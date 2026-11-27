import test from "node:test";
import assert from "node:assert/strict";
import {prepareCheckout, isPendingCheckout, shouldRetainCheckout} from "../ecommerce/static/checkout-state.mjs";

test("a new checkout records one normalized intent", () => {
  assert.deepEqual(prepareCheckout("cart-1", " SAVE-ABC ", null, () => "key-1"),
    {cartId: "cart-1", couponCode: "SAVE-ABC", key: "key-1"});
  assert.equal(prepareCheckout("cart-1", "  ", null, () => "key-2").couponCode, null);
});

test("repeated checkout and reload preserve original coupon and key", () => {
  const original = prepareCheckout("cart-1", "SAVE-ORIGINAL", null, () => "key-original");
  const fromStorage = JSON.parse(JSON.stringify(original));
  for (let attempt = 0; attempt < 5; attempt++) {
    assert.deepEqual(prepareCheckout("cart-1", "SAVE-CHANGED", fromStorage, () => { throw new Error("Must not create a new key"); }), original);
  }
});

test("an unresolved checkout cannot be transferred to a different cart", () => {
  const original = prepareCheckout("cart-1", "", null, () => "key");
  assert.throws(() => prepareCheckout("cart-2", "", original), /unresolved checkout/);
});

test("ambiguous outcomes preserve intent; definitive domain failures allow correction", () => {
  for (const status of [undefined, 0, 408, 500, 503]) assert.equal(shouldRetainCheckout(status), true);
  for (const [status, code] of [[400, "INVALID_REQUEST"], [404, "COUPON_NOT_FOUND"],
    [409, "INSUFFICIENT_STOCK"], [409, "COUPON_ALREADY_REDEEMED"], [409, "EMPTY_CART"]]) {
    assert.equal(shouldRetainCheckout(status, code), false);
  }
  assert.equal(shouldRetainCheckout(409, "IDEMPOTENCY_CONFLICT"), true);
});

test("malformed persisted checkout records are rejected", () => {
  for (const value of [null, {}, [], {cartId: "x", key: 3, couponCode: null},
    {cartId: "x", key: "", couponCode: null}, {cartId: "x", key: "key", couponCode: 5}]) {
    assert.equal(isPendingCheckout(value), false);
  }
  assert.equal(isPendingCheckout({cartId: "x", key: "key", couponCode: null}), true);
});
