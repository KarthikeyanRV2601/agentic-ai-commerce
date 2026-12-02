# Submission and handoff

[Back to README](../README.md) · [Design decisions](../DECISIONS.md) · [Validation record](VALIDATION.md) · [Time spent](TIME_SPENT.md)

This document records the original assignment handoff. The later offline shopping chat is a learning
extension; its current behavior, API, and limitations are documented in [AGENTIC_AI.md](AGENTIC_AI.md)
and [CHAT_API.md](CHAT_API.md). Historical publication notes below do not establish publication of
subsequent working-tree changes.

## Repository

Repository project: **Agentic AI Commerce**. Application name: **The Daily Supply**.

Submission destination: [KarthikeyanRV2601/agentic-ai-commerce](https://github.com/KarthikeyanRV2601/agentic-ai-commerce).
The deliverable is this Git repository and its committed files. The assignment does not specify an
email recipient, portal, repository name, or a requirement to deploy a public running website.

The reviewer must be able to access the repository. If it is private, grant the reviewers access
before sharing its link. No private service, API key, or database credentials are required to run the app.

## Included deliverables

| Deliverable | Location |
|---|---|
| Application source and local frontend assets | `ecommerce/` |
| Schema and repeatable seed data | `ecommerce/schema.sql`, `ecommerce/db.py` |
| Repeatable setup/configuration/run instructions | [RUNNING.md](RUNNING.md) |
| API endpoints, requests/responses, statuses, errors, and curl examples | [API.md](API.md) |
| Business semantics and ambiguities resolved | [BUSINESS_RULES.md](BUSINESS_RULES.md) |
| Automated business/concurrency/HTTP/client-state tests | `tests/` |
| Observed test, UI, coupon-error, and restart results | [VALIDATION.md](VALIDATION.md) |
| Current 84-image feature/error gallery and reproduction | [FEATURE_GALLERY.md](FEATURE_GALLERY.md), `screenshots/current/` |
| Four laptop/mobile device presentations and reproducible sources | [mockups/README.md](mockups/README.md) |
| Historical storefront screenshot walkthrough | [UI_WALKTHROUGH.md](UI_WALKTHROUGH.md) |
| Offline chat and dummy payment extension | [AGENTIC_AI.md](AGENTIC_AI.md), [CHAT_API.md](CHAT_API.md) |
| Design alternatives, trade-offs, invariants, AI account, and future work | [DECISIONS.md](../DECISIONS.md) |
| Requirement-to-evidence mapping | [REQUIREMENTS.md](../REQUIREMENTS.md) |
| Approximate effort and estimate limitations | [TIME_SPENT.md](TIME_SPENT.md) |
| Executable end-to-end API walkthrough | `examples/demo.py` |
| Image-generation provenance and prompt | [ASSETS.md](../ecommerce/static/ASSETS.md) |

## Meaningful development increments

The existing development history is retained as real increments. Documentation updates add their own
commits; no feature work was artificially split or backdated to create a misleading history.

| Increment / commit subject | Purpose |
|---|---|
| Implement transactional SQLite store and JSON HTTP API | Domain model, constraints, checkout transaction, HTTP/CLI |
| Test checkout retries, competing inventory and coupons, and rollback | Focused concurrency/failure evidence |
| Document API, design tradeoffs, coverage, and executable walkthrough | Initial evaluation documentation |
| Add storefront, cart checkout, and administrator interface | Optional frontend and client retry-state tests |
| Replace warehouse hero with coffee and tea lifestyle imagery | User-directed relevance improvement |
| docs: split API reference, run guide, and business rules from README | Separate evaluator/client guides |
| docs: record validation evidence, design inputs, time, and submission handoff | Final reasoning and validation record |
| docs: confirm successful GitHub publication | Replace the earlier connection-blocked status with verified delivery |
| docs: add UI screenshots and feature/error walkthrough | Real browser captures, README gallery, and a repeatable local recovery demonstration |

At the owner's request, unpublished commits use the supplied personal email. Re-authoring changes
commit IDs; file contents, commit messages, ordering, and original dates are preserved. This is an
identity correction to unpublished history, not a claim of additional development sessions.

## Current learning extension handoff

The later extension adds a five-product photo storefront, a shared bag/chat cart, eight validated
offline shopper tools, persistent replayable conversation turns, version conflict detection, reviewed
dummy payment links, and retry-safe confirmation. The README now embeds all 84 current feature/error
captures and four screenshot-based device presentations. Reproduction guides label controlled failure
conditions separately from ordinary user flows. Validation at that stage: **41 Python tests and 5 JavaScript
tests passed**; the latter cover the original storefront's checkout-state logic, not an automated DOM suite.

The subsequent [Groq integration](GROQ.md) adds opt-in LLM planning; current regression validation
is **54 Python tests and 5 JavaScript tests passed** with stubbed provider responses. No live Groq
completion, MCP, or real payment integration is claimed.
The original 70-minute estimate below excludes all later learning/redesign/gallery/mockup work.
See [VALIDATION.md](VALIDATION.md) and [TIME_SPENT.md](TIME_SPENT.md) for exact scope. This extension
is published in coherent feature and documentation increments; the final handoff gives their commit
IDs and reports remote-main verification after pushing.

## Original assignment submission summary (historical)

The Daily Supply is a Python/SQLite ecommerce application with a small browser frontend. Checkout
atomically records the order, stock deductions, coupon redemption, cart closure, and durable replay
record. Focused tests cover competing checkouts, inventory contention, coupon races, partial-write
rollback, historical prices, rounding, and reporting consistency.

Validation completed with AI assistance: **23 Python tests and 5 JavaScript tests passed**, the API
demo and documented curl requests ran successfully, and browser flows covered cart management,
normal/discounted checkout, invalid/redeemed coupons, milestone eligibility, stock rejection, and
administrator reporting. Approximate active effort is **about 1 hour 10 minutes**, excluding unreported personal
review time. See the validation/time documents for evidence and limitations.

## Publication status

Published successfully to `main` on **27 November 2026**. The remote branch hash returned by
`git ls-remote origin refs/heads/main` matched local `git rev-parse HEAD`. The earlier network
connectivity blocker was resolved, and the prepared implementation/documentation history was pushed
without force. Commits use the requested personal author and committer email.

The final handoff reports the delivery commit. Use the commands below to verify the current remote
branch whenever reviewing a later revision.

## Intentional limitations and incomplete work

- Payment is simulated checkout success. There are no real charges, taxes, shipping, or refunds.
- Administrative operations are identified but have no authentication/authorization.
- SQLite and the bundled HTTP adapter target single-host local evaluation; multi-host production
  deployment would use a production server and database/locking strategy described in DECISIONS.md.
- Product administration, quote acknowledgement in the earlier manual store, coupon expiry/ownership, pagination, versioned schema upgrades,
  rate limiting, observability, and process-kill/load testing are intentionally deferred.

## Publishing / verifying delivery

Run from the repository root on a network that can reach GitHub, with write access to the repository:

```sh
git remote -v
git fetch origin
git log --oneline --reverse HEAD
git push --set-upstream origin HEAD:main
git ls-remote origin refs/heads/main
```

Compare the remote main hash with `git rev-parse HEAD`, then open the repository and verify that the
README, code, tests, and linked documents are visible. If remote history already exists, integrate it
before pushing; do not force-push over reviewers' or collaborators' work. Git author email does not
by itself grant GitHub push access; GitHub authentication is a separate prerequisite.

The final handoff should state whether the remote hash was verified. Share the repository URL through
the channel where the assignment was received, along with the approximate time and incomplete-work
disclosure above. No private AI transcripts are included.
