# Requirement coverage

IDs match the checklist extracted from the assignment in the chat. File/method references are
relative to this repository. Tests are in `tests/test_store.py` and `tests/test_http.py`.

## Current storefront redesign — 1 December 2026

| Requirement | Implementation / evidence |
|---|---|
| UI1 Full-width storefront | Edge-to-edge header/footer and fluid page layout in `chat.html`/`chat.css`; no framed sidebar shell |
| UI2 Provided UI mockups and wireframes | Top navigation, rounded search, photo grid, filters/sort, separate shopping bag and summary |
| UI3 Different palette | Deep plum, soft lilac, warm cream; own branding and generated assets |
| UI4 Minimal catalog with matching images | Five original SKUs; five local 800px product photos; asset routes tested for MIME/HEAD and file allowlisting |
| UI5 Preserve shopping flows | Catalog and chat share a cart through existing message API; quantities/removal, coupon errors, checkout, payment/receipt, administration verified in browser |
| UI6 Redesign before LLM integration | Offline label retained; Groq choice documented for next stage; no model/API-key integration added |

Evidence: `docs/STOREFRONT.md`, screenshots 28–33, and the current section in `docs/VALIDATION.md`.

## Offline agentic learning extension — 1 December 2026

| Requirement | Implementation / evidence |
|---|---|
| Agent1 Simple shopping chat | `/` and `/chat`; `chat.html`, `chat.js`, `chat.css`; real browser flow |
| Agent2 Add products and enter coupons in chat | `OfflinePlanner`, `ShoppingTools`; multi-add, quantity/removal, coupon preview and errors; `tests/test_chat.py` |
| Agent3 Checkout and dummy payment redirect | `prepare_checkout` tool → `/payment?id=...` → Pay demo → existing atomic `Store.checkout`; receipt reload, replay, quote/stock/coupon failure tests |
| Agent4 Tool boundary for later MCP | Eight validated JSON Schema contracts, session-bound execution, read-only catalog at `/chat/tools`; actual MCP transport deferred |
| Agent5 Learn agentic engineering | `docs/AGENTIC_AI.md`, `docs/CHAT_API.md`, expanded design decisions, visible execution traces, offline-first label, isolated retry-fault example |

User preference: **offline demo first**. Existing store data and behavior are preserved; the manual
storefront moved to `/store`. The new tests also cover response/turn rollback, existing-schema upgrade,
stale tabs, repeated/concurrent additions, payment retries, last-unit and coupon races.

| Requirement | Implementation / evidence |
|---|---|
| Req1 Product fields | `schema.sql` products; `Store.list_products()` |
| Req2 Five seeds | `db.py` SEED_PRODUCTS; cart/catalog test |
| Req3 Limited stock | Two kettles; domain and HTTP overselling tests |
| Req4 Create/retrieve carts | `create_cart()`, `get_cart()`; HTTP lifecycle test |
| Req5 Multiple products/quantities | `cart_items`; multi-line rollback and rounding tests |
| Req6 Add item | `set_item(add=True)`; cart and HTTP lifecycle tests |
| Req7 Change quantity | `set_item(add=False)`; cart and HTTP lifecycle tests |
| Req8 Remove item | `remove_item()`; cart and HTTP lifecycle tests |
| Req9 Invalid item/quantity rejection | Product lookup and strict integer bounds; cart validation test |
| Req10 Cart prices/totals | `_cart_view()`; cart totals test |
| Req11 Price changes | Current prices at checkout; historical snapshot test; DECISIONS.md |
| Req12 Availability changes | Revalidate without reservation; inventory-change test |
| Req13 Checkout creates validated order | `checkout()`; empty-cart and lifecycle tests |
| Req14 One checkout per cart | Transaction + UNIQUE cart_id; competing different-key test |
| Req15 Safe retries | `checkout_requests`; same-key race, restart, and HTTP replay tests |
| Req16 No overselling | Immediate writer transaction + conditional deduction; stock races |
| Req17 Historical order | `order_items` snapshots; product-change test |
| Req18 Exact money | Integer cents and half-up order rounding; rounding tests |
| Req19 Useful errors | `APIError`, HTTP envelope; validation/conflict tests; docs/API.md and docs/VALIDATION.md |
| Req20 Payment choice | Atomic checkout represents success; documented alternatives |
| Req21 Retrieve order | `get_order()`; HTTP lifecycle and demo |
| Req22 Configure n/x | CLI + persisted settings; configuration validation test |
| Req23 Every nth successful order | Count committed orders, allocate milestone; coupon test |
| Req24 Admin generation | `POST /admin/coupons`; domain and HTTP tests |
| Req25 Eligibility | `NO_ELIGIBLE_MILESTONE`; milestone boundary test |
| Req26 One coupon per milestone | Write transaction + UNIQUE milestone; generation race |
| Req27 Optional coupon checkout | `checkout(coupon_code=...)`; HTTP coupon test |
| Req28 Redeem once | UNIQUE orders.coupon_code; redemption race |
| Req29 Failed checkout preserves coupon | Stock-failure and mid-write rollback tests |
| Req30 Concurrent coupon exclusion | Competing redemption test |
| Req31 Deterministic discounts | Integer formula; half-up and multi-line tests |
| Req32 Nonnegative total | Percentage bounds and SQL checks; 100% discount test |
| Req33 Coupon semantics | docs/BUSINESS_RULES.md and coupon allocation decision |
| Req34 Purchased product quantities | `report()` line aggregation; reconciliation test |
| Req35 Gross revenue | `report()` order aggregation; reconciliation test |
| Req36 Total discounts | `report()` order aggregation; reconciliation test |
| Req37 Net revenue | `report()` order aggregation; reconciliation test |
| Req38 Coupon counts | Derived from coupon/order ledger; reconciliation test |
| Req39 Successful orders | `report()` count; reconciliation test |
| Req40 Report reconciliation | Public admin lists + ledger comparison test |
| Req41 Read-only reports | Explicit read snapshot; before/after database dump test |
| Req42 API documentation | docs/API.md request/status/error table, response shapes, executed curl guide and demo |
| Req43 Admin identification | All `/admin/*` routes marked administrative in README and docs/API.md |
| Req44 Repeatable setup | docs/RUNNING.md; `python3 -m ecommerce`; automatic initialization and seeding |
| Req45 No private dependencies | Python standard library and local SQLite only |
| Req46 Focused tests | Business, rollback, persistence, rounding, HTTP tests |
| Req47 Competing/repeated test | Barrier-released domain and real HTTP races |
| Req48 Invariants | DECISIONS.md scope and invariants |
| Req49 Ambiguities | Explicit choices in docs/BUSINESS_RULES.md and DECISIONS.md |
| Req50 Five material decisions | Nine decision sections with context/options/choice/why/consequences |
| Req51 Transaction/concurrency/retry | First three decisions and production evolution |
| Req52 Money rules | Integer money decision and README |
| Req53 Error choices | Stable error codes decision, docs/API.md, and coverage boundaries in docs/VALIDATION.md |
| Req54 Implemented/deferred | Dedicated DECISIONS.md section |
| Req55 Production evolution | PostgreSQL/locking/outbox strategy in DECISIONS.md |
| Req56 AI account with correction | DECISIONS.md AI usage and ownership |
| Req57 Additional two hours | Dedicated DECISIONS.md section |
| Req58 Meaningful commits | Local implementation, validation, and documentation increments |
| Req59 Public/access-granted repository | Published to the supplied GitHub repository on main; remote commit verified against local HEAD; docs/SUBMISSION.md |
| Req60 Time/incomplete disclosure | docs/TIME_SPENT.md, docs/SUBMISSION.md, DECISIONS.md, and README links |
| Req61 Timebox | About 1 hour 10 minutes estimated AI-assisted active effort including the screenshot gallery; estimate limitations in docs/TIME_SPENT.md |
| Req62 No private transcripts | Concise AI account only; no transcript files added |
| Req63 Database explanation | SQLite selected, no external database server; README and decisions |

## Requested frontend

| Requirement | Implementation / evidence |
|---|---|
| UI1 Product browsing | Products view, text search, category filters, price/stock display; browser walkthrough |
| UI2 Cart management | Add, quantity controls, absolute quantity input, remove, reload persistence; browser walkthrough |
| UI3 Coupon checkout and safe retry | Coupon input, persisted intent, retry lock, immutable receipt; 5 JavaScript tests and browser checkout validation |
| UI4 Administrator report | Revenue/discount/order metrics, purchased quantities, coupon counts, refresh; browser reconciliation |
| UI5 Reference style | Pale sidebar, wide banner with relevant product photography, restrained colors, bordered cards; desktop visual inspection |
| UI6 Integration and validation | Same-origin allowlisted static serving; 23 Python tests, 5 JavaScript tests, real browser walkthrough and 390px bounds check |

## Hero image revision

| Requirement | Implementation / evidence |
|---|---|
| Hero1 Relevant imagery | Local generated coffee, tea, mug, filter, and kettle photograph; provenance in `ecommerce/static/ASSETS.md` |
| Hero2 Layout and responsive readability | Existing hero dimensions preserved; directional overlay and mobile focal point; desktop and 390px visual checks |
| Hero3 Application validation | Updated JPEG MIME/signature/HEAD asset check; all 23 Python tests pass; no browser console errors or mobile overflow |

## Submission documentation revision

| Requirement | Implementation / evidence |
|---|---|
| Doc1 Meaningful increments | Existing logical increments preserved; API/run-guide split and validation/design/submission documentation have separate commits |
| Doc2 Approximate time | docs/TIME_SPENT.md; estimated active AI-assisted work, with unreported personal review excluded |
| Doc3 Validation evidence | docs/VALIDATION.md; current automated results, actual UI/coupon/stock checks, and explicit coverage limits |
| Doc4 Design record and mockup inputs | DECISIONS.md; confirmed user inputs, review rationale, nine structured decisions, AI corrections, deferrals, and production evolution |
| Doc5 Separate Markdown guides | docs/API.md, RUNNING.md, BUSINESS_RULES.md, VALIDATION.md, TIME_SPENT.md, SUBMISSION.md |
| Doc6 README navigation and verified instructions | README links to every guide; local Markdown targets checked; documented demo and curl flow executed |
| Doc7 Repository and author identity | Supplied origin configured; commits use the requested personal email; main pushed and verified against local HEAD |

## README screenshot gallery

| Requirement | Implementation / evidence |
|---|---|
| Shot1 Primary features and flows | 24 actual browser JPEG captures under docs/screenshots; numbered walkthrough covers browsing, cart edits, normal/discounted checkout, receipts, coupons, reports, and mobile |
| Shot2 Errors and recovery | Quantity, stock, invalid/redeemed coupon, ineligible generation, sold-out state; separate labelled catalog/post-commit 503 fixture and successful one-order retry |
| Shot3 README and detailed guide | All captures embedded in the README gallery and docs/UI_WALKTHROUGH.md with reproduction steps and evidence boundaries |
| Shot4 Validation and publication | JPEG signatures/dimensions and local documentation paths checked; reports reconciled; committed and pushed using the requested personal email, with remote verification in final handoff |

## Current feature gallery, device mockups, and documentation refresh

| Requirement | Implementation / evidence |
|---|---|
| Req1 Screenshots for every implemented browser feature and applicable errors/flows | 84 actual captures in `docs/screenshots/current/`; all eight tools, catalog/bag/payment/coupons/admin, mobile, empty/error/recovery states; manifest and FEATURE_GALLERY.md index |
| Req2 Laptop and mobile mockups | Four browser-rendered 1400 × 1040 boards in `docs/mockups/`; exact screenshot sources plus reproducible HTML/CSS, clearly labelled presentation frames |
| Req3 Add all screenshots/mockups to GitHub README | README embeds every manifest capture in grouped details and all four device exports, with click-through originals |
| Req4 Validate application and documentation | 41 Python tests and 5 JavaScript tests passed; syntax/compile, real browser flows, image/manifest/local-link/whitespace checks; docs/VALIDATION.md |
| Req5 Meaningful personal-email commits and push | Coherent feature and documentation increments using karthikradha06@gmail.com; final handoff records commit IDs and verifies remote main after push |
| Req6 Refresh README documentation | Current quick start, routes, features, architecture/invariants, API links, test commands/results, time boundaries, limitations, LLM/MCP next stage, and separate current/historical evidence |

API/protocol-only failure codes are covered at the domain/HTTP boundary rather than fabricated as
browser features. Controlled fixture screenshots, browser viewport tests, and device presentations
do not claim real outages, physical hardware validation, or exhaustive interleaving coverage.

## Groq integration — 2 December 2026

| Requirement | Implementation / evidence |
|---|---|
| LLM1 Groq free-tier integration with GPT-OSS 20B | `groq_planner.py`, fixed HTTPS Chat Completions endpoint, existing eight schemas, exact-command routing, bounded natural-language plan |
| LLM2 Preserve validation/replay/payment | Replay/version checks before and after network planning; atomic local tool effects/result; domain validation; explicit Pay demo; concurrent/stale/rollback tests |
| LLM3 Configuration/documentation/tests | Opt-in CLI, server-only key, ignored env files, mode/model UI labels, GROQ.md and updated guides, 54 Python + 5 JavaScript tests passing |

Live Groq inference remains unverified because no key was configured. Contract tests and browser
checks use explicit provider stubs; this does not claim real-model semantic accuracy or account access.
