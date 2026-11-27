# Business rules and selected semantics

[Back to README](../README.md) · [API reference](API.md) · [Design decisions](../DECISIONS.md)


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
- There are no taxes, shipping, refunds, or real payment calls. See [DECISIONS.md](../DECISIONS.md)
  for the invariants, alternatives, concurrency strategy, AI usage, and deferred work.
