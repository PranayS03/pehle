"""Drift Watch: early warning signals before a retailer switches to a competitor.

Model: x(t) is the retailer's daily Marico offtake (units, from distributor billing or scan data). It grows logistically towards shelf
capacity K and is eaten away by competitor pressure c(t), which saturates (Holling type III):

    dx = [ r x (1 - x / K) - c(t) x^2 / (1 + x^2) ] dt + sigma dW

For slowly rising c the high-offtake state meets a fold bifurcation near c = 2.6 and the outlet
drops suddenly to a low state. Before the drop the system recovers more slowly from shocks
(critical slowing down), so rolling variance and lag-1 autocorrelation rise. Both are computed
with agent.models.ews_indicators, the same function production would run on weekly order data.

With weekly order data the same code runs with a 26-week window.

Run:  python scripts/ews_demo.py   -> docs/ews_chart.png and printed Kendall trends
Needs numpy and matplotlib (only for this demo, not for the agent).
"""
from __future__ import annotations

import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from agent.models import ews_indicators  # noqa: E402

R, K, SIGMA = 1.0, 10.0, 0.25
DAYS, DT = 400, 0.1


def simulate(seed: int = 7):
    rng = np.random.default_rng(seed)
    steps = int(DAYS / DT)
    c = np.linspace(1.6, 2.9, steps)
    x = np.empty(steps)
    x[0] = 8.5
    for i in range(1, steps):
        xi = x[i - 1]
        drift = R * xi * (1 - xi / K) - c[i] * xi ** 2 / (1 + xi ** 2)
        x[i] = max(xi + drift * DT + SIGMA * np.sqrt(DT) * rng.standard_normal(), 0.0)
    every = int(1 / DT)
    return x[::every], c[::every]


def main():
    x, c = simulate()
    days = np.arange(len(x))
    tip = int(np.argmax(x < 3.0))                    # first day in the low state
    pre = x[:tip].tolist()
    win = 50
    ind = ews_indicators(pre, win)
    print(f"Switch to competitor on day {tip} (pressure c = {c[tip]:.2f})")
    print(f"Kendall tau before the switch: variance {ind['tau_variance']:.2f}, autocorrelation {ind['tau_ac1']:.2f}")
    # alarm: both indicators above 1.5x their first-quarter median for 7 days running
    var, ac = np.array(ind["variance"]), np.array(ind["ac1"])
    q = max(len(var) // 4, 5)
    hot = (var > 1.5 * np.median(var[:q])) & (ac > np.median(ac[:q]) + 0.15)
    alarm = None
    for i in range(len(hot) - 6):
        if hot[i:i + 7].all():
            alarm = i + win - 1
            break
    if alarm is not None:
        print(f"Alarm on day {alarm}: {tip - alarm} days before the switch")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.spines.top": False,
                         "axes.spines.right": False})
    teal, ink, warn = "#0f766e", "#1f2933", "#c2410c"
    fig, ax = plt.subplots(3, 1, figsize=(7.6, 6.2), sharex=True, gridspec_kw={"height_ratios": [1.5, 1, 1]})
    ax[0].plot(days, x, color=teal, lw=1.4)
    ax[0].axvline(tip, color=warn, lw=1.5, ls="--")
    ax[0].text(tip + 2, 8.6, "switches to\ncompetitor", color=warn, fontsize=12, va="top")
    ax[0].set_ylabel("Daily offtake (units)")
    xs = days[win - 1:tip]
    ax[1].plot(xs, ind["variance"], color=ink, lw=1.6)
    ax[1].set_ylabel("Variance")
    ax[2].plot(xs, ind["ac1"], color=ink, lw=1.6)
    ax[2].set_ylabel("Lag-1 autocorr.")
    ax[2].set_xlabel("Day")
    if alarm is not None:
        for a in ax:
            a.axvspan(alarm, tip, color=warn, alpha=0.08)
        ax[0].text(alarm - 4, 1.2, f"alarm: sales visit\n{tip - alarm} days before the switch", color=warn, fontsize=12, ha="right")
    ax[1].text(xs[0], max(ind["variance"]) * 0.92, f"Kendall τ = {ind['tau_variance']:.2f}", fontsize=12)
    ax[2].text(xs[0], max(ind["ac1"]) * 0.97, f"Kendall τ = {ind['tau_ac1']:.2f}", fontsize=12)
    for a in ax:
        a.set_xlim(0, DAYS)
    fig.tight_layout()
    out = os.path.join(ROOT, "docs", "ews_chart.png")
    fig.savefig(out, dpi=200)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
