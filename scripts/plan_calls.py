"""Builds today's outbound call list: who to call, in which time window, and what to pitch.

Run:  python scripts/plan_calls.py      -> outputs/call_plan.csv
"""
from __future__ import annotations

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.catalog import Catalog  # noqa: E402
from agent.data import DataStore  # noqa: E402
from agent.logic import call_priority, recommendations  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "outputs", "call_plan.csv")


def main():
    ds = DataStore()
    cat = Catalog(ds)
    rows = []
    for r in ds.retailers.values():
        pri = call_priority(r, ds)
        recs = recommendations(ds, r) if pri["eligible"] else []
        rows.append({
            "retailer_id": r.rid, "retailer_name": r.name, "city": r.city, "language": r.language,
            "distributor_id": r.distributor, "call_window": r.calling_window, "call_today": "Yes" if pri["eligible"] else "No",
            "priority_score": pri["score"], "products_due": pri.get("due_skus", 0),
            "max_stockout_risk": pri.get("max_risk", 0), "sales_at_risk_inr": pri.get("lost_value", 0),
            "drift_score": pri.get("drift_score", 0), "sales_visit": "Yes" if pri.get("at_risk") else "No",
            "reason": pri["reason"],
            "opening_pitch": "; ".join(f"{cat.say(s.sku)} x {s.qty}" for s in recs),
            "cross_sell_signal": r.cross_sell,
        })
    rows.sort(key=lambda x: (x["call_today"] != "Yes", x["call_window"], -x["priority_score"]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    yes = [r for r in rows if r["call_today"] == "Yes"]
    print(f"{len(yes)} of {len(rows)} retailers to call today. Saved {OUT}")
    for win in sorted({r["call_window"] for r in yes}):
        n = sum(r["call_window"] == win for r in yes)
        print(f"  {win}: {n} calls")
    print(f"Early warning: {sum(r['sales_visit'] == 'Yes' for r in rows)} retailers flagged for a sales visit")


if __name__ == "__main__":
    main()
