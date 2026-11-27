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

## Documentation

| Document | What it covers |
|---|---|
| [Setup and run instructions](docs/RUNNING.md) | Prerequisites, configuration, seed data, persistence, UI walkthrough, demo, tests, troubleshooting |
| [HTTP API reference](docs/API.md) | Endpoints, request/response shapes, statuses, errors, checkout keys, executable requests |
| [Business rules](docs/BUSINESS_RULES.md) | Price/stock changes, cart semantics, coupon milestones, retry behavior, rounding |
| [Design decisions](DECISIONS.md) | Invariants, alternatives, trade-offs, transactions, concurrency, production evolution, AI usage |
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

Approximate active effort: **about 1 hour of AI-assisted work**, excluding unreported independent
personal review time. See [time spent](docs/TIME_SPENT.md) and the [AI usage account](DECISIONS.md#ai-usage-and-ownership).

## Source layout

- `ecommerce/db.py`, `schema.sql`: initialization, seed data, connections, constraints.
- `ecommerce/service.py`: carts, atomic checkout, coupons, and reporting.
- `ecommerce/http.py`, `__main__.py`: HTTP adapter and CLI entry point.
- `ecommerce/static/`: browser interface and local media assets.
- `tests/`: concurrency, rollback, persistence, HTTP, and client checkout-state tests.
- `examples/demo.py`: executable end-to-end API example.

The submission repository is [KarthikeyanRV2601/the-daily-supply](https://github.com/KarthikeyanRV2601/the-daily-supply).
The current environment could not reach GitHub for publication verification; see
[submission status and publishing instructions](docs/SUBMISSION.md#intentional-limitations-and-incomplete-work).
