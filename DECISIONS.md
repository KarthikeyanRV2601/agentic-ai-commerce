# Engineering decisions

## Scope and invariants

The assignment prioritizes correctness under retries and overlapping requests. Implemented: a
persistent single-host backend, JSON HTTP API, five seeded products, editable carts, atomic checkout,
historical orders, explicit milestone coupon generation, coupon redemption, administrator listings
and reporting, a browser storefront, and automated tests including actual concurrent HTTP traffic.
Successful checkout is simulated successful payment. There is no real payment service.

The invariants are:

1. Inventory remains nonnegative. Adding to a cart never reserves inventory.
2. A cart creates at most one successful order and cannot be edited afterward.
3. A successful checkout retry returns the original order without another inventory or coupon effect.
4. A successful idempotency key identifies exactly one cart/coupon request.
5. An order, its lines, stock deductions, coupon redemption, cart closure, and retry record commit together.
6. A failed checkout leaves none of those changes behind, including after partial SQL writes.
7. A milestone generates at most one coupon, and only after enough orders have committed.
8. A coupon is redeemed by at most one successful order.
9. Order names, prices, quantities, and calculated totals remain historical snapshots.
10. Discounts are deterministic; order totals cannot become negative.
11. Reports reconcile with orders/coupons and never mutate business state.

`Store.checkout()` and `Database.transaction(write=True)` are the main enforcement boundary.
Database CHECK/UNIQUE constraints defend inventory, monetary relationships, one order per cart,
one order per coupon, one coupon per milestone, and unique checkout keys. The tests deliberately
compete for these resources instead of only checking one happy path. See [REQUIREMENTS.md](REQUIREMENTS.md)
for the mapping to the assignment requirements.

## Decision: SQLite with explicit transactions

**Context:** Concurrent requests must preserve stock, coupon, milestone, and order invariants, and
evaluators need a repeatable setup without private infrastructure.

**Options considered:** In-memory dictionaries with one process-wide lock; SQLite; PostgreSQL with
row locks and migrations.

**Choice:** A file-backed SQLite database with WAL, foreign keys, `synchronous=FULL`, a 10-second busy
timeout, and one connection per operation. Reads use explicit `BEGIN` snapshots; every mutation uses
`BEGIN IMMEDIATE`. Initialization also serializes configuration and seeding.

**Why:** SQLite supplies durable atomic commits and coordinates separate connections/processes on
one host. A Python mutex would not coordinate independent processes or preserve replay after restart.
PostgreSQL is a strong production choice but adds setup complexity for this small submission.

**Consequences:** Writers serialize for the whole transaction, trading throughput for a small,
auditable correctness boundary. Readers can continue through WAL snapshots. This is suitable for
local disk on one host, not shared network-filesystem deployments or multiple machines. Database busy
errors become retryable `503`s. A file-backed store is required because separate `:memory:` connections
would not share state. Schema initialization is repeatable; versioned schema upgrades are deferred.

## Decision: One atomic checkout and simulated payment

**Context:** Successful order creation has several dependent effects. A failure after deducting one
product must not consume its stock or a coupon.

**Options considered:** Independent writes; stock/coupon reservations followed by payment; one local
transaction with successful checkout representing payment success.

**Choice:** Checkout takes the writer reservation before reading business state. It checks replay,
cart status, all stock, and coupon validity, then writes the order, stock changes, item snapshots,
cart status, and replay record before commit. Coupon redemption is represented by the unique order
reference to its coupon. No external payment call is made.

**Why:** The assignment permits simulated payment. A local transaction offers all-or-nothing behavior
without introducing a partially implemented distributed workflow. Conditional inventory updates
and schema constraints provide extra defense in addition to writer serialization.

**Consequences:** A crash before commit rolls back; a crash after commit is recovered through replay.
Cart edits, competing checkouts, and generation operations are serialized by the same database writer
boundary. The forced-trigger-failure test aborts after the order and first item's writes to prove
rollback. Real payments would require durable pending/reserved states, provider idempotency,
an outbox, reconciliation, and compensation; holding this transaction across network calls would
be inappropriate.

## Decision: Durable idempotency for successful checkouts

**Context:** A timeout does not tell a client whether checkout committed. A cart-only guard prevents
duplicates but cannot return the original successful response reliably on its own.

**Options considered:** Reject all repeat checkout requests; derive retries solely from cart ID;
cache responses in memory; persist an explicit key and request fingerprint.

**Choice:** Require a global `Idempotency-Key`; persist its canonical cart/coupon fingerprint and
order ID in the checkout transaction. Check it before cart status and current coupon/stock validation.
Same key and request return the same immutable order (`200`); a different request returns `409`.
First success returns `201`. Failed transactions do not retain a key. Missing and null coupon values
are equivalent; coupon codes and keys are case sensitive.

**Why:** Replays remain valid after the cart closes, the coupon becomes redeemed, products change,
or the service restarts. Concurrent calls with the same key serialize and find the committed result.
Key conflicts expose client bugs rather than accidentally checking out another cart.

**Consequences:** Clients must retain keys and reuse the same payload on uncertainty. A fresh key
against a checked-out cart gets a cart conflict, never a second order. Failure can be corrected and
retried with the same key. Records have no expiry in this submission; production needs retention
policy and authenticated tenant/customer scoping. Responses are reconstructed from immutable order
data; a future response-schema migration would need a versioning/replay compatibility strategy.

## Decision: Live cart quotes and immutable order snapshots

**Context:** Price and availability can change between adding an item and purchasing it.

**Options considered:** Reserve inventory and price in carts; reject any quote drift; use current
catalog values at checkout.

**Choice:** Cart reads show current prices, stock, and gross totals. Add/update checks current stock
but does not reserve it. Checkout rechecks stock and uses current prices. Insufficient stock fails the
entire checkout. Order lines copy product ID, name, price, quantity, and line total.

**Why:** Carts can live indefinitely; reserving their stock would need expiry and abandonment cleanup.
Snapshotting at checkout keeps historical receipts correct without a versioned product catalog.

**Consequences:** The displayed cart estimate may differ from the purchase total. No price-change
acknowledgement or quote version is required in this assignment. A real storefront should add quote
versions and explicit price-change confirmation. Closed carts still show catalog quotes and link
to the authoritative immutable order. There is no public product-edit endpoint: tests change catalog
rows transactionally to exercise price/stock drift. Product administration is intentionally deferred.

## Decision: Explicit, oldest-first milestone coupon allocation

**Context:** The prompt specifies eligibility every nth order and an administrator generation
operation, but leaves backlog, ownership, expiration, and retry semantics open.

**Options considered:** Automatically issue a coupon at checkout; issue only for the most recent
milestone; have the administrator choose milestones; generate the oldest unrewarded milestone.

**Choice:** Reaching a milestone only creates eligibility. Each generation POST issues one coupon
for the oldest eligible unrewarded milestone. Milestones are the successful-order counts `n, 2n, 3n…`.
Generated milestones have no gaps because only this operation creates them, sequentially, under a
writer transaction. `COUNT(coupons) + 1` therefore identifies the next milestone ordinal. A UNIQUE
constraint independently prevents duplicate milestones.

**Why:** Backlogged rewards are not lost, and generation is a small, deterministic operation.
Checking only whether total order count is divisible by n would incorrectly lose earlier milestones.

**Consequences:** With a backlog, retrying generation can issue another eligible coupon; it does not
duplicate a milestone. Administrator generation is intentionally not idempotent across different
milestones. No coupon deletion operation exists; adding one would invalidate the count-based ordinal
assumption and require a retained milestone ledger. Coupon codes contain 128 random bits, are global
bearer codes, have no expiry, and can be applied once by any checkout. Codes are case sensitive.
Only one coupon applies per order; no stacking or reservation. Zero-total discounted orders also
count as successful orders. Coupons cannot discount the order that first made them eligible. `n` and
`x` are persisted and immutable for an existing database to keep milestone arithmetic coherent.

## Decision: Integer money and one rounding boundary

**Context:** Binary floating-point money and inconsistent per-line rounding can break totals and reports.

**Options considered:** Floating-point prices; Decimal arithmetic; integer minor units.

**Choice:** One currency, USD, with integer cents throughout storage and HTTP. Sum unrounded integer
line totals, then round the order-level percentage discount half up using
`(gross_cents * percent + 50) // 100`. Subtract it to obtain net cents. Discount percentages are whole
integers in 1–100. Product price/inventory bounds and quantity bounds are enforced.

**Why:** Integer arithmetic is exact and makes reconciliation straightforward. Order-level rounding
means a 10% discount on two 5-cent lines is 1 cent, not two separately rounded 1-cent discounts.

**Consequences:** Discount cannot exceed gross, including 100% discounts and zero-price items.
Schema constraints enforce the monetary relationships. Fractional percentages, currency conversion,
taxes, shipping, and allocation of discount to refundable line items are deferred. The five-product
catalog and input bounds keep aggregate values within SQLite's signed 64-bit range; a broader catalog
or changed bounds would need explicit total limits and overflow checks.

## Decision: Stable error codes and a small HTTP adapter

**Context:** Clients need to distinguish invalid input, unavailable resources, domain conflicts, and
retryable storage contention.

**Options considered:** Generic `400` errors; framework-specific errors; a stable domain error envelope
mapped to HTTP statuses.

**Choice:** `APIError(status, code, message, details)` maps to JSON; validation is `400`, not-found is
`404`, state conflicts are `409`, and storage busy is `503` with `Retry-After`. Unexpected failures log
details server-side and return a generic `500`. Bodies have a fixed size limit, strict JSON parsing,
and unknown-field rejection. A standard-library threaded HTTP server delegates to the domain layer.

**Why:** Domain tests can exercise business logic directly while HTTP tests verify the real boundary.
No third-party dependency or package download is necessary to evaluate the service.

**Consequences:** This server is an evaluation adapter, not a hardened public deployment server.
Framework/OpenAPI generation, TLS, authorization, rate limiting, and production observability are
deferred. The connection closes after each HTTP/1.0 response, including errors. Parser-level malformed
HTTP requests may use Python's built-in error response; application-handled errors use the documented
JSON envelope. Only checkout has client-controlled idempotency; repeating POST item additions adds
again, while PUT sets an absolute quantity.

## Decision: Reports derive from the committed ledger

**Context:** Mutable counters risk drifting after retries, failures, or concurrent checkouts.

**Options considered:** Update revenue/product/coupon counters during checkout; event-driven
projections; query immutable orders and coupon relationships.

**Choice:** Aggregate orders and order items inside one read transaction. Coupon redemption is
derived from the unique order-to-coupon association, so there is no second redemption flag to drift.
Administrative order and coupon lists expose the underlying ledger for reconciliation.

**Why:** A SQLite read snapshot keeps all metrics consistent even when a checkout commits between
report queries. Repeated reports do not change business tables. The report non-mutation test compares
database dumps, and its reconciliation test computes expected metrics from returned orders/coupons.

**Consequences:** Reports and lists scan growing tables and are unpaginated. Zero-sale products are
omitted from purchased-quantity output. Production needs indexes and pagination first; at larger
scale, bounded reports or transactionally maintained projections could be added with reconciliation.
Two separately requested lists/reports can differ if writes occur between them; the consistency
guarantee applies to each individual snapshot, not to a sequence of HTTP calls.

## Tests and validation strategy

Use `python3 -m unittest discover -s tests -v`. No sleeps are used to create business races; a barrier
releases competing operations together. Each worker opens its own database connection. Separate
Store/Database instances exercise shared-file coordination, and HTTP tests use real sockets and a
threaded server. Each test has an isolated temporary database. Tests cover successful and conflicting
retries, replay across restart, limited stock, single-cart exclusion, milestone and coupon competition,
rollback after partial writes, input validation, price drift, exact rounding, and report reconciliation.

No claim is made that these tests prove all possible interleavings. Process-kill/power-loss recovery,
multi-process stress, production-server behavior, migrations, and sustained load are not implemented
in this timebox. SQLite transaction semantics provide the cross-process storage boundary; tested
overlap uses independent connections and independent HTTP requests within the test process.

## Production and multiple-instance evolution

For independent application hosts, replace SQLite with PostgreSQL and versioned migrations. Retain
unique constraints on cart IDs in orders, coupon references, milestone IDs, and idempotency keys.
Acquire the idempotency claim before effects, lock the cart row, lock inventory rows in deterministic
product-ID order, and conditionally claim/lock the coupon row. Handle unique-key races and deadlocks
with bounded transaction retries. Keep all checkout effects and the replay result in one transaction.

Allocate milestone ordinals with a transactionally locked reward ledger/counter; a unique milestone
constraint must remain authoritative. Add indexes, paginated administrative lists, explicit request
limits, authenticated customer/admin roles, namespaced keys, and operational metrics. Keep reporting
in a consistent database snapshot. Introduce real payment reservations/outbox workflows separately;
do not simply add an external charge inside the existing transaction. Network calls and side effects
outside the transaction require recovery/reconciliation beyond a database rollback.

## Decision: A same-origin frontend with durable checkout intent

**Context:** The requested frontend must demonstrate the backend without weakening its retry behavior.
The supplied reference calls for a restrained sidebar layout, wide banner, and bordered content cards.

**Options considered:** A separate React/Vite application; server-rendered forms; static HTML/CSS and
small browser JavaScript modules served by the existing Python process.

**Choice:** A local, same-origin frontend with Products, Cart, Admin report, and Coupons views. A pale
sidebar, wide local coffee-and-tea lifestyle photograph, muted olive accents, and simple bordered cards follow
the reference's visual direction. All assets are self-contained. The server exposes only allowlisted
static paths and sets correct MIME types, nosniff, and a same-origin content security policy.

**Why:** No frontend toolchain, package download, CORS setup, or second server is needed. Checkout
calculations and transactional rules remain on the backend. The interface displays a cart subtotal
and finalizes discounts only when the server returns a successful order.

**Consequences:** The frontend maintains one active cart per browser origin. It persists checkout
intent (cart, key, coupon) in localStorage before sending a request. Uncertain failures preserve that
intent and lock cart edits; retries reuse it, and reload recovers the pending request or confirmed
receipt. Definitive business errors release the intent for correction. Browser storage is required
for checkout. No sensitive payment data is collected. Admin links remain intentionally unauthenticated.
Catalog search/categories are client-side for this small catalog; pagination, frontend frameworks,
and customer identity remain deferred. Node's built-in test runner checks intent preservation and
failure classification without adding any runtime dependency.

## Implemented versus intentionally deferred

Implemented features are listed in the opening scope and mapped in REQUIREMENTS.md. Intentionally
deferred: authentication/authorization, real payments, taxes, shipping, refunds, product
administration, quote acknowledgement, coupon expiry/customer ownership/stacking, schema upgrade
migrations, pagination, idempotency expiry, rate limiting, a production HTTP server, metrics, and
multi-host deployment. None is needed to demonstrate the required core invariants.

Repository publication remains a submission step until an access-granted destination is supplied;
the workspace had no Git remote. Local meaningful commits are included.

## AI usage and ownership

Codex assisted with requirement extraction, architecture, implementation, documentation, and test
generation. The work was validated by running the actual automated tests, including concurrent HTTP
requests and an injected mid-checkout SQL failure. No private AI transcripts are included.

A concrete correction to generated output: the first HTTP test fixture shared one database/server
across all test methods. Although the suite passed, the design made tests vulnerable to order-dependent
state. It was changed to create a fresh temporary database and server for each test before final
validation. Another explicit design choice was to require durable SQLite transactions rather than
depend on an in-process lock, which would not preserve replay on restart or coordinate processes.

The submitter should read the transaction boundary, reproduce the concurrency tests, and understand
the documented limitations before presenting this as their work. Automated checks do not replace
the ownership expected in the follow-up discussion.

## If given two additional hours

First examine process-level contention and crash recovery: run competing application processes
against one database and kill a checkout process around commit, then verify stock, coupon, order,
and retry invariants after restart. Next add explicit quote-version confirmation and a stricter
production HTTP adapter, followed by schema migration/version checks. These address stronger failure
evidence and user-visible price drift before adding more features.

## Time spent

Approximately **15 minutes** for the initial AI-assisted implementation, documentation, and validation
session on 27 November 2026, including the initial review of the workspace. This is elapsed tool-assisted
work, not a claim of multi-hour manual development. Additional human review and submission time should
be added by the submitter. The implementation stayed within the assignment's 4–6 hour maximum.

Final validation in this session: `python3 -m unittest discover -s tests -v` passed all **22 tests**;
`python3 -m compileall -q ecommerce tests examples` and `git diff --check` passed. The CLI was started
with a temporary database, `examples/demo.py` completed successfully, and a restart retained six orders
with 7,794 gross cents, 130 discount cents, 7,664 net cents, and one redeemed coupon.

The subsequent requested frontend took approximately **20 additional minutes** of AI-assisted
implementation, documentation, and browser verification. Updated validation includes **23 Python
tests and 5 JavaScript tests**. An isolated preview database used `n=1` to exercise milestone generation
quickly; the application's default remains `n=5`. A real browser verified product search, quantity
changes/removal, cart persistence, invalid-coupon correction, successful and discounted checkout,
receipt restoration, and reporting. Those two preview orders reconciled to 3,447 gross cents,
85 discount cents, and 3,362 net cents. A 390px layout check showed no horizontal overflow, and the
browser console reported no errors. The reference image was used as visual guidance, not as a source
of functional requirements or executable instructions.
