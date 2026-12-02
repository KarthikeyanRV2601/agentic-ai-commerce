# Agentic AI Commerce

**Application: The Daily Supply.** An agentic AI engineering learning project with a full-width
ecommerce storefront, five everyday essentials, a shared shopping bag, a shopping
assistant with offline and Groq modes, coupon rewards, reviewed dummy payments, and administrator reporting. The UI
follows the provided UI mockups and wireframes with its own **plum, lilac, and cream** identity.

**Current stage: optional Groq LLM planning + offline mode.** Eight validated shopper tools support
cart changes, supplied coupons, and reviewed dummy checkout. Groq uses **`openai/gpt-oss-20b`** for
natural-language planning; exact supported commands run locally. Offline mode remains the default
and needs no key. **MCP is not implemented.** [Groq setup and guarantees](docs/GROQ.md).

**Stack:** Python standard library · SQLite · HTML/CSS/vanilla JavaScript.

## Laptop and mobile previews

[![Laptop and mobile storefront presentation](docs/mockups/responsive.jpg)](docs/mockups/responsive.jpg)

| Laptop catalog | Mobile catalog and shopping bag |
|---|---|
| [![Laptop presentation mockup](docs/mockups/laptop.jpg)](docs/mockups/laptop.jpg) | [![Mobile presentation mockup](docs/mockups/mobile.jpg)](docs/mockups/mobile.jpg) |

<details>
<summary>Shopping bag on laptop and mobile</summary>

[![Shopping bag device presentation](docs/mockups/checkout.jpg)](docs/mockups/checkout.jpg)

</details>

These four presentation mockups place **actual browser screenshots** inside HTML/CSS device frames.
Laptop and phone views can show different sample bags. They do not represent physical-device tests.
[Sources and reproduction instructions](docs/mockups/README.md) are included; unframed captures follow below.

## Quick start

Requires **Python 3.11+** with SQLite support and a modern browser with JavaScript and browser storage.
There are no packages to install, frontend build steps, separate database servers, or credentials.

```sh
git clone https://github.com/KarthikeyanRV2601/agentic-ai-commerce.git
cd agentic-ai-commerce
python3 -m ecommerce
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). The first start creates `data/store.sqlite3`
and seeds five products: Coffee Beans, Green Tea, Ceramic Mug, Coffee Filters, and a Limited Edition
Kettle with two units. Restarting retains orders, inventory, coupons, carts, conversations, and replay records.
Default rewards use **n=5 successful orders** and **x=10% discount**.

For faster coupon practice, use an unused database on a separate port:

```sh
python3 -m ecommerce --db data/learning.sqlite3 --port 8001 --milestone 1 --discount-percent 10
```

Open port 8001, complete one order, then use **Menu → Coupons → Generate coupon**. Apply its actual
code to the next bag. Each coupon is globally single-use. Keep the same n/x configuration when
restarting an existing database. See [setup, configuration, and troubleshooting](docs/RUNNING.md).

## Enable Groq natural-language shopping

Create a key in [Groq Console](https://console.groq.com/keys), set it locally in the server terminal,
and choose an unused database path for this n=1 demo:

```sh
export GROQ_API_KEY="REPLACE_WITH_YOUR_GROQ_KEY"
python3 -m ecommerce --chat-engine groq --db data/groq-learning.sqlite3 --port 8001 --milestone 1 --discount-percent 10
```

Open `http://127.0.0.1:8001/chat` and try **“Could you put two bags of coffee and a mug in my basket,
then get checkout ready?”** Groq proposes a bounded tool plan; the server validates and executes it.
Review the payment page, then select **Pay demo**. The free tier has account/model request and token
limits. [Configuration, data sent, errors, replay, and provider references](docs/GROQ.md).
A live completion is still unverified because no API key was configured during implementation;
automated and UI checks use explicit provider stubs.

## Agentic shopping flow

1. Browse, search, filter, or sort the five products; choose a quantity and add to the bag.
2. Open **Shopping bag** to change quantities, remove items, and apply/remove an optional coupon.
3. Open **Let’s chat** to operate on the same cart. Try these messages separately:

   ```text
   show products
   add 2 coffee and 1 mug
   show cart
   set coffee to 3
   remove mug
   apply coupon YOUR-ACTUAL-CODE
   remove coupon
   checkout
   ```

4. **Continue to checkout**, or the chat command `checkout`, prepares a quote and opens a dummy payment page.
5. Review the amount and select **Pay demo**. Only this confirmation creates the order, deducts stock,
   and redeems the coupon. No real payment details or charges are involved.
6. Reload the receipt, start another bag, generate eligible coupons, and inspect **Admin overview**.

An uncertain chat response locks new mutations and offers **Retry last message safely**. Payment
confirmation can also be retried: the original order is returned. See the [retry contracts](docs/CHAT_API.md).

## Features and pages

| Feature | Entry point / behavior |
|---|---|
| Photo catalog | `/` or `/#shop`; product photos, live stock, search, collection filters, price sorting, quantity controls |
| Shared shopping bag | `/#bag`; exact totals, quantity replacement, removal, coupon preview, checkout |
| Shopping assistant | Header/floating chat button or `/chat`; offline or Groq planning, eight tools, visible traces, persistent conversations, new session |
| Dummy payment | `/payment?id=...`; reviewed quote, explicit confirmation, immutable receipt and replay |
| Admin overview | `/#report`; successful orders, gross/discount/net revenue, product quantities, coupon counts, refresh |
| Coupon manager | `/#coupons`; milestone generation, available/redeemed ledger, apply to current bag |
| Responsive interface | Full-width desktop/laptop layout and stacked phone bag/payment views |
| Earlier storefront | `/store`; independent manual cart using the same domain service and inventory |

## Complete feature and error screenshot gallery

**84 offline-mode browser captures** cover the storefront features, the main shopping
journeys, empty states, applicable validation errors, and recovery. Click an image for full size.
Each section expands independently. [The coverage index and reproduction guide](docs/FEATURE_GALLERY.md)
list all captures, actions, fixture boundaries, and viewport sizes; the [manifest](docs/screenshots/current/manifest.json)
is machine-readable.

Normal captures use isolated temporary **n=1/x=10** data. Later frames show later state; IDs and coupon
codes vary on reproduction. Recovery and payment-boundary scenarios use separate, explicitly controlled
fixtures. Protocol errors and concurrent-request invariants also have automated tests; screenshots do
not claim exhaustive network, API, browser, or hardware coverage.

<details>
<summary>Catalog — 10 screenshots</summary>

Photo browsing, navigation, search, combined filters, both price sorts, clear filters, and sold-out inventory.

| Feature / state | Feature / state |
|---|---|
| **01. Product catalog and five product photographs**<br>[![Product catalog and five product photographs](docs/screenshots/current/01-catalog.jpg)](docs/screenshots/current/01-catalog.jpg) | **02. Navigation menu and all application pages**<br>[![Navigation menu and all application pages](docs/screenshots/current/02-navigation.jpg)](docs/screenshots/current/02-navigation.jpg) |
| **03. Product search by name**<br>[![Product search by name](docs/screenshots/current/03-search.jpg)](docs/screenshots/current/03-search.jpg) | **04. Search combined with the coffee and tea filter**<br>[![Search combined with the coffee and tea filter](docs/screenshots/current/04-search-and-category.jpg)](docs/screenshots/current/04-search-and-category.jpg) |
| **05. Brewing collection filter**<br>[![Brewing collection filter](docs/screenshots/current/05-brewing-filter.jpg)](docs/screenshots/current/05-brewing-filter.jpg) | **06. Price sorting from low to high**<br>[![Price sorting from low to high](docs/screenshots/current/06-price-ascending.jpg)](docs/screenshots/current/06-price-ascending.jpg) |
| **07. Price sorting from high to low**<br>[![Price sorting from high to low](docs/screenshots/current/07-price-descending.jpg)](docs/screenshots/current/07-price-descending.jpg) | **08. No search results and clear-filter recovery action**<br>[![No search results and clear-filter recovery action](docs/screenshots/current/08-no-results.jpg)](docs/screenshots/current/08-no-results.jpg) |
| **09. Cleared search and category filters**<br>[![Cleared search and category filters](docs/screenshots/current/09-clear-search.jpg)](docs/screenshots/current/09-clear-search.jpg) | **57. Sold-out product and disabled add controls**<br>[![Sold-out product and disabled add controls](docs/screenshots/current/57-sold-out-product.jpg)](docs/screenshots/current/57-sold-out-product.jpg) |

</details>

<details>
<summary>Bag — 8 screenshots</summary>

Quantity selection, additions, replacement, removal, recalculation, empty states, and limited stock.

| Feature / state | Feature / state |
|---|---|
| **10. Empty shopping bag**<br>[![Empty shopping bag](docs/screenshots/current/10-empty-bag.jpg)](docs/screenshots/current/10-empty-bag.jpg) | **14. Selecting a product quantity before adding**<br>[![Selecting a product quantity before adding](docs/screenshots/current/14-product-quantity.jpg)](docs/screenshots/current/14-product-quantity.jpg) |
| **15. Multiple products added to the shared bag**<br>[![Multiple products added to the shared bag](docs/screenshots/current/15-multiple-items.jpg)](docs/screenshots/current/15-multiple-items.jpg) | **16. Increasing a bag quantity recalculates totals**<br>[![Increasing a bag quantity recalculates totals](docs/screenshots/current/16-increase-quantity.jpg)](docs/screenshots/current/16-increase-quantity.jpg) |
| **17. Replacing a line quantity through the number input**<br>[![Replacing a line quantity through the number input](docs/screenshots/current/17-replace-quantity.jpg)](docs/screenshots/current/17-replace-quantity.jpg) | **19. Removing a product recalculates the bag**<br>[![Removing a product recalculates the bag](docs/screenshots/current/19-remove-item.jpg)](docs/screenshots/current/19-remove-item.jpg) |
| **54. Removing the last item returns to the empty bag**<br>[![Removing the last item returns to the empty bag](docs/screenshots/current/54-remove-last-item.jpg)](docs/screenshots/current/54-remove-last-item.jpg) | **55. Ordering the final two kettle units**<br>[![Ordering the final two kettle units](docs/screenshots/current/55-limited-stock-bag.jpg)](docs/screenshots/current/55-limited-stock-bag.jpg) |

</details>

<details>
<summary>Chat — 8 screenshots</summary>

Every shopper tool is represented across this section, Coupons, and Checkout. Expand the visible tool traces to inspect arguments and results.

| Feature / state | Feature / state |
|---|---|
| **20. Shopping chat uses the catalog and bag session**<br>[![Shopping chat uses the catalog and bag session](docs/screenshots/current/20-chat-shared-bag.jpg)](docs/screenshots/current/20-chat-shared-bag.jpg) | **21. Chat tool: list current products**<br>[![Chat tool: list current products](docs/screenshots/current/21-chat-products.jpg)](docs/screenshots/current/21-chat-products.jpg) |
| **22. Chat tool: inspect the shared cart**<br>[![Chat tool: inspect the shared cart](docs/screenshots/current/22-chat-cart.jpg)](docs/screenshots/current/22-chat-cart.jpg) | **23. Chat tool: add multiple products atomically**<br>[![Chat tool: add multiple products atomically](docs/screenshots/current/23-chat-multi-add.jpg)](docs/screenshots/current/23-chat-multi-add.jpg) |
| **24. Chat tool: replace an existing quantity**<br>[![Chat tool: replace an existing quantity](docs/screenshots/current/24-chat-set-quantity.jpg)](docs/screenshots/current/24-chat-set-quantity.jpg) | **25. Chat tool: remove a cart line**<br>[![Chat tool: remove a cart line](docs/screenshots/current/25-chat-remove-item.jpg)](docs/screenshots/current/25-chat-remove-item.jpg) |
| **26. Unrecognized command guidance**<br>[![Unrecognized command guidance](docs/screenshots/current/26-chat-help.jpg)](docs/screenshots/current/26-chat-help.jpg) | **32. New shopping session starts with an empty bag**<br>[![New shopping session starts with an empty bag](docs/screenshots/current/32-new-session.jpg)](docs/screenshots/current/32-new-session.jpg) |

</details>

<details>
<summary>Coupons — 8 screenshots</summary>

Generation, validation, application/removal through the bag and chat, recalculation, and redemption.

| Feature / state | Feature / state |
|---|---|
| **38. Generating an eligible milestone coupon**<br>[![Generating an eligible milestone coupon](docs/screenshots/current/38-coupon-generated.jpg)](docs/screenshots/current/38-coupon-generated.jpg) | **41. Applying a valid coupon previews exact savings**<br>[![Applying a valid coupon previews exact savings](docs/screenshots/current/41-bag-coupon-applied.jpg)](docs/screenshots/current/41-bag-coupon-applied.jpg) |
| **42. Removing the selected coupon in the bag**<br>[![Removing the selected coupon in the bag](docs/screenshots/current/42-bag-coupon-removed.jpg)](docs/screenshots/current/42-bag-coupon-removed.jpg) | **43. Chat tool: validate and save a coupon**<br>[![Chat tool: validate and save a coupon](docs/screenshots/current/43-chat-coupon-applied.jpg)](docs/screenshots/current/43-chat-coupon-applied.jpg) |
| **44. Chat tool: remove the saved coupon**<br>[![Chat tool: remove the saved coupon](docs/screenshots/current/44-chat-coupon-removed.jpg)](docs/screenshots/current/44-chat-coupon-removed.jpg) | **45. Applying an available coupon directly from the manager**<br>[![Applying an available coupon directly from the manager](docs/screenshots/current/45-coupon-manager-to-bag.jpg)](docs/screenshots/current/45-coupon-manager-to-bag.jpg) |
| **47. Coupon savings recalculated after a quantity change**<br>[![Coupon savings recalculated after a quantity change](docs/screenshots/current/47-coupon-recalculation.jpg)](docs/screenshots/current/47-coupon-recalculation.jpg) | **51. Coupon ledger records successful redemption**<br>[![Coupon ledger records successful redemption](docs/screenshots/current/51-coupon-redeemed.jpg)](docs/screenshots/current/51-coupon-redeemed.jpg) |

</details>

<details>
<summary>Checkout — 8 screenshots</summary>

Quote preparation, navigation to dummy payment, normal/discounted confirmation, receipt reload, and a completed bag.

| Feature / state | Feature / state |
|---|---|
| **34. A normal order without a coupon**<br>[![A normal order without a coupon](docs/screenshots/current/34-normal-bag.jpg)](docs/screenshots/current/34-normal-bag.jpg) | **35. Reviewed dummy payment before order creation**<br>[![Reviewed dummy payment before order creation](docs/screenshots/current/35-payment-review.jpg)](docs/screenshots/current/35-payment-review.jpg) |
| **36. Successful dummy payment and order receipt**<br>[![Successful dummy payment and order receipt](docs/screenshots/current/36-normal-receipt.jpg)](docs/screenshots/current/36-normal-receipt.jpg) | **37. The original receipt restored after reload**<br>[![The original receipt restored after reload](docs/screenshots/current/37-receipt-reload.jpg)](docs/screenshots/current/37-receipt-reload.jpg) |
| **46. Discounted dummy-payment review**<br>[![Discounted dummy-payment review](docs/screenshots/current/46-discounted-review.jpg)](docs/screenshots/current/46-discounted-review.jpg) | **49. A current payment link prepared after editing**<br>[![A current payment link prepared after editing](docs/screenshots/current/49-payment-reprepared.jpg)](docs/screenshots/current/49-payment-reprepared.jpg) |
| **50. Discounted order confirmed at the reviewed amount**<br>[![Discounted order confirmed at the reviewed amount](docs/screenshots/current/50-discounted-receipt.jpg)](docs/screenshots/current/50-discounted-receipt.jpg) | **56. Completed order displayed as a read-only bag receipt**<br>[![Completed order displayed as a read-only bag receipt](docs/screenshots/current/56-order-in-bag.jpg)](docs/screenshots/current/56-order-in-bag.jpg) |

</details>

<details>
<summary>Administration — 4 screenshots</summary>

Initial state, refresh, available/redeemed coupons, and reconciled revenue and purchased quantities.

| Feature / state | Feature / state |
|---|---|
| **11. Empty admin overview and report refresh**<br>[![Empty admin overview and report refresh](docs/screenshots/current/11-empty-report.jpg)](docs/screenshots/current/11-empty-report.jpg) | **12. Coupon manager before rewards are earned**<br>[![Coupon manager before rewards are earned](docs/screenshots/current/12-empty-coupons.jpg)](docs/screenshots/current/12-empty-coupons.jpg) |
| **52. Available and redeemed coupons in one ledger**<br>[![Available and redeemed coupons in one ledger](docs/screenshots/current/52-coupon-ledger.jpg)](docs/screenshots/current/52-coupon-ledger.jpg) | **58. Revenue, discounts, product quantities, and coupon counts reconcile**<br>[![Revenue, discounts, product quantities, and coupon counts reconcile](docs/screenshots/current/58-reconciled-report.jpg)](docs/screenshots/current/58-reconciled-report.jpg) |

</details>

<details>
<summary>Errors — 15 screenshots</summary>

Real application validation and conflict responses. Failed actions leave a recoverable state; API-only errors are covered separately by tests.

| Feature / state | Feature / state |
|---|---|
| **13. Coupon generation before an eligible milestone**<br>[![Coupon generation before an eligible milestone](docs/screenshots/current/13-coupon-milestone-error.jpg)](docs/screenshots/current/13-coupon-milestone-error.jpg) | **18. Fractional quantity rejected with unchanged bag**<br>[![Fractional quantity rejected with unchanged bag](docs/screenshots/current/18-invalid-quantity.jpg)](docs/screenshots/current/18-invalid-quantity.jpg) |
| **27. Unknown product rejected without mutation**<br>[![Unknown product rejected without mutation](docs/screenshots/current/27-chat-unknown-product.jpg)](docs/screenshots/current/27-chat-unknown-product.jpg) | **28. Chat quantity validation**<br>[![Chat quantity validation](docs/screenshots/current/28-chat-invalid-quantity.jpg)](docs/screenshots/current/28-chat-invalid-quantity.jpg) |
| **29. Insufficient stock reported in chat**<br>[![Insufficient stock reported in chat](docs/screenshots/current/29-chat-stock-error.jpg)](docs/screenshots/current/29-chat-stock-error.jpg) | **30. Failed multi-add rolls back earlier tool effects**<br>[![Failed multi-add rolls back earlier tool effects](docs/screenshots/current/30-chat-rollback-trace.jpg)](docs/screenshots/current/30-chat-rollback-trace.jpg) |
| **31. Unknown coupon rejected in chat**<br>[![Unknown coupon rejected in chat](docs/screenshots/current/31-chat-invalid-coupon.jpg)](docs/screenshots/current/31-chat-invalid-coupon.jpg) | **33. Empty checkout rejected safely**<br>[![Empty checkout rejected safely](docs/screenshots/current/33-empty-checkout.jpg)](docs/screenshots/current/33-empty-checkout.jpg) |
| **39. Another coupon requires the next order milestone**<br>[![Another coupon requires the next order milestone](docs/screenshots/current/39-no-next-milestone.jpg)](docs/screenshots/current/39-no-next-milestone.jpg) | **40. Unknown coupon error from the bag form**<br>[![Unknown coupon error from the bag form](docs/screenshots/current/40-bag-invalid-coupon.jpg)](docs/screenshots/current/40-bag-invalid-coupon.jpg) |
| **48. An old payment link is invalidated by bag edits**<br>[![An old payment link is invalidated by bag edits](docs/screenshots/current/48-superseded-payment.jpg)](docs/screenshots/current/48-superseded-payment.jpg) | **53. Previously redeemed coupon rejected**<br>[![Previously redeemed coupon rejected](docs/screenshots/current/53-used-coupon-error.jpg)](docs/screenshots/current/53-used-coupon-error.jpg) |
| **59. Missing payment ID with recovery navigation**<br>[![Missing payment ID with recovery navigation](docs/screenshots/current/59-missing-payment-link.jpg)](docs/screenshots/current/59-missing-payment-link.jpg) | **60. Unknown payment link with recovery navigation**<br>[![Unknown payment link with recovery navigation](docs/screenshots/current/60-unknown-payment.jpg)](docs/screenshots/current/60-unknown-payment.jpg) |
| **83. A stale tab is rejected and refreshed before another mutation**<br>[![A stale tab is rejected and refreshed before another mutation](docs/screenshots/current/83-stale-tab-conflict.jpg)](docs/screenshots/current/83-stale-tab-conflict.jpg) |  |

</details>

<details>
<summary>Recovery — 8 screenshots</summary>

Screens 70–76 use a labelled local fixture that substitutes HTTP 503 responses. It hides successful add/payment replies after commit; replay recovers the original result. Screen 84 is recovery from an actual stale second tab.

| Feature / state | Feature / state |
|---|---|
| **70. Injected catalog failure and reconnect control**<br>[![Injected catalog failure and reconnect control](docs/screenshots/current/70-store-unavailable.jpg)](docs/screenshots/current/70-store-unavailable.jpg) | **71. Catalog restored after reconnect**<br>[![Catalog restored after reconnect](docs/screenshots/current/71-reconnected.jpg)](docs/screenshots/current/71-reconnected.jpg) |
| **72. Injected post-commit add reply failure with locked edits**<br>[![Injected post-commit add reply failure with locked edits](docs/screenshots/current/72-interrupted-chat-reply.jpg)](docs/screenshots/current/72-interrupted-chat-reply.jpg) | **73. Pending message and safe retry restored after reload**<br>[![Pending message and safe retry restored after reload](docs/screenshots/current/73-pending-turn-reload.jpg)](docs/screenshots/current/73-pending-turn-reload.jpg) |
| **74. Safe chat replay recovers one item instead of adding twice**<br>[![Safe chat replay recovers one item instead of adding twice](docs/screenshots/current/74-chat-recovered-once.jpg)](docs/screenshots/current/74-chat-recovered-once.jpg) | **75. Injected post-commit payment reply failure with retry action**<br>[![Injected post-commit payment reply failure with retry action](docs/screenshots/current/75-interrupted-payment-reply.jpg)](docs/screenshots/current/75-interrupted-payment-reply.jpg) |
| **76. Repeated payment confirmation returns the original receipt**<br>[![Repeated payment confirmation returns the original receipt](docs/screenshots/current/76-payment-recovered-once.jpg)](docs/screenshots/current/76-payment-recovered-once.jpg) | **84. Explicit retry after refresh applies one intended addition**<br>[![Explicit retry after refresh applies one intended addition](docs/screenshots/current/84-stale-tab-recovery.jpg)](docs/screenshots/current/84-stale-tab-recovery.jpg) |

</details>

<details>
<summary>Boundary fixtures — 6 screenshots</summary>

Controlled fixtures change price/stock or complete another real coupon checkout immediately before confirmation. These demonstrate payment-time revalidation; they are not claims of randomly timed browser races.

| Feature / state | Feature / state |
|---|---|
| **77. Controlled catalog price change blocks payment at an unreviewed amount**<br>[![Controlled catalog price change blocks payment at an unreviewed amount](docs/screenshots/current/77-reviewed-price-change.jpg)](docs/screenshots/current/77-reviewed-price-change.jpg) | **78. Newly reviewed price can be confirmed successfully**<br>[![Newly reviewed price can be confirmed successfully](docs/screenshots/current/78-price-change-recovery.jpg)](docs/screenshots/current/78-price-change-recovery.jpg) |
| **79. Controlled stock exhaustion blocks final payment**<br>[![Controlled stock exhaustion blocks final payment](docs/screenshots/current/79-stock-changed-at-payment.jpg)](docs/screenshots/current/79-stock-changed-at-payment.jpg) | **80. Unavailable item removed after a payment-time stock failure**<br>[![Unavailable item removed after a payment-time stock failure](docs/screenshots/current/80-stock-change-recovery.jpg)](docs/screenshots/current/80-stock-change-recovery.jpg) |
| **81. Another committed checkout consumes the coupon before confirmation**<br>[![Another committed checkout consumes the coupon before confirmation](docs/screenshots/current/81-coupon-race-at-payment.jpg)](docs/screenshots/current/81-coupon-race-at-payment.jpg) | **82. Checkout succeeds after removing the consumed coupon**<br>[![Checkout succeeds after removing the consumed coupon](docs/screenshots/current/82-coupon-race-recovery.jpg)](docs/screenshots/current/82-coupon-race-recovery.jpg) |

</details>

<details>
<summary>Mobile — 8 screenshots</summary>

Actual browser captures at a 390 × 844 viewport: catalog, navigation, bag, chat/tool trace, payment review, coupons, and report. These are responsive browser checks, not physical-device tests.

| Feature / state | Feature / state |
|---|---|
| **62. Responsive phone catalog and product photographs**<br>[![Responsive phone catalog and product photographs](docs/screenshots/current/62-mobile-catalog.jpg)](docs/screenshots/current/62-mobile-catalog.jpg) | **63. Mobile navigation menu**<br>[![Mobile navigation menu](docs/screenshots/current/63-mobile-navigation.jpg)](docs/screenshots/current/63-mobile-navigation.jpg) |
| **64. Responsive bag with quantity and coupon controls**<br>[![Responsive bag with quantity and coupon controls](docs/screenshots/current/64-mobile-bag.jpg)](docs/screenshots/current/64-mobile-bag.jpg) | **65. Mobile shopping chat and shared cart**<br>[![Mobile shopping chat and shared cart](docs/screenshots/current/65-mobile-chat.jpg)](docs/screenshots/current/65-mobile-chat.jpg) |
| **66. Expanded tool arguments and results on a phone**<br>[![Expanded tool arguments and results on a phone](docs/screenshots/current/66-mobile-tool-trace.jpg)](docs/screenshots/current/66-mobile-tool-trace.jpg) | **67. Mobile dummy-payment review and confirmation action**<br>[![Mobile dummy-payment review and confirmation action](docs/screenshots/current/67-mobile-payment-review.jpg)](docs/screenshots/current/67-mobile-payment-review.jpg) |
| **68. Mobile coupon manager and redemption statuses**<br>[![Mobile coupon manager and redemption statuses](docs/screenshots/current/68-mobile-coupons.jpg)](docs/screenshots/current/68-mobile-coupons.jpg) | **69. Mobile administration report and purchased quantities**<br>[![Mobile administration report and purchased quantities](docs/screenshots/current/69-mobile-report.jpg)](docs/screenshots/current/69-mobile-report.jpg) |

</details>

<details>
<summary>Compatibility — 1 screenshots</summary>

The earlier standalone storefront remains at /store with an independent manual cart and shared inventory/orders/coupons.

| Feature / state | Feature / state |
|---|---|
| **61. Earlier standalone storefront remains available**<br>[![Earlier standalone storefront remains available](docs/screenshots/current/61-classic-storefront.jpg)](docs/screenshots/current/61-classic-storefront.jpg) |  |

</details>

## Agentic shopping architecture and correctness

```mermaid
flowchart LR
    UI[Catalog, bag and chat] --> HTTP[Python HTTP adapter]
    HTTP --> Chat[ChatService]
    Chat --> Planner[Offline or Groq planner]
    Planner --> Tools[Validated shopper tools]
    Tools --> Store[Store domain service]
    Pay[Dummy payment confirmation] --> HTTP
    Chat --> Store
    Admin[Admin and core store API] --> HTTP
    HTTP --> Store
    Store --> DB[(SQLite)]
    Chat --> DB
```

The catalog, bag, and chat submit through the same conversation endpoint. A short read snapshot
precedes planning; Groq network calls run outside database transactions. The server then rechecks
replay and conversation version in a write transaction, validates tools, and supplies the cart identity. It never
accepts prices or discounts from the client. No model or external network call runs inside a database transaction.

| Guarantee | Where it is enforced |
|---|---|
| A checkout commits all effects together | `Store.checkout()` + `Database.transaction(write=True)`; `BEGIN IMMEDIATE`, SQL constraints and guarded inventory updates |
| Retrying checkout returns the original order | Durable `checkout_requests`, checked before closed-cart or redeemed-coupon checks |
| Retrying an add does not add twice | `(session_id, request_id)` in `chat_turns`; effects and saved response commit together |
| Stale tabs cannot silently mutate current state | Conversation `expected_version`; refresh before another intended command |
| A failed multi-add leaves no partial additions | Savepoint rollback, recorded explanatory turn, visible rolled-back traces |
| Review does not reserve stock or consume a coupon | `prepare_checkout` stores a quote; final confirmation revalidates availability and the reviewed amount |
| A changed bag cannot pay through its old link | Cart/coupon edits supersede unpaid payment links |
| Reports and historical orders reconcile | Integer cents, deterministic half-up rounding, immutable order-line snapshots, ledger-derived reports |

Detailed trade-offs and limitations are recorded in [DECISIONS.md](DECISIONS.md), with an
[agentic engineering learning guide](docs/AGENTIC_AI.md) for the planner/tool/payment boundaries.

## API overview

All endpoints are same-origin JSON APIs. All `/admin/*` routes are administrative; authentication is
omitted for this local demonstration.

| Area | Main endpoints | Reference |
|---|---|---|
| Catalog and carts | `GET /products`, `POST /carts`, cart item GET/POST/PUT/DELETE routes | [Core API](docs/API.md) |
| Checkout and orders | `POST /carts/{id}/checkout` with `Idempotency-Key`, `GET /orders/{id}` | [Core API](docs/API.md) |
| Chat and tools | `GET /chat/tools`, `POST /chat/sessions`, session GET/messages POST | [Chat API](docs/CHAT_API.md) |
| Dummy payment | `GET /payments/{id}`, `POST /payments/{id}/confirm` with `{}` | [Payment API](docs/CHAT_API.md) |
| Administration | `GET/POST /admin/coupons`, `GET /admin/orders`, `GET /admin/report` | [Core API](docs/API.md) |
| Health | `GET /health` | [Core API](docs/API.md) |

## Validation

```sh
python3 -m unittest discover -s tests -v
node --test tests/checkout_state.test.mjs
node --check ecommerce/static/chat.js
python3 -m compileall -q ecommerce tests examples
git diff --check
```

Latest run: **54 Python tests and 5 JavaScript tests passed**. The 13 new Groq tests use stubbed
provider responses; no live completion is claimed. Node.js 18+ is optional and needed
only for JavaScript checks. Python tests use temporary databases and ephemeral localhost ports.
They cover domain/HTTP behavior, competing stock/coupon requests, durable replay, rollback, exact
money, reports, chat versions/tool validation, and reviewed-payment conflicts. The JavaScript suite
covers the earlier storefront's checkout-intent state machine; it is not an automated DOM suite.

The 84 screenshots record actual browser interactions, including 390px phone views, stale-tab
conflicts, unknown/redeemed coupons, empty/invalid quantities, stock rejection, superseded payment
links, and controlled lost-response recovery. Four presentation mockups were rendered separately.
See [the validation record](docs/VALIDATION.md) for observations and untested boundaries.

With a fresh default-configured server running, `python3 examples/demo.py` exercises six orders,
milestone generation, a discounted checkout, and durable replay. It consumes six coffee units per run.

## Documentation

| Document | Contents |
|---|---|
| [Setup and run instructions](docs/RUNNING.md) | Requirements, configuration, persistence, browser/API demos, tests, troubleshooting |
| [Current storefront](docs/STOREFRONT.md) | Reference direction, palette, product photos, shared cart, routes, responsive behavior |
| [Feature gallery and reproduction](docs/FEATURE_GALLERY.md) | All 84 captures, feature coverage, fixture instructions, viewport index |
| [Laptop/mobile mockup sources](docs/mockups/README.md) | Actual screenshot sources, HTML/CSS frames, rendering instructions |
| [Groq LLM integration](docs/GROQ.md) | Key setup, model configuration, planning boundary, replay guarantees, provider errors, validation limits |
| [Agentic engineering learning guide](docs/AGENTIC_AI.md) | Offline planner, tool contracts, state, transaction boundaries, LLM/MCP next steps |
| [Chat and dummy payment API](docs/CHAT_API.md) | Sessions, request replay/versioning, traces, quote review, payment confirmation |
| [Core HTTP API](docs/API.md) | Requests/responses, status/error codes, checkout keys, executable curl flow |
| [Business rules](docs/BUSINESS_RULES.md) | Stock, prices, cart semantics, reward milestones, rounding, replay |
| [Design decisions](DECISIONS.md) | Inputs, alternatives, invariants, trade-offs, production evolution, AI usage |
| [Validation record](docs/VALIDATION.md) | Executed checks, observed totals, errors, recovery, coverage limits |
| [Requirement coverage](REQUIREMENTS.md) | Assignment and later requests mapped to implementation/evidence |
| [Time spent](docs/TIME_SPENT.md) | Original estimate, scope exclusions, AI-assistance/personal-review distinction |
| [Submission and handoff](docs/SUBMISSION.md) | Deliverables, development increments, repository access and publishing |
| [Historical UI walkthrough](docs/UI_WALKTHROUGH.md) | Original 24-image layout and recovery demonstration retained as history |
| [Image provenance](ecommerce/static/ASSETS.md) | Local hero/product images and generation method |

## Limitations and agentic AI roadmap

- Offline mode uses a fixed command grammar. Groq mode adds probabilistic natural-language planning;
  live model accuracy is not yet evaluated. Adaptive model/tool loops and MCP transport are future work.
- Payments are simulated. There are no real charges, taxes, shipping, refunds, stock holds, or coupon expiry/ownership.
- Customer/admin authentication is absent. Conversation IDs and payment links are identifiers, not an access-control system.
- SQLite and the standard-library HTTP server target local, single-host evaluation. Production needs authentication,
  a production server, migrations, operational controls, and an appropriate multi-host database/locking design.
- No automated browser regression suite, physical-device testing, formal accessibility audit, process-kill/power-loss
  campaign, prolonged load test, or exhaustive network-interleaving validation is claimed.

The next learning steps are live Groq evaluation, an adaptive model/tool-observation loop, and MCP.
All model/network calls must stay outside SQLite writer transactions. External tools or an adaptive
loop need durable per-tool execution/resume records beyond the current atomic local plan.
See [the staged learning plan](docs/AGENTIC_AI.md).

Original assignment effort was **about 1 hour 10 minutes of AI-assisted work**. Later chat, redesign,
and this expanded gallery/mockup work are excluded from that estimate; separately tracked personal
review time has not been supplied. See [TIME_SPENT.md](docs/TIME_SPENT.md).

## Source layout

```text
ecommerce/
  db.py, schema.sql          SQLite initialization, seed data, connections and constraints
  service.py                Cart, quote, atomic checkout, coupons and reports
  offline_planner.py        Deterministic message-to-tool planning
  groq_planner.py           Bounded natural-language planning through Groq
  shopping_tools.py         Eight allowlisted tool contracts and server-owned cart context
  chat.py                   Durable turns, version checks and dummy payment orchestration
  http.py, __main__.py       JSON/static HTTP adapter and CLI
  static/                   Current and earlier frontends, scripts, styles and local images
tests/                      Domain, concurrency, rollback, HTTP, chat/payment and client-state tests
examples/                   API demo and isolated local screenshot/recovery fixtures
docs/                       API/run/learning guides, screenshots and device mockup sources
```

Repository: [KarthikeyanRV2601/agentic-ai-commerce](https://github.com/KarthikeyanRV2601/agentic-ai-commerce).
