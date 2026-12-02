"""Web server for the AI telecalling prototype. Standard library only.

Run:  python server.py        then open http://localhost:8000 in Chrome or Edge.
"""
from __future__ import annotations

import json
import mimetypes
import os
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from agent import llm
from agent.catalog import Catalog
from agent.data import DataStore
from agent.dialogue import Call
from agent.logic import ESCALATION_RULES, call_priority, recommendations, risks

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(ROOT, "web")
LOCK = threading.Lock()
STATE = {"ds": None, "cat": None, "calls": {}, "oms_inbox": []}


def load():
    ds = DataStore()
    STATE.update(ds=ds, cat=Catalog(ds), calls={})


def retailer_card(rid: str) -> dict:
    ds, cat = STATE["ds"], STATE["cat"]
    r = ds.retailers[rid]
    pri = call_priority(r, ds)
    rk = risks(r, ds)
    hist = []
    for sku, h in sorted(r.history.items(), key=lambda kv: kv[1].days_since):
        p = ds.products[sku]
        hist.append({"sku_id": sku, "product": cat.say(sku), "last_qty": h.last_qty, "prev_qty": h.prev_qty,
                     "avg_monthly": h.avg_monthly, "days_since": h.days_since,
                     "stock": ds.stock(r.distributor, sku), "stock_status": ds.stock_status(r.distributor, sku),
                     "stockout_risk": round(rk[sku].risk, 3)})
    recs = [{"sku_id": s.sku, "product": cat.say(s.sku), "suggested_qty": s.qty, "last_qty": s.last_qty,
             "stock": s.stock, "reason": s.reason} for s in recommendations(ds, r)]
    return {
        "retailer_id": r.rid, "name": r.name, "city": r.city, "state": r.state, "language": r.language,
        "outlet_type": r.outlet_type, "segment": r.segment, "distributor_id": r.distributor, "contact": r.contact,
        "calling_window": r.calling_window, "preferred_brands": r.preferred_brands,
        "purchase_frequency_days": r.purchase_frequency_days, "typical_order_value": r.typical_order_value,
        "cross_sell": r.cross_sell, "do_not_call": r.do_not_call, "days_since_last_order": r.days_since_last_order,
        "priority": pri, "history": hist, "recommendations": recs,
    }


def plan() -> list[dict]:
    ds = STATE["ds"]
    rows = []
    for r in ds.retailers.values():
        pri = call_priority(r, ds)
        rows.append({"retailer_id": r.rid, "name": r.name, "city": r.city, "language": r.language,
                     "window": r.calling_window, "eligible": pri["eligible"], "score": pri["score"], "reason": pri["reason"],
                     "do_not_call": r.do_not_call, "max_risk": pri.get("max_risk", 0), "at_risk": pri.get("at_risk", False)})
    rows.sort(key=lambda x: (-x["eligible"], -x["score"], x["retailer_id"]))
    return rows


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code: int, body, ctype="application/json"):
        data = body if isinstance(body, (bytes, bytearray)) else json.dumps(body, ensure_ascii=False, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if "json" in ctype or "text" in ctype else ""))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _json(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def do_GET(self):
        path = urlparse(self.path).path
        with LOCK:
            if path == "/api/status":
                ds = STATE["ds"]
                return self._send(200, {"llm": llm.provider(), "retailers": len(ds.retailers), "products": len(ds.products),
                                        "data_notes": ds.data_notes, "escalation_rules": ESCALATION_RULES,
                                        "server_time": datetime.now().isoformat(timespec="seconds")})
            if path == "/api/retailers":
                return self._send(200, plan())
            if path.startswith("/api/retailer/"):
                rid = path.rsplit("/", 1)[-1]
                if rid not in STATE["ds"].retailers:
                    return self._send(404, {"error": "unknown retailer"})
                return self._send(200, retailer_card(rid))
            if path == "/api/oms/orders":
                return self._send(200, STATE["oms_inbox"])
        if path == "/" or path == "":
            path = "/index.html"
        f = os.path.normpath(os.path.join(WEB, path.lstrip("/")))
        if f.startswith(WEB) and os.path.isfile(f):
            with open(f, "rb") as fh:
                return self._send(200, fh.read(), mimetypes.guess_type(f)[0] or "application/octet-stream")
        self._send(404, {"error": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        body = self._json()
        with LOCK:
            if path == "/api/call/start":
                rid = body.get("retailer_id")
                if rid not in STATE["ds"].retailers:
                    return self._send(404, {"error": "unknown retailer"})
                lang = body.get("language") or None
                if lang not in (None, "Hindi", "English", "Tamil", "Bengali", "Odia"):
                    lang = None
                call = Call(STATE["ds"], STATE["cat"], rid, language=lang)
                STATE["calls"][call.call_id] = call
                return self._send(200, call.start())
            if path.startswith("/api/call/") and path.endswith("/say"):
                cid = path.split("/")[3]
                call = STATE["calls"].get(cid)
                if not call:
                    return self._send(404, {"error": "unknown call"})
                had_order = call.order is not None
                out = call.handle(str(body.get("text", ""))[:500], body.get("confidence"))
                if call.order and not had_order:
                    ack = self._oms_accept(call.order)
                    out["oms_ack"] = ack
                return self._send(200, out)
            if path == "/api/oms/orders":
                return self._send(200, self._oms_accept(body))
            if path == "/api/reset":
                load()
                return self._send(200, {"ok": True})
        self._send(404, {"error": "not found"})

    @staticmethod
    def _oms_accept(order: dict) -> dict:
        """Mock distributor OMS: validates the record and acknowledges it."""
        required = {"order_id", "retailer_id", "distributor_id", "lines", "order_value_inr", "confirmation_status"}
        missing = sorted(required - set(order))
        ok = not missing and order.get("confirmation_status") == "CONFIRMED_BY_RETAILER"
        ack = {"status": "ACCEPTED" if ok else "REJECTED", "missing_fields": missing,
               "dms_reference": f"DMS-{order.get('distributor_id', 'NA')}-{order.get('order_id', 'NA')[-4:]}",
               "received_at": datetime.now().isoformat(timespec="seconds")}
        STATE["oms_inbox"].append({"ack": ack, "order": order})
        return ack


def main():
    load()
    port = int(os.environ.get("PORT", "8000"))
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"Marico AI telecaller running at http://localhost:{port}   (LLM: {llm.provider() or 'off, rules only'})")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
