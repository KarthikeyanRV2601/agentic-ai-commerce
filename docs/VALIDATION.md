# Validation record and review checklist

[Back to README](../README.md) · [Run instructions](RUNNING.md) · [API reference](API.md) · [Design decisions](../DECISIONS.md)

## Groq planning integration — 2 December 2026

| Check | Command or method | Observed result |
|---|---|---|
| Full regression suite | `python3 -m unittest discover -s tests -v` | **54 tests passed**, including 13 new Groq contract/orchestration checks |
| Client checkout-state suite | `node --test tests/checkout_state.test.mjs` | **5 tests passed** |
| UI script syntax | `node --check ecommerce/static/chat.js` | Passed after mode-label and in-dialog error changes |
| Missing-key startup | Subprocess CLI test with GROQ_API_KEY absent | Exit 2 with configuration message; no database created |
| Model validation | Stubbed real response envelope through GroqPlanner | Eight allowed tools only, bounded plan, strict JSON, no invented coupon, no pay/admin/foreign cart arguments |
| Durable execution | Concurrent identical plans and restarted replay | One committed cart effect; completed replay makes no model request |
| Writer boundary | Block stubbed planning, acquire an independent writer, change conversation | Writer acquired during planning; stale result rejected with CONVERSATION_CHANGED |
| Error handling | Stubbed HTTP/auth/quota/timeout/transport/malformed/oversized responses | Explicit safe errors; no raw provider body/key leaked; no automatic provider retry |
| UI, controlled provider stub | Actual browser message input, tool disclosure, mode/model note, checkout redirect, Pay demo, receipt reload | Two coffees and one mug, 4098 cents; same confirmed receipt after reload |
| UI retry, controlled provider stub | One injected LLM_RATE_LIMITED, reload, Retry last message safely | Visible error in the dialog, locked mutations while pending, recovery without cart changes |
| Documentation and source checks | Local target/anchor scan, credential-pattern scan, compilation, `git diff --check` | 17 Markdown files and 371 local targets/anchors pass; no credential patterns; Python compilation and whitespace pass |

**Validation Anchor Used:** `python3 -m unittest discover -s tests -v`

All model outputs in these checks are controlled stubs, not live Groq completions. A temporary local
UI fixture replaced only the provider response; planning validation, tools, transactions, HTTP, browser
state, and payment were the real application. An initial UI check showed the provider error was behind
the dialog; rendering it inside the dialog was corrected and verified. The first unprivileged HTTP
test run could not bind a socket under the sandbox; the complete socket-enabled run passed.

No API key is configured in the implementation environment. Live account/model access, provider
semantic accuracy, actual quota/latency, and end-to-end TLS/network behavior remain unverified.
The configured mode label is not a successful provider connectivity check. Existing screenshots
record the earlier offline mode; no synthetic screenshot is presented as live model evidence.
See [GROQ.md](GROQ.md) for setup and exact guarantees. No MCP or external payment was added.

## Complete feature gallery and device documentation — 1 December 2026

This is the latest validation pass; earlier records below retain their original scope and counts.

| Check | Command or method | Observed result |
|---|---|---|
| Full Python regression | `python3 -m unittest discover -s tests -v` | **41 tests passed** |
| Client checkout-state tests | `node --test tests/checkout_state.test.mjs` | **5 tests passed** |
| Script syntax | `node --check ecommerce/static/chat.js` | Passed |
| Python compilation | `python3 -m compileall -q ecommerce tests examples` | Passed, including the local gallery fixture |
| Current feature gallery | Actual browser navigation/input/actions; [complete index](FEATURE_GALLERY.md) | 84 JPEG captures, all embedded in README; all eight tools represented |
| Catalog/bag | Search plus category, both sorts, no-results clear, selected add quantity, typed replacement, increment/decrement, removal, new session, sold-out state | Expected counts/totals; invalid quantity preserved the bag |
| Chat and ordinary errors | Tool traces, help, unknown product/coupon, quantity/stock/empty-cart errors, multi-add rollback | Correct error/rollback states; no partial multi-add effects |
| Coupons/payment | Generation, apply/remove from bag/chat/manager, quantity recalculation, normal/discounted payment, receipt reload, superseded/missing/unknown link | Tea order: 849 gross cents, 85 discount, 764 net; original receipt retained |
| Normal-fixture report | Three orders; compare purchased units, gross, discount, net, coupon counts | Coffee 1, tea 1, kettle 2; gross 12146, discount 85, net 12061 cents; coupons 2 generated / 1 available / 1 redeemed |
| Stale second tab | Same conversation in two actual browser tabs; first tab changes it, second tries a mutation | CONVERSATION_CHANGED, refresh, then one explicit intended addition; no silent stale mutation |
| Pending-turn recovery | Injected 503 after an add commits; reload then safe retry | Pending envelope retained, edits locked, one coffee at 1299 cents recovered |
| Payment-response recovery | Injected 503 after payment commits, repeat confirmation | Original receipt; one order and one deduction |
| Payment boundary fixtures | Controlled price increase, zero stock, competing real coupon checkout before confirmation | QUOTE_CHANGED / INSUFFICIENT_STOCK / COUPON_ALREADY_REDEEMED; correction/review paths captured |
| Phone views | 390 × 844 browser viewport: catalog, navigation, bag, chat/trace, payment review, coupons, report | Responsive views captured; no physical hardware claim |
| Device presentation | Four native HTML/CSS boards, full-page browser export | Four 1400 × 1040 JPEGs; loaded images, captions, and frame alignment visually inspected |
| Documentation/assets | Local Markdown target/anchor scan, manifest/README comparison, JPEG header/dimension checks, `git diff --check` | 16 Markdown files and 354 local targets/anchors resolve; all 84 unique captures and four device exports are embedded; mockup source links and whitespace pass |

**Validation Anchor Used:** `python3 -m unittest discover -s tests -v`

The normal n=1/x=10 gallery and each controlled fixture use separate temporary databases. User demo
data was not reset. The [fixture guide](FEATURE_GALLERY.md#controlled-recovery-and-payment-boundary-fixtures)
explains each trigger. HTTP 503 substitution is not a real outage/crash test; the coupon fixture
executes a competing checkout before confirmation, while the automated suite exercises concurrent
requests independently. Screenshots are actual renders, and device frames are labelled mockups.
Documentation targets, image signatures/dimensions, manifest completeness, and whitespace passed
before publication. No automated DOM regression suite, formal accessibility audit, physical-device,
LLM/MCP, or real-payment validation is claimed.

## Current storefront redesign — 1 December 2026

| Check | Command or method | Observed result |
|---|---|---|
| Full regression suite | `python3 -m unittest discover -s tests -v` | **41 tests passed**; existing HTTP asset test extended to all five product JPEGs |
| Existing client checkout-state suite | `node --test tests/checkout_state.test.mjs` | **5 tests passed** |
| New storefront script syntax | `node --check ecommerce/static/chat.js` | Passed |
| Python compilation | `python3 -m compileall -q ecommerce tests examples` | Passed |
| Desktop storefront | 1280px browser; actual search, filters, selected quantity, add controls, price sort | All five photos loaded; page width 1280px; expected filter/sort results |
| Shopping bag | Actual increment/decrement, removal, coupon entry, navigation, and chat interactions | Bag totals and count updated; chat and product buttons used the same cart |
| Errors | Invalid coupon and excessive kettle quantity | `COUPON_NOT_FOUND` / `INSUFFICIENT_STOCK`; rejected changes did not affect the cart |
| Checkout and receipt | Two completed dummy orders, including a generated coupon entered in the bag | Discounted tea: 849 gross cents, 85 discount, 764 net; receipt survived reload |
| Report reconciliation | Redesigned admin overview after both orders | Two orders; 4947 gross cents, 85 discount, 4862 net; coffee 2, mug 1, tea 1 |
| Retry from a product card | Isolated retry fixture substituted one 503 after committing `add 1 coffee`; reload and retry through the new dialog | One saved turn and one coffee at 1299 cents; new mutations disabled while pending |
| Mobile layout | 390px viewport; actual catalog and bag inspected | Page width matched 390px, two-column catalog, stacked bag/summary; temporary viewport reset |

**Validation Anchor Used:** `python3 -m unittest discover -s tests -v`

Product photos are illustrative generated assets. Screenshots 28–33 capture the redesigned catalog,
bag, receipt, chat dialog, and mobile pages; earlier captures remain historical layouts. The new
browser checks used a separate n=1/x=10 database and a temporary retry-fault database. No original
store data was reset. The injected HTTP 503 is not a real network outage. There is no automated DOM
suite or formal accessibility audit, and LLM/MCP/real payment behavior remains outside this revision.

## Offline shopping chat — 1 December 2026

This section records the later learning extension. The original assignment's validation record below
is retained with its original date and counts.

| Check | Command or method | Result |
|---|---|---|
| Full Python suite | `python3 -m unittest discover -s tests -v` | **41 tests passed** (18 new chat/payment/upgrade checks; original 23 retained) |
| Existing client checkout state | `node --test tests/checkout_state.test.mjs` | **5 tests passed**; these are the original manual-store tests |
| New chat script syntax | `node --check ecommerce/static/chat.js` | Passed |
| Python compilation | `python3 -m compileall -q ecommerce tests examples` | Passed |
| Chat browser journey | Actual form/button interactions against an isolated n=1/x=10 database | Product additions, invalid coupon, stock rejection, redirect, Pay demo, persisted receipt, new order, valid coupon, tool trace |
| Discounted dummy payment | Entered generated coupon in chat and confirmed payment | 849 gross cents, 85 discount cents, 764 net cents |
| Chat replay UI | Separate `examples/chat_retry_fault_server.py` process; one injected post-commit 503, reload, Retry last message safely | One saved add turn; cart remained two coffees and one mug at 4098 cents |
| New screenshots | Real browser captures 25–27, linked from README/learning guide | Shopping chat, payment review, discounted confirmation |

**Validation Anchor Used:** `python3 -m unittest discover -s tests -v`

The new automated tests cover multi-add rollback, lost-response replay across restart, concurrent
message retries, conflicting IDs and stale versions, tool allowlisting/argument validation, failed
turn persistence, invalid/used coupons, empty carts, quantity errors, and unknown/ambiguous commands.
Payment coverage includes repeated/concurrent confirmation, failures after partial checkout writes,
superseded links, reviewed-price drift, last-unit competition, coupon competition, stale chat commands
after payment, and additive schema upgrade without resetting existing carts/inventory.

An initial coupon-race assertion assumed which cart would win; it was corrected to verify the winner
and loser independently of thread scheduling. The final full suite passes. Browser tests used only
disposable demo data; the pre-existing store database was not used for them.

The retry fixture deliberately substitutes an HTTP 503 after commit. It is not evidence of a real
network disconnection or power-loss test. There is no new automated browser/DOM suite; the new chat UI
was exercised manually through browser automation. No LLM/MCP or real payment integration is present
or tested. Mobile-specific testing was not rerun for this extension.

## Visual walkthrough and recovery demonstration

The [UI screenshot walkthrough](UI_WALKTHROUGH.md) contains 24 real browser captures of all primary
views, shopping steps, errors, and mobile layouts. A fresh n=1/x=10 fixture was used to capture rewards
quickly; the application's n=5/x=10 defaults are unchanged. Its three completed orders reconcile to
14945 gross cents, 85 discount cents, and 14860 net cents; rejected requests did not add orders.

The separate local-only `examples/screenshot_fault_server.py` fixture demonstrated a catalog 503
and an ambiguous checkout response. It committed a real checkout, then replaced that success response
with one injected 503. The browser retained its checkout intent, disabled cart/coupon edits, and
offered Retry checkout. Retrying and reloading restored the original receipt. Follow-up API checks
confirmed exactly one order, 1299 net cents, and 99 remaining coffee units. This is an explicit
fault-injected HTTP demonstration, not a claim of a genuine dropped network connection or SQLite
busy-timeout test. The normal application entry point never imports the fixture.

## Scope and result

Validation date: **27 November 2026**. Environment: Python 3.14, SQLite, Node.js 22, and a real browser.
The checks below were performed with Codex assistance. Independent personal review time has not been
reported separately; this document records observed results rather than attributing unreported work.

| Check | Command or method | Result |
|---|---|---|
| Backend/domain/HTTP suite | `python3 -m unittest discover -s tests -v` | **23 tests passed** |
| Client checkout-state suite | `node --test tests/checkout_state.test.mjs` | **5 tests passed** |
| Python byte-compilation | `python3 -m compileall -q ecommerce tests examples` | Passed |
| Runnable API example | `python3 examples/demo.py --base-url <temporary-server-url>` | Passed against a fresh default-configured database |
| API documentation example | Executed the shell/curl block in API.md against an isolated server | Passed; retry returned the original order |
| Restart persistence | Restarted the CLI against the same temporary database | Orders, revenue, coupon state, and stock retained |
| Browser flows | Real storefront navigation and form interactions | Results below |
| Responsive layout | Desktop and 390px-wide browser inspection | No horizontal overflow; headline and products readable |
| Documentation integrity | Local Markdown targets/anchors and screenshot assets checked; `git diff --check` | All local targets resolve; 24 JPEG screenshot signatures/dimensions checked; whitespace check passed |

**Validation Anchor Used:** `python3 -m unittest discover -s tests -v`

All automated Python tests use isolated temporary databases; HTTP tests bind ephemeral localhost
ports. Concurrency tests release competing workers with a barrier and use separate SQLite connections.
They do not depend on timing sleeps or on the manually explored preview database.

## Automated backend and HTTP scenarios

The test names below are implemented in [test_store.py](../tests/test_store.py) and
[test_http.py](../tests/test_http.py). Every row was exercised by the passing Python suite.

| Scenario / test method | Assertion that matters |
|---|---|
| `test_cart_validation_add_update_remove_and_prices` | Catalog seeded; add increments, PUT sets, remove works; invalid product/quantity/stock cannot enter the cart |
| `test_empty_and_missing_resources` | Empty checkout and missing cart/order/coupon have distinguishable errors |
| `test_prices_are_revalidated_and_order_is_immutable_snapshot` | Checkout uses changed prices; later product-name/price edits do not alter the order |
| `test_inventory_changes_do_not_reserve_stock_in_cart` | Another order can consume stock; stale cart fails, remains open, and can be corrected |
| `test_simultaneous_same_key_creates_exactly_one_order_and_survives_restart` | Ten competing retries yield one order and one inventory deduction; restart replays it |
| `test_simultaneous_different_keys_same_cart_only_one_succeeds` | Eight competing keys cannot produce multiple orders from one cart; closed-cart edits fail |
| `test_independent_instances_compete_for_limited_inventory` | Eight separate Store/Database instances compete for two kettles; exactly two succeed |
| `test_idempotency_payload_conflicts_and_key_validation` | Successful keys reject another cart or coupon; malformed keys fail validation |
| `test_coupon_milestones_and_concurrent_generation` | Pre-milestone generation fails; eight competing generation calls issue one reward; backlog milestones are retained |
| `test_competing_coupon_redemption_and_retry` | Six checkouts compete for one coupon; exactly one wins; successful replay remains valid |
| `test_stock_failure_does_not_consume_coupon` | Stock failure leaves the coupon available and the report unchanged; corrected retry succeeds |
| `test_failure_after_partial_writes_rolls_back_every_effect` | Injected SQL failure after earlier writes rolls back the order, stock, lines, cart closure, coupon effect, and retry record |
| `test_rounding_half_up_and_hundred_percent_never_negative` | A half-cent discount rounds up; a 100% discount produces zero, not a negative total |
| `test_round_once_on_order_not_per_line` | Two 5-cent lines at 10% produce one 1-cent order discount |
| `test_report_reconciles_and_is_read_only` | Returned orders/coupons reproduce report metrics; repeated reports leave the database dump unchanged |
| `test_configuration_persists_and_invalid_configuration_is_rejected` | Restart retains state; changed/invalid n/x configuration is rejected |
| `test_http_cart_lifecycle_and_order_retrieval` | Real HTTP create/add/update/remove/checkout/retrieve flow, status codes, and receipt link |
| `test_competing_http_retries_return_same_order` | Eight overlapping HTTP retries return one `201` and seven `200` responses for one order |
| `test_competing_http_checkout_cannot_oversell` | Six actual HTTP checkouts compete for two kettles; four fail with stock conflicts |
| `test_invalid_json_fields_media_and_quantity` | Malformed/duplicate/nonstandard JSON, wrong body shape, unknown fields, wrong content type, large body, invalid quantity, and missing key are rejected |
| `test_health_routes_methods_and_admin_listing` | Health/catalog/admin routes respond; unknown routes return 404 and unsupported methods return 405 with Allow |
| `test_frontend_assets_are_allowlisted_and_api_remains_json` | HTML/CSS/JS/SVG/JPEG MIME and HEAD handling are correct; arbitrary files/traversal are unavailable |
| `test_admin_coupon_generation_checkout_and_replay_conflict` | Real HTTP coupon issuance/redemption, successful replay, and changed-payload conflict |

## JavaScript scenarios

[checkout_state.test.mjs](../tests/checkout_state.test.mjs) verifies:

- A new checkout has one normalized cart/coupon/key intent.
- Five repeated attempts after a simulated storage round-trip preserve the original coupon and key.
- A pending intent cannot be moved to another cart.
- Network uncertainty, 408, and server errors retain the intent; definitive business failures allow correction.
- Malformed saved checkout records are rejected.

These are focused client-state tests. They are not an automated full-browser network-fault suite.

## UI flow validation

The following browser-driven checks were completed across the implementation and documentation review
sessions. The preview used an isolated `n=1`, `x=10` database for fast milestone verification; the
default configuration remains `n=5`, `x=10`.

| UI flow | Observed result |
|---|---|
| Open Products | Five products render with current prices, stock, and limited-stock messaging |
| Search and clear | Searching for tea narrows the collection; clearing restores products |
| Add multiple products | Cart badge and subtotals update from server responses |
| Increase quantity and remove a line | Quantity/line/subtotals update; removed product disappears |
| Reload an open cart | Saved cart restores with its server-side quantities |
| Checkout without a coupon | Confirmation displays the created order, line prices, and total |
| Generate an eligible coupon | A new available coupon appears for the next milestone |
| Use a coupon in a new cart | Code is carried to checkout; a previous receipt does not block starting another cart |
| Discounted checkout | A tea order at 849 cents received 85 cents discount and 764 cents net |
| Reload a confirmed order | The historical receipt restores without another order |
| Admin report | Gross/net revenue, discounts, order count, product quantities, and coupon counts render |
| Relevant hero and mobile layout | Coffee/tea/brewing scene, readable overlay, and no 390px horizontal overflow |

### Coupon and other errors checked in the UI

| Action | Observed error/recovery |
|---|---|
| Submit an unknown coupon | “We couldn’t find that coupon”; cart stays open and code can be corrected |
| Submit a redeemed coupon | “That coupon has already been used”; cart remains editable |
| Generate again with no eligible milestone | Message identifies the next order milestone and current successful count |
| Increase typed quantity beyond available stock | Stock error displays availability; the server quantity and subtotal remain unchanged |
| Navigate to the admin report after rejected operations | Report remains available; failed checkouts do not become successful orders |

The latest browser review used three existing successful preview orders. After the rejected checkouts,
the report still showed **3 orders**, **4746 gross cents**, **215 discount cents**, and **4531 net cents**;
coupon counts were **3 generated, 1 available, 2 redeemed**. These are session observations, not the
fresh-database demo fixture below.

## Repeatable fresh-database reconciliation

The default-configured CLI demo was executed and then the process was restarted against its database:

| Metric | Observed |
|---|---:|
| Successful orders | 6 |
| Coffee units purchased | 6 |
| Coffee inventory after restart | 94 |
| Gross revenue, cents | 7794 |
| Discount, cents | 130 |
| Net revenue, cents | 7664 |
| Coupons generated / available / redeemed | 1 / 0 / 1 |

The exact curl walkthrough in [API.md](API.md) was also executed on a separate fresh database. It
created one order and returned the original result with `Idempotency-Replayed: true` on retry.

## Error coverage boundaries

Automated checks cover invalid quantities/products, missing resources, empty/closed carts, insufficient
stock, unknown/redeemed coupons, ineligible generation, key conflicts, malformed JSON, request fields,
media/body-size errors, route/method errors, and invalid persisted configuration. The forced SQL
trigger test demonstrates rollback at the domain/storage boundary.

Implemented but not explicitly induced as live HTTP failures: the socket-read timeout (`408`),
SQLite busy timeout (`503`), and an unexpected storage exception mapped to the generic `500` envelope.
The JavaScript suite tests timeout/server-error retry classification, not actual network disconnection.
Process kills around commit, power loss, disk exhaustion, multi-process stress, prolonged load,
accessibility auditing, and all possible browser/network interleavings remain untested.

## Candidate review before discussion

The completed checks establish reproducible evidence. Before the follow-up discussion, independently
trace `Store.checkout()`, explain the SQLite write boundary, reproduce the coupon race and rollback
tests, and confirm the public/private repository access. No independent human sign-off is implied by
an agent-run test record.
