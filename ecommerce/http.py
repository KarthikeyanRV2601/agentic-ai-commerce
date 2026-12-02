"""Small JSON HTTP adapter; domain rules live in service.py."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
from pathlib import Path
import re
import sqlite3
from urllib.parse import unquote, urlsplit

from .service import APIError
from .chat import ChatService


LOG = logging.getLogger(__name__)
MAX_BODY_BYTES = 65536
STATIC_ROOT = Path(__file__).with_name("static")
STATIC_ROUTES = {
    "/": ("chat.html", "text/html; charset=utf-8"),
    "/chat": ("chat.html", "text/html; charset=utf-8"),
    "/payment": ("chat.html", "text/html; charset=utf-8"),
    "/store": ("index.html", "text/html; charset=utf-8"),
    "/assets/chat.js": ("chat.js", "text/javascript; charset=utf-8"),
    "/assets/chat.css": ("chat.css", "text/css; charset=utf-8"),
    "/assets/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/assets/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/assets/checkout-state.mjs": ("checkout-state.mjs", "text/javascript; charset=utf-8"),
    "/assets/warehouse.svg": ("warehouse.svg", "image/svg+xml"),
    "/assets/daily-ritual.jpg": ("daily-ritual.jpg", "image/jpeg"),
    **{f"/assets/products/{product}.jpg": (f"products/{product}.jpg", "image/jpeg")
       for product in ("coffee", "tea", "mug", "filter", "kettle")},
}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"Nonstandard JSON constant: {value}")


class StoreServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, store, planner=None):
        self.store = store
        self.chat = ChatService(store.db, planner=planner)
        super().__init__(address, Handler)

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(10)
        return connection, address


class Handler(BaseHTTPRequestHandler):
    server_version = "Ecommerce/1.0"

    def log_message(self, message, *args):
        LOG.info("%s %s", self.client_address[0], message % args)

    def _body(self, required=(), optional=()):
        if self.headers.get("Transfer-Encoding") is not None:
            raise APIError(400, "INVALID_REQUEST", "Transfer-Encoding is not supported; send Content-Length")
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) > 1:
            raise APIError(400, "INVALID_REQUEST", "Multiple Content-Length headers are not supported")
        try:
            length = int(lengths[0]) if lengths else 0
        except ValueError:
            raise APIError(400, "INVALID_REQUEST", "Invalid Content-Length") from None
        if length < 0:
            raise APIError(400, "INVALID_REQUEST", "Content-Length cannot be negative")
        if length > MAX_BODY_BYTES:
            raise APIError(413, "REQUEST_TOO_LARGE", "JSON body limit is 65536 bytes")
        data = {}
        if length:
            if self.headers.get_content_type() != "application/json":
                raise APIError(415, "UNSUPPORTED_MEDIA_TYPE", "Use Content-Type: application/json")
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise APIError(400, "INVALID_JSON", "Request body is incomplete")
            try:
                data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                                  parse_constant=reject_constant)
            except (ValueError, RecursionError):
                raise APIError(400, "INVALID_JSON", "Body must contain valid UTF-8 JSON without duplicate fields") from None
        if not isinstance(data, dict):
            raise APIError(400, "INVALID_REQUEST", "JSON body must be an object")
        if set(required) - data.keys() or data.keys() - set(required) - set(optional):
            raise APIError(400, "INVALID_REQUEST", "Missing or unknown request fields",
                           {"required": list(required), "optional": list(optional)})
        return data

    def _dispatch(self):
        path = urlsplit(self.path).path
        method = self.command
        store = self.server.store
        if path in STATIC_ROUTES:
            if method not in {"GET", "HEAD"}:
                raise APIError(405, "METHOD_NOT_ALLOWED", "Static files support GET and HEAD",
                               {"allowed": ["GET", "HEAD"]})
            filename, content_type = STATIC_ROUTES[path]
            return 200, (STATIC_ROOT / filename).read_bytes(), {
                "Content-Type": content_type,
                "Content-Security-Policy": "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
            }
        routes = (
            (r"/health", {"GET"}),
            (r"/products", {"GET"}),
            (r"/carts", {"POST"}),
            (r"/carts/([^/]+)", {"GET"}),
            (r"/carts/([^/]+)/items", {"POST"}),
            (r"/carts/([^/]+)/items/([^/]+)", {"PUT", "DELETE"}),
            (r"/carts/([^/]+)/checkout", {"POST"}),
            (r"/orders/([^/]+)", {"GET"}),
            (r"/admin/coupons", {"GET", "POST"}),
            (r"/admin/orders", {"GET"}),
            (r"/admin/report", {"GET"}),
            (r"/chat/tools", {"GET"}),
            (r"/chat/sessions", {"POST"}),
            (r"/chat/sessions/([^/]+)", {"GET"}),
            (r"/chat/sessions/([^/]+)/messages", {"POST"}),
            (r"/payments/([^/]+)", {"GET"}),
            (r"/payments/([^/]+)/confirm", {"POST"}),
        )
        for pattern, methods in routes:
            match = re.fullmatch(pattern, path)
            if match:
                if method not in methods:
                    raise APIError(405, "METHOD_NOT_ALLOWED", "Method is not supported for this route",
                                   {"allowed": sorted(methods)})
                parts = [unquote(part) for part in match.groups()]
                break
        else:
            raise APIError(404, "ROUTE_NOT_FOUND", "Route does not exist")
        if path == "/health":
            # Read persisted state so this also checks database availability.
            with store.db.transaction() as connection:
                connection.execute("SELECT id FROM settings").fetchone()
            return 200, {"status": "ok"}, {}
        if path == "/products":
            return 200, store.list_products(), {}
        if path == "/chat/tools":
            return 200, self.server.chat.tools(), {}
        if path == "/chat/sessions":
            self._body()
            session = self.server.chat.create_session()
            return 201, session, {"Location": f'/chat/sessions/{session["id"]}'}
        if pattern == r"/chat/sessions/([^/]+)":
            return 200, self.server.chat.get_session(parts[0]), {}
        if pattern == r"/chat/sessions/([^/]+)/messages":
            body = self._body(required=("request_id", "message", "expected_version"))
            result, replay = self.server.chat.send(parts[0], **body)
            return 200, result, {"Idempotency-Replayed": str(replay).lower()}
        if pattern == r"/payments/([^/]+)":
            return 200, self.server.chat.get_payment(parts[0]), {}
        if pattern == r"/payments/([^/]+)/confirm":
            self._body()
            order, replay = self.server.chat.pay(parts[0])
            return (200 if replay else 201), order, {"Idempotency-Replayed": str(replay).lower()}
        if path == "/carts":
            self._body()
            cart = store.create_cart()
            return 201, cart, {"Location": f"/carts/{cart['id']}"}
        if pattern == r"/carts/([^/]+)":
            return 200, store.get_cart(parts[0]), {}
        if pattern == r"/carts/([^/]+)/items":
            body = self._body(required=("product_id", "quantity"))
            return 200, store.set_item(parts[0], body["product_id"], body["quantity"], add=True), {}
        if pattern == r"/carts/([^/]+)/items/([^/]+)":
            if method == "DELETE":
                self._body()
                return 200, store.remove_item(*parts), {}
            body = self._body(required=("quantity",))
            return 200, store.set_item(*parts, body["quantity"]), {}
        if pattern == r"/carts/([^/]+)/checkout":
            body = self._body(optional=("coupon_code",))
            keys = self.headers.get_all("Idempotency-Key", [])
            if len(keys) != 1:
                raise APIError(400, "INVALID_IDEMPOTENCY_KEY", "Exactly one Idempotency-Key header is required")
            order, replay = store.checkout(parts[0], keys[0], body.get("coupon_code"))
            return (200 if replay else 201), order, {
                "Location": f"/orders/{order['id']}", "Idempotency-Replayed": str(replay).lower()
            }
        if pattern == r"/orders/([^/]+)":
            return 200, store.get_order(parts[0]), {}
        if path == "/admin/coupons":
            if method == "POST":
                self._body()
                return 201, store.generate_coupon(), {}
            return 200, store.list_coupons(), {}
        if path == "/admin/orders":
            return 200, store.list_orders(), {}
        return 200, store.report(), {}

    def _handle(self):
        # HTTP/1.0 closes each connection; rejected bodies cannot corrupt a later request.
        self.close_connection = True
        try:
            status, body, headers = self._dispatch()
        except APIError as error:
            status, body, headers = error.status, {"error": {
                "code": error.code, "message": error.message, "details": error.details
            }}, {}
            if status == 405:
                headers["Allow"] = ", ".join(error.details["allowed"])
        except sqlite3.OperationalError as error:
            if getattr(error, "sqlite_errorcode", None) in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                status, body, headers = 503, {"error": {
                    "code": "DATABASE_BUSY", "message": "Database is busy; retry with the same checkout key",
                    "details": {}
                }}, {"Retry-After": "1"}
            else:
                LOG.exception("Database operation failed")
                status, body, headers = self._internal_error()
        except TimeoutError:
            status, body, headers = 408, {"error": {
                "code": "REQUEST_TIMEOUT", "message": "Request body read timed out", "details": {}
            }}, {}
        except Exception:
            LOG.exception("Unhandled request failure")
            status, body, headers = self._internal_error()
        encoded = body if isinstance(body, bytes) else json.dumps(body, separators=(",", ":"), allow_nan=False).encode()
        try:
            self.send_response(status)
            self.send_header("Content-Type", headers.pop("Content-Type", "application/json; charset=utf-8"))
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(encoded)
        except (BrokenPipeError, ConnectionResetError):
            # A disconnected client can safely retry checkout after a committed response is lost.
            pass

    @staticmethod
    def _internal_error():
        return 500, {"error": {"code": "INTERNAL_ERROR", "message": "Unexpected server error", "details": {}}}, {}

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = _handle
