# Historical UI screenshot walkthrough

[Back to README](../README.md) · [Run instructions](RUNNING.md) · [API reference](API.md) · [Validation record](VALIDATION.md)

This guide preserves the original 24-image layout. The authoritative current UI evidence is the
[84-image feature gallery](FEATURE_GALLERY.md), embedded in the [README](../README.md), with separate
[laptop/mobile mockups](mockups/README.md). The original storefront remains at `/store`; captures
25–27 document the first chat layout, and 28–33 document the earlier redesign review.

## Capture provenance

These are **24 actual browser screenshots**, captured on 27 November 2026 from the running application,
not generated UI mockups. JPEG bytes were saved directly from the browser without changing the image
contents or editing the page to manufacture states. Desktop captures use a 1280px-wide browser and
full-page capture. Mobile captures use a 390px-wide viewport; the catalog image is viewport-height and
the mobile cart is full-page. Files total approximately 2.3 MB and contain only disposable demo data.

The ordinary-flow screenshots use a fresh isolated SQLite database with **n=1, x=10** on port 8766.
The real application defaults remain **n=5, x=10**. Order IDs, coupon codes, and timestamps vary across
runs. The normal preview database and any personal carts were not used for these captures.

Screenshots 22–24 use a separate, explicitly fault-injected temporary server on port 8767. They show
real frontend reactions to injected API responses; the fixture is not part of normal startup.

## Reproduce the shopping and error flows

From the repository root, choose an unused database path and start:

```sh
python3 -m ecommerce --db data/screenshot-session.sqlite3 --port 8766 --milestone 1 --discount-percent 10
```

Open http://127.0.0.1:8766/store in a browser. Use the numbered steps below. The database must be fresh to
obtain the same stock/revenue figures. No customer identity, credentials, or real payment is involved.
Click any screenshot to open the original asset.

### 01. Product catalog and current stock

Open Products. The five seeded products show current prices, stock, and the limited two-kettle inventory.

[![Product catalog and current stock](screenshots/01-products.jpg)](screenshots/01-products.jpg)

### 02. Empty cart and browsing entry point

Open Your cart before adding anything. The empty state offers a link back to browsing.

[![Empty cart and browsing entry point](screenshots/02-empty-cart.jpg)](screenshots/02-empty-cart.jpg)

### 03. Search combined with a collection filter

Select Coffee & tea and search for tea. The collection narrows to Green Tea while retaining the search input and selected filter.

[![Search combined with a collection filter](screenshots/03-search-and-filter.jpg)](screenshots/03-search-and-filter.jpg)

### 04. No results and clear-filter recovery

Search for espresso machine. No products match; Clear filters restores the collection.

[![No results and clear-filter recovery](screenshots/04-no-search-results.jpg)](screenshots/04-no-search-results.jpg)

### 05. Administrator report before any purchases

Open Administration → Overview before purchasing. Every revenue/order/coupon metric is zero.

[![Administrator report before any purchases](screenshots/05-empty-admin-report.jpg)](screenshots/05-empty-admin-report.jpg)

### 06. Multiple products and quantity controls

Add coffee, tea, and a mug. Increase coffee to two units. The cart has four units and a subtotal of $49.47.

[![Multiple products and quantity controls](screenshots/06-cart-management.jpg)](screenshots/06-cart-management.jpg)

### 07. Cart recalculated after removing a product

Remove Green Tea. The cart retains two coffee units and one mug, reducing its subtotal to $40.98.

[![Cart recalculated after removing a product](screenshots/07-cart-after-removal.jpg)](screenshots/07-cart-after-removal.jpg)

### 08. Invalid quantity rejected without changing the cart

Enter quantity 0 and leave the field. The frontend rejects it and restores the stored cart quantity.

[![Invalid quantity rejected without changing the cart](screenshots/08-error-invalid-quantity.jpg)](screenshots/08-error-invalid-quantity.jpg)

### 09. Insufficient stock with available quantity

Attempt 51 mugs when only 50 are available. The API rejects the change; the UI reports available stock and retains the existing quantity/subtotal.

[![Insufficient stock with available quantity](screenshots/09-error-insufficient-stock.jpg)](screenshots/09-error-insufficient-stock.jpg)

### 10. Unknown coupon rejected with an editable cart

Enter NOT-A-VALID-COUPON and place the order. The normal API returns COUPON_NOT_FOUND; the cart remains editable.

[![Unknown coupon rejected with an editable cart](screenshots/10-error-invalid-coupon.jpg)](screenshots/10-error-invalid-coupon.jpg)

### 11. Normal checkout and immutable order receipt

Clear the invalid coupon and place the order. It succeeds at $40.98 with no discount, displaying historical line prices and a receipt ID.

[![Normal checkout and immutable order receipt](screenshots/11-order-confirmation.jpg)](screenshots/11-order-confirmation.jpg)

### 12. Coupon generated for an eligible order milestone

Open Coupons and generate a coupon. With n=1, that successful order makes milestone 1 eligible; one 10% coupon becomes available.

[![Coupon generated for an eligible order milestone](screenshots/12-coupon-generated.jpg)](screenshots/12-coupon-generated.jpg)

### 13. Coupon generation rejected before the next milestone

Generate again immediately. No unrewarded milestone is eligible, so the message shows the next required order count.

[![Coupon generation rejected before the next milestone](screenshots/13-error-no-milestone.jpg)](screenshots/13-error-no-milestone.jpg)

### 14. Available coupon carried into checkout

Continue shopping, add one Green Tea, and choose Use in cart on the available coupon. The $8.49 subtotal is shown; the server will finalize the discount at checkout.

[![Available coupon carried into checkout](screenshots/14-coupon-checkout.jpg)](screenshots/14-coupon-checkout.jpg)

### 15. Discounted receipt restored after reload

Place the discounted order, then reload. The same confirmed receipt is restored with an 85-cent discount and $7.64 paid.

[![Discounted receipt restored after reload](screenshots/15-discounted-receipt-restored.jpg)](screenshots/15-discounted-receipt-restored.jpg)

### 16. Sold-out product with its add control disabled

Start another cart, add both remaining kettles, and check out without a coupon. Products now shows Sold out and disables the kettle add control.

[![Sold-out product with its add control disabled](screenshots/16-sold-out-product.jpg)](screenshots/16-sold-out-product.jpg)

### 17. Already-redeemed coupon rejected

Start a new coffee cart and attempt checkout with the coupon redeemed in step 15. The API returns COUPON_ALREADY_REDEEMED, and no new order is placed.

[![Already-redeemed coupon rejected](screenshots/17-error-redeemed-coupon.jpg)](screenshots/17-error-redeemed-coupon.jpg)

### 18. Available and redeemed coupons in the administrator ledger

Generate the next eligible coupon. The ledger now shows one redeemed and one available coupon, each tied to a distinct milestone.

[![Available and redeemed coupons in the administrator ledger](screenshots/18-coupon-ledger.jpg)](screenshots/18-coupon-ledger.jpg)

### 19. Revenue, discounts, purchased quantities, and coupon reconciliation

Open/refresh Overview. The three successful orders reconcile to $149.45 gross, $0.85 discounts, and $148.60 net; product quantities and coupon counts match.

[![Revenue, discounts, purchased quantities, and coupon reconciliation](screenshots/19-admin-report.jpg)](screenshots/19-admin-report.jpg)

### 20. Mobile product browsing at 390px

Inspect Products at a 390px viewport. Navigation reflows and the catalog remains usable without horizontal overflow.

[![Mobile product browsing at 390px](screenshots/20-mobile-products.jpg)](screenshots/20-mobile-products.jpg)

### 21. Mobile cart and checkout at 390px

Inspect the open one-coffee cart at 390px. Clear the old coupon field; item controls and the checkout summary remain accessible in one column.

[![Mobile cart and checkout at 390px](screenshots/21-mobile-cart.jpg)](screenshots/21-mobile-cart.jpg)

## Reproduce the injected recovery demo

Use a fresh process (it creates/removes its own temporary database):

```sh
python3 -m examples.screenshot_fault_server --port 8767
```

Open http://127.0.0.1:8767/store. The first catalog request returns a one-shot `503 DEMO_STORE_UNAVAILABLE`.
After reconnect, the first successful checkout response is replaced by a one-shot
`503 DEMO_CHECKOUT_RESPONSE_UNAVAILABLE` **after the checkout transaction has committed**. A matching
retry receives the existing order. This simulates response uncertainty without modifying production
logic, the browser DOM, or the database behind the transaction. Stop with Ctrl+C; restart to reset.
The fixture always binds to localhost and is never imported by `python3 -m ecommerce`.

### 22. Fault-injected store-unavailable and reconnect screen

On the separate recovery-demo server, the first catalog GET deliberately returns 503. The UI displays a connection/unavailable message and Try again.

[![Fault-injected store-unavailable and reconnect screen](screenshots/22-demo-store-unavailable.jpg)](screenshots/22-demo-store-unavailable.jpg)

### 23. Fault-injected lost response with safe retry and locked edits

Click Try again, add one coffee, and place the order. The fixture commits the real checkout transaction, then deliberately replaces its response with one 503. The UI retains the original key/cart/coupon intent, locks edits, and enables Retry checkout.

[![Fault-injected lost response with safe retry and locked edits](screenshots/23-demo-checkout-retry.jpg)](screenshots/23-demo-checkout-retry.jpg)

### 24. Original order recovered by retry and preserved after reload

Click Retry checkout, then reload. The original order is returned/restored. A report and stock check verified exactly one order at 1299 cents and 99 coffee units remaining.

[![Original order recovered by retry and preserved after reload](screenshots/24-demo-recovered-order.jpg)](screenshots/24-demo-recovered-order.jpg)

## Reconciliation and evidence boundaries

| Successful order | Gross, cents | Discount, cents | Net, cents |
|---|---:|---:|---:|
| Two coffees + one mug | 4098 | 0 | 4098 |
| One tea with 10% coupon | 849 | 85 | 764 |
| Two kettles | 9998 | 0 | 9998 |
| **Total** | **14945** | **85** | **14860** |

The open coffee cart in later screenshots is not an order. The normal-flow report has three
successful orders and two generated coupons (one available, one redeemed). The recovery fixture's
single order is in a different temporary database and does not contribute to those totals.

A screenshot demonstrates a visible state, not every underlying concurrency guarantee. Competing
checkout keys, overselling races, coupon races, partial-write rollback, price drift, and report
non-mutation are exercised by the tests linked from [VALIDATION.md](VALIDATION.md). API-only malformed
requests and status codes are documented in [API.md](API.md); the catalog UI does not expose arbitrary
invalid product IDs or malformed JSON inputs.

True network disconnection, process-kill recovery, and a real SQLite busy timeout are not claimed by
the injected-503 screenshots. The fixture demonstrates frontend recovery from an ambiguous
post-commit HTTP result, while the normal backend idempotency/atomicity tests cover the corresponding
storage invariants. Desktop/mobile captures are review evidence, not a full accessibility audit.
