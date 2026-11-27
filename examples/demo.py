"""Executable API walkthrough. Run against a local server using the default n=5 config."""

import argparse
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import uuid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()

    def call(method, path, body=None, key=None):
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Idempotency-Key"] = key
        request = Request(args.base_url.rstrip("/") + path, method=method, headers=headers,
                          data=json.dumps(body or {}).encode() if method != "GET" else None)
        try:
            with urlopen(request, timeout=20) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            raise SystemExit(f"{method} {path}: HTTP {error.code}: {error.read().decode()}") from error

    def cart():
        _, created = call("POST", "/carts")
        path = f"/carts/{created['id']}"
        call("POST", path + "/items", {"product_id": "coffee", "quantity": 1})
        return path

    call("GET", "/health")
    for _ in range(5):
        path = cart()
        status, _ = call("POST", path + "/checkout", key=str(uuid.uuid4()))
        assert status == 201
    _, coupon = call("POST", "/admin/coupons")
    path, key = cart(), str(uuid.uuid4())
    status, order = call("POST", path + "/checkout", {"coupon_code": coupon["code"]}, key)
    assert status == 201 and order["discount_cents"] > 0
    status, replay = call("POST", path + "/checkout", {"coupon_code": coupon["code"]}, key)
    assert status == 200 and replay == order
    _, retrieved = call("GET", f"/orders/{order['id']}")
    assert retrieved == order
    _, report = call("GET", "/admin/report")
    print(json.dumps({"discounted_order": order, "report": report}, indent=2))
    print("Verified: milestone generation, discounted checkout, retry replay, and order retrieval.")


if __name__ == "__main__":
    main()
