"""Business rules: when to call, what to recommend, how much, when to cross-sell, when to escalate.

Every rule is deterministic and explainable. The language model never decides
quantities, prices or stock; it only helps with language.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .catalog import Catalog
from .data import DataStore, Retailer
from .models import (CALL_RISK_THRESHOLD, DRIFT_THRESHOLD, LEAD_TIME_DAYS, drift_score, newsvendor_qty,
                     sku_risk)

DUE_THRESHOLD = CALL_RISK_THRESHOLD  # SKU is due when P(stockout before delivery) >= 0.5 (Poisson model)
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
def risks(r: Retailer, ds: DataStore) -> dict:
    """Shelf Clock: Poisson stockout risk for every SKU the retailer buys (see agent/models.py)."""
    return {sku: sku_risk(sku, h.last_qty, h.avg_monthly, h.days_since, ds.products[sku].price)
            for sku, h in r.history.items()}


def retention_flag(r: Retailer, ds: DataStore) -> dict:
    """Drift Watch: is this retailer drifting to a competitor? Flagged outlets get a sales visit."""
    score = drift_score(r.history, {s: p.price for s, p in ds.products.items()})
    return {"drift_score": round(score, 3), "at_risk": score >= DRIFT_THRESHOLD}


def call_priority(r: Retailer, ds: DataStore | None = None) -> dict:
    """Score a retailer for today's outbound list. Higher score = call earlier.

    A SKU is due when it is more likely than not to run out before an order placed today can be
    delivered: P(D(t + L) >= last_qty) >= 0.5 with Poisson demand. The score is the expected margin
    the retailer loses on due, in-stock SKUs if we do not call today, so the call that prevents the
    biggest lost sale goes first.
    """
    ds = ds or DataStore()
    ret = retention_flag(r, ds)
    if r.do_not_call:
        return {"eligible": False, "reason": "Do-not-call flag", "score": 0.0, "due_skus": 0, "due_value": 0,
                "max_risk": 0.0, **ret}
    rk = risks(r, ds)
    due = [k for k in rk.values() if k.risk >= DUE_THRESHOLD and ds.stock(r.distributor, k.sku) > 0]
    max_risk = max((k.risk for k in rk.values()), default=0.0)
    if not due:
        return {"eligible": False, "reason": "Shelf Clock: no product likely to run out before the next delivery",
                "score": 0.0, "due_skus": 0, "due_value": 0, "max_risk": round(max_risk, 2), **ret}
    lost = sum(k.lost_value for k in due)
    cycle = max(r.purchase_frequency_days, 1)
    due_value = sum(r.history[k.sku].avg_monthly * cycle / 30 * ds.products[k.sku].price for k in due)
    reason = (f"Shelf Clock: {len(due)} products likely to run out before an order placed today arrives ({LEAD_TIME_DAYS} days), "
              f"highest risk {max_risk:.0%}; expected lost sales Rs {lost:,.0f} if not called; call in {r.calling_window}")
    if ret["at_risk"]:
        reason += ". Drift Watch: orders falling, sales visit raised"
    return {"eligible": True, "score": round(lost), "due_skus": len(due), "due_value": round(due_value),
            "lost_value": round(lost), "max_risk": round(max_risk, 2), "reason": reason, **ret}


# ---------------------------------------------------------- what and how much
def suggested_qty(ds: DataStore, r: Retailer, sku: str) -> int:
    """Fill Line (newsvendor): order up to the critical-ratio quantile of demand over one cycle plus
    lead time, minus what is expected to be left on the shelf. Capped by distributor stock."""
    h = r.history.get(sku)
    p = ds.products[sku]
    stock = ds.stock(r.distributor, sku)
    if h:
        cycle = max(r.purchase_frequency_days, 7)
        on_shelf = max(h.last_qty - h.avg_monthly / 30 * h.days_since, 0)
        q, _, _ = newsvendor_qty(h.avg_monthly, cycle, on_shelf)
        if q <= 0:
            return 0
    else:
        q = 6 if p.price < 50 else 3  # small trial quantity for a product the outlet has never bought
    q = max(q, p.moq, 1)
    return min(q, stock)


def recommendations(ds: DataStore, r: Retailer, exclude: set[str] | None = None) -> list[Suggestion]:
    """SKUs likely to run out before delivery, in stock, ranked by expected lost sales and brand preference."""
    exclude = exclude or set()
    ranked = []
    for sku, k in risks(r, ds).items():
        if sku in exclude or k.risk < DUE_THRESHOLD:
            continue
        stock = ds.stock(r.distributor, sku)
        if stock <= 0:
            continue
        p = ds.products[sku]
        brand_boost = 1.25 if p.brand in r.preferred_brands else 1.0
        q = suggested_qty(ds, r, sku)
        if q <= 0:
            continue
        h = r.history[sku]
        ranked.append((k.lost_value * brand_boost + k.risk, Suggestion(
            sku, q, h.last_qty, f"{k.risk:.0%} chance of running out before delivery; {h.days_since} days since last order", stock)))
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
    ("retention_risk", "Early warning: orders falling across products; sales rep visit raised before the call"),
]


def is_high_value(r: Retailer, value: float) -> bool:
    return r.typical_order_value > 0 and value > HIGH_VALUE_MULTIPLE * r.typical_order_value
