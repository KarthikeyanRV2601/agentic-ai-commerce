# Learning agentic engineering: shopping chat

[README](../README.md) · [Chat API](CHAT_API.md) · [Run instructions](RUNNING.md) · [Validation](VALIDATION.md#offline-shopping-chat--1-december-2026)

## Current stage: optional Groq planning

The default offline mode below is still available. The application now also supports opt-in
Groq planning with `openai/gpt-oss-20b`; [GROQ.md](GROQ.md) explains setup and traces one natural-language
request. Exact supported commands stay local. Other messages become one bounded plan of up to eight
validated tool calls, executed atomically after network planning finishes. The final result comes
from actual tool outcomes. Live model verification needs a locally configured API key and has not
yet been performed. MCP and adaptive tool-observation loops remain future stages.

The sections below explain the original offline mode; references to no model/network apply to that
mode. The current `ChatService` performs replay/version preflight and closes its read transaction
before either planner runs, then rechecks replay/version under the writer before executing effects.

## What this first version teaches

The application opens a photo storefront at `/`; its chat button opens a shopping dialog, and `/chat`
opens that dialog directly. The catalog and chat share one cart. See the [current UI guide](STOREFRONT.md).
The first version is an **offline
command demo**, as requested. It has no LLM, API key, model bill, external network dependency, or MCP
server. It demonstrates the foundations needed before adding model-driven tool selection:
structured tool contracts, validated execution, session state, observable tool results, failure
handling, replay protection, and an explicit payment confirmation boundary.

The earlier standalone storefront remains at `/store`; its manual cart is independent from the
new catalog/chat cart. Both use the same inventory, coupons, orders, and administrator reports.

## Run and try the flow

From the repository root:

```sh
python3 -m ecommerce --db data/learning.sqlite3 --port 8000 --milestone 1 --discount-percent 10
```

Use a new database path with these settings; existing databases must retain their original settings.
Open [shopping chat](http://127.0.0.1:8000/chat), then send each line as a separate message:

```text
show products
add 2 coffee and 1 mug
show cart
checkout
```

`checkout` navigates to `/payment?id=...`. Review the itemized total and select **Pay demo** to
place the order. There is no real payment or card entry. Refreshing the payment page restores its
receipt. Returning to chat and adding another product starts a new cart within that conversation.

To try a valid coupon, finish that first order, open **Administration → Coupons**, and generate a
coupon. The separate `--milestone 1` learning database makes one coupon eligible after each successful
order. Copy an available code and return to chat:

```text
add 1 green tea
apply coupon SAVE-REPLACE-WITH-THE-ACTUAL-CODE
checkout
```

The placeholder above is not a working coupon. The actual generated code is case-sensitive.
Default configuration remains every **five** successful orders; the chat cannot issue its own coupons.

## Supported language

| Command | Meaning |
|---|---|
| `show products` | Read the current catalog and stock |
| `add 2 coffee and 1 mug` | Add multiple lines, all or nothing; commas also work |
| `add two coffee beans` | Common number words one–ten and fixed product aliases work |
| `set coffee to 3` | Replace an existing line's quantity |
| `remove mug` | Remove a line |
| `show cart` | Read the conversation's current cart |
| `apply coupon CODE` | Validate a provided code and preview savings; add an item first |
| `remove coupon` | Clear the selected coupon |
| `checkout` | Validate a quote and open dummy payment |

Use one command per message, at most 500 characters and eight additions. Unknown or ambiguous commands
show guidance without making changes. This parser does not understand general conversation, pronouns,
arbitrary product synonyms, or mixed intents such as “add coffee and checkout”.

## Follow one turn through the code

```mermaid
sequenceDiagram
    participant UI as Chat UI
    participant Chat as ChatService
    participant Plan as OfflinePlanner
    participant Tools as ShoppingTools
    participant Store as Store / SQLite
    UI->>Chat: message + request_id + expected_version
    Chat->>Store: Read replay/version; close snapshot
    Chat->>Plan: plan(message, context)
    Plan-->>Chat: ToolCall[]
    Chat->>Store: BEGIN IMMEDIATE; recheck replay/version
    Chat->>Tools: validate and execute calls
    Tools->>Store: cart/coupon/quote operations
    Store-->>Chat: structured observations
    Chat->>Store: save response + version; COMMIT
    Chat-->>UI: reply + trace + snapshot + optional payment URL
```

Read the modules in this order:

1. `ecommerce/offline_planner.py`: converts recognized text into `ToolCall(name, arguments)` values.
   It does not execute tools or access SQL.
2. `ecommerce/shopping_tools.py`: declares eight JSON Schema input contracts, validates their
   arguments, and binds every operation to the server's session cart. Tools cannot choose another
   cart ID, issue coupons, run arbitrary SQL, or confirm a payment.
3. `ecommerce/chat.py`: coordinates the plan, executes it within a bounded offline transaction,
   records tool traces, handles rollback, and stores a durable response.
4. `ecommerce/service.py`: remains responsible for inventory, coupon redemption, money, and atomic
   order creation. `quote_checkout()` previews the same rules used at final checkout.
5. `ecommerce/static/chat.js`: persists a pending message before sending it, offers safe retries,
   and follows a successful checkout tool's same-origin payment URL.

Open shopping chat and expand **See tool steps** on a reply to inspect the actual tool name, arguments, result, and status.
These are execution records, not hidden model reasoning. An unsuccessful multi-add shows earlier
steps as `rolled_back`; their displayed intermediate results were not committed.

## State and guarantees

| Storage | Purpose |
|---|---|
| `chat_sessions` | Server-owned cart, selected coupon, active payment link, turn version |
| `chat_turns` | Unique `(session_id, request_id)`, original message/version, complete JSON response |
| `dummy_payments` | Immutable reviewed quote, cart, coupon, and owning conversation |
| `checkout_requests` | Existing final-order replay record; key is `payment:<payment_id>` |
| Browser localStorage | Last conversation ID; no API secrets |
| Browser sessionStorage | Per-tab unresolved message envelope, retained across reloads |

**Add retries:** the cart effects and saved turn response commit in the same SQLite transaction.
A timeout followed by the same request ID, message, and original expected version replays the saved
response. Changed contents return `CHAT_REQUEST_CONFLICT`. Distinct messages carrying an outdated
version return `CONVERSATION_CHANGED`, so another tab cannot silently apply a stale command. Business
errors are recorded as completed turns and advance the version; correcting a command needs a new ID.
The first successful demo payment also advances the session version; payment replays do not.
Each tab keeps its pending envelope separately, so one tab cannot overwrite another tab's retry key.

**Multi-item failure:** a savepoint rolls back every tool effect in that turn. The user-facing error
and rolled-back trace are still saved. An unexpected database failure rolls back the entire turn,
including the replay response, so retrying cannot duplicate a partially committed addition.

**Payment retries:** preparing checkout creates no order, stock reservation, or redemption. The
payment confirmation endpoint derives a stable idempotency key on the server and delegates to
`Store.checkout()`. Its replay lookup precedes current cart/coupon/quote validation, preserving an
already-paid receipt even after another order begins or catalog data changes.

**Changes before payment:** cart/coupon edits invalidate the prior unpaid link. Confirmation returns
`PAYMENT_SUPERSEDED`. An external change to reviewed prices/quantities returns `QUOTE_CHANGED`.
Stock and coupon availability are checked again within the final write transaction. One winner
gets the last unit or a shared coupon; the loser receives the existing domain error. Returning to
chat to adjust the cart/remove the coupon and typing `checkout` prepares a current review.

The `TransactionDatabase` adapter makes the existing Store methods participate in the outer
transaction without nesting `BEGIN` or committing early. It is appropriate for this short offline
flow. **Do not put an LLM/network call inside that write transaction.**

### Reproduce an uncertain chat reply

```sh
python3 -m examples.chat_retry_fault_server --port 8768
```

Open `http://127.0.0.1:8768/chat` and select **Add 2 coffee and 1 mug**. This isolated fixture
commits the cart update, then substitutes one explicit `503 DEMO_CHAT_REPLY_UNAVAILABLE` response.
The browser keeps its pending envelope and disables new commands. Reload, then select **Retry last
message safely**: the recovered cart still contains two coffees and one mug, with one saved turn.
Stop with Ctrl+C; restarting resets the temporary database and one-shot fault. This is an injected
post-commit HTTP error, not a real network outage. Normal startup never imports this fixture.

## Suggested learning progression

| Stage | Exercise | What must remain true |
|---|---|---|
| 1 — implemented | Trace add → coupon → checkout → Pay demo; reproduce a failed multi-add | Business rules live in Store; traces reflect executed tools |
| 2 — implemented, live evaluation pending | Groq produces one bounded local tool plan; an adaptive observation loop is next | Model output is untrusted; validated schemas, allowed tools, max steps/time, no network calls holding a DB writer |
| 3 — next | Expose shopper tools through an MCP server with list/call operations | Bind tool calls to authenticated session context; keep payment confirmation outside autonomous tools |
| 4 — later | Add order lookup, tracking, or support tools | Separate permissions, evaluate tool selection, and test failure/retry paths |

Planning now runs outside transactions, followed by one short transaction for the entire local plan
and response. The replay/version double-check prevents duplicate effects. For an adaptive observation
loop or external tool effects, add a durable per-tool execution ledger/resume protocol before splitting
execution across transactions; the local atomic-plan approach does not provide those guarantees.

`GET /chat/tools` exposes the current tool catalog for inspection. It is an ordinary JSON endpoint,
**not MCP transport**; no MCP SDK, handshake, or tools/call endpoint is included yet.

## Limits of this learning version

- Offline mode has fixed commands/aliases. Groq mode adds model interpretation; its accuracy requires live evaluation.
- No authentication/authorization, quotas, CSRF tokens, or production HTTP hosting. Session/payment IDs
  act as local demo capability links; anyone with an ID can use the corresponding API. Keep the server local.
- Chat and manual storefront use separate carts. Shared stock and coupons may change between preview and payment.
- No actual payment provider, shipping/tax calculation, inventory holds, refunds, link expiry, or cleanup job.
- The UI restores the latest 50 turns. Older durable replay records remain stored; storage grows without retention.
- Automated tests cover commit/retry semantics, including an injected response-record failure. They do not
  simulate power loss or every browser/network interleaving. See the validation record for observed evidence.

## Screenshots

Captured from the real browser against an isolated `n=1`, `x=10` learning database.

| Shopping chat | Dummy payment review |
|---|---|
| ![Shopping chat and its cart](screenshots/25-shopping-chat.jpg) | ![Reviewed dummy payment](screenshots/26-chat-payment-review.jpg) |

![Confirmed discounted dummy payment](screenshots/27-chat-payment-receipt.jpg)
