"""Structured outputs: orders for the distributor's order management system, plus follow-up tasks.

Orders are written as JSON (one file per order) and appended to CSV files, which is the
simplest format any distributor system or DMS can import. In production these would be
API calls to the DMS; the server also exposes a mock endpoint at /api/oms/orders.
"""
from __future__ import annotations

import csv
import json
import os
from datetime import datetime

OUT = os.path.join(os.path.dirname(os.path.dirname(__file__)), "outputs")


def _ensure():
    os.makedirs(os.path.join(OUT, "orders"), exist_ok=True)


def save_order(order: dict) -> str:
    _ensure()
    path = os.path.join(OUT, "orders", f"{order['order_id']}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(order, f, indent=2, ensure_ascii=False)
    lines_csv = os.path.join(OUT, "order_lines.csv")
    new = not os.path.exists(lines_csv)
    with open(lines_csv, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["order_id", "created_at", "retailer_id", "distributor_id", "sku_id", "product", "pack_size",
                        "quantity_units", "unit_price_inr", "line_value_inr", "order_value_inr", "confirmation_status",
                        "review_flag", "channel", "call_id"])
        for ln in order["lines"]:
            w.writerow([order["order_id"], order["created_at"], order["retailer_id"], order["distributor_id"],
                        ln["sku_id"], ln["product"], ln["pack_size"], ln["quantity_units"], ln["unit_price_inr"],
                        ln["line_value_inr"], order["order_value_inr"], order["confirmation_status"],
                        order["review_flag"] or "", order["channel"], order["call_id"]])
    return path


def save_event(event: dict) -> None:
    _ensure()
    path = os.path.join(OUT, "tasks_and_events.csv")
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["event_id", "created_at", "type", "retailer_id", "call_id", "due_at", "details"])
        w.writerow([event["id"], event["created_at"], event["type"], event["retailer_id"], event["call_id"],
                    event.get("due_at", ""), event.get("details", "")])


def save_transcript(call_id: str, transcript: list[dict], summary: dict) -> None:
    _ensure()
    os.makedirs(os.path.join(OUT, "transcripts"), exist_ok=True)
    with open(os.path.join(OUT, "transcripts", f"{call_id}.json"), "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "transcript": transcript}, f, indent=2, ensure_ascii=False)


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()
