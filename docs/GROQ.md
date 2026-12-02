# Groq shopping planner

[README](../README.md) · [Run instructions](RUNNING.md) · [Chat API](CHAT_API.md) · [Learning guide](AGENTIC_AI.md)

## Implemented scope

The Daily Supply can use **Groq** with **`openai/gpt-oss-20b`** to translate natural-language shopping
requests into the existing eight shopper tools. Groq is the hosting provider; GPT-OSS is an
OpenAI open-weight model. This integration does not use Grok/xAI or the OpenAI-hosted GPT API.
The application name and product/business rules are unchanged.

The default remains the local offline planner. In Groq mode, exact commands understood by the
existing parser run locally, including catalog buttons and coupon forms. Other language is sent
to Groq. This routing saves quota and preserves deterministic controls; it is not a fallback after
an API error. A Groq failure is reported explicitly and retains the pending request for safe retry.

This stage makes **one planning request**, with at most eight ordered tool calls. The application
executes that complete plan atomically and produces its final result from actual tool outcomes.
There is no iterative model/tool-observation loop, model-generated success summary, autonomous
payment, external side-effecting tool, or MCP transport in this stage.

## Configure and run

1. Create a free Groq account and a key at [Groq Console](https://console.groq.com/keys).
2. Keep the account on its Free plan for free-tier use. A paid Developer plan has usage charges.
   Request/token limits and model availability vary; check your account's current limits.
3. Set the key in the **server terminal**, then start the application from the repository root:

```sh
export GROQ_API_KEY="REPLACE_WITH_YOUR_GROQ_KEY"
python3 -m ecommerce --chat-engine groq --db data/groq-learning.sqlite3 --port 8001 --milestone 1 --discount-percent 10
```

The example value must be replaced with your real key locally. Do not paste the key into chat,
commit it, or put it into frontend JavaScript. `.env` files are ignored by Git, but the application
does not automatically load them; it reads the server environment.

Open `http://127.0.0.1:8001/chat`. The mode note shows Groq and the configured model. It describes
configuration, not a successful provider health check. Try:

```text
Could you put two bags of coffee and a mug in my basket?
Could you make that three coffees instead?
Please use my coupon ACTUAL-CODE and get checkout ready.
```

Use a real available coupon generated after an eligible order; the placeholder is not valid.
Review the dummy payment page and select **Pay demo** to create the order. No actual charge occurs.

| Setting | Default | Purpose |
|---|---|---|
| `--chat-engine` | `offline` | Choose `offline` or `groq` |
| `GROQ_API_KEY` | Required only in Groq mode | Server-side Groq credential; never returned by the API |
| `--groq-model` / `GROQ_MODEL` | `openai/gpt-oss-20b` | Groq model ID; choose a tool-capable model available to your account |
| `--llm-timeout` | 15 seconds | Provider request timeout, accepted range 1–30 seconds |

Explicit `--groq-model` overrides the environment. The GPT-OSS defaults request low reasoning effort
and hidden reasoning output, with a 2048-token completion cap. No automatic model-call retry is
performed. Running `python3 -m ecommerce` without flags still starts the offline application without
a key, model bill, package installation, or model download.

## Follow one request

```mermaid
sequenceDiagram
    participant UI as Browser
    participant Chat as ChatService
    participant Plan as GroqPlanner
    participant Groq as Groq API
    participant DB as SQLite / Store
    UI->>Chat: request_id + message + expected_version
    Chat->>DB: Read saved response and current version/context
    DB-->>Chat: Snapshot (read transaction closes)
    Chat->>Plan: plan(message, context)
    alt Exact supported command
        Plan-->>Chat: Local deterministic plan
    else Natural language
        Plan->>Groq: Catalog/cart/recent turns + tool schemas
        Groq-->>Plan: Tool calls or clarification
        Plan-->>Chat: Bounded validated plan
    end
    Chat->>DB: BEGIN IMMEDIATE; recheck replay/version
    Chat->>DB: Execute local tools + save full response + COMMIT
    Chat-->>UI: Actual outcomes, traces, snapshot, optional payment URL
```

`GroqPlanner` never opens a database connection, executes a tool, or pays. The request uses the fixed
HTTPS endpoint `https://api.groq.com/openai/v1/chat/completions`, normal certificate validation,
a bounded response, no redirects, and no exposed provider error body. It uses Python's standard
library; no SDK installation is needed.

The provider receives the current catalog, this conversation's cart and selected coupon, the latest
six user/assistant exchanges, and the new message. It does not receive the API key as message data,
an administrator coupon ledger, or other conversations. Messages and supplied coupons leave your
machine when a natural-language request goes to Groq. Exact local commands do not make that call.

## Validation, transactions and replay

- Tool names and fields must match the allowlist; duplicate JSON fields, truncated replies,
  invented coupon codes, more than eight calls, or checkout before another operation are rejected.
- `ShoppingTools` independently validates values and supplies the cart from server-owned context.
  A model cannot select another cart, set prices, issue a coupon, run SQL, or confirm payment.
- The complete local tool plan and its saved turn response use one short SQLite write transaction.
  A failed compound request rolls back every earlier effect; its explanatory business-error turn is saved.
- Replay is checked before model planning and again after acquiring the writer. Concurrent identical
  requests can spend provider quota more than once before one commits, but cart effects commit once.
- Another tab or payment can advance the version during planning. The stale plan is rejected with
  `CONVERSATION_CHANGED`; it cannot silently apply against the newer state.
- A committed retry returns its original saved response without another model call, including after
  restart. A failed/uncommitted planning attempt may be planned again: no tool effects happened yet.
- Provider failures save no turn and advance no version. The browser retains its original pending
  envelope; retry it after fixing the issue or waiting for quota.

The existing `chat_turns` record is sufficient for this bounded plan because every executed tool
only changes the same local SQLite database. A future adaptive network/tool loop or external tool
requires durable per-tool execution/resume records and idempotency at each external boundary.

## Errors and troubleshooting

| Code / situation | Behavior and correction |
|---|---|
| Missing key at startup | Groq startup fails before creating the database; set `GROQ_API_KEY` or choose offline mode |
| `503 LLM_AUTH_FAILED` | Check the server key and model permissions, restart, then retry the same pending message |
| `503 LLM_RATE_LIMITED` | Wait for account quota to recover and retry; no automatic paid-plan upgrade occurs |
| `503/502 LLM_UNAVAILABLE` | Check connectivity/model access/provider availability, then retry |
| `504 LLM_TIMEOUT` | The bounded provider call timed out; retry safely |
| `502 LLM_INVALID_RESPONSE` | An incomplete, malformed, oversized or disallowed plan was rejected before effects; retry |
| Invalid quantity, unavailable stock or coupon | Normal domain validation rolls back the plan; correct it in a new message |
| `CONVERSATION_CHANGED` | Refresh current state and explicitly resend your intended request |
| TLS certificate problem | Fix the Python installation's trusted CA certificates or configure a trusted `SSL_CERT_FILE`; certificate verification must remain enabled |

A free-form clarification is prefixed **No changes made.** No tool effects are inferred from model
text. Language understanding is probabilistic; a structurally valid plan can still misunderstand
intent. Inspect the resulting bag and reviewed quote. Explicit payment confirmation remains required.

## Evidence and limits

The latest keyless regression run passed **54 Python tests and 5 JavaScript tests**. The 13 new
Groq tests exercise the actual planner/parser/orchestrator using stubbed provider responses and
transport failures. They cover compound add/coupon/review/payment, replay across restart, concurrent
plans, stale versions, writer availability during planning, rollback, strict parsing, failure/retry,
HTTP mode/errors, and missing-key startup. They are not live model accuracy evaluations.

No Groq API key was configured during implementation, so **a live Groq completion has not been
verified**. Browser UI verification uses a controlled provider stub and is documented in the
[validation record](VALIDATION.md). Real account access, rate limits, latency, semantic accuracy,
and end-to-end network/TLS behavior remain to be checked with your configured key.

## Provider references

Verified on 2 December 2026:

- [Groq supported models](https://console.groq.com/docs/models)
- [GPT-OSS 20B](https://console.groq.com/docs/model/openai/gpt-oss-20b)
- [Free-plan rate limits](https://console.groq.com/docs/rate-limits)
- [Billing and Free/Developer tiers](https://console.groq.com/docs/billing-faqs)
- [Tool calling](https://console.groq.com/docs/tool-use/overview)
- [Chat API reference](https://console.groq.com/docs/api-reference)
