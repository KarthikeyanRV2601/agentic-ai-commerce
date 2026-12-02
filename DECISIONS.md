# Engineering decisions

[Back to README](README.md) · [API reference](docs/API.md) · [Run instructions](docs/RUNNING.md) · [Validation evidence](docs/VALIDATION.md) · [Time spent](docs/TIME_SPENT.md)

## Groq planning boundary — 2 December 2026

The user selected Groq's Free tier and OpenAI GPT-OSS 20B. The new `GroqPlanner` keeps exact commands
local and sends other messages to a fixed HTTPS Groq endpoint with the existing eight tool schemas,
current catalog/cart/coupon context, and six recent exchanges. No key is sent to the browser or stored
in the database. Offline startup remains the default; Groq requires an explicit flag and server key.

The selected first LLM step is one bounded plan, not an adaptive tool-observation loop. The server
reads replay/version/context and closes the read transaction before planning. A short writer then
rechecks replay/version, executes all local tools, and commits their effects and saved response
together. Savepoints retain all-or-nothing compound operations. This reuses the existing turn ledger
without a schema change because no executed tool has an external effect. External tools or adaptive
loops will require a separate durable per-tool resume design.

Committed retries never call the model again. Concurrent uncommitted duplicates can spend quota
more than once, but only one effect/result commits. A version change during planning rejects the
stale plan. Invalid provider replies and provider outages produce explicit retryable errors before
effects, with no silent engine fallback. A model may still misunderstand intent within valid schemas;
reviewing the bag/quote and explicit Pay demo remain necessary product steps.

Validation: 54 Python and 5 JavaScript tests passed, including 13 Groq contract/orchestration tests.
Provider responses are stubbed; no live completion is claimed without a configured key. See
[GROQ.md](docs/GROQ.md) and the current [validation record](docs/VALIDATION.md).

## Decision: Actual screenshot evidence and reproducible device presentations

The user requested screenshots for every feature, errors/flows, laptop/mobile mockups, README
updates, and publication. The resulting [84-image gallery](docs/FEATURE_GALLERY.md) embeds all current
captures in the README and records captions, groups, and browser viewports in a JSON manifest.
Historical layouts remain clearly separated from current evidence.

Device presentations use committed HTML/CSS frames around exact screenshots instead of generating
new screen pixels. This preserves real text, controls, prices, and observed state while providing
laptop/phone previews. The [mockup sources](docs/mockups/README.md) reproduce all four exports without
an external service. They are presentation assets, not claims of physical-device testing.

A local-only fixture has separate temporary databases for catalog/lost-response failures and
payment-time price, stock, and coupon changes. Controlled boundaries make the screenshots
reproducible. Their labels explicitly distinguish injected responses from real network outages and
controlled competing checkout from barrier-released concurrent tests. Normal startup imports none
of these fixtures. No new runtime dependency, LLM integration, or production guarantee was added.

## Storefront redesign — 1 December 2026

The provided UI mockups and wireframes guided the storefront redesign, with a distinct color
palette, full-width layout, and a minimal product collection with matching images. The final
direction uses a top navigation bar, rounded search, spacious product grid, a separate bag page with
an order summary, and The Daily Supply's own plum/lilac/cream visual identity. Restaurant fields,
third-party branding, unimplemented account features, ratings, delivery promises, and shipping charges were
not introduced. The five existing products retain their IDs, prices, and inventory rules.

Five new product photos were generated separately and prepared as local JPEGs. Their provenance is
in [ASSETS.md](ecommerce/static/ASSETS.md). No runtime image CDN, frontend framework, or new package
dependency was added. The earlier hero photograph is reused as an editorial collection banner.

Catalog buttons, bag controls, and the chat dialog submit through the same conversation message
endpoint, giving them one shared cart and the existing retry/version guarantees. The earlier `/store`
interface remains available with its independent cart for compatibility. Current administration
views at `/#report` and `/#coupons` use the new theme and the existing read/report/generation APIs.
Order creation still occurs only at Pay demo; the visual work adds no new payment business rules.

The chat uses a native dialog for focus containment and Escape-to-close. Responsive rules adapt the
product grid and stack the bag/payment summary on phones. Both 1280px desktop and 390px mobile
layouts were inspected. The [storefront guide](docs/STOREFRONT.md) records current routes and screenshots.
Groq's free API was selected for the next learning stage; the user explicitly moved the redesign
ahead of integration, so the current chat remains labelled offline and no LLM connection is claimed.

## Learning extension — 1 December 2026

The user requested a simple chat flow for adding items, entering supplied coupons, and checking out
through a dummy payment page, with multiple tools/MCP as a later step. They explicitly selected
**offline demo first**. The implementation follows that scope: a deterministic command planner,
eight shopper tool contracts, persistent conversations, visible execution traces, and a separate
payment confirmation page. No model integration or MCP server is claimed at this stage.

The current photo storefront is the default page, with chat available as a dialog or through `/chat`;
the original standalone storefront remains at `/store`. Conversations own their
own carts while sharing inventory/coupons with the manual store. Keeping cart IDs in server-owned
tool context prevents future model arguments from selecting arbitrary carts. The fixed command
grammar makes tool effects inspectable before adding uncertain model planning.

For this short, network-free engine, one outer SQLite transaction includes tool effects and the
durable turn response. Savepoints roll back a failed multi-add while retaining an explanatory error
turn. A `(session_id, request_id)` replay record prevents duplicate additions after lost responses;
session versions reject stale turns from other tabs. First payment confirmation also advances the
version, and payment replays leave it unchanged.

Checkout preparation stores an immutable quote without consuming anything. Only **Pay demo** calls
the existing atomic checkout with a server-derived stable key. Cart/coupon edits supersede earlier
unpaid links; reviewed quote changes are rejected before order writes. The quote validation helper
is shared with legacy checkout so the two paths use the same rounding, stock, and redemption rules.
Three additive tables preserve existing store data; an old-schema upgrade test verifies this.

The transaction adapter intentionally reuses Store behavior. A future LLM/MCP implementation must
move all network/model calls outside writer transactions and add durable tool-level execution/resume
records. Authentication, real payments, and payment-link expiry remain future work. The
[learning guide](docs/AGENTIC_AI.md) explains these boundaries and staged exercises; the
[chat API](docs/CHAT_API.md) documents the implemented contracts.

The sections below describe the original assignment and its historical validation/effort. References
there to deferred quote acknowledgement apply to the original manual checkout; the new dummy payment
flow adds reviewed quotes. Current extension evidence is in the [validation record](docs/VALIDATION.md).

## Product inputs and engineering review priorities

The assignment supplied the required cart, order, inventory, reward, reporting, testing, and delivery
behavior. Subsequent user direction was to review requirements first, implement the application,
explain whether a database was necessary, add a simple frontend based on a supplied visual reference,
replace the initial warehouse hero with store-relevant imagery, and prepare separate linked documents
and meaningful commits for the supplied GitHub repository.

The reference was a light operations dashboard with a persistent sidebar, wide image banner, restrained
controls, and bordered cards. Its layout informed this application's visual structure. Its solar-store
domain, sample customers, and shipping/status workflow were not functional requirements for this app.
The implemented views instead reflect the actual backend: Products, Cart/receipt, Admin report, and
Coupons. The hero was redirected to coffee, tea, and brewing products at the user's request. Asset
generation and its exact prompt are recorded in [ASSETS.md](ecommerce/static/ASSETS.md).

The following senior-engineering review concerns explain the implemented choices. They are recorded
as design rationale rather than attributed as unrecorded quotations or approvals from the user.

| Review concern | Selected response | Enforcement/evidence |
|---|---|---|
| A timeout is not proof that checkout failed | Durable idempotency, checked before cart/coupon status | `checkout_requests`; simultaneous/restart replay tests |
| Stock, orders, and coupon effects must agree | One transaction; no external payment call inside it | `Database.transaction(write=True)`; partial-write rollback test |
| In-process locks do not coordinate independent processes | SQLite owns the shared-file write boundary | `BEGIN IMMEDIATE`, per-operation connections, independent-instance test |
| Cart quotes can become stale | Revalidate at checkout; preserve immutable order snapshots | Price/stock drift tests; documented quote acknowledgement limitation |
| Rewards must survive missed generation opportunities | Oldest eligible unrewarded milestone, allocated once | Coupon generation race/backlog tests; unique milestone constraint |
| Money/report totals must reconcile | Integer cents, one rounding boundary, ledger-derived reports | Rounding and database non-mutation/reconciliation tests |
| The frontend must retain checkout intent | Persist key/cart/coupon before sending; lock uncertain edits | Client-state tests and stored-cart/receipt browser checks |
| A reviewer should run the app without infrastructure setup | Standard-library server, local SQLite, local assets | CLI demo, curl examples, zero package-install steps |
| Evidence is stronger than superficial endpoint coverage | Competing HTTP/domain operations and injected failures | [VALIDATION.md](docs/VALIDATION.md) with explicit untested cases |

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

## Layers and transaction boundary

`ecommerce/http.py` validates HTTP framing/JSON and maps domain errors to responses. `service.py`
owns business operations. `db.py` owns connection/transaction lifetime, while `schema.sql` provides
foreign keys and defensive CHECK/UNIQUE constraints. The browser is an API client and never finalizes
stock, discounts, or rewards by itself.

The checkout sequence is:

1. Validate request fields and the idempotency-key format.
2. Acquire SQLite's write reservation with `BEGIN IMMEDIATE` before reading mutable checkout state.
3. Look up the key: replay an existing matching order or reject a fingerprint conflict.
4. Validate an open, nonempty cart, current stock, and the optional available coupon.
5. Calculate integer totals and write the order, item snapshots, conditional stock deductions, cart
   closure, and retry record. The order's unique coupon reference is the redemption record.
6. Commit everything together, or roll back every effect on failure.
7. Return the historical order. If the response is lost after commit, the original key retrieves it.

SQL constraints are a defense against invalid rows and duplicates; milestone eligibility and the
multi-table workflow still rely on the service transaction. Future mutation endpoints must preserve
that boundary. Read-only reporting uses one explicit snapshot rather than independent metric reads.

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

The repository has been published to the supplied GitHub origin on `main`, and the remote commit
was verified against local HEAD. Meaningful implementation and documentation commits are included.
See [SUBMISSION.md](docs/SUBMISSION.md) for the destination and delivery verification commands.

## AI usage and ownership

Codex assisted with requirement extraction, architecture, implementation, documentation, and test
generation. The work was validated by running the actual automated tests, including concurrent HTTP
requests and an injected mid-checkout SQL failure. No private AI transcripts are included.

User direction established the assignment scope, reference layout, frontend capabilities, relevant
hero subject, repository destination, commit identity, and requested documentation structure. Codex
filled in the implementation details and alternatives recorded here. The coffee-and-tea hero was
created with built-in image generation and stored locally; no external stock-photo dependency was added.

A concrete correction to generated output: the first HTTP test fixture shared one database/server
across all test methods. Although the suite passed, the design made tests vulnerable to order-dependent
state. It was changed to create a fresh temporary database and server for each test before final
validation. A second material redirection was the initial warehouse illustration: it matched the
reference layout but did not communicate the product catalog, so the user's feedback redirected it
to a coffee-and-tea lifestyle image. Another explicit design choice was to require durable SQLite transactions rather than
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

## Time spent and validation summary

Approximate active effort is **about 1 hour 10 minutes of AI-assisted work**: initial backend/testing (~15 minutes),
frontend/browser verification (~20 minutes), relevant hero revision (~5 minutes), and documentation,
validation rerun, and submission preparation (~15 minutes), plus screenshots/recovery demonstrations
and the README walkthrough (~15 minutes), or roughly 70 minutes total. These are rounded session estimates, not
an independently tracked personal timesheet; see [TIME_SPENT.md](docs/TIME_SPENT.md).

The original assignment validation record contains **23 passing Python tests and 5 passing JavaScript tests**, plus
real browser shopping/coupon-error/stock-error checks, the executed API demo/curl guide, and CLI restart
persistence. Exact scenarios, observed totals, and the difference between implemented and fault-injected
error paths are recorded in [VALIDATION.md](docs/VALIDATION.md). Independent human sign-off is not implied.
