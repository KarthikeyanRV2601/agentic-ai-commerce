# The Daily Supply

A small ecommerce application focused on correct checkout behavior under retries, failures, and
concurrent requests. Includes a product storefront, editable carts, optional coupon checkout,
order receipts, and administrator reporting/coupon generation.

**Stack:** Python standard library + SQLite + plain HTML/CSS/JavaScript. No package installation,
private services, credentials, or separate database server are required to run it.

## Quick start

```sh
git clone https://github.com/KarthikeyanRV2601/the-daily-supply.git
cd the-daily-supply
python3 -m ecommerce
```

Requires Python 3.11+ with SQLite support. Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/).
The first start initializes the schema and five products, including a kettle limited to two units.
Default rewards: every fifth successful order makes a 10% coupon eligible for administrator generation.

## UI screenshots and flows

**24 real browser screenshots** cover the shopping journey, administration, errors, recovery, and
mobile layouts. Click an image to open it at full size. The isolated capture fixture uses **n=1,
x=10** to demonstrate rewards quickly; application defaults remain **n=5, x=10**.
See the [step-by-step screenshot walkthrough](docs/UI_WALKTHROUGH.md) for actions, expected results,
reproduction instructions, and the difference between ordinary errors and injected demo failures.

| **Product catalog and current stock** | **Multiple products and quantity controls** |
|---|---|
| [![Product catalog and current stock](docs/screenshots/01-products.jpg)](docs/screenshots/01-products.jpg) | [![Multiple products and quantity controls](docs/screenshots/06-cart-management.jpg)](docs/screenshots/06-cart-management.jpg) |

| **Available coupon carried into checkout** | **Discounted receipt restored after reload** |
|---|---|
| [![Available coupon carried into checkout](docs/screenshots/14-coupon-checkout.jpg)](docs/screenshots/14-coupon-checkout.jpg) | [![Discounted receipt restored after reload](docs/screenshots/15-discounted-receipt-restored.jpg)](docs/screenshots/15-discounted-receipt-restored.jpg) |

| **Available and redeemed coupons in the administrator ledger** | **Revenue, discounts, purchased quantities, and coupon reconciliation** |
|---|---|
| [![Available and redeemed coupons in the administrator ledger](docs/screenshots/18-coupon-ledger.jpg)](docs/screenshots/18-coupon-ledger.jpg) | [![Revenue, discounts, purchased quantities, and coupon reconciliation](docs/screenshots/19-admin-report.jpg)](docs/screenshots/19-admin-report.jpg) |
<details>
<summary>Browse more normal flows, empty states, and sold-out inventory</summary>

| **Empty cart and browsing entry point** | **Search combined with a collection filter** |
|---|---|
| [![Empty cart and browsing entry point](docs/screenshots/02-empty-cart.jpg)](docs/screenshots/02-empty-cart.jpg) | [![Search combined with a collection filter](docs/screenshots/03-search-and-filter.jpg)](docs/screenshots/03-search-and-filter.jpg) |

| **No results and clear-filter recovery** | **Administrator report before any purchases** |
|---|---|
| [![No results and clear-filter recovery](docs/screenshots/04-no-search-results.jpg)](docs/screenshots/04-no-search-results.jpg) | [![Administrator report before any purchases](docs/screenshots/05-empty-admin-report.jpg)](docs/screenshots/05-empty-admin-report.jpg) |

| **Cart recalculated after removing a product** | **Normal checkout and immutable order receipt** |
|---|---|
| [![Cart recalculated after removing a product](docs/screenshots/07-cart-after-removal.jpg)](docs/screenshots/07-cart-after-removal.jpg) | [![Normal checkout and immutable order receipt](docs/screenshots/11-order-confirmation.jpg)](docs/screenshots/11-order-confirmation.jpg) |

| **Coupon generated for an eligible order milestone** | **Sold-out product with its add control disabled** |
|---|---|
| [![Coupon generated for an eligible order milestone](docs/screenshots/12-coupon-generated.jpg)](docs/screenshots/12-coupon-generated.jpg) | [![Sold-out product with its add control disabled](docs/screenshots/16-sold-out-product.jpg)](docs/screenshots/16-sold-out-product.jpg) |

</details>

<details>
<summary>See quantity, stock, coupon, and milestone errors</summary>

These are real validation/domain errors produced through the normal application. Failed operations leave the cart available for correction.

| **Invalid quantity rejected without changing the cart** | **Insufficient stock with available quantity** |
|---|---|
| [![Invalid quantity rejected without changing the cart](docs/screenshots/08-error-invalid-quantity.jpg)](docs/screenshots/08-error-invalid-quantity.jpg) | [![Insufficient stock with available quantity](docs/screenshots/09-error-insufficient-stock.jpg)](docs/screenshots/09-error-insufficient-stock.jpg) |

| **Unknown coupon rejected with an editable cart** | **Coupon generation rejected before the next milestone** |
|---|---|
| [![Unknown coupon rejected with an editable cart](docs/screenshots/10-error-invalid-coupon.jpg)](docs/screenshots/10-error-invalid-coupon.jpg) | [![Coupon generation rejected before the next milestone](docs/screenshots/13-error-no-milestone.jpg)](docs/screenshots/13-error-no-milestone.jpg) |

| **Already-redeemed coupon rejected** |  |
|---|---|
| [![Already-redeemed coupon rejected](docs/screenshots/17-error-redeemed-coupon.jpg)](docs/screenshots/17-error-redeemed-coupon.jpg) |  |

</details>

<details>
<summary>See reconnect and safe-checkout-retry recovery (fault-injected demo)</summary>

A separate local-only demo server deliberately returns one catalog 503, then one 503 in place of a committed checkout response. Retry retrieves the original order: one purchase and one stock deduction. These are labelled demonstrations, not production outage claims.

| **Fault-injected store-unavailable and reconnect screen** | **Fault-injected lost response with safe retry and locked edits** |
|---|---|
| [![Fault-injected store-unavailable and reconnect screen](docs/screenshots/22-demo-store-unavailable.jpg)](docs/screenshots/22-demo-store-unavailable.jpg) | [![Fault-injected lost response with safe retry and locked edits](docs/screenshots/23-demo-checkout-retry.jpg)](docs/screenshots/23-demo-checkout-retry.jpg) |

| **Original order recovered by retry and preserved after reload** |  |
|---|---|
| [![Original order recovered by retry and preserved after reload](docs/screenshots/24-demo-recovered-order.jpg)](docs/screenshots/24-demo-recovered-order.jpg) |  |

</details>

<details>
<summary>See mobile browsing and checkout</summary>

Captured at a 390px viewport with no horizontal overflow.

| **Mobile product browsing at 390px** | **Mobile cart and checkout at 390px** |
|---|---|
| [![Mobile product browsing at 390px](docs/screenshots/20-mobile-products.jpg)](docs/screenshots/20-mobile-products.jpg) | [![Mobile cart and checkout at 390px](docs/screenshots/21-mobile-cart.jpg)](docs/screenshots/21-mobile-cart.jpg) |

</details>

## Documentation

| Document | What it covers |
|---|---|
| [Setup and run instructions](docs/RUNNING.md) | Prerequisites, configuration, seed data, persistence, UI walkthrough, demo, tests, troubleshooting |
| [HTTP API reference](docs/API.md) | Endpoints, request/response shapes, statuses, errors, checkout keys, executable requests |
| [Business rules](docs/BUSINESS_RULES.md) | Price/stock changes, cart semantics, coupon milestones, retry behavior, rounding |
| [Design decisions](DECISIONS.md) | Invariants, alternatives, trade-offs, transactions, concurrency, production evolution, AI usage |
| [UI screenshot walkthrough](docs/UI_WALKTHROUGH.md) | All 24 screenshots, exact user flows/errors, fixture details, and recovery-demo reproduction |
| [Validation record](docs/VALIDATION.md) | Actual automated results, UI flows, coupon/stock errors, restart evidence, and untested boundaries |
| [Approximate time spent](docs/TIME_SPENT.md) | Rounded effort by work area and AI-assistance/personal-review distinction |
| [Submission and handoff](docs/SUBMISSION.md) | Deliverables, meaningful commit increments, limitations, repository access, and publication status |
| [Requirement coverage](REQUIREMENTS.md) | Assignment requirements mapped to code and validation evidence |
| [Hero image provenance](ecommerce/static/ASSETS.md) | Local image asset, generation method, and prompt |

## What is implemented

- Product browsing/search, cart quantities/removal, coupon checkout, and persistent order receipts.
- One atomic checkout transaction for orders, inventory, coupons, cart closure, and the durable retry record.
- Immutable purchase snapshots, exact integer money, and distinguishable API errors.
- Milestone coupon generation, exclusive redemption, and reconcilable administrator reports.
- A same-origin responsive frontend with locally served assets and saved checkout intent.

All `/admin/*` routes are administrative. Authentication is omitted as permitted by the assignment.
Checkout represents simulated successful payment. This is a local evaluation service, not a production deployment.

## Validate

```sh
python3 -m unittest discover -s tests -v
node --test tests/checkout_state.test.mjs
```

Node.js 18+ is optional and needed only for the JavaScript tests. With a default-configured server
running, `python3 examples/demo.py` exercises orders, milestone generation, discounted checkout, and replay.

Latest recorded validation: **23 Python tests + 5 JavaScript tests passed**, plus real browser checks
for shopping, coupon errors, stock rejection, checkout/receipt recovery, and reporting. See the
[validation record](docs/VALIDATION.md) for the exact scenarios and coverage limits.

Approximate active effort: **about 1 hour 10 minutes of AI-assisted work**, excluding unreported independent
personal review time. See [time spent](docs/TIME_SPENT.md) and the [AI usage account](DECISIONS.md#ai-usage-and-ownership).

## Source layout

- `ecommerce/db.py`, `schema.sql`: initialization, seed data, connections, constraints.
- `ecommerce/service.py`: carts, atomic checkout, coupons, and reporting.
- `ecommerce/http.py`, `__main__.py`: HTTP adapter and CLI entry point.
- `ecommerce/static/`: browser interface and local media assets.
- `tests/`: concurrency, rollback, persistence, HTTP, and client checkout-state tests.
- `examples/demo.py`: executable end-to-end API example.

The submission repository is [KarthikeyanRV2601/the-daily-supply](https://github.com/KarthikeyanRV2601/the-daily-supply).
The `main` branch has been published and checked against the local commit; see
[submission status and delivery verification](docs/SUBMISSION.md#publication-status).
