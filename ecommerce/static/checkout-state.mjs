// Keep checkout intent stable after a lost response, including across page reloads.
export function prepareCheckout(cartId, couponCode, pending = null, makeKey = () => crypto.randomUUID()) {
  if (pending) {
    if (pending.cartId !== cartId) throw new Error("Another cart has an unresolved checkout. Reload to recover it.");
    return pending;
  }
  return {cartId, couponCode: couponCode.trim() || null, key: makeKey()};
}

export function isPendingCheckout(value) {
  return !!value && typeof value.cartId === "string" && typeof value.key === "string" &&
    value.cartId.length > 0 && value.key.length > 0 &&
    (value.couponCode === null || typeof value.couponCode === "string");
}

export function shouldRetainCheckout(status, code) {
  // A transport failure, timeout, or server failure does not prove that checkout failed.
  return !status || status === 408 || status >= 500 || code === "IDEMPOTENCY_CONFLICT";
}
