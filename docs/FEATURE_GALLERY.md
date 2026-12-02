# Feature screenshot coverage and reproduction

[README gallery](../README.md#complete-feature-and-error-screenshot-gallery) · [Run instructions](RUNNING.md) · [Validation](VALIDATION.md) · [Device mockups](mockups/README.md)

## Capture scope

The current gallery contains **84 real browser screenshots**, captured on 1 December 2026 using
actual navigation, form input, and button interactions. Every implemented user-facing feature is
represented, together with normal/discounted checkout, empty states, validation errors, and the
controlled recovery scenarios below. The README embeds every capture, grouped by feature.

The [manifest](screenshots/current/manifest.json) records each filename, caption, group, and browser
viewport. Full-page image heights can exceed the recorded viewport height. Phone views use a
390 × 844 browser viewport. Desktop/laptop captures use 1366 × 854 or 1280 × 720. Device-frame
presentations are separate artifacts; no physical-device test is implied. Screens are not fabricated
by editing the DOM. IDs, timestamps, codes, and data evolve between frames.

The earlier numbered images directly under `screenshots/` are historical layouts: 01–24 original
storefront, 25–27 first chat layout, and 28–33 initial redesign review. The `screenshots/current/`
directory is the authoritative gallery for the present UI.

## Reproduce normal features

From the repository root:

```sh
python3 -m examples.feature_gallery_server --port 8770
```

Open `http://127.0.0.1:8770/`. This local-only fixture starts an isolated temporary database with
n=1/x=10 and no initial orders. The normal scenario runs the ordinary application handler. Stop it
with Ctrl+C; its temporary database is removed. To retain your own demo state, use the normal CLI
and an unused database path instead, as described in [RUNNING.md](RUNNING.md).

| Feature group | Reproduction actions and expected result |
|---|---|
| Catalog | Open menu; search coffee; combine with Coffee & tea; clear; filter brewing; sort prices in both directions; search a nonexistent item and clear |
| Bag | Select two coffees and add a mug; increment/decrement; replace the whole quantity; remove a line; remove the final line; totals/count follow the server |
| Chat | Open Let's chat; show products/cart; add multiple products; set quantity; remove a line; inspect a trace; send an unknown command; start a new session |
| Coupons | Complete an order, generate one coupon, attempt generation again, apply/remove via bag/chat/manager, change quantity, pay, inspect redeemed status |
| Payment | Prepare checkout, review, confirm Pay demo, reload receipt; edit the bag after preparing another link to make the old link superseded |
| Administration | Inspect empty overview/coupons; refresh; after purchases compare revenue, quantities and coupon counts |
| Ordinary errors | Type 1.5 or chat quantity 0; request three kettles; unknown product/coupon; reuse a redeemed coupon; checkout empty; missing/unknown payment ID |
| Multi-add rollback | Send `add 1 mug and 3 kettle`; the stock failure rolls back the mug addition and the trace identifies rolled-back work |
| Stale tab | Open the same origin in two tabs; mutate in one, then mutate from the stale second tab; expect CONVERSATION_CHANGED, refresh, then explicitly resend the intended action |
| Mobile | Use a 390 × 844 viewport; inspect menu, catalog, bag, chat/expanded trace, payment, coupons, and report |
| Compatibility | Open `/store`; it uses a separate manual cart with the same underlying catalog, orders and coupon ledger |

The normal gallery's report at frames 58 and 69 reconciles three completed orders:

| Metric | Observed |
|---|---:|
| Successful orders | 3 |
| Purchased coffee / tea / kettle / mug / filter units | 1 / 1 / 2 / 0 / 0 |
| Gross revenue, cents | 12146 |
| Discount, cents | 85 |
| Net revenue, cents | 12061 |
| Coupons generated / available / redeemed | 2 / 1 / 1 |

These totals belong to the normal fixture at that point in the walkthrough. Other fixtures have
independent databases; their orders must not be combined with these totals.

## Controlled recovery and payment-boundary fixtures

Run each command in its own terminal and open the corresponding port:

```sh
python3 -m examples.feature_gallery_server --port 8771 --scenario recovery
python3 -m examples.feature_gallery_server --port 8772 --scenario price-change
python3 -m examples.feature_gallery_server --port 8773 --scenario stock-change
python3 -m examples.feature_gallery_server --port 8774 --scenario coupon-race
```

| Scenario | Trigger, visible result, and recovery |
|---|---|
| recovery, frames 70–76 | First product request gets one injected 503; reconnect succeeds. The first successful add commits but its reply becomes 503. Editing is locked, pending intent survives reload, and Retry last message safely recovers one coffee. The first successful payment also commits before its reply becomes 503; confirming again returns the same receipt. One order/one stock deduction results. |
| price-change, frames 77–78 | Add one coffee, prepare and confirm. The fixture increases its price by 100 cents just before confirmation; QUOTE_CHANGED prevents payment at an unreviewed amount. Return to bag, prepare again, review 1399 cents, and confirm successfully. |
| stock-change, frames 79–80 | Add one coffee and prepare payment. The fixture sets that product's stock to zero immediately before confirmation; INSUFFICIENT_STOCK prevents an order. Return to bag and remove the unavailable item. |
| coupon-race, frames 81–82 | The fixture seeds one order and one available coupon. Apply that code to a new bag and prepare payment. Before confirmation it performs another real checkout with that coupon; your confirmation gets COUPON_ALREADY_REDEEMED. Remove the consumed code, prepare again, and confirm without it. |

These scenarios intentionally create the boundary condition before the ordinary application handles
confirmation. Injected 503 responses simulate an ambiguous response; they are not proof of an actual
network outage, process kill, or power failure. The coupon fixture is a controlled competing checkout,
not a randomly timed simultaneous browser race. Barrier-released concurrent operations are exercised
in the automated tests. None of these fixture modules is imported by `python3 -m ecommerce`.

## Coverage boundaries

The gallery documents the implemented browser surface. It does not turn protocol-only conditions
into fake UI features. Malformed JSON, invalid fields, wrong methods, idempotency payload conflicts,
and concurrent request invariants are tested at the domain/HTTP boundary; see [VALIDATION.md](VALIDATION.md).
At capture time the suite had 41 Python tests and 5 original client checkout-state tests.
The later Groq integration raises the Python count to 54; see [GROQ.md](GROQ.md). Browser interactions were
performed through automation, but no persistent automated DOM regression suite was added.
LLM/MCP, real payments, production operations, and physical devices are outside current validation.

## Complete capture index

| No. | Group | Feature / state | Viewport | Screenshot |
|---:|---|---|---|---|
| 01 | Catalog | Product catalog and five product photographs | 1366 × 854 | [01-catalog.jpg](screenshots/current/01-catalog.jpg) |
| 02 | Catalog | Navigation menu and all application pages | 1366 × 854 | [02-navigation.jpg](screenshots/current/02-navigation.jpg) |
| 03 | Catalog | Product search by name | 1366 × 854 | [03-search.jpg](screenshots/current/03-search.jpg) |
| 04 | Catalog | Search combined with the coffee and tea filter | 1366 × 854 | [04-search-and-category.jpg](screenshots/current/04-search-and-category.jpg) |
| 05 | Catalog | Brewing collection filter | 1366 × 854 | [05-brewing-filter.jpg](screenshots/current/05-brewing-filter.jpg) |
| 06 | Catalog | Price sorting from low to high | 1366 × 854 | [06-price-ascending.jpg](screenshots/current/06-price-ascending.jpg) |
| 07 | Catalog | Price sorting from high to low | 1366 × 854 | [07-price-descending.jpg](screenshots/current/07-price-descending.jpg) |
| 08 | Catalog | No search results and clear-filter recovery action | 1366 × 854 | [08-no-results.jpg](screenshots/current/08-no-results.jpg) |
| 09 | Catalog | Cleared search and category filters | 1366 × 854 | [09-clear-search.jpg](screenshots/current/09-clear-search.jpg) |
| 10 | Bag | Empty shopping bag | 1366 × 854 | [10-empty-bag.jpg](screenshots/current/10-empty-bag.jpg) |
| 11 | Administration | Empty admin overview and report refresh | 1366 × 854 | [11-empty-report.jpg](screenshots/current/11-empty-report.jpg) |
| 12 | Administration | Coupon manager before rewards are earned | 1366 × 854 | [12-empty-coupons.jpg](screenshots/current/12-empty-coupons.jpg) |
| 13 | Errors | Coupon generation before an eligible milestone | 1366 × 854 | [13-coupon-milestone-error.jpg](screenshots/current/13-coupon-milestone-error.jpg) |
| 14 | Bag | Selecting a product quantity before adding | 1366 × 854 | [14-product-quantity.jpg](screenshots/current/14-product-quantity.jpg) |
| 15 | Bag | Multiple products added to the shared bag | 1366 × 854 | [15-multiple-items.jpg](screenshots/current/15-multiple-items.jpg) |
| 16 | Bag | Increasing a bag quantity recalculates totals | 1366 × 854 | [16-increase-quantity.jpg](screenshots/current/16-increase-quantity.jpg) |
| 17 | Bag | Replacing a line quantity through the number input | 1366 × 854 | [17-replace-quantity.jpg](screenshots/current/17-replace-quantity.jpg) |
| 18 | Errors | Fractional quantity rejected with unchanged bag | 1366 × 854 | [18-invalid-quantity.jpg](screenshots/current/18-invalid-quantity.jpg) |
| 19 | Bag | Removing a product recalculates the bag | 1366 × 854 | [19-remove-item.jpg](screenshots/current/19-remove-item.jpg) |
| 20 | Chat | Shopping chat uses the catalog and bag session | 1366 × 854 | [20-chat-shared-bag.jpg](screenshots/current/20-chat-shared-bag.jpg) |
| 21 | Chat | Chat tool: list current products | 1366 × 854 | [21-chat-products.jpg](screenshots/current/21-chat-products.jpg) |
| 22 | Chat | Chat tool: inspect the shared cart | 1366 × 854 | [22-chat-cart.jpg](screenshots/current/22-chat-cart.jpg) |
| 23 | Chat | Chat tool: add multiple products atomically | 1366 × 854 | [23-chat-multi-add.jpg](screenshots/current/23-chat-multi-add.jpg) |
| 24 | Chat | Chat tool: replace an existing quantity | 1366 × 854 | [24-chat-set-quantity.jpg](screenshots/current/24-chat-set-quantity.jpg) |
| 25 | Chat | Chat tool: remove a cart line | 1366 × 854 | [25-chat-remove-item.jpg](screenshots/current/25-chat-remove-item.jpg) |
| 26 | Chat | Unrecognized command guidance | 1366 × 854 | [26-chat-help.jpg](screenshots/current/26-chat-help.jpg) |
| 27 | Errors | Unknown product rejected without mutation | 1366 × 854 | [27-chat-unknown-product.jpg](screenshots/current/27-chat-unknown-product.jpg) |
| 28 | Errors | Chat quantity validation | 1366 × 854 | [28-chat-invalid-quantity.jpg](screenshots/current/28-chat-invalid-quantity.jpg) |
| 29 | Errors | Insufficient stock reported in chat | 1366 × 854 | [29-chat-stock-error.jpg](screenshots/current/29-chat-stock-error.jpg) |
| 30 | Errors | Failed multi-add rolls back earlier tool effects | 1366 × 854 | [30-chat-rollback-trace.jpg](screenshots/current/30-chat-rollback-trace.jpg) |
| 31 | Errors | Unknown coupon rejected in chat | 1366 × 854 | [31-chat-invalid-coupon.jpg](screenshots/current/31-chat-invalid-coupon.jpg) |
| 32 | Chat | New shopping session starts with an empty bag | 1366 × 854 | [32-new-session.jpg](screenshots/current/32-new-session.jpg) |
| 33 | Errors | Empty checkout rejected safely | 1366 × 854 | [33-empty-checkout.jpg](screenshots/current/33-empty-checkout.jpg) |
| 34 | Checkout | A normal order without a coupon | 1366 × 854 | [34-normal-bag.jpg](screenshots/current/34-normal-bag.jpg) |
| 35 | Checkout | Reviewed dummy payment before order creation | 1366 × 854 | [35-payment-review.jpg](screenshots/current/35-payment-review.jpg) |
| 36 | Checkout | Successful dummy payment and order receipt | 1366 × 854 | [36-normal-receipt.jpg](screenshots/current/36-normal-receipt.jpg) |
| 37 | Checkout | The original receipt restored after reload | 1366 × 854 | [37-receipt-reload.jpg](screenshots/current/37-receipt-reload.jpg) |
| 38 | Coupons | Generating an eligible milestone coupon | 1366 × 854 | [38-coupon-generated.jpg](screenshots/current/38-coupon-generated.jpg) |
| 39 | Errors | Another coupon requires the next order milestone | 1366 × 854 | [39-no-next-milestone.jpg](screenshots/current/39-no-next-milestone.jpg) |
| 40 | Errors | Unknown coupon error from the bag form | 1366 × 854 | [40-bag-invalid-coupon.jpg](screenshots/current/40-bag-invalid-coupon.jpg) |
| 41 | Coupons | Applying a valid coupon previews exact savings | 1366 × 854 | [41-bag-coupon-applied.jpg](screenshots/current/41-bag-coupon-applied.jpg) |
| 42 | Coupons | Removing the selected coupon in the bag | 1366 × 854 | [42-bag-coupon-removed.jpg](screenshots/current/42-bag-coupon-removed.jpg) |
| 43 | Coupons | Chat tool: validate and save a coupon | 1366 × 854 | [43-chat-coupon-applied.jpg](screenshots/current/43-chat-coupon-applied.jpg) |
| 44 | Coupons | Chat tool: remove the saved coupon | 1366 × 854 | [44-chat-coupon-removed.jpg](screenshots/current/44-chat-coupon-removed.jpg) |
| 45 | Coupons | Applying an available coupon directly from the manager | 1366 × 854 | [45-coupon-manager-to-bag.jpg](screenshots/current/45-coupon-manager-to-bag.jpg) |
| 46 | Checkout | Discounted dummy-payment review | 1366 × 854 | [46-discounted-review.jpg](screenshots/current/46-discounted-review.jpg) |
| 47 | Coupons | Coupon savings recalculated after a quantity change | 1366 × 854 | [47-coupon-recalculation.jpg](screenshots/current/47-coupon-recalculation.jpg) |
| 48 | Errors | An old payment link is invalidated by bag edits | 1366 × 854 | [48-superseded-payment.jpg](screenshots/current/48-superseded-payment.jpg) |
| 49 | Checkout | A current payment link prepared after editing | 1366 × 854 | [49-payment-reprepared.jpg](screenshots/current/49-payment-reprepared.jpg) |
| 50 | Checkout | Discounted order confirmed at the reviewed amount | 1366 × 854 | [50-discounted-receipt.jpg](screenshots/current/50-discounted-receipt.jpg) |
| 51 | Coupons | Coupon ledger records successful redemption | 1366 × 854 | [51-coupon-redeemed.jpg](screenshots/current/51-coupon-redeemed.jpg) |
| 52 | Administration | Available and redeemed coupons in one ledger | 1366 × 854 | [52-coupon-ledger.jpg](screenshots/current/52-coupon-ledger.jpg) |
| 53 | Errors | Previously redeemed coupon rejected | 1366 × 854 | [53-used-coupon-error.jpg](screenshots/current/53-used-coupon-error.jpg) |
| 54 | Bag | Removing the last item returns to the empty bag | 1366 × 854 | [54-remove-last-item.jpg](screenshots/current/54-remove-last-item.jpg) |
| 55 | Bag | Ordering the final two kettle units | 1366 × 854 | [55-limited-stock-bag.jpg](screenshots/current/55-limited-stock-bag.jpg) |
| 56 | Checkout | Completed order displayed as a read-only bag receipt | 1366 × 854 | [56-order-in-bag.jpg](screenshots/current/56-order-in-bag.jpg) |
| 57 | Catalog | Sold-out product and disabled add controls | 1366 × 854 | [57-sold-out-product.jpg](screenshots/current/57-sold-out-product.jpg) |
| 58 | Administration | Revenue, discounts, product quantities, and coupon counts reconcile | 1366 × 854 | [58-reconciled-report.jpg](screenshots/current/58-reconciled-report.jpg) |
| 59 | Errors | Missing payment ID with recovery navigation | 1366 × 854 | [59-missing-payment-link.jpg](screenshots/current/59-missing-payment-link.jpg) |
| 60 | Errors | Unknown payment link with recovery navigation | 1366 × 854 | [60-unknown-payment.jpg](screenshots/current/60-unknown-payment.jpg) |
| 61 | Compatibility | Earlier standalone storefront remains available | 1366 × 854 | [61-classic-storefront.jpg](screenshots/current/61-classic-storefront.jpg) |
| 62 | Mobile | Responsive phone catalog and product photographs | 390 × 844 | [62-mobile-catalog.jpg](screenshots/current/62-mobile-catalog.jpg) |
| 63 | Mobile | Mobile navigation menu | 390 × 844 | [63-mobile-navigation.jpg](screenshots/current/63-mobile-navigation.jpg) |
| 64 | Mobile | Responsive bag with quantity and coupon controls | 390 × 844 | [64-mobile-bag.jpg](screenshots/current/64-mobile-bag.jpg) |
| 65 | Mobile | Mobile shopping chat and shared cart | 390 × 844 | [65-mobile-chat.jpg](screenshots/current/65-mobile-chat.jpg) |
| 66 | Mobile | Expanded tool arguments and results on a phone | 390 × 844 | [66-mobile-tool-trace.jpg](screenshots/current/66-mobile-tool-trace.jpg) |
| 67 | Mobile | Mobile dummy-payment review and confirmation action | 390 × 844 | [67-mobile-payment-review.jpg](screenshots/current/67-mobile-payment-review.jpg) |
| 68 | Mobile | Mobile coupon manager and redemption statuses | 390 × 844 | [68-mobile-coupons.jpg](screenshots/current/68-mobile-coupons.jpg) |
| 69 | Mobile | Mobile administration report and purchased quantities | 390 × 844 | [69-mobile-report.jpg](screenshots/current/69-mobile-report.jpg) |
| 70 | Recovery | Injected catalog failure and reconnect control | 1366 × 854 | [70-store-unavailable.jpg](screenshots/current/70-store-unavailable.jpg) |
| 71 | Recovery | Catalog restored after reconnect | 1366 × 854 | [71-reconnected.jpg](screenshots/current/71-reconnected.jpg) |
| 72 | Recovery | Injected post-commit add reply failure with locked edits | 1366 × 854 | [72-interrupted-chat-reply.jpg](screenshots/current/72-interrupted-chat-reply.jpg) |
| 73 | Recovery | Pending message and safe retry restored after reload | 1366 × 854 | [73-pending-turn-reload.jpg](screenshots/current/73-pending-turn-reload.jpg) |
| 74 | Recovery | Safe chat replay recovers one item instead of adding twice | 1366 × 854 | [74-chat-recovered-once.jpg](screenshots/current/74-chat-recovered-once.jpg) |
| 75 | Recovery | Injected post-commit payment reply failure with retry action | 1366 × 854 | [75-interrupted-payment-reply.jpg](screenshots/current/75-interrupted-payment-reply.jpg) |
| 76 | Recovery | Repeated payment confirmation returns the original receipt | 1366 × 854 | [76-payment-recovered-once.jpg](screenshots/current/76-payment-recovered-once.jpg) |
| 77 | Boundary fixtures | Controlled catalog price change blocks payment at an unreviewed amount | 1366 × 854 | [77-reviewed-price-change.jpg](screenshots/current/77-reviewed-price-change.jpg) |
| 78 | Boundary fixtures | Newly reviewed price can be confirmed successfully | 1366 × 854 | [78-price-change-recovery.jpg](screenshots/current/78-price-change-recovery.jpg) |
| 79 | Boundary fixtures | Controlled stock exhaustion blocks final payment | 1280 × 720 | [79-stock-changed-at-payment.jpg](screenshots/current/79-stock-changed-at-payment.jpg) |
| 80 | Boundary fixtures | Unavailable item removed after a payment-time stock failure | 1280 × 720 | [80-stock-change-recovery.jpg](screenshots/current/80-stock-change-recovery.jpg) |
| 81 | Boundary fixtures | Another committed checkout consumes the coupon before confirmation | 1280 × 720 | [81-coupon-race-at-payment.jpg](screenshots/current/81-coupon-race-at-payment.jpg) |
| 82 | Boundary fixtures | Checkout succeeds after removing the consumed coupon | 1280 × 720 | [82-coupon-race-recovery.jpg](screenshots/current/82-coupon-race-recovery.jpg) |
| 83 | Errors | A stale tab is rejected and refreshed before another mutation | 1280 × 720 | [83-stale-tab-conflict.jpg](screenshots/current/83-stale-tab-conflict.jpg) |
| 84 | Recovery | Explicit retry after refresh applies one intended addition | 1280 × 720 | [84-stale-tab-recovery.jpg](screenshots/current/84-stale-tab-recovery.jpg) |
