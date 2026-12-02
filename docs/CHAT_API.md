# Shopping chat and dummy payment API

[README](../README.md) · [Learning guide](AGENTIC_AI.md) · [Core store API](API.md)

The server can use the default offline planner or opt-in [Groq planning](GROQ.md).
Base URL: `http://127.0.0.1:8000`. Requests/responses follow the JSON body, size, error, and same-origin
rules in the core API reference. No credentials are required for this local demonstration.

| Method and path | Body | Result |
|---|---|---|
| `GET /` or `/chat` | — | Current storefront HTML; `/chat` also opens the offline chat dialog |
| `GET /store` | — | Original storefront HTML; hash routes include `#products`, `#cart`, `#coupons`, `#report` |
| `GET /payment?id={id}` | — | Dummy payment HTML; page fetches the record below |
| `GET /chat/tools` | — | `200 {mode: "offline-demo" or "groq", model: null or model ID, tools: [...]}` |
| `POST /chat/sessions` | `{}` | `201` session snapshot and empty `turns`; `Location` identifies the session |
| `GET /chat/sessions/{id}` | — | `200` current snapshot plus latest 50 turns in ascending order |
| `POST /chat/sessions/{id}/messages` | `{request_id, message, expected_version}` | `200` completed turn; includes business errors inside `error` |
| `GET /payments/{id}` | — | `200 {id, session_id, quote, order, status}` |
| `POST /payments/{id}/confirm` | `{}` | `201` new immutable order, `200` original order on replay |

Unknown or extra body fields are rejected. The client cannot supply amounts, cart IDs, tool names,
redirect URLs, or coupon discounts to the chat message/payment confirmation endpoints.

## Sessions and messages

Create a session with `POST /chat/sessions`, then use its returned `id`:

```json
{
  "request_id": "turn-001",
  "message": "add 2 coffee and 1 mug",
  "expected_version": 0
}
```

`request_id` is a nonempty string of at most 128 characters, unique within that conversation.
`message` contains 1–500 characters after trimming. `expected_version` is the nonnegative integer
from the latest session snapshot. A completed turn increases it by one, including a tool/business
failure or help reply. The conversation's cart and coupon are controlled on the server.
The first successful payment confirmation also increases the session version; payment replays do not.

Response fields:

| Field | Meaning |
|---|---|
| `request_id`, `user_message` | Original request identity/text |
| `message` | Deterministic user-facing response |
| `error` | `null` or `{code, message, details}` for a command/tool failure |
| `trace` | `[{tool, arguments, status, result?, error?}]`; statuses `ok`, `error`, `rolled_back` |
| `redirect_url` | `null` or `/payment?id=...` after a successful `checkout` command |
| `session` | Snapshot with `id`, `version`, `mode`, `model`, `cart`, `coupon_code`, `quote`, `quote_error`, `order`, `payment_url` |

`quote`/`order` are nullable. Quotes have `currency`, `coupon_code`, `discount_percent`, `gross_cents`,
`discount_cents`, `net_cents`, and item snapshots (`product_id`, `product_name`, price, quantity,
line total). `quote_error` describes availability problems detected while reading an open cart.
Session retrieval adds `turns` containing the recent complete turn responses.

On message replay, `Idempotency-Replayed: true` accompanies the exact original response, which may
contain an older snapshot. Use `GET /chat/sessions/{id}` to refresh current state after a replay.
Retry a pending request with **all original fields**, including its original expected version.
Do not create a new request ID merely because a response was lost.

## Error semantics

Protocol/resource errors use the core `{"error":{...}}` envelope and HTTP status:

| HTTP | Code | Recovery |
|---|---|---|
| `400` | `INVALID_MESSAGE`, `INVALID_REQUEST` | Correct the body |
| `404` | `CHAT_NOT_FOUND`, `PAYMENT_NOT_FOUND` | Start a chat or use a valid payment link |
| `409` | `CHAT_REQUEST_CONFLICT` | Refresh chat; a saved request ID cannot represent a different message/version |
| `409` | `CONVERSATION_CHANGED` | Refresh the session before issuing a new command |
| `409` | `PAYMENT_SUPERSEDED` | Cart/coupon was edited; return to chat and type checkout |
| `409` | `QUOTE_CHANGED` | Reviewed prices/items changed; return to chat and type checkout |
| `409` | `INSUFFICIENT_STOCK`, `COUPON_ALREADY_REDEEMED`, `CART_ALREADY_CHECKED_OUT` | Refresh/adjust chat before preparing another payment |
| `503` | `DATABASE_BUSY` | Retry the original message envelope or same payment URL |

A recognized chat command that fails a domain rule returns **HTTP 200**, a non-null turn `error`, and
no redirect. Examples: `EMPTY_CART`, `INVALID_QUANTITY`, `COUPON_NOT_FOUND`, `COUPON_ALREADY_REDEEMED`,
`INSUFFICIENT_STOCK`, `ITEM_NOT_FOUND`. The error turn is durably recorded; a correction uses a new
request ID and the next version. Unknown/ambiguous text yields help or `PRODUCT_NOT_UNDERSTOOD`.

## Payment lifecycle

The payment GET status is `ready`, `superseded`, or `paid`. `order` is null until confirmed.
Creating/reloading a payment link does not create an order, change stock, or consume a coupon.

Confirming uses the server-derived key `payment:<id>` in `checkout_requests`. No
`Idempotency-Key` header is needed for this endpoint. Concurrent/repeated confirmations create
one order and return that same order thereafter; `Idempotency-Replayed` distinguishes the replay.
Amounts and coupon status are revalidated within the final checkout transaction. A paid link
continues to show its original receipt after later cart or catalog changes.

These are dummy payments only. No card data or external provider calls are implemented.

## Groq planning errors and replay

The message body and payment API do not change in Groq mode. `model` in snapshots/tool metadata
identifies the configured model, not a verified provider health state. Older saved responses may
omit this additive field; refresh the session for current configuration.

Groq planning occurs after a read-only replay/version check and outside every database transaction.
The writer transaction then rechecks replay/version before running the whole local tool plan and
saving the response atomically. Committed retries skip planning. Concurrent identical uncommitted
requests may invoke Groq more than once, while their effects still commit once. A changed version
rejects the stale plan. No per-tool network loop is implemented.

`503 LLM_RATE_LIMITED`, `503 LLM_AUTH_FAILED`, `503/502 LLM_UNAVAILABLE`, `504 LLM_TIMEOUT`, and
`502 LLM_INVALID_RESPONSE` are protocol-level failures. They save no turn and change no version or
cart. Retain and retry the exact original request envelope. A normal tool/business failure remains
a saved `200` response with `error` and rolled-back traces. Model clarifications execute no tools and
are prefixed `No changes made.`; successful action summaries are constructed from actual outcomes.
