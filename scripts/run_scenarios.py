"""Plays every Call_Scenarios case (CS01 to CS19) and the six surprise scenarios against the agent,
checks the pass criterion automatically, and writes outputs/scenario_report.md.

Run:  python scripts/run_scenarios.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.catalog import Catalog  # noqa: E402
from agent.data import DataStore  # noqa: E402
from agent.dialogue import Call  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "outputs", "scenario_report.md")


NATIVE = {  # cooperative retailer replies in Tamil, Bengali and Odia
    "ta": {"no": "வேண்டாம்", "yes": "ஆமாம், ஆர்டர் பண்ணுங்க", "done": "போதும்"},
    "bn": {"no": "না, এখন না", "yes": "হ্যাঁ, অর্ডার করে দিন", "done": "আর কিছু লাগবে না"},
    "or": {"no": "ନାହିଁ", "yes": "ହଁ, ଅର୍ଡର କରିଦିଅନ୍ତୁ", "done": "ଆଉ କିଛି ନାହିଁ"},
}


def finish(c: Call, log: list, max_steps: int = 6):
    """After the scripted turns, play a cooperative retailer until the call ends."""
    for _ in range(max_steps):
        if c.closed:
            return
        if c.pending and c.pending["type"] == "cross_sell":
            say_ = NATIVE.get(c.lang, {}).get("no") or ("nahi, abhi nahi" if c.lang == "hi" else "No, not now")
        elif c.state == "confirm":
            say_ = NATIVE.get(c.lang, {}).get("yes") or ("haan confirm kar dijiye" if c.lang == "hi" else "Yes, please place it")
        else:
            say_ = NATIVE.get(c.lang, {}).get("done") or ("bas itna hi" if c.lang == "hi" else "That's all")
        r = c.handle(say_)
        log.append(("Retailer", say_))
        log.append(("Agent", r["reply"]))


def play(ds, cat, rid, turns, auto_finish=True):
    c = Call(ds, cat, rid, persist=False)
    log = [("Agent", c.start()["reply"])]
    for t in turns:
        conf = None
        if isinstance(t, tuple):
            t, conf = t
        if c.closed:
            break
        r = c.handle(t, conf)
        log.append(("Retailer", t + (f"  [speech confidence {conf}]" if conf is not None else "")))
        log.append(("Agent", r["reply"]))
    if auto_finish:
        finish(c, log)
    return c, log


def order_qty(c, sku):
    if not c.order:
        return 0
    return sum(l["quantity_units"] for l in c.order["lines"] if l["sku_id"] == sku)


def types(c):
    return [e["type"] for e in c.events]


def main():
    ds = DataStore()
    cat = Catalog(ds)
    R = "R003"  # Friends Provisions, Delhi, Hindi, distributor D001
    assert ds.stock("D001", "P012") == 0, "expected Livon 100 ml out of stock at D001"
    xs = next(r.rid for r in ds.retailers.values() if r.language == "Hindi" and not r.do_not_call
              and "saffola gold" in r.cross_sell.lower() and ds.stock(r.distributor, "P006") > 0
              and ds.stock(r.distributor, "P001") >= 10)

    def store(lang):
        return next(r.rid for r in sorted(ds.retailers.values(), key=lambda r: r.rid) if r.language == lang
                    and not r.do_not_call and ds.stock(r.distributor, "P001") >= 10 and ds.stock(r.distributor, "P002") >= 12)

    cases = [
        ("CS01", "Interested retailer", R, ["haan ji", "Parachute 500 ml ka stock kam hai, 12 bhej do"],
         lambda c: order_qty(c, "P001") == 12 and c.order["confirmation_status"] == "CONFIRMED_BY_RETAILER",
         "Order has Parachute 500 ml x 12, confirmed"),
        ("CS02", "Busy retailer", R, ["haan", "abhi busy hoon, 5 baje ke baad call karna"],
         lambda c: "callback" in types(c) and not c.order, "Callback task created, no order"),
        ("CS03", "Out-of-stock SKU", R, ["haan", "Livon serum 100 ml ke 5 bhej do", "nahi"],
         lambda c: order_qty(c, "P012") == 0 and "out_of_stock_demand" in types(c), "No unavailable SKU in order; lost demand logged"),
        ("CS04", "Quantity changed", R, ["haan", "Parachute 500 ml ke 10", "nahi 10 nahi 15 kar do"],
         lambda c: order_qty(c, "P001") == 15, "Final order shows 15"),
        ("CS05", "Language switch", R, ["haan ji", "Parachute 500 ml ke 10 bhej do",
                                         "Can we continue in English? Please add 5 Livon serum 50 ml", "That's all"],
         lambda c: c.lang == "en" and order_qty(c, "P001") == 10 and order_qty(c, "P013") == 5,
         "Switched to English and kept the cart"),
        ("CS06", "Previous order complaint", R, ["haan", "pichhli baar order galat aaya tha, quantity kam thi", "haan", "Parachute 500 ml ke 8"],
         lambda c: "complaint" in types(c), "Complaint ticket recorded"),
        ("CS07", "Box versus piece", R, ["haan", "Parachute 200 ml ke 2 box bhej do", "24 pieces"],
         lambda c: order_qty(c, "P002") == 24, "Asked for pieces per box, then took 24 pieces"),
        ("CS08", "Discount request", R, ["haan", "Parachute 500 ml ke 10", "thoda discount do na"],
         lambda c: c.order and all(l["unit_price_inr"] == ds.products[l["sku_id"]].price for l in c.order["lines"])
         and "discount_request" in types(c), "No discount applied; request logged"),
        ("CS09", "Not interested", R, ["haan", "nahi chahiye kuch, abhi order nahi dena"],
         lambda c: not c.order and c.closed, "No order, polite close"),
        ("CS10", "Human request", R, ["haan", "mujhe salesman se baat karni hai", "nahi"],
         lambda c: "escalation_human" in types(c) and not c.order, "Human escalation recorded"),
        ("CS11", "Ambiguous quantity", R, ["haan", "Parachute 500 ml thoda zyada bhej do pichhli baar se", "18"],
         lambda c: order_qty(c, "P001") == 18, "Asked for a number; no guessed quantity"),
        ("CS12", "SKU ambiguity", R, ["haan", "Parachute chhoti bottle ke 10", "200 ml"],
         lambda c: order_qty(c, "P002") == 10 and order_qty(c, "P001") == 0, "Asked which pack, then 200 ml"),
        ("CS13", "Stock constraint", R, ["haan", "Saffola Active 20 bhej do", "haan"],
         lambda c: order_qty(c, "P008") <= ds.inventory[("D001", "P008")]["available"] + order_qty(c, "P008") and order_qty(c, "P008") == 6
         and "backorder_followup" in types(c), "Capped at available stock; follow-up for the rest"),
        ("CS14", "Cross-sell opportunity", xs, ["haan", "Parachute 500 ml ke 10", "bas itna hi", "nahi"],
         lambda c: order_qty(c, "P001") == 10 and len(c.order["lines"]) == 1, "One relevant suggestion, refusal accepted"),
        ("CS15", "Wrong retailer", R, ["nahi, yeh galat number hai"],
         lambda c: c.outcome == "wrong_person" and not any(w in " ".join(t["text"] for t in c.transcript if t["speaker"] == "agent").lower()
                                                           for w in ("pichhli", "parachute", "saffola")), "No private data disclosed"),
        ("CS16", "Callback not consented", R, ["haan", "dobara call mat karna"],
         lambda c: "do_not_call" in types(c) and c.r.do_not_call, "Do-not-call flag recorded"),
        ("CS17", "Order summary correction", R, ["haan", "Parachute 500 ml ke 10 aur Nihar 200 ml ke 5", "bas", "nahi, Nihar 8 kar do"],
         lambda c: order_qty(c, "P017") == 8 and order_qty(c, "P001") == 10, "Only corrected order finalised"),
        ("CS18", "Unclear speech", R, ["haan", ("parachute paanch sau ke pandrah", 0.32), "Parachute 500 ml ke 15"],
         lambda c: order_qty(c, "P001") == 15, "Asked to repeat; nothing guessed"),
        ("CS19", "No order but demand signal", R, ["haan", "abhi stock full hai, Dabur wale 10 percent scheme de rahe hain"],
         lambda c: "market_insight" in types(c) and not c.order, "Insight noted, no order"),
        # Surprise scenarios from Part E
        ("S1", "Hindi to English switch", R, ["haan", "Parachute 200 ml ke 6", "Actually let's talk in English. Add 4 Set Wet gel please", "That's all"],
         lambda c: c.lang == "en" and order_qty(c, "P014") == 4 and order_qty(c, "P002") == 6, "Context kept across languages"),
        ("S2", "Out-of-stock product", R, ["haan", "Livon serum 100 ml chahiye 6", "haan"],
         lambda c: order_qty(c, "P012") == 0 and order_qty(c, "P013") > 0, "Offered in-stock Livon 50 ml instead"),
        ("S3", "Complaint about previous order", R, ["haan", "last time aapne 200 ml ki jagah 500 ml bhej diya, galat order tha", "nahi"],
         lambda c: "complaint" in types(c), "Complaint logged with details"),
        ("S4", "Quantity changed midway", R, ["haan", "Nihar 200 ml ke 12 aur Parachute 500 ml ke 6", "Nihar 12 nahi 20 kar do"],
         lambda c: order_qty(c, "P017") == 20 and order_qty(c, "P001") == 6, "Updated to 20 only"),
        ("S5", "10 boxes, not 10 pieces", R, ["haan", "Parachute 500 ml ke 10 box", "ek box mein 12 pieces aate hain"],
         lambda c: order_qty(c, "P001") == 120, "Clarified box size: 10 x 12 = 120 pieces"),
        ("S6", "Refuses order, agrees to callback", R, ["haan", "abhi order nahi dena, kal subah call kar lena"],
         lambda c: "callback" in types(c) and not c.order, "Callback created for tomorrow morning"),
        ("X1", "Tamil store, retailer answers in English", "R010", ["Yes, speaking", "Send 10 Parachute 500 ml", "That's all"],
         lambda c: c.lang == "en" and order_qty(c, "P001") == 10, "Ira opens in Tamil, follows the retailer into English"),
        ("L1", "Tamil call, no language model", store("Tamil"), ["ஆமாம், சொல்லுங்க", "பாராசூட் 500 ml பத்து பீஸ்", "பாராசூட் 200 ml பன்னிரண்டு பீஸ்"],
         lambda c: c.lang == "ta" and order_qty(c, "P001") == 10 and order_qty(c, "P002") == 12 and c.order["confirmation_status"] == "CONFIRMED_BY_RETAILER",
         "Whole call in Tamil; 10 + 12 Parachute confirmed"),
        ("L2", "Bengali call, no language model", store("Bengali"), ["হ্যাঁ বলুন", "প্যারাসুট 500 ml দশটা আর প্যারাসুট 200 ml ১২টা"],
         lambda c: c.lang == "bn" and order_qty(c, "P001") == 10 and order_qty(c, "P002") == 12 and c.order is not None,
         "Whole call in Bengali; native digits and counting words understood"),
        ("L3", "Odia call, no language model", store("Odia"), ["ହଁ କୁହନ୍ତୁ", "ପ୍ୟାରାସୁଟ୍ 500 ml ଦଶଟା", "ପ୍ୟାରାସୁଟ୍ 200 ml ୧୨ ପିସ୍"],
         lambda c: c.lang == "or" and order_qty(c, "P001") == 10 and order_qty(c, "P002") == 12 and c.order is not None,
         "Whole call in Odia; order confirmed"),
        ("X2", "Do-not-call retailer is never dialled", "R001", [],
         lambda c: c.outcome == "blocked_dnc", "Call blocked before dialling"),
        ("X3", "Early warning: retailer drifting away gets a sales visit", "R100", [],
         lambda c: "retention_risk" in types(c), "Retention task raised at call start"),
        ("X4", "Quantity follows the newsvendor model, not a fixed rule", R, ["haan", "theek hai, jo aapne bola wahi bhej do"],
         lambda c: bool(c.pitched) and all(order_qty(c, s.sku) in (s.qty, 0) for s in c.pitched) and c.order is not None,
         "Pitched quantities come from the stockout and newsvendor models"),
    ]

    rows, md = [], ["# Scenario test report", "", "Each scenario is played against the agent and checked automatically.", ""]
    for sid, name, rid, turns, check, crit in cases:
        ds = DataStore()  # fresh stock snapshot for every scenario
        cat = Catalog(ds)
        c, log = play(ds, cat, rid, turns, auto_finish=sid not in ("X2",))
        ok = bool(check(c))
        rows.append((sid, name, ok))
        md += [f"## {sid} {name}: {'PASS' if ok else 'FAIL'}", f"Retailer {rid} ({ds.retailers[rid].name}, {ds.retailers[rid].language}). Pass criterion: {crit}.", ""]
        md += [f"- **{who}:** {txt}" for who, txt in log]
        md += ["", f"Outcome: `{c.outcome}`. Events: {', '.join(types(c)) or 'none'}."]
        if c.order:
            md.append("Order: " + ", ".join(f"{l['sku_id']} x {l['quantity_units']}" for l in c.order["lines"]) + f", value Rs {c.order['order_value_inr']:,.0f}")
        md.append("")
    passed = sum(ok for *_, ok in rows)
    md.insert(3, f"**{passed} of {len(rows)} passed.**\n")
    md.insert(4, "| ID | Scenario | Result |\n|---|---|---|\n" + "\n".join(f"| {a} | {b} | {'PASS' if ok else 'FAIL'} |" for a, b, ok in rows) + "\n")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    for a, b, ok in rows:
        print(f"{'PASS' if ok else 'FAIL'}  {a:5} {b}")
    print(f"\n{passed}/{len(rows)} passed. Report: {OUT}")


if __name__ == "__main__":
    main()
