"""Business rules: when to call, what to recommend, how much, when to cross-sell, when to escalate.

Every rule is deterministic and explainable. The language model never decides
quantities, prices or stock; it only helps with language.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .catalog import Catalog
from .data import DataStore, Retailer

DUE_THRESHOLD = 0.8          # SKU is due when days since last order >= 80% of the retailer's buying cycle
MAX_PITCH_ITEMS = 3          # never read out more than 3 products in the opening pitch
HIGH_VALUE_MULTIPLE = 3.0    # orders above 3x the typical order value are flagged for a human check
MAX_MISUNDERSTANDINGS = 2    # after 2 failed turns in a row, offer a human


@dataclass
class Suggestion:
    sku: str
    qty: int
    last_qty: int
    reason: str
    stock: int


# ---------------------------------------------------------------- when to call
def call_priority(r: Retailer, ds: DataStore | None = None) -> dict:
    """Score a retailer for today's outbound list. Higher score = call earlier.

    A retailer is worth calling when products they buy are due for reorder (days since that
    product's last order >= 80% of their buying cycle). The score is the expected value of
    those due products, so the biggest likely orders are called first.
    """
    if r.do_not_call:
        return {"eligible": False, "reason": "Do-not-call flag", "score": 0.0, "due_skus": 0, "due_value": 0}
    cycle = max(r.purchase_frequency_days, 1)
    due_value, due_skus = 0.0, 0
    for sku, h in r.history.items():
        if h.days_since >= DUE_THRESHOLD * cycle:
            if ds is not None and ds.stock(r.distributor, sku) <= 0:
                continue
            price = ds.products[sku].price if ds is not None else 100
            due_value += h.avg_monthly * cycle / 30 * price
            due_skus += 1
    if due_skus == 0:
        return {"eligible": False, "reason": f"Nothing due yet (buys every {cycle} days)", "score": 0.0, "due_skus": 0, "due_value": 0}
    return {"eligible": True, "score": round(due_value), "due_skus": due_skus, "due_value": round(due_value),
            "reason": f"{due_skus} products due for reorder, about Rs {due_value:,.0f} expected; call in {r.calling_window}"}


# ---------------------------------------------------------- what and how much
def suggested_qty(ds: DataStore, r: Retailer, sku: str) -> int:
    """Blend of the last order and the usual quantity for one buying cycle, capped by stock."""
    h = r.history.get(sku)
    p = ds.products[sku]
    stock = ds.stock(r.distributor, sku)
    if h:
        cycle_qty = h.avg_monthly * max(r.purchase_frequency_days, 7) / 30
        q = round((h.last_qty + cycle_qty) / 2)
    else:
        q = 6 if p.price < 50 else 3  # small trial quantity for a product the outlet has never bought
    q = max(q, p.moq, 1)
    return min(q, stock)


def recommendations(ds: DataStore, r: Retailer, exclude: set[str] | None = None) -> list[Suggestion]:
    """SKUs due for replenishment, in stock, ranked by expected value and brand preference."""
    exclude = exclude or set()
    cycle = max(r.purchase_frequency_days, 1)
    ranked = []
    for sku, h in r.history.items():
        if sku in exclude:
            continue
        stock = ds.stock(r.distributor, sku)
        if stock <= 0:
            continue
        due = h.days_since / cycle
        if due < DUE_THRESHOLD:
            continue
        p = ds.products[sku]
        brand_boost = 1.25 if p.brand in r.preferred_brands else 1.0
        score = min(due, 3.0) * h.avg_monthly * p.price * brand_boost
        q = suggested_qty(ds, r, sku)
        if q <= 0:
            continue
        ranked.append((score, Suggestion(sku, q, h.last_qty, f"{h.days_since} days since last order; cycle {cycle} days", stock)))
    ranked.sort(key=lambda x: -x[0])
    return [s for _, s in ranked[:MAX_PITCH_ITEMS]]


# ------------------------------------------------------------- when to cross-sell
def cross_sell(ds: DataStore, cat: Catalog, r: Retailer, cart: dict[str, int]) -> Suggestion | None:
    """One relevant, in-stock suggestion based on the retailer's flagged opportunity."""
    opp = r.cross_sell.lower()
    candidates: list[str] = []
    if "trade-up" in opp:
        if "P002" in cart or "P002" in r.history:
            candidates = ["P001"]
    elif "saffola gold" in opp:
        candidates = ["P007", "P006"] if r.history.get("P007") and (r.history.get("P007").avg_monthly >= r.history.get("P006").avg_monthly if r.history.get("P006") else True) else ["P006", "P007"]
    elif "livon" in opp or "set wet" in opp:
        candidates = ["P012", "P014", "P013", "P015"]
    elif "oats" in opp:
        candidates = ["P009", "P011", "P010"]
    for sku in candidates:
        if sku in cart:
            continue
        if any(cat.family_of(sku) == cat.family_of(c) for c in cart) and "trade-up" not in opp:
            continue
        stock = ds.stock(r.distributor, sku)
        if stock <= 0:
            continue
        q = suggested_qty(ds, r, sku)
        if q <= 0:
            continue
        h = r.history.get(sku)
        return Suggestion(sku, q, h.last_qty if h else 0, r.cross_sell, stock)
    return None


# ------------------------------------------------------------------ alternatives
def alternative_for(ds: DataStore, cat: Catalog, r: Retailer, sku: str, cart: dict[str, int]) -> str | None:
    """Closest in-stock substitute: same family first, then same brand and category, then same category."""
    p = ds.products[sku]
    fam = cat.family_of(sku)
    pools = [
        [s for s in ds.products if cat.family_of(s) == fam and s != sku],
        [s for s, q in ds.products.items() if q.brand == p.brand and q.category == p.category and s != sku],
        [s for s, q in ds.products.items() if q.category == p.category and s != sku],
    ]
    for pool in pools:
        pool = [s for s in pool if ds.stock(r.distributor, s) > 0 and s not in cart]
        if pool:
            pool.sort(key=lambda s: (s not in r.history, abs(ds.products[s].price - p.price)))
            return pool[0]
    return None


# --------------------------------------------------------------- when to escalate
ESCALATION_RULES = [
    ("human_request", "Retailer asks for a person"),
    ("complaint", "Complaint about a past order or product"),
    ("repeated_misunderstanding", f"{MAX_MISUNDERSTANDINGS} turns in a row not understood"),
    ("high_value", f"Order value above {HIGH_VALUE_MULTIPLE:g}x the retailer's typical order"),
    ("discount_request", "Asks for a discount the agent cannot authorise (logged, not escalated live)"),
]


def is_high_value(r: Retailer, value: float) -> bool:
    return r.typical_order_value > 0 and value > HIGH_VALUE_MULTIPLE * r.typical_order_value
