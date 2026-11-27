# The Daily Supply — transactional ecommerce application

Browser storefront and Python JSON API with SQLite persistence, atomic checkout, durable idempotency,
milestone coupons, and reconcilable reporting. Uses only the Python standard library: no package installation,
database server, credentials, or private services are required.

## Setup and run

Requires **Python 3.11+**, built with SQLite support. Validated with Python 3.14.
Run all commands from the repository root:

```sh
python3 -m ecommerce --db data/store.sqlite3 --milestone 5 --discount-percent 10
```

The service listens at `http://127.0.0.1:8000`. Options: `--host`, `--port`, `--db`,
`--milestone` (1–1,000,000), and `--discount-percent` (1–100).
Database tables and seed products are created automatically on first startup. Restarting with the
same database preserves carts, inventory, orders, coupons, and checkout keys. The milestone and
discount configuration is persisted; a different configuration against that database is rejected.
To try another configuration without destroying existing data, select a new `--db` path.

The included HTTP server is intended for local assignment evaluation. Authentication and
authorization are intentionally absent. **Every `/admin/*` route is administrative.**

### Browser frontend

Open **http://127.0.0.1:8000/** after starting the server. No frontend build or package install is needed.
All fonts, illustrations, styles, and scripts are local; the frontend has no CDN dependency.

- **Products:** search by name or ID, filter by collection, inspect prices/stock, and add items.
- **Your cart:** change quantities, remove products, enter an optional coupon, and place an order.
  A confirmed order displays its immutable receipt. Continue shopping to begin another cart.
- **Administration → Overview:** gross/net revenue, discounts, successful orders, purchased product
  quantities, and generated/available/redeemed coupon counts. Refresh to fetch current metrics.
- **Administration → Coupons:** generate a coupon for an eligible milestone and use an available code
  in your cart. An eligibility error explains the next required order count.

The browser retains its cart ID in localStorage. Checkout saves its key and coupon intent **before**
sending the request. A lost response or server error preserves that intent, locks cart/coupon edits,
and offers **Retry checkout**; reloading restores the same pending request. A definitive business
failure releases the lock so stock quantities or coupon codes can be corrected. A completed cart
restores its historical receipt after reload. Browser storage must be enabled to checkout.
Other devices and browsers have independent active carts. The UI provides no sign-in or admin access
control, consistent with the assignment. Prices and discounts are finalized by the backend.

### Seed catalog

All prices are integer USD cents; initial quantities are shown below. Carts do not reserve inventory.

| Product ID | Name | Unit price, cents | Inventory |
|---|---|---:|---:|
| `coffee` | Coffee Beans | 1299 | 100 |
| `tea` | Green Tea | 849 | 100 |
| `mug` | Ceramic Mug | 1500 | 50 |
| `filter` | Coffee Filters | 599 | 100 |
| `kettle` | Limited Edition Kettle | 4999 | 2 |

## Validation and executable example

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q ecommerce tests examples
```

Optional JavaScript behavior tests require Node.js 18+ (Node is not needed to run the application):

```sh
node --test tests/checkout_state.test.mjs
```

These verify stable checkout intent across retries/reloads, coupon-payload preservation, cross-cart
protection, and classification of ambiguous versus definitive failures. HTTP tests additionally check
frontend asset MIME types, HEAD responses, restrictive asset routing, and the existing JSON API.

Tests use temporary databases and ephemeral localhost ports; they do not modify the running store.
They exercise competing inventory purchases through separate store instances and actual HTTP
requests, competing checkout keys on one cart, simultaneous retries with one key, coupon generation
and redemption races, rollback after partial writes, historical price snapshots, restart-safe
idempotency, rounding, invalid requests, and report reconciliation and non-mutation.

With the server running using default `--milestone 5 --discount-percent 10`:

```sh
python3 examples/demo.py
```

The example creates five successful orders, generates one eligible coupon, checks out a sixth
order with it, retries that checkout, verifies order retrieval, and prints the report. It consumes
six coffee units per run. Use a fresh database for reproducible initial totals.

## Business behavior

- Cart additions increment an existing item's quantity; PUT sets its absolute quantity. Quantities
  must be JSON integers from 1 to 1,000,000; booleans, fractions, strings, and zero are rejected.
  Add/update rejects quantities above current stock, but makes no reservation.
- Cart retrieval always quotes current catalog prices and availability. These are estimates:
  checkout revalidates inventory and uses current prices. A checked-out cart links to its order;
  its displayed catalog quote can change later. The order is the authoritative historical receipt.
- Checkout is simulated payment success. An order is created only when the whole transaction commits.
- `Idempotency-Key` is mandatory for checkout. Keys are global to this service, case sensitive,
  and contain 1–128 ASCII letters, digits, `.`, `_`, `:`, or `-`. Generate a fresh UUID per intended
  checkout, and retain it for retries. A successful replay returns the original immutable order.
  A key reused with a different cart or coupon returns `409 IDEMPOTENCY_CONFLICT`.
  Omitted and JSON `null` coupon values are equivalent. Failed attempts are rolled back and do not
  reserve keys. A new key for an already checked-out cart returns `409 CART_ALREADY_CHECKED_OUT`.
- When a successful order count reaches a multiple of `n`, that milestone becomes eligible.
  Coupon generation is explicit: each administrator POST generates **one** coupon for the oldest
  eligible unrewarded milestone. Missed milestones accumulate. Requests are serialized and cannot
  generate two coupons for one milestone. With several pending milestones, repeated POSTs generate
  different coupons, one per milestone; generation POST is not a replay API.
- Coupons are global bearer codes, case sensitive, without expiry or ownership. Exactly one coupon
  may apply to an order. They apply to the entire gross order amount, and are consumed only at
  successful commit. Discounted orders, including orders discounted to zero, count toward milestones.
  A newly eligible coupon must be generated after the triggering checkout; it cannot discount that order.
- Money is integer cents. Discount is `(gross_cents * percent + 50) // 100`, rounded half up
  once per order. `net_cents = gross_cents - discount_cents`; percentages are constrained to 1–100.
- There are no taxes, shipping, refunds, or real payment calls. See [DECISIONS.md](DECISIONS.md)
  for the invariants, alternatives, concurrency strategy, AI usage, and deferred work.

## HTTP API

Requests with bodies use `Content-Type: application/json`. Bodies are JSON objects; unknown fields,
duplicate fields, and nonstandard JSON numbers are rejected. Empty bodies are accepted as `{}`.
Body limit: 65,536 bytes. No trailing slash is required or accepted. Path IDs below come from API responses.
Responses are JSON with `Cache-Control: no-store`. All timestamps are UTC ISO 8601 strings.

### Endpoints

The frontend lives at `GET /` (`200 text/html`). Its local files are served from explicit
`/assets/*` paths with the appropriate CSS/JavaScript/SVG MIME types; GET and HEAD are supported.
These routes use a same-origin content security policy and never expose arbitrary filesystem paths.

| Method and path | Request body | Success response | Important errors |
|---|---|---|---|
| `GET /health` | None | `200 {"status":"ok"}` after a database read | `503 DATABASE_BUSY` |
| `GET /products` | None | `200` catalog object | `503 DATABASE_BUSY` |
| `POST /carts` | `{}` | `201` cart; `Location: /carts/{id}` | `400 INVALID_REQUEST` |
| `GET /carts/{id}` | None | `200` cart | `404 CART_NOT_FOUND` |
| `POST /carts/{id}/items` | `{"product_id":"coffee","quantity":2}` | `200` updated cart; adds to existing quantity | `400 INVALID_QUANTITY`, `404 PRODUCT_NOT_FOUND`, `409 INSUFFICIENT_STOCK` |
| `PUT /carts/{id}/items/{product_id}` | `{"quantity":3}` | `200` updated cart; sets quantity | `400 INVALID_QUANTITY`, `404 ITEM_NOT_FOUND`, `409 INSUFFICIENT_STOCK` |
| `DELETE /carts/{id}/items/{product_id}` | `{}` or none | `200` updated cart | `404 ITEM_NOT_FOUND` |
| `POST /carts/{id}/checkout` | `{}` or `{"coupon_code":"SAVE-..."}`; **header `Idempotency-Key` required** | `201` new order; `200` replay; `Location: /orders/{id}` and `Idempotency-Replayed: true/false` | `400 INVALID_IDEMPOTENCY_KEY`, `404 COUPON_NOT_FOUND`, `409 EMPTY_CART`, `409 INSUFFICIENT_STOCK`, `409 COUPON_ALREADY_REDEEMED`, `409 IDEMPOTENCY_CONFLICT` |
| `GET /orders/{id}` | None | `200` immutable order | `404 ORDER_NOT_FOUND` |
| `POST /admin/coupons` | `{}` | `201` generated coupon | `409 NO_ELIGIBLE_MILESTONE` |
| `GET /admin/coupons` | None | `200 {"coupons":[coupon,...]}` in milestone order | Common errors below |
| `GET /admin/orders` | None | `200 {"orders":[order,...]}` in creation order | Common errors below |
| `GET /admin/report` | None | `200` report from one database snapshot | Common errors below |

All cart-specific operations can return `404 CART_NOT_FOUND`. Mutating a checked-out cart or checking it
out with a fresh key returns `409 CART_ALREADY_CHECKED_OUT`. Updating an unknown product returns
`404 PRODUCT_NOT_FOUND`; deleting a product absent from the cart returns `404 ITEM_NOT_FOUND`.
DELETE accepts no fields and repeated deletion returns `404 ITEM_NOT_FOUND`.

### Response shapes

`GET /products` returns:

```json
{"currency":"USD","products":[{"id":"coffee","name":"Coffee Beans","unit_price_cents":1299,"inventory":100}]}
```

The example shows one entry; the actual fresh catalog has all five products.
Cart responses include the following fields (an empty cart has `items: []` and `gross_cents: 0`):

```json
{
  "id": "cart-uuid",
  "status": "open",
  "created_at": "2026-11-27T08:00:00+00:00",
  "currency": "USD",
  "items": [{"product_id":"coffee","name":"Coffee Beans","unit_price_cents":1299,"available_inventory":100,"quantity":2,"line_total_cents":2598}],
  "gross_cents": 2598,
  "order_id": null,
  "pricing": "current_catalog_prices"
}
```

An order stores the price and name used at checkout, quantities, exact totals, and applied coupon:

```json
{
  "id": "order-uuid",
  "cart_id": "cart-uuid",
  "currency": "USD",
  "gross_cents": 2598,
  "discount_cents": 260,
  "net_cents": 2338,
  "coupon_code": "SAVE-example",
  "discount_percent": 10,
  "created_at": "2026-11-27T08:00:00+00:00",
  "items": [{"product_id":"coffee","product_name":"Coffee Beans","unit_price_cents":1299,"quantity":2,"line_total_cents":2598}]
}
```

Without a coupon, `coupon_code` is `null`, `discount_percent` and `discount_cents` are zero.
A coupon response is:

```json
{"code":"SAVE-example","milestone":5,"discount_percent":10,"created_at":"2026-11-27T08:00:00+00:00","status":"available","redeemed_order_id":null}
```

The list response derives `status: "redeemed"` and its `redeemed_order_id` from the successful order.
Codes generated by the application have a `SAVE-` prefix followed by 32 uppercase hexadecimal characters.

A report starts empty as follows:

```json
{
  "currency": "USD",
  "successful_orders": 0,
  "gross_revenue_cents": 0,
  "total_discounts_cents": 0,
  "net_revenue_cents": 0,
  "purchased_quantity_by_product": [],
  "coupons": {"generated":0,"available":0,"redeemed":0}
}
```

After purchases, `purchased_quantity_by_product` contains entries such as
`{"product_id":"coffee","quantity":6}`, sorted by product ID; zero-sale products are omitted.
Revenue is computed from historical orders, and purchased quantities from their line items.
`net_revenue_cents = gross_revenue_cents - total_discounts_cents` and
`generated = available + redeemed`. Reporting never generates coupons.

### Error contract

```json
{"error":{"code":"INSUFFICIENT_STOCK","message":"Inventory changed; adjust the cart and retry","details":{"product_id":"kettle","available":0}}}
```

Clients should branch on `error.code`, not message text. Every error has `code`, `message`, and an
object `details`. In addition to endpoint errors:

| Status | Codes / behavior |
|---|---|
| `400` | `INVALID_JSON` for invalid UTF-8/JSON, duplicate fields, or NaN/Infinity; `INVALID_REQUEST` for missing/unknown fields, wrong object shape, invalid string fields or body framing; quantity/key codes above |
| `404` | `ROUTE_NOT_FOUND` or a resource-specific not-found code |
| `405` | `METHOD_NOT_ALLOWED`, with an `Allow` header listing accepted methods |
| `408` | `REQUEST_TIMEOUT` when reading a request body exceeds the socket timeout |
| `409` | Domain conflicts listed above; milestone errors include `successful_orders` and `next_milestone` |
| `413` | `REQUEST_TOO_LARGE` |
| `415` | `UNSUPPORTED_MEDIA_TYPE` |
| `500` | `INTERNAL_ERROR`; details logged server-side; transaction changes rolled back |
| `503` | `DATABASE_BUSY` after SQLite's 10-second busy timeout; `Retry-After: 1` |

Retry checkout after a network error or `503` using **the same key and payload**. A request may have
committed even when the client did not receive its response. Correct business conflicts before retrying.
The JSON contract covers application-handled routes; malformed HTTP framing rejected by Python's HTTP
parser itself may use its built-in error response. Chunked request bodies are unsupported.

## Layout and submission

- `ecommerce/db.py`, `schema.sql`: initialization, seed data, transactional connection boundaries, constraints.
- `ecommerce/service.py`: carts, checkout, coupons, and reports.
- `ecommerce/http.py`, `__main__.py`: HTTP mapping and CLI.
- `ecommerce/static/`: responsive storefront, checkout state handling, local hero photograph, and SVG icons.
  Image provenance and the generation prompt are recorded in `ecommerce/static/ASSETS.md`.
- `tests/`: business-rule, rollback, concurrency, persistence, and HTTP tests.
- `examples/demo.py`: executable API example.
- `DECISIONS.md`: design reasoning and limitations.

The pre-existing unrelated `main.py` is preserved and is not the application entry point.
This workspace initially had no configured Git remote. Local commits are provided; publication to a
public or access-granted repository requires a destination supplied by the submitter. No remote
repository has been created or pushed by this implementation.
