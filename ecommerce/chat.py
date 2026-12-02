"""Plan outside SQLite writes, then commit each local shopping turn atomically."""

import json
import uuid

from .offline_planner import HELP, OfflinePlanner
from .groq_planner import Plan
from .service import APIError, Store, identifier, now
from .shopping_tools import ShoppingTools, TOOL_DEFINITIONS, TransactionDatabase


def dollars(cents):
    return f"${cents // 100}.{cents % 100:02d}"


class ChatService:
    def __init__(self, database, planner=None):
        self.db = database
        self.planner = planner if planner is not None else OfflinePlanner()

    @staticmethod
    def _session(connection, session_id):
        row = connection.execute("SELECT * FROM chat_sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            raise APIError(404, "CHAT_NOT_FOUND", "Chat does not exist. Start a new chat")
        return dict(row)

    def _snapshot(self, connection, session):
        cart = Store._cart_view(connection, session["cart_id"])
        order = Store._order_view(connection, cart["order_id"]) if cart["order_id"] else None
        quote, quote_error = None, None
        if cart["status"] == "open" and cart["items"]:
            try:
                quote = Store._checkout_quote(connection, cart["id"], session["coupon_code"])
            except APIError as error:
                quote_error = {"code": error.code, "message": error.message}
        return {"id": session["id"], "version": session["version"], "mode": self.planner.mode,
                "model": getattr(self.planner, "model", None),
                "cart": cart, "coupon_code": session["coupon_code"], "order": order,
                "quote": quote, "quote_error": quote_error,
                "payment_url": f'/payment?id={session["payment_id"]}' if session["payment_id"] and not order else None}

    def create_session(self):
        with self.db.transaction(write=True) as connection:
            cart = Store(TransactionDatabase(connection)).create_cart()
            session_id = str(uuid.uuid4())
            connection.execute("INSERT INTO chat_sessions (id, cart_id, created_at) VALUES (?, ?, ?)",
                               (session_id, cart["id"], now()))
            return {**self._snapshot(connection, self._session(connection, session_id)), "turns": []}

    def get_session(self, session_id):
        with self.db.transaction() as connection:
            session = self._session(connection, session_id)
            turns = connection.execute(
                "SELECT response_json FROM chat_turns WHERE session_id = ? ORDER BY expected_version DESC LIMIT 50",
                (session_id,),
            ).fetchall()
            return {**self._snapshot(connection, session),
                    "turns": [json.loads(row[0]) for row in reversed(turns)]}

    def tools(self):
        return {"mode": self.planner.mode, "model": getattr(self.planner, "model", None), "tools": TOOL_DEFINITIONS}

    @staticmethod
    def _replay(connection, session_id, request_id, message, expected_version):
        previous = connection.execute("SELECT * FROM chat_turns WHERE session_id = ? AND request_id = ?",
                                      (session_id, request_id)).fetchone()
        if previous:
            if previous["message"] != message or previous["expected_version"] != expected_version:
                raise APIError(409, "CHAT_REQUEST_CONFLICT", "Request ID was already used for another message")
            return json.loads(previous["response_json"])

    @staticmethod
    def _current_version(session, expected_version):
        if session["version"] != expected_version:
            raise APIError(409, "CONVERSATION_CHANGED", "Chat changed in another tab. Reload it before sending again")

    def _planning_context(self, connection, session):
        # Only this conversation's compact state is sent; no other carts, admin ledger or secrets.
        products = [dict(row) for row in connection.execute("SELECT * FROM products ORDER BY id")]
        history = connection.execute(
            "SELECT response_json FROM chat_turns WHERE session_id = ? ORDER BY expected_version DESC LIMIT 6",
            (session["id"],),
        ).fetchall()
        snapshot = self._snapshot(connection, session)
        return {"products": products, "cart": snapshot["cart"], "coupon_code": session["coupon_code"],
                "recent_turns": [{"user": turn["user_message"], "assistant": turn["message"]}
                                 for turn in (json.loads(row[0]) for row in reversed(history))]}

    @staticmethod
    def _reply(calls, traces):
        if not calls:
            return HELP
        name, result = calls[-1].name, traces[-1]["result"]
        if name == "list_products":
            return "Available products: " + "; ".join(
                f'{p["name"]} ({p["id"]}) — {dollars(p["unit_price_cents"])}; {p["inventory"]} in stock'
                for p in result["products"]) + ". What would you like to add?"
        if name == "prepare_checkout":
            return f'Your total is {dollars(result["quote"]["net_cents"])}. Opening demo payment. Review it and select Pay demo to place the order.'
        if name == "apply_coupon":
            return f'Coupon applied: {result["discount_percent"]}% off. You save {dollars(result["discount_cents"])}; total {dollars(result["net_cents"])}. Type checkout when ready.'
        if name == "remove_coupon":
            return "Coupon removed. Type checkout when ready."
        if result["status"] == "checked_out":
            return "This cart is already paid. Add a product to begin a new order."
        count = sum(item["quantity"] for item in result["items"])
        prefix = "Your cart" if name == "view_cart" else "Cart updated"
        return f'{prefix}: {count} item(s), subtotal {dollars(result["gross_cents"])}. You can apply a coupon or type checkout.'

    def send(self, session_id, request_id, message, expected_version):
        identifier(request_id, "request_id")
        if not isinstance(message, str) or not 1 <= len(message.strip()) <= 500:
            raise APIError(400, "INVALID_MESSAGE", "Enter a message of 1–500 characters")
        if type(expected_version) is not int or expected_version < 0:
            raise APIError(400, "INVALID_REQUEST", "expected_version must be a nonnegative integer")
        # Close the read snapshot before any network call. Committed retries never call the model.
        with self.db.transaction() as connection:
            session = self._session(connection, session_id)
            previous = self._replay(connection, session_id, request_id, message, expected_version)
            if previous is not None:
                return previous, True
            self._current_version(session, expected_version)
            context = self._planning_context(connection, session) if self.planner.mode != "offline-demo" else None
        planning_error, plan = None, None
        try:
            planned = self.planner.plan(message, context)
            plan = planned if isinstance(planned, Plan) else Plan(planned)
        except APIError as failure:
            if failure.status >= 500:
                raise  # Upstream failures have no effects or saved turn; the same envelope can retry.
            planning_error = failure

        with self.db.transaction(write=True) as connection:
            session = self._session(connection, session_id)
            # Another tab/payment or the same retry may have committed while Groq was working.
            previous = self._replay(connection, session_id, request_id, message, expected_version)
            if previous is not None:
                return previous, True
            self._current_version(session, expected_version)
            saved_session = dict(session)
            calls, traces, error = [], [], None
            connection.execute("SAVEPOINT shopping_turn")
            try:
                if planning_error is not None:
                    raise planning_error
                calls = plan.calls
                tools = ShoppingTools(connection, session)
                for call in calls:
                    trace = {"tool": call.name, "arguments": call.arguments, "status": "running"}
                    traces.append(trace)
                    trace["result"] = tools.execute(call)
                    trace["status"] = "ok"
                reply = self._reply(calls, traces) if calls else (plan.clarification or HELP)
            except APIError as failure:
                # A failed multi-item command cannot leave its earlier additions behind.
                connection.execute("ROLLBACK TO shopping_turn")
                session = saved_session
                error = {"code": failure.code, "message": failure.message, "details": failure.details}
                for trace in traces:
                    if trace["status"] == "running":
                        trace["error"] = error
                    trace["status"] = "rolled_back" if trace["status"] == "ok" else "error"
                reply = failure.message
            connection.execute("RELEASE shopping_turn")
            session["version"] += 1
            connection.execute("UPDATE chat_sessions SET cart_id = ?, coupon_code = ?, payment_id = ?, version = ? WHERE id = ?",
                               (session["cart_id"], session["coupon_code"], session["payment_id"], session["version"], session_id))
            redirect = traces[-1]["result"]["redirect_url"] if not error and calls and calls[-1].name == "prepare_checkout" else None
            result = {"request_id": request_id, "user_message": message, "message": reply,
                      "error": error, "trace": traces, "redirect_url": redirect,
                      "session": self._snapshot(connection, session)}
            # Tool effects and response commit together: retries cannot add a cart line twice.
            connection.execute("INSERT INTO chat_turns VALUES (?, ?, ?, ?, ?)",
                               (session_id, request_id, message, expected_version, json.dumps(result)))
            return result, False

    def _payment(self, connection, payment_id):
        row = connection.execute("SELECT * FROM dummy_payments WHERE id = ?", (payment_id,)).fetchone()
        if row is None:
            raise APIError(404, "PAYMENT_NOT_FOUND", "Demo payment does not exist")
        payment = dict(row)
        previous = connection.execute("SELECT order_id FROM checkout_requests WHERE idempotency_key = ?",
                                      (f"payment:{payment_id}",)).fetchone()
        order = Store._order_view(connection, previous["order_id"]) if previous else None
        session = self._session(connection, payment["session_id"])
        active = session["payment_id"] == payment_id
        return {**payment, "quote": json.loads(payment["quote_json"]), "order": order,
                "status": "paid" if order else "ready" if active else "superseded"}

    def get_payment(self, payment_id):
        with self.db.transaction() as connection:
            payment = self._payment(connection, payment_id)
            return {key: payment[key] for key in ("id", "session_id", "quote", "order", "status")}

    def pay(self, payment_id):
        with self.db.transaction(write=True) as connection:
            payment = self._payment(connection, payment_id)
            if payment["status"] == "superseded":
                raise APIError(409, "PAYMENT_SUPERSEDED", "Your cart changed. Return to chat and check out again")
            store = Store(TransactionDatabase(connection))
            # The stable key is derived on the server, never generated anew on each button press.
            order, replay = store.checkout(payment["cart_id"], f"payment:{payment_id}", payment["coupon_code"],
                                           expected_quote=payment["quote"])
            if not replay:
                # A payment is also a session change; reject chat commands based on a pre-payment tab.
                connection.execute("UPDATE chat_sessions SET version = version + 1 WHERE id = ?",
                                   (payment["session_id"],))
            return order, replay
