"""Provider-contract and transaction-boundary tests; no key or live Groq calls."""

from http.client import HTTPConnection
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from ecommerce.chat import ChatService
from ecommerce.db import Database
from ecommerce.groq_planner import DEFAULT_MODEL, GroqPlanner, MAX_RESPONSE_BYTES
from ecommerce.http import StoreServer
from ecommerce.service import APIError, Store
from tests.test_store import compete


def completion(*calls, content=None, finish=None):
    return {"choices": [{"finish_reason": finish or ("tool_calls" if calls else "stop"), "message": {
        "content": content,
        "tool_calls": [{"id": f"call-{i}", "type": "function", "function": {
            "name": name, "arguments": json.dumps(arguments),
        }} for i, (name, arguments) in enumerate(calls)],
    }}]}


class GroqTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.directory.name) / "groq.sqlite3", 1, 10)
        self.store = Store(self.database)
        self.planner = GroqPlanner("test-key-never-real")
        self.chat = ChatService(self.database, planner=self.planner)
        self.session = self.chat.create_session()

    def tearDown(self):
        self.directory.cleanup()

    def send(self, message, request="turn", version=0):
        return self.chat.send(self.session["id"], request, message, version)

    def assert_api_error(self, code, operation):
        with self.assertRaises(APIError) as caught:
            operation()
        self.assertEqual(caught.exception.code, code)
        return caught.exception

    def test_natural_language_plan_add_coupon_review_and_payment(self):
        cart = self.store.create_cart()
        self.store.set_item(cart["id"], "tea", 1, add=True)
        self.store.checkout(cart["id"], "coupon-fixture")
        code = self.store.generate_coupon()["code"]
        phrase = f"Could you put two bags of coffee and a mug in my basket, use {code}, then get checkout ready?"
        response = completion(("add_to_cart", {"product_id": "coffee", "quantity": 2}),
                              ("add_to_cart", {"product_id": "mug", "quantity": 1}),
                              ("apply_coupon", {"coupon_code": code}), ("prepare_checkout", {}))
        with patch.object(self.planner, "_complete", return_value=response) as provider:
            turn, replay = self.send(phrase)
        self.assertFalse(replay)
        self.assertIsNone(turn["error"])
        self.assertEqual((turn["session"]["mode"], turn["session"]["model"]), ("groq", DEFAULT_MODEL))
        self.assertEqual(turn["session"]["quote"]["net_cents"], 3688)
        self.assertEqual(self.store.report()["successful_orders"], 1)
        payload = provider.call_args.args[0]
        self.assertEqual(len(payload["tools"]), 8)
        context = json.loads(payload["messages"][1]["content"].split(": ", 1)[1])
        self.assertEqual(len(context["products"]), 5)
        self.assertNotIn("test-key-never-real", json.dumps(payload))
        self.assertNotIn("admin", json.dumps(payload["tools"]))
        payment_id = turn["trace"][-1]["result"]["payment_id"]
        order, replay = self.chat.pay(payment_id)
        self.assertEqual(order["net_cents"], 3688)
        self.assertFalse(replay)
        self.assertEqual(self.chat.pay(payment_id), (order, True))

    def test_exact_commands_stay_local_and_do_not_spend_quota(self):
        with patch.object(self.planner, "_complete", side_effect=AssertionError("Provider must not be called")):
            result, _ = self.send("add 2 coffee and 1 mug")
            self.assertEqual(result["session"]["cart"]["gross_cents"], 4098)
            self.send("checkout", "review", 1)

    def test_model_clarification_has_no_effects(self):
        with patch.object(self.planner, "_complete", return_value=completion(content="Which product did you mean?")):
            result, _ = self.send("Could you add that one?")
        self.assertTrue(result["message"].startswith("No changes made."))
        self.assertEqual(result["trace"], [])
        self.assertEqual(result["session"]["cart"]["items"], [])

    def test_untrusted_model_plans_are_rejected_without_effects(self):
        invalid = [
            completion(("pay", {})),
            completion(("generate_coupon", {})),
            completion(("add_to_cart", {"product_id": "coffee", "quantity": 1, "cart_id": "other"})),
            completion(("apply_coupon", {"coupon_code": "MODEL-INVENTED"})),
            completion(("prepare_checkout", {}), ("add_to_cart", {"product_id": "coffee", "quantity": 1})),
            completion(*[("view_cart", {})] * 9),
            completion(("add_to_cart", {"product_id": "coffee", "quantity": 1}), finish="length"),
            {"choices": []},
        ]
        duplicate = completion(("view_cart", {}))
        duplicate["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = '{"x":1,"x":2}'
        invalid.append(duplicate)
        for response in invalid:
            with self.subTest(response=response), patch.object(self.planner, "_complete", return_value=response):
                self.assert_api_error("LLM_INVALID_RESPONSE", lambda: self.send("Please help me shop"))
                current = self.chat.get_session(self.session["id"])
                self.assertEqual((current["version"], current["cart"]["items"], current["turns"]), (0, [], []))

    def test_domain_validation_and_rollback_still_apply_to_model_calls(self):
        response = completion(("add_to_cart", {"product_id": "mug", "quantity": 1}),
                              ("add_to_cart", {"product_id": "kettle", "quantity": 3}))
        with patch.object(self.planner, "_complete", return_value=response):
            result, _ = self.send("A mug and three kettles, please")
        self.assertEqual(result["error"]["code"], "INSUFFICIENT_STOCK")
        self.assertEqual([t["status"] for t in result["trace"]], ["rolled_back", "error"])
        self.assertEqual(result["session"]["cart"]["items"], [])
        bad_quantity = completion(("add_to_cart", {"product_id": "tea", "quantity": True}))
        with patch.object(self.planner, "_complete", return_value=bad_quantity):
            result, _ = self.send("Could I have some tea?", "quantity", 1)
        self.assertEqual(result["error"]["code"], "INVALID_QUANTITY")

    def test_network_planning_holds_no_writer_and_rejects_changed_state(self):
        entered, release = threading.Event(), threading.Event()
        outcome = []
        def provider(_):
            entered.set()
            if not release.wait(5):
                raise AssertionError("Test did not release planner")
            return completion(("add_to_cart", {"product_id": "mug", "quantity": 1}))
        def slow_send():
            try: outcome.append(self.send("Could I get a mug?"))
            except APIError as error: outcome.append(error)
        with patch.object(self.planner, "_complete", side_effect=provider):
            worker = threading.Thread(target=slow_send)
            worker.start()
            try:
                self.assertTrue(entered.wait(3))
                # This independent writer would fail if a model call kept BEGIN IMMEDIATE open.
                connection = self.database.connect()
                try:
                    connection.execute("PRAGMA busy_timeout=100")
                    connection.execute("BEGIN IMMEDIATE")
                    connection.rollback()
                finally:
                    connection.close()
                self.send("add 1 tea", "other-tab", 0)
            finally:
                release.set()
                worker.join(timeout=5)
        self.assertFalse(worker.is_alive())
        self.assertEqual(outcome[0].code, "CONVERSATION_CHANGED")
        self.assertEqual([i["product_id"] for i in self.chat.get_session(self.session["id"])["cart"]["items"]], ["tea"])

    def test_concurrent_model_plans_commit_once_and_replay_without_provider(self):
        barrier = threading.Barrier(4)
        def provider(_):
            barrier.wait(timeout=5)
            return completion(("add_to_cart", {"product_id": "coffee", "quantity": 2}))
        with patch.object(self.planner, "_complete", side_effect=provider) as mocked:
            results = compete([lambda: self.send("Two bags of coffee, please")] * 4)
            self.assertEqual(mocked.call_count, 4)  # Quota can be spent twice; cart effects cannot.
        self.assertEqual(sum(not replay for _, replay in results), 1)
        self.assertEqual(self.chat.get_session(self.session["id"])["cart"]["items"][0]["quantity"], 2)
        restarted = ChatService(Database(self.database.path, 1, 10), planner=GroqPlanner("another-fake-key"))
        with patch.object(restarted.planner, "_complete", side_effect=AssertionError("Replay must skip provider")):
            recovered, replay = restarted.send(self.session["id"], "turn", "Two bags of coffee, please", 0)
        self.assertTrue(replay)
        self.assertEqual(recovered, results[0][0])

    def test_provider_failure_has_no_turn_and_same_envelope_can_retry(self):
        with patch.object(self.planner, "_complete", side_effect=APIError(503, "LLM_RATE_LIMITED", "Wait")):
            self.assert_api_error("LLM_RATE_LIMITED", lambda: self.send("A coffee, please"))
        self.assertEqual(self.chat.get_session(self.session["id"])["turns"], [])
        with patch.object(self.planner, "_complete", return_value=completion(("add_to_cart", {"product_id": "coffee", "quantity": 1}))):
            result, replay = self.send("A coffee, please")
        self.assertFalse(replay)
        self.assertEqual(result["session"]["cart"]["gross_cents"], 1299)

    def test_provider_transport_errors_hide_secrets_and_raw_responses(self):
        cases = [(HTTPError("https://api.groq.com/", status, "secret raw error", {}, io.BytesIO(b"private")), code)
                 for status, code in [(401, "LLM_AUTH_FAILED"), (403, "LLM_AUTH_FAILED"), (429, "LLM_RATE_LIMITED"), (500, "LLM_UNAVAILABLE"), (302, "LLM_UNAVAILABLE")]]
        cases += [(TimeoutError("secret"), "LLM_TIMEOUT"), (URLError("secret"), "LLM_UNAVAILABLE")]
        for failure, code in cases:
            with self.subTest(code=code), patch("ecommerce.groq_planner.urllib.request.build_opener") as opener:
                opener.return_value.open.side_effect = failure
                error = self.assert_api_error(code, lambda: self.planner._complete({}))
                self.assertNotIn("secret", error.message)
                request = opener.return_value.open.call_args.args[0]
                self.assertEqual(request.full_url, "https://api.groq.com/openai/v1/chat/completions")
                self.assertEqual(opener.return_value.open.call_count, 1)

    def test_malformed_and_oversized_provider_json_is_rejected(self):
        for raw in (b'not json', b'{"choices": [], "choices": []}', b'{"x":NaN}', b'x' * (MAX_RESPONSE_BYTES + 1)):
            with self.subTest(raw_length=len(raw)), patch("ecommerce.groq_planner.urllib.request.build_opener") as opener:
                opener.return_value.open.return_value.__enter__.return_value.read.return_value = raw
                self.assert_api_error("LLM_INVALID_RESPONSE", lambda: self.planner._complete({}))

    def test_context_tracks_current_cart_and_recent_conversation(self):
        self.send("add tea")
        with patch.object(self.planner, "_complete", return_value=completion(content="How many more would you like?")) as provider:
            self.send("Could I have some more?", "next", 1)
        payload = provider.call_args.args[0]
        context = json.loads(payload["messages"][1]["content"].split(": ", 1)[1])
        self.assertEqual(context["cart"]["items"][0]["product_id"], "tea")
        self.assertEqual(context["recent_turns"][0]["user"], "add tea")

    def test_missing_key_fails_before_creating_a_database(self):
        path = Path(self.directory.name) / "not-created.sqlite3"
        environment = {k: v for k, v in os.environ.items() if k != "GROQ_API_KEY"}
        result = subprocess.run([sys.executable, '-m', 'ecommerce', '--chat-engine', 'groq', '--db', str(path)],
                                env=environment, capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 2)
        self.assertIn("GROQ_API_KEY", result.stderr)
        self.assertFalse(path.exists())
        for kwargs in ({"api_key": ""}, {"api_key": "key\nunsafe"}, {"api_key": "key", "timeout": float('nan')},
                       {"api_key": "key", "timeout": 31}, {"api_key": "key", "model": "invalid model"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                GroqPlanner(**kwargs)

    def test_http_provider_failure_retry_mode_and_replay(self):
        with StoreServer(("127.0.0.1", 0), self.store, planner=self.planner) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            def request(path, body=None):
                connection = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                try:
                    connection.request("GET" if body is None else "POST", path,
                                       None if body is None else json.dumps(body), {"Content-Type": "application/json"})
                    response = connection.getresponse()
                    return response.status, json.loads(response.read()), dict(response.getheaders())
                finally:
                    connection.close()
            try:
                status, tools, _ = request("/chat/tools")
                self.assertEqual((status, tools["mode"], tools["model"]), (200, "groq", DEFAULT_MODEL))
                path = f'/chat/sessions/{self.session["id"]}/messages'
                body = {"request_id": "http-groq", "message": "Could I have a coffee?", "expected_version": 0}
                with patch.object(self.planner, "_complete", side_effect=APIError(503, "LLM_RATE_LIMITED", "Wait")):
                    status, failure, _ = request(path, body)
                self.assertEqual((status, failure["error"]["code"]), (503, "LLM_RATE_LIMITED"))
                with patch.object(self.planner, "_complete", return_value=completion(("add_to_cart", {"product_id": "coffee", "quantity": 1}))) as provider:
                    status, turn, _ = request(path, body)
                    replay_status, replay, headers = request(path, body)
                self.assertEqual((status, replay_status, provider.call_count), (200, 200, 1))
                self.assertEqual(turn, replay)
                self.assertEqual(headers["Idempotency-Replayed"], "true")
                self.assertEqual(turn["session"]["cart"]["gross_cents"], 1299)
            finally:
                server.shutdown()
                worker.join(timeout=5)


if __name__ == '__main__':
    unittest.main()
