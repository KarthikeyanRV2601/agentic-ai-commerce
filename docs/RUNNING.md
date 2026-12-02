# Setup and run instructions

[Back to README](../README.md) · [API reference](API.md) · [Business rules](BUSINESS_RULES.md)

## Prerequisites

- Python **3.11+** with its standard-library SQLite module. Validated with Python 3.14.
- A modern browser with JavaScript and localStorage enabled for the storefront.
- Git to clone the repository.
- Optional: Node.js **18+** to run the JavaScript behavior tests. Node is not required to run the app.

No `pip install`, `npm install`, database server, API key, private service, or frontend build is needed.
The hero image, icons, scripts, and styles are served locally.

## Clone and start

```sh
git clone https://github.com/KarthikeyanRV2601/agentic-ai-commerce.git
cd agentic-ai-commerce
python3 --version
python3 -c 'import sqlite3; print(sqlite3.sqlite_version)'
python3 -m ecommerce --db data/store.sqlite3 --milestone 5 --discount-percent 10
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in your browser. In another terminal:

```sh
curl -i http://127.0.0.1:8000/health
```

Expected response: `200` with `{"status":"ok"}`. Stop the server with Ctrl+C in its terminal.
Run commands from the repository root. The entry point is `python3 -m ecommerce`.

The default page is the full-width **photo storefront**. Its **Let’s chat** button opens the offline
shopping dialog and shares the catalog's cart. Try `add 2 coffee and 1 mug`, enter a provided
code with `apply coupon CODE`, and send `checkout`. Review the dummy payment page and select **Pay demo**.
No LLM credentials or real payment details are needed. The [learning guide](AGENTIC_AI.md) explains
the implementation and how to obtain a valid coupon. Current administration is at `/#report` and
`/#coupons`. The earlier standalone store remains at `/store` with its separate manual cart.
See [the storefront guide](STOREFRONT.md) for current pages and interactions, the
[84-image gallery](FEATURE_GALLERY.md) for feature/error reproduction, and the
[device mockup guide](mockups/README.md) for static laptop/mobile preview sources.

## Optional Groq mode

The offline server above needs no key. For natural-language planning, set a server-side key from
[Groq Console](https://console.groq.com/keys) and start an unused n=1 learning database:

```sh
export GROQ_API_KEY="REPLACE_WITH_YOUR_GROQ_KEY"
python3 -m ecommerce --chat-engine groq --db data/groq-learning.sqlite3 --port 8001 --milestone 1 --discount-percent 10
```

Do not commit the key or put it in browser code. `.env` files are ignored but are not loaded by the
application. In Groq mode, exact supported commands remain local; other language invokes the
configured model. Provider failures are explicit, with safe retry and no silent offline fallback.
See [GROQ.md](GROQ.md) for limits, troubleshooting, data flow, and the unverified live-test boundary.

## Configuration

| Option | Default | Meaning |
|---|---|---|
| `--db` | `data/store.sqlite3` | File-backed SQLite path; parent directory is created automatically |
| `--host` | `127.0.0.1` | Listening interface |
| `--port` | `8000` | HTTP port; the frontend and API share it |
| `--milestone` | `5` | `n`: successful orders per coupon milestone, integer 1–1,000,000 |
| `--discount-percent` | `10` | `x`: coupon discount, integer 1–100 |
| `--chat-engine` | `offline` | `offline` or `groq`; Groq requires server environment `GROQ_API_KEY` |
| `--groq-model` | `GROQ_MODEL` or `openai/gpt-oss-20b` | Groq tool-capable model ID |
| `--llm-timeout` | `15` | Groq request timeout in seconds, range 1–30 |

`n`, `x`, and USD currency are persisted when the database is initialized. Restart with the same
`--db`, `--milestone`, and `--discount-percent` values. Changing reward configuration for an existing
database is rejected to prevent ambiguous milestone accounting.

For a separate evaluation run, select an unused database path:

```sh
python3 -m ecommerce --db data/evaluation.sqlite3 --port 8001 --milestone 5 --discount-percent 10
```

For quick manual coupon testing, use a different database with `n=1`:

```sh
python3 -m ecommerce --db data/coupon-demo.sqlite3 --port 8002 --milestone 1 --discount-percent 10
```

Open port 8002, complete one order, then open **Administration → Coupons → Generate coupon**.
The default application configuration remains `n=5`, `x=10`.

## Data initialization and persistence

`ecommerce/schema.sql` creates tables automatically on first startup. `ecommerce/db.py` seeds the
following products exactly once as part of the initial settings/seed transaction:

| Product ID | Name | Unit price, USD cents | Initial inventory |
|---|---|---:|---:|
| `coffee` | Coffee Beans | 1299 | 100 |
| `tea` | Green Tea | 849 | 100 |
| `mug` | Ceramic Mug | 1500 | 50 |
| `filter` | Coffee Filters | 599 | 100 |
| `kettle` | Limited Edition Kettle | 4999 | 2 |

Restarting the same database retains carts, orders, inventory deductions, coupon records, checkout
keys, chat sessions/turns, and dummy payment quotes. The learning extension adds three tables with
`CREATE TABLE IF NOT EXISTS`; existing store rows are retained. Carts do not reserve stock.
Initialization is repeatable; versioned schema-upgrade migrations
are intentionally deferred. SQLite databases/WAL files are ignored by Git and are not part of the submission.

## Current browser flow

1. Open `/`, search/filter/sort the catalog, choose quantities, and add items.
2. Open **Shopping bag** (`/#bag`) to replace quantities, remove lines, and apply/remove an optional coupon.
3. Use **Let's chat** to inspect or change the same cart; `show products`, `add 2 coffee and 1 mug`,
   `show cart`, `set coffee to 3`, `remove mug`, `apply coupon CODE`, and `checkout` are example commands.
4. **Continue to checkout**, or chat `checkout`, prepares a quote and opens `/payment?id=...`.
5. Review and select **Pay demo** to create the order. Reload restores the same receipt.
6. Open **Menu → Admin overview** (`/#report`) or **Coupons** (`/#coupons`) for reports and eligible rewards.

Conversation IDs persist per browser origin; pending message envelopes persist per tab. If a reply
is uncertain, use **Retry last message safely** with the retained request. A stale-tab conflict requires
a refresh before another intended mutation. Payment retries use a server-derived stable key.
Preparing a quote neither reserves stock nor redeems a coupon. Final confirmation can reject stock,
coupon, or reviewed-price changes. Return to the bag, correct it, and prepare a new link.

See [the learning guide](AGENTIC_AI.md#run-and-try-the-flow) for commands and transaction details, or
[FEATURE_GALLERY.md](FEATURE_GALLERY.md) for the complete screenshot/reproduction index.

## Earlier standalone browser flow

This section describes the original storefront at `/store` and its independent manual cart.

See the [24-image UI walkthrough](UI_WALKTHROUGH.md) for screenshots of these flows, validation errors,
mobile layouts, and the separately labelled reconnect/retry fault demonstration.

1. **Products:** search by product name/ID or filter the collection. Add available products to the cart.
2. **Your cart:** increment/decrement or type a whole quantity; remove an item; enter an optional coupon.
3. **Place order:** review the confirmed order, exact discount, and total returned by the server.
4. **Continue shopping:** add another product to start a new cart.
5. **Administration → Overview:** inspect revenue, discounts, successful orders, purchased quantities,
   and coupon counts. Use **Refresh report** for current values.
6. **Administration → Coupons:** generate one coupon per eligible milestone, then select **Use in cart**.

The browser keeps one active cart per origin in localStorage. An uncertain checkout preserves its key
and coupon, locks editing, and offers **Retry checkout**. Reuse that action after connection problems.
A confirmed receipt is restored on reload. A nonexistent saved cart is discarded when switching to a
fresh database. Admin routes have no authentication; this is an assignment demonstration server.

## Repeatable API demo

Start the app using a fresh database with the default `n=5`, `x=10`, then in another terminal run:

```sh
python3 examples/demo.py
```

For a non-default port using the same `n=5`, `x=10` configuration:

```sh
python3 examples/demo.py --base-url http://127.0.0.1:8001
```

The demo places five orders, generates an eligible coupon, places a sixth discounted order, retries
it with the same key/payload, retrieves the original order, and prints a report. It consumes six
coffee units per run. On a fresh default-configured database, expected totals are:

| Metric | Expected |
|---|---:|
| Successful orders | 6 |
| Coffee quantity purchased | 6 |
| Gross revenue, cents | 7794 |
| Discounts, cents | 130 |
| Net revenue, cents | 7664 |
| Coupons generated / available / redeemed | 1 / 0 / 1 |

## Test commands

```sh
python3 -m unittest discover -s tests -v
node --test tests/checkout_state.test.mjs
python3 -m compileall -q ecommerce tests examples
```

Python tests use temporary databases and ephemeral localhost ports. They do not depend on the
running demonstration server. JavaScript tests use Node's built-in runner without package installs.

## Troubleshooting

| Symptom | Action |
|---|---|
| Address already in use | Choose a different `--port` and open that port in the browser |
| Persisted configuration differs | Supply the database's original n/x values, or choose an unused `--db` path |
| Coupon generation returns `NO_ELIGIBLE_MILESTONE` | Place enough successful orders; the error reports the next eligible count |
| Coupon is invalid or already redeemed | Correct the code or select another available coupon; failed checkout does not consume it |
| Insufficient stock | Reduce/remove the unavailable quantity; checkout revalidates current stock |
| Uncertain checkout / network error | Use **Retry checkout** with its retained key and coupon |
| Storage disabled | Enable localStorage and sessionStorage for the app's origin |
| Pending chat update | Open chat and use **Retry last message safely**; do not start a different mutation |
| CONVERSATION_CHANGED | Refresh the current state, review it, then explicitly resend the intended command |
| QUOTE_CHANGED or superseded payment | Return to the bag, review/correct it, and prepare a new payment link |
| Browser still shows an older UI | Reload the page; when Python routing changes, restart the server as well |
| `DATABASE_BUSY` | Wait and retry; checkout must reuse the same key and payload |

Do not use the included standard-library HTTP adapter as a public production server. Production
changes and consciously deferred features are documented in [DECISIONS.md](../DECISIONS.md).
