# Storefront redesign

[README](../README.md) · [Learning guide](AGENTIC_AI.md) · [Run instructions](RUNNING.md) · [Validation](VALIDATION.md)

The current storefront follows the provided UI mockups and wireframes: a full-width white page, a top
navigation bar, rounded search, collection filters, generous product photography, and a separate
shopping bag with an order summary. The Daily Supply retains its own branding. The palette uses
deep plum (`#382548`), soft lilac (`#eeebf4`), warm cream (`#f5f0e8`), and charcoal text.

The five original products and prices are retained. Each has a locally served generated product
photo; [asset provenance](../ecommerce/static/ASSETS.md) records the subjects and production method.
The reference's restaurant ordering fields, third-party branding, account features, delivery promises,
ratings, and shipping charges were not added as application features.

## Run

```sh
python3 -m ecommerce
```

Open `http://127.0.0.1:8000/`. For a separate learning database with quick coupon eligibility:

```sh
python3 -m ecommerce --db data/redesign-learning.sqlite3 --port 8001 --milestone 1 --discount-percent 10
```

## Pages and interactions

| Entry point | Behavior |
|---|---|
| `/` or `/#shop` | Five-product photo catalog; search, collection filters, price sorting, quantity selection, add to bag |
| `/#bag` | Product images, editable quantities, removal, coupon entry/removal, total, continue to checkout |
| Header chat icon or “A little help?” | Opens a native dialog with the existing offline command flow and tool traces |
| `/chat` | Opens the storefront with its shopping-chat dialog already open |
| `/payment?id=...` | Reviewed dummy payment and persisted order receipt |
| `/#report` | Revenue, discounts, completed orders, purchased quantities, coupon counts |
| `/#coupons` | Generate eligible coupons and apply available codes to the current bag |
| `/store` | Earlier standalone storefront retained for compatibility; its manual cart is separate |

The redesigned catalog, shopping bag, and chat share **one conversation-owned cart**. Product buttons
submit commands through the same message endpoint as chat. They reuse its durable request IDs,
conversation versions, validation, and retry behavior. Product-card quantities are additions; the
bag quantity controls replace the line's quantity. A new addition after a completed order starts
a new cart in the same conversation.

Checkout still has two stages: **Continue to checkout** prepares the quote and navigates to the
payment page; **Pay demo** commits the order through `Store.checkout()`. Only the final step
deducts stock and redeems a coupon. No new prices, tax, delivery, reservation, or payment rules
were introduced by the visual redesign.

If a response is uncertain, new cart mutations are disabled. Open chat and select **Retry last
message safely**. The existing per-tab pending envelope is preserved across reloads. The local
`python3 -m examples.chat_retry_fault_server --port 8768` fixture can demonstrate this path by
substituting one HTTP 503 after a committed addition.

## Responsive behavior

Wide screens show five products in a row. Medium screens use three columns; small screens use
two. The shopping bag and payment summary stack below the items at narrow widths. The search moves
to its own header row on phones. Native dialog behavior provides keyboard focus containment and
Escape-to-close for shopping chat. There are no external font or image-CDN dependencies.

Desktop checks used a 1280px browser; mobile catalog/bag checks used a 390px viewport and confirmed
that page width matched viewport width. This is targeted responsive verification, not a formal
accessibility audit. The later [Groq integration](GROQ.md) adds opt-in natural-language planning and a dynamic
mode/model note; the original offline mode remains the default. Older captures show offline mode.

## Complete current gallery and device previews

The [84-image feature gallery](FEATURE_GALLERY.md) covers every current browser feature, all eight
shopper tools, normal/discounted payments, administrator views, errors, and controlled recovery.
Every image is embedded in the [main README](../README.md). The index records viewport sizes and
fixture boundaries. [Laptop/mobile mockups](mockups/README.md) use real browser screenshots inside
reproducible HTML/CSS frames.

Current phone checks include catalog, menu, bag, chat, expanded tool traces, payment review, coupons,
and report at 390 × 844. Desktop captures use 1366 × 854 or 1280 × 720. No physical-device test is
implied. Controlled payment fixtures cover quote drift, stock exhaustion, and a consumed coupon.

## Earlier redesign review captures

Captured in a real browser against a separate `n=1`, `x=10` demo database. IDs, coupon codes, and
stock quantities vary by run. Earlier screenshots remain historical records of previous layouts.

| Catalog | Shopping bag |
|---|---|
| ![Full-width photo catalog](screenshots/28-redesign-storefront.jpg) | ![Shopping bag and summary](screenshots/29-redesign-shopping-bag.jpg) |

| Screen | Screenshot |
|---|---|
| Discounted dummy-payment receipt | [30-redesign-receipt.jpg](screenshots/30-redesign-receipt.jpg) |
| Shopping chat and tool traces | [31-redesign-chat.jpg](screenshots/31-redesign-chat.jpg) |
| Mobile shopping bag | [32-redesign-mobile-bag.jpg](screenshots/32-redesign-mobile-bag.jpg) |
| Mobile photo catalog | [33-redesign-mobile-catalog.jpg](screenshots/33-redesign-mobile-catalog.jpg) |
