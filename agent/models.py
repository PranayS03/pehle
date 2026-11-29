"""Pehle's four models. Each business decision in the agent comes from one of them.

    Shelf Clock  : when to call      (Poisson stockout risk)
    Fill Line    : how much to offer (newsvendor quantity)
    Drift Watch  : who needs a visit (early warning signals of a retailer switching)
    Peak Pool    : how many lines    (Erlang C queue sizing)

1. Shelf Clock (when to call): retailer demand for a SKU is a Poisson process with rate
   lambda = avg_monthly / 30 units per day. The shelf was last filled with `last_qty` units,
   `t` days ago. If we do not call today, the next delivery arrives after a lead time L, so

       P(stockout) = P(D(t + L) >= last_qty) = 1 - F(last_qty - 1; lambda (t + L))

   where F is the Poisson CDF. Expected lost units are E[(D(t + L) - last_qty)^+].

2. Fill Line (how much), the newsvendor model: order up to the smallest S with F(S; lambda (R + L)) >= c_u / (c_u + c_o),
   where R is the buying cycle, c_u the retailer margin lost per unit short and c_o the cost of
   holding one unsold unit for a cycle. The order is S minus the expected units still on the shelf.

3. Drift Watch (who is drifting away): a retailer moving from Marico to a competitor behaves like
   a system approaching a fold bifurcation. Before the switch, recovery from small shocks slows
   down (critical slowing down), so order quantities show rising variance and rising lag-1
   autocorrelation. With weekly order data per outlet, `ews_indicators` computes both and their
   Kendall trend. The workbook only has last, previous and average quantity, so the prototype uses
   `drift_score`, a decline signal built from the same idea.

4. Peak Pool (how many lines), Erlang C: sizes concurrent call channels for the peak hour at scale.

Only the standard library is used, so the agent still runs with openpyxl alone.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

LEAD_TIME_DAYS = 2           # order today, delivered by the distributor in about 2 days
CALL_RISK_THRESHOLD = 0.5    # call when some in-stock SKU is more likely than not to run out before delivery
RETAILER_MARGIN = 0.20       # retailer margin as a share of billing price (MRP is about 25% above billing)
HOLDING_RATE_YEAR = 0.30     # cost of capital, shelf space and damage, per year, as a share of price
DRIFT_THRESHOLD = 0.25       # value-weighted decline above this marks a retailer for a sales visit


# ------------------------------------------------------------------ Poisson
def pois_pmf(k: int, mu: float) -> float:
    if k < 0:
        return 0.0
    if mu <= 0:
        return 1.0 if k == 0 else 0.0
    return math.exp(k * math.log(mu) - mu - math.lgamma(k + 1))


def pois_cdf(k: int, mu: float) -> float:
    if k < 0:
        return 0.0
    if mu <= 0:
        return 1.0
    p = math.exp(-mu)
    s = p
    for i in range(1, int(k) + 1):
        p *= mu / i
        s += p
    return min(s, 1.0)


def pois_quantile(q: float, mu: float) -> int:
    """Smallest S with F(S; mu) >= q."""
    if mu <= 0:
        return 0
    p = math.exp(-mu)
    s, k = p, 0
    while s < q and k < 10_000:
        k += 1
        p *= mu / k
        s += p
    return k


def expected_shortfall(stock: int, mu: float) -> float:
    """E[(D - stock)^+] for D ~ Poisson(mu)."""
    # E[(D-s)^+] = mu - s + sum_{k<s} (s-k) P(D=k)
    s = max(int(stock), 0)
    below = sum((s - k) * pois_pmf(k, mu) for k in range(s))
    return max(mu - s + below, 0.0)


# ------------------------------------------------- Shelf Clock: stockout risk
@dataclass
class SkuRisk:
    sku: str
    rate_per_day: float
    on_shelf: float        # expected units still on the shelf today
    risk: float            # P(stockout before a delivery ordered today arrives)
    lost_units: float      # expected units short if we do not call today
    lost_value: float      # lost_units x billing price


def sku_risk(sku: str, last_qty: int, avg_monthly: float, days_since: int, price: float,
             lead: int = LEAD_TIME_DAYS) -> SkuRisk:
    lam = max(avg_monthly, 0) / 30.0
    mu = lam * (max(days_since, 0) + lead)
    risk = 1.0 - pois_cdf(last_qty - 1, mu)
    lost = expected_shortfall(last_qty, mu)
    return SkuRisk(sku, lam, max(last_qty - lam * days_since, 0.0), risk, lost, lost * price)


# --------------------------------------------------- Fill Line: newsvendor
def critical_ratio(cycle_days: int, margin: float = RETAILER_MARGIN, holding: float = HOLDING_RATE_YEAR) -> float:
    cu = margin                                   # margin lost per unit short (share of price)
    co = holding * max(cycle_days, 1) / 365.0     # cost of carrying one unsold unit for a cycle
    return cu / (cu + co)


def newsvendor_qty(avg_monthly: float, cycle_days: int, on_shelf: float, lead: int = LEAD_TIME_DAYS) -> tuple[int, float, int]:
    """Returns (order quantity, critical ratio, order-up-to level S)."""
    cr = critical_ratio(cycle_days)
    mu = max(avg_monthly, 0) / 30.0 * (max(cycle_days, 1) + lead)
    S = pois_quantile(cr, mu)
    return max(S - round(on_shelf), 0), cr, S


# ------------------------------------------------ Drift Watch: early warning
def drift_score(history: dict, prices: dict) -> float:
    """Value-weighted share of the retailer's usual Marico business that has fallen away.

    For each SKU the decline is (average - last)^+ counted only when the last order is below
    the previous one too (a falling sequence, not one small order). Weighted by value.
    """
    lost, base = 0.0, 0.0
    for sku, h in history.items():
        p = prices.get(sku, 100)
        base += h.avg_monthly * p
        if h.last_qty < h.prev_qty and h.last_qty < h.avg_monthly:
            lost += (h.avg_monthly - h.last_qty) * p
    return lost / base if base else 0.0


def kendall_tau(y: list[float]) -> float:
    n = len(y)
    if n < 3:
        return 0.0
    c = d = 0
    for i in range(n):
        for j in range(i + 1, n):
            s = (y[j] - y[i])
            if s > 0:
                c += 1
            elif s < 0:
                d += 1
    return (c - d) / (n * (n - 1) / 2)


def ews_indicators(series: list[float], window: int) -> dict:
    """Rolling variance and lag-1 autocorrelation of a detrended series, with Kendall trends.

    Use on weekly order quantities per retailer (production data). A clear positive trend in both
    indicators means the retailer is losing resilience: send a sales rep before the order stops.
    """
    n = len(series)
    if n < window + 2:
        return {"variance": [], "ac1": [], "tau_variance": 0.0, "tau_ac1": 0.0}
    # detrend with a centred moving average
    h = max(window // 4, 1)
    trend = [sum(series[max(0, i - h):i + h + 1]) / len(series[max(0, i - h):i + h + 1]) for i in range(n)]
    res = [a - b for a, b in zip(series, trend)]
    var, ac1 = [], []
    for e in range(window, n + 1):
        w = res[e - window:e]
        m = sum(w) / window
        v = sum((x - m) ** 2 for x in w) / (window - 1)
        cov = sum((w[i] - m) * (w[i - 1] - m) for i in range(1, window)) / (window - 1)
        var.append(v)
        ac1.append(cov / v if v > 0 else 0.0)
    return {"variance": var, "ac1": ac1, "tau_variance": kendall_tau(var), "tau_ac1": kendall_tau(ac1)}


# ----------------------------------------------------- Peak Pool: Erlang C
def erlang_c(n: int, a: float) -> float:
    """Probability that a connected call has to wait for a free channel (n channels, a Erlangs)."""
    if n <= a:
        return 1.0
    # Erlang B by the stable recursion, then convert to C
    b = 1.0
    for k in range(1, n + 1):
        b = a * b / (k + a * b)
    return n * b / (n - a * (1 - b))


def lines_needed(calls_per_hour: float, aht_min: float, max_wait_prob: float = 0.05) -> dict:
    a = calls_per_hour * aht_min / 60.0
    n = int(a) + 1
    while erlang_c(n, a) > max_wait_prob:
        n += 1
    return {"erlangs": a, "lines": n, "p_wait": erlang_c(n, a), "occupancy": a / n,
            "sqrt_staffing_beta": (n - a) / math.sqrt(a)}
