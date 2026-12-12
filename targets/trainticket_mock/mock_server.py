"""Stateful mock of a TrainTicket-like order service, with a switchable contract version
and fault injection. This is the *system under test* for the pilot - NOT TrainTicket itself.

  Admin API (no auth):  POST /__admin/version {"version":"v1|v2"}
                        POST /__admin/fault   {"fault":"none|error_500|latency","ms":3000}
                        POST /__admin/reset
  Spec for baselines:   GET  /openapi.json  (the spec of the *current* version, no auth)
"""
import json, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import yaml

SPEC_DIR = Path(__file__).parent / "specs"
VERSIONS = {
    "v1": {"base": "/api/v1/orderservice/order",  "prefix": "Bearer"},
    "v2": {"base": "/api/v1/orderservice/orders", "prefix": "Token"},
}


class State:
    version = "v1"; fault = "none"; latency_ms = 0; orders = {}

    @classmethod
    def reset(cls):
        cls.orders = {"order-001": {"id": "order-001", "trainNumber": "G1234",
                                    "from": "Shanghai", "to": "Beijing", "price": 200.0}}


State.reset()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length", 0))
        if not n: return {}
        try: return json.loads(self.rfile.read(n))
        except Exception: return None

    def _handle(self, method):
        path = self.path.split("?")[0]
        # ---- admin + spec (no auth) ----
        if path.startswith("/__admin/"):
            b = self._body() or {}
            if path.endswith("version"): State.version = b.get("version", "v1")
            elif path.endswith("fault"):
                State.fault = b.get("fault", "none"); State.latency_ms = b.get("ms", 0)
            elif path.endswith("reset"): State.reset()
            return self._send(200, {"version": State.version, "fault": State.fault})
        if path == "/openapi.json":
            spec = yaml.safe_load((SPEC_DIR / f"order_service_{State.version}.yaml").read_text())
            return self._send(200, spec)
        # ---- injected faults ----
        if State.fault == "latency": time.sleep(State.latency_ms / 1000)
        if State.fault == "error_500":
            return self._send(500, {"status": 0, "msg": "Internal Server Error"})
        # ---- auth (checked before routing, like most real gateways) ----
        v = VERSIONS[State.version]
        auth = self.headers.get("Authorization", "")
        if not auth.startswith(v["prefix"] + " ") or len(auth) <= len(v["prefix"]) + 1:
            return self._send(401, {"status": 0, "msg": "Unauthorized"})
        base = v["base"]
        # ---- routes ----
        if path == base:
            if method == "GET":  return self._send(200, {"status": 1, "data": list(State.orders.values())})
            if method == "POST":
                b = self._body()
                if not b or not all(k in b for k in ("trainNumber", "from", "to")):
                    return self._send(400, {"status": 0, "msg": "missing fields"})
                oid = "order-" + uuid.uuid4().hex[:6]
                State.orders[oid] = {"id": oid, **b}
                return self._send(200, {"status": 1, "data": {"id": oid}})
        elif path.startswith(base + "/price/") and method == "GET":
            o = State.orders.get(path.rsplit("/", 1)[1])
            return self._send(200, {"status": 1, "data": {"price": o.get("price", 0.0)}}) if o \
                else self._send(404, {"status": 0, "msg": "order not found"})
        elif path.startswith(base + "/") and method in ("GET", "DELETE"):
            oid = path.rsplit("/", 1)[1]
            if oid not in State.orders: return self._send(404, {"status": 0, "msg": "order not found"})
            if method == "DELETE": State.orders.pop(oid)
            return self._send(200, {"status": 1, "data": State.orders.get(oid)})
        return self._send(404, {"status": 0, "msg": "not found"})

    def do_GET(self): self._handle("GET")
    def do_POST(self): self._handle("POST")
    def do_DELETE(self): self._handle("DELETE")
    def do_PUT(self): self._handle("PUT")


class MockServer:
    def __init__(self, host="localhost", port=12031):
        self.httpd = ThreadingHTTPServer((host, port), Handler)

    def start(self):
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        return self

    def stop(self):
        self.httpd.shutdown(); self.httpd.server_close()


if __name__ == "__main__":
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 12031
    MockServer(port=port).start(); print(f"mock on :{port}  (Ctrl+C to stop)")
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt: pass
