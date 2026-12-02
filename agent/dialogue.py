"""The call: state machine that runs one retailer conversation end to end.

States: identity -> pitch -> ordering -> (cross_sell) -> confirm -> closed
A 'pending' slot holds the one clarification the agent is waiting for (pack size,
quantity, box conversion, stock revision, alternative, cross-sell answer, ...).
"""
from __future__ import annotations

import itertools
import random
import re
from collections import OrderedDict
from datetime import datetime, timedelta

from . import llm, oms
from .catalog import FAMILIES, Catalog
from .data import DataStore
from .logic import (MAX_MISUNDERSTANDINGS, alternative_for, cross_sell, is_high_value, recommendations,
                    retention_flag)
from .nlu import ItemReq, has_any, parse, SAME_AS_LAST
from .responses import NATIVE_HELLO, SPEECH_CODES, say
from .regional import AND as REG_AND, LANG_CODES, SPEECH as REG_SPEECH, has_regional_script, to_roman, when_text
from .text import ENGLISH_MARKERS, HINDI_MARKERS, detect_language, has_other_indic_script, normalise

SURNAMES = {"Sharma", "Gupta", "Patel", "Kumar", "Anand", "Mohammed"}
_seq = itertools.count(1)
ADDED = "\x00ADDED\x00"


def _id(prefix: str) -> str:
    """Readable IDs, e.g. ORD-261129-4821. The last four digits are what the agent says aloud."""
    return f"{prefix}-{datetime.now().strftime('%y%m%d')}-{random.randint(1000, 9999)}{next(_seq) % 10}"[:-1]


def _spoken(full_id: str) -> str:
    return full_id.rsplit("-", 1)[-1]


def _money(v: float) -> str:
    return f"{v:,.0f}"


class Call:
    def __init__(self, ds: DataStore, cat: Catalog, retailer_id: str, now: datetime | None = None, persist: bool = True,
                 language: str | None = None):
        self.ds, self.cat = ds, cat
        self.r = ds.retailers[retailer_id]
        self.now = now or datetime.now()
        self.persist = persist
        self.call_id = _id("CALL")
        # Call language: the store's preference unless the operator picks another one.
        self.lang_name = language or self.r.language
        self.native = None
        if self.lang_name in LANG_CODES:          # Tamil, Bengali, Odia: built in, no LLM needed
            self.lang = LANG_CODES[self.lang_name]
        elif self.lang_name == "Hindi":
            self.lang = "hi"
        else:
            self.lang = "en"
            if self.lang_name != "English":
                self.native = self.lang_name     # other regional languages: optional LLM layer
        self.use_native = bool(self.native) and llm.enabled()
        self.state = "identity"
        self.cart: "OrderedDict[str, int]" = OrderedDict()
        self.pending: dict | None = None
        self.queue: list[ItemReq] = []
        self.pitched = []
        self.cross_sell_done = False
        self.fails = 0
        self.focus_family: str | None = None
        self.focus_sku: str | None = None
        self.events: list[dict] = []
        self.order: dict | None = None
        self.transcript: list[dict] = []
        self.closed = False
        self.outcome = "in_progress"
        self._added: list[tuple[str, int, str]] = []
        self._summary_after_items = False
        self.last_agent = ""
        first = self.r.name.split()[0]
        self.hon = f" {first} ji" if first in SURNAMES else ""

    # ------------------------------------------------------------------ helpers
    def _t(self, key: str, **kw) -> str:
        kw.setdefault("name", self.hon)
        return say(key, self.lang, **kw)

    def _unit(self, sku: str, q: int) -> str:
        return self.cat.unit_word(sku, q, self.lang)

    def _item_line(self, sku: str, q: int) -> str:
        if self.lang == "hi":
            return f"{self.cat.say(sku)} ke {q} {self._unit(sku, q)}"
        if self.lang in REG_AND:
            return f"{self.cat.say(sku)} {q} {self._unit(sku, q)}"
        return f"{q} {self._unit(sku, q)} of {self.cat.say(sku)}"

    def _join(self, parts: list[str]) -> str:
        if len(parts) <= 1:
            return "".join(parts)
        conj = REG_AND.get(self.lang) or (" aur " if self.lang == "hi" else " and ")
        return ", ".join(parts[:-1]) + conj + parts[-1]

    def _event(self, etype: str, details: str = "", due_at: str = "") -> dict:
        prefix = {"complaint": "CMP", "callback": "CBK", "escalation_human": "ESC", "escalation_unclear": "ESC",
                  "do_not_call": "DNC", "market_insight": "INS", "backorder_followup": "BKO",
                  "retention_risk": "RET"}.get(etype, "EVT")
        ev = {"id": _id(prefix), "created_at": oms.now_iso(), "type": etype, "retailer_id": self.r.rid,
              "call_id": self.call_id, "due_at": due_at, "details": details}
        self.events.append(ev)
        if self.persist:
            oms.save_event(ev)
        return ev

    def _close(self, outcome: str):
        self.closed = True
        self.state = "closed"
        self.outcome = outcome
        if self.persist:
            oms.save_transcript(self.call_id, self.transcript, self.snapshot())

    def _reply(self, parts: list[str]) -> dict:
        if ADDED in parts:
            lines = [self._item_line(s, q) for s, q, _ in self._added]
            notes = " ".join(n for _, _, n in self._added if n)
            merged = self._t("added_many", lines=self._join(lines)) + (" " + notes if notes else "")
            first = parts.index(ADDED)
            parts = [x for i, x in enumerate(parts) if x != ADDED or i == first]
            parts[first] = merged
        self._added = []
        text = " ".join(p for p in parts if p).strip()
        self.last_agent = text
        shown = text
        voice = REG_SPEECH.get(self.lang, "en-IN")
        if self.use_native:
            tr = llm.translate_reply(text, self.native)
            if tr:
                shown = tr
                voice = SPEECH_CODES.get(self.native, "en-IN")
        self.transcript.append({"speaker": "agent", "text": shown, "english_or_hinglish": text, "time": oms.now_iso()})
        out = self.snapshot()
        out.update({"reply": shown, "reply_source": text, "voice_lang": voice})
        return out

    def snapshot(self) -> dict:
        cart = []
        for sku, q in self.cart.items():
            p = self.ds.products[sku]
            cart.append({"sku_id": sku, "product": p.name, "pack_size": p.pack, "quantity_units": q,
                         "unit_price_inr": p.price, "line_value_inr": round(p.price * q, 2),
                         "stock_now": self.ds.stock(self.r.distributor, sku)})
        return {
            "call_id": self.call_id, "retailer_id": self.r.rid, "state": self.state, "lang": self.lang,
            "listen_lang": (SPEECH_CODES.get(self.native) if self.use_native else REG_SPEECH.get(self.lang) or ("hi-IN" if self.lang == "hi" else "en-IN")),
            "pending": self.pending["type"] if self.pending else None, "cart": cart,
            "cart_value_inr": round(sum(c["line_value_inr"] for c in cart), 2), "events": self.events,
            "order": self.order, "closed": self.closed, "outcome": self.outcome,
        }

    # ------------------------------------------------------------------ opening
    def start(self) -> dict:
        if self.r.do_not_call:
            self.transcript.append({"speaker": "system", "text": "Call blocked: retailer is on the do-not-call list."})
            self._close("blocked_dnc")
            out = self.snapshot()
            out.update({"reply": "Call not placed: this retailer is on the do-not-call list.",
                        "reply_source": "", "voice_lang": "en-IN", "system": True})
            return out
        if self.native and not self.use_native:
            self._early_warning()
            text = say("greet_native", "en", hello=NATIVE_HELLO.get(self.native, "Hello"), store=self.r.name)
            self.transcript.append({"speaker": "agent", "text": text, "time": oms.now_iso()})
            out = self.snapshot()
            out.update({"reply": text, "reply_source": text, "voice_lang": "en-IN"})
            return out
        self._early_warning()
        return self._reply([self._t("greet", store=self.r.name)])

    def _early_warning(self):
        """Critical-slowing-down style signal: orders falling across products. A person visits."""
        ret = retention_flag(self.r, self.ds)
        if ret["at_risk"]:
            self._event("retention_risk", f"Drift Watch score {ret['drift_score']:.2f}: last orders below previous and "
                        "average on a large share of value. Sales rep visit before the next cycle.")

    def _pitch(self) -> list[str]:
        self.state = "pitch"
        self.pitched = recommendations(self.ds, self.r, exclude=set(self.cart))
        if not self.pitched:
            self.state = "ordering"
            return [self._t("pitch_none")]
        if self.lang == "hi":
            last = [self._item_line(self.pitched[0].sku, self.pitched[0].last_qty)]
            sugg = [self._item_line(s.sku, s.qty) for s in self.pitched]
        else:
            last = [self._item_line(self.pitched[0].sku, self.pitched[0].last_qty)]
            sugg = [self._item_line(s.sku, s.qty) for s in self.pitched]
        self.pending = {"type": "pitch"}
        return [self._t("pitch", last_lines=self._join(last), sugg_lines=self._join(sugg))]

    # ------------------------------------------------------------------ main turn
    def handle(self, text: str, confidence: float | None = None) -> dict:
        self.transcript.append({"speaker": "retailer", "text": text, "confidence": confidence, "time": oms.now_iso()})
        if self.closed:
            return self._reply([self._t("closed")])

        # 1. language: translate other Indian scripts with the LLM, otherwise normalise directly
        raw = text
        reg_script = None
        if has_regional_script(text):            # Tamil, Bengali, Odia: built-in word map, no LLM
            for code, rng in (("ta", "\u0B80-\u0BFF"), ("bn", "\u0980-\u09FF"), ("or", "\u0B00-\u0B7F")):
                if re.search(f"[{rng}]", text):
                    reg_script = code
                    break
            text = to_roman(text)
            self.transcript[-1]["understood_as"] = text
        elif has_other_indic_script(text):
            eng = llm.to_simple_english(text, self._context())
            if eng:
                text = eng
                self.transcript[-1]["understood_as"] = eng
            else:
                self.fails += 1
                return self._reply([self._t("not_understood")])
        norm = normalise(text)
        prev_lang = self.lang
        if reg_script and self.lang != reg_script and (self.state == "identity" or len(raw.split()) >= 2):
            self.lang = reg_script                # the retailer answered in Tamil, Bengali or Odia
            self.use_native = False
        elif self.lang in REG_AND and not reg_script:
            # the retailer asked for, or is clearly speaking, Hindi or English
            if re.search(r"\b(english|hindi)\b", norm):
                self.lang = "en" if "english" in norm.split() else "hi"
            else:
                # Latin or Devanagari speech in a Tamil, Bengali or Odia call: follow the retailer
                words = re.findall(r"[a-z]+", norm)
                en = sum(w in ENGLISH_MARKERS for w in words)
                hi = sum(w in HINDI_MARKERS for w in words) + (3 if re.search(r"[\u0900-\u097F]", raw) else 0)
                if en and en > hi:
                    self.lang = "en"
                elif hi and hi > en:
                    self.lang = "hi"
        elif not has_other_indic_script(raw):
            new_lang = detect_language(raw, norm, self.lang)
            if new_lang != self.lang or (self.use_native and re.search(r"[A-Za-zऀ-ॿ]", raw)):
                self.lang = new_lang
                if self.use_native and len(norm.split()) >= 2:
                    self.use_native = False
        parts: list[str] = []
        if self.lang != prev_lang and re.search(r"\b(english|hindi)\b", norm):
            parts.append(say("switch_en" if self.lang == "en" else "switch_hi", self.lang))
        elif self.lang != prev_lang and self.lang in REG_AND and prev_lang not in REG_AND and self.state != "identity":
            parts.append(say("switch_reg", self.lang))

        # 2. unclear speech: never guess
        if confidence is not None and confidence < 0.5:
            self.fails += 1
            if self.fails >= MAX_MISUNDERSTANDINGS + 1:
                return self._escalate_unclear()
            return self._reply(parts + [self._t("low_confidence")])

        p = parse(norm, self.cat, self.r.history, self.focus_family, self.focus_sku)
        I = p.intents
        has_items = bool(p.items)
        if self.lang != prev_lang and re.search(r"\b(english|hindi)\b", norm) and not has_items:
            I -= {"yes", "no", "done"}   # "speak in Hindi" is a language request, never an answer

        # 3. safety and consent first
        if "wrong_person" in I or (self.state == "identity" and "no" in I and "yes" not in I and not ({"busy", "human", "dnc"} & I) and not has_items):
            self._event("wrong_contact", f"Person said: {raw}")
            self._close("wrong_person")
            return self._reply(parts + [self._t("wrong_person")])
        if "dnc" in I:
            self._event("do_not_call", f"Retailer asked not to be called. Said: {raw}")
            self.r.do_not_call = True
            self._close("do_not_call")
            return self._reply(parts + [self._t("dnc")])

        handled = False
        # 4. escalations and notes that do not end the call
        if "human" in I:
            ev = self._event("escalation_human", f"Retailer asked for a sales representative. Said: {raw}")
            parts.append(self._t("human", tid=_spoken(ev["id"])))
            if self.cart:
                parts.append(self._t("anything_else"))
                self.pending = None
            else:
                parts.append(self._t("human_continue"))
                self.pending = {"type": "human_continue"}
            self.state = "ordering" if self.state == "identity" else self.state
            return self._reply(parts)
        if "complaint" in I:
            ev = self._event("complaint", f"Complaint about previous order. Said: {raw}")
            parts.append(self._t("complaint", tid=_spoken(ev["id"])))
            handled = True
            if self.state == "identity":
                self.state = "ordering"
            if not has_items and not self.cart:
                parts.append(self._t("complaint_continue"))
                self.pending = {"type": "complaint_continue"}
                return self._reply(parts)
        if "insight" in I:
            self._event("market_insight", f"Retailer mentioned competitor activity: {raw}")
            parts.append(self._t("insight_ack"))
            handled = True
            if not has_items and not self.cart:
                self._event("no_order", "Retailer stocked up; insight captured")
                parts.append(self._t("no_order_close", days=max(7, self.r.purchase_frequency_days // 2)))
                self._close("no_order_insight")
                return self._reply(parts)
        if "discount" in I:
            sku = next((it.sku for it in p.items if it.sku), None) or self.focus_sku
            self._event("discount_request", f"Asked for extra discount (not granted). Said: {raw}")
            if sku:
                pr = self.ds.products[sku]
                parts.append(self._t("discount", item=self.cat.say(sku), price=_money(pr.price), mrp=_money(pr.mrp)))
            else:
                parts.append(self._t("discount_generic"))
            handled = True
            if not has_items:
                if self.state == "confirm":
                    parts.append(self._summary())
                elif self.cart:
                    parts.append(self._t("anything_else"))
                return self._reply(parts)

        # 5. callbacks and refusals (only when the retailer is not ordering in the same breath)
        if "busy" in I and not has_items and self.state in ("identity", "pitch", "ordering") and not self.cart:
            when_iso, when_txt = self._parse_when(norm)
            self._event("callback", f"Retailer asked for a callback ({when_txt}). Said: {raw}", due_at=when_iso)
            parts.append(self._t("callback", when=when_txt))
            self._close("callback_scheduled")
            return self._reply(parts)
        if "not_interested" in I and not has_items and not self.cart and self.pending is None or (
                "not_interested" in I and not has_items and not self.cart and self.pending and self.pending["type"] in ("pitch", "complaint_continue", "human_continue")):
            self._event("no_order", f"Retailer declined. Said: {raw}")
            parts.append(self._t("not_interested"))
            self._close("no_order")
            return self._reply(parts)

        # 6. identity confirmed
        if self.state == "identity":
            if "yes" in I or has_items or "order_intent" in I or "price" in I:
                if not has_items:
                    parts.extend(self._pitch())
                    return self._reply(parts)
                self.state = "ordering"
            elif not handled:
                return self._not_understood(parts)

        # 7. price questions
        if "price" in I:
            skus = [it.sku for it in p.items if it.sku] or ([self.focus_sku] if self.focus_sku else [])
            if not skus:
                fam = next((it.family for it in p.items if it.family), None)
                skus = FAMILIES[fam]["skus"] if fam else []
            for s in skus[:3]:
                pr = self.ds.products[s]
                parts.append(self._t("price", item=self.cat.say(s), price=_money(pr.price), mrp=_money(pr.mrp)))
            if skus:
                self.focus_family = self.cat.family_of(skus[0])
                if len(skus) == 1:
                    self.focus_sku = skus[0]
                if not any(it.qty for it in p.items):
                    parts.append(self._t("ask_qty", item=self.cat.say(skus[0]) if len(skus) == 1 else FAMILIES[self.focus_family]["say"],
                                         unit="pieces" if self.lang == "en" else "pieces"))
                    if len(skus) == 1:
                        self.pending = {"type": "qty", "sku": skus[0]}
                    return self._reply(parts)

        # 8. pending clarification
        if self.pending:
            res = self._resolve_pending(p, norm, raw)
            if res is not None:
                parts.extend(res)
                return self._finish_turn(parts)

        # 9. confirmation step
        if self.state == "confirm":
            if has_items:
                for it in p.items:
                    parts.extend(self._apply(it))
                    if self.pending:
                        return self._reply(parts)
                parts.append(self._summary())
                return self._reply(parts)
            if "yes" in I and "no" not in I:
                return self._place(parts)
            if "no" in I or "done" not in I:
                self.state = "ordering"
                parts.append(self._t("confirm_change"))
                return self._reply(parts)

        # 10. order items
        if has_items:
            self.state = "ordering" if self.state in ("pitch", "identity") else self.state
            self.pending = None
            self.queue = list(p.items)
            parts.extend(self._drain_queue())
            return self._finish_turn(parts)

        # 11. "that's all" / plain yes-no in ordering
        if self.cart and re.search(r"\b(confirm|place|final|book)\b", p.norm):
            parts.append(self._summary())
            return self._reply(parts)
        if "repeat" in I and self.last_agent:
            return self._reply(parts + [self.last_agent])
        if "done" in I or ("no" in I and self.state == "ordering" and self.cart):
            return self._wrap_up(parts)
        if "yes" in I and self.state == "ordering" and self.cart:
            return self._reply(parts + [self._t("ask_more")])
        if "yes" in I and self.state == "ordering" and not self.cart:
            parts.extend(self._pitch() if not self.pitched else [self._t("ask_product")])
            return self._reply(parts)
        if handled:
            if self.cart or self.state == "ordering":
                parts.append(self._t("anything_else"))
            return self._reply(parts)
        if self.lang != prev_lang and parts:
            # Only a language change this turn: repeat the open question in the new language.
            if self.state == "pitch" and self.pitched:
                parts.extend(self._pitch())
            elif self.state == "identity":
                parts.append(self._t("greet", store=self.r.name))
            elif self.state == "confirm" and self.cart:
                parts.append(self._summary())
            else:
                parts.append(self._t("ask_more"))
            return self._reply(parts)
        return self._not_understood(parts)

    # ------------------------------------------------------------------ pending slots
    def _resolve_pending(self, p, norm: str, raw: str) -> list[str] | None:
        pd = self.pending
        I = p.intents
        t = pd["type"]
        nums = [int(float(x)) for x in re.findall(r"\b\d+(?:\.\d+)?\b", p.norm)]

        if t == "pitch":
            if p.items:
                return None  # handled as normal items
            if has_any(p.norm, SAME_AS_LAST):
                self.pending = None
                out = []
                for s in self.pitched:
                    out.extend(self._apply(ItemReq(family=self.cat.family_of(s.sku), sku=s.sku, qty=s.last_qty or s.qty)))
                return out
            if "yes" in I and "no" not in I:
                self.pending = None
                out = []
                for s in self.pitched:
                    out.extend(self._apply(ItemReq(family=self.cat.family_of(s.sku), sku=s.sku, qty=s.qty)))
                return out
            if "no" in I:
                self.pending = None
                self.state = "ordering"
                return [self._t("ask_product")]
            return None

        if t == "product":
            fam_items = [it for it in p.items if it.family]
            if fam_items:
                self.pending = None
                it = fam_items[0]
                if it.qty is None and pd.get("qty") and it.qty_kind == "exact":
                    it.qty = pd["qty"]
                    if it.need == "qty":
                        it.need = None
                self.queue = [it] + [x for x in p.items if x is not it]
                return self._drain_queue()
            return None

        if t in ("human_continue", "complaint_continue"):
            if p.items:
                self.pending = None
                return None
            if "yes" in I and "no" not in I:
                self.pending = None
                self.state = "ordering"
                return self._pitch() if not self.pitched else [self._t("ask_more")]
            if "no" in I or "done" in I:
                self.pending = None
                self._close("escalated_no_order" if t == "human_continue" else "complaint_no_order")
                return [self._t("human_close") if t == "human_continue" else self._t("not_interested")]
            return None

        if t == "family":
            fam = next((it.family for it in p.items if it.family), None)
            if fam:
                self.pending = None
                qty = pd.get("qty")
                it = next(it for it in p.items if it.family)
                if it.qty is None and qty:
                    it.qty = qty
                self.queue.insert(0, it)
                return self._drain_queue()
            return None

        if t == "size":
            fam = pd["family"]
            if len([it for it in p.items if it.sku or it.need == "size"]) >= 2 or any(it.family and it.family != fam for it in p.items):
                self.pending = None
                return None
            sizes = self.cat.sizes_in(p.norm)
            sku = None
            if sizes:
                sku = self.cat.sku_for_size(fam, sizes[-1][2])
            if not sku:
                for n in nums:
                    for s in FAMILIES[fam]["skus"]:
                        b = self.cat.base.get(s)
                        if b and b[1] == n:
                            sku = s
            if not sku and "yes" in I and pd.get("hint"):
                sku = pd["hint"]
            words = set(p.norm.split())
            if not sku and words & {"chhota", "chhoti", "small", "chota", "choti", "smaller"}:
                sku = min(FAMILIES[fam]["skus"], key=lambda s: self.cat.base[s][1])
            if not sku and words & {"bada", "badi", "big", "large", "bigger", "bara"}:
                sku = max(FAMILIES[fam]["skus"], key=lambda s: self.cat.base[s][1])
            if sku:
                self.pending = None
                qty = pd.get("qty")
                rem = [n for n in nums if not any(self.cat.base[s][1] == n for s in FAMILIES[fam]["skus"])]
                if rem and not qty:
                    qty = rem[-1]
                it = ItemReq(family=fam, sku=sku, qty=qty, qty_kind=pd.get("kind", "exact"), box_count=pd.get("box"))
                if qty is None and it.qty_kind == "exact":
                    it.need = "qty"
                self.queue.insert(0, it)
                return self._drain_queue()
            return None

        if t == "qty":
            sku = pd["sku"]
            if p.items and any(it.sku and it.sku != sku for it in p.items):
                self.pending = None
                return None
            if has_any(p.norm, SAME_AS_LAST) and sku in self.r.history:
                self.pending = None
                return self._apply(ItemReq(family=self.cat.family_of(sku), sku=sku, qty=self.r.history[sku].last_qty))
            if p.items and p.items[-1].qty_kind == "box":
                self.pending = None
                it = p.items[-1]
                it.sku, it.family = sku, self.cat.family_of(sku)
                return self._apply(it)
            if nums:
                self.pending = None
                q = nums[-1]
                if re.search(r"\bdozen\b", p.norm):
                    q *= 12
                return self._apply(ItemReq(family=self.cat.family_of(sku), sku=sku, qty=q))
            if "no" in I or "done" in I:
                self.pending = None
                return [self._t("cs_declined")] + self._wrap_up_parts()
            return [self._t("vague_qty", item=self.cat.say(sku), unit=self._unit(sku, 2))] if has_any(p.norm, ["kuch", "thoda", "few", "some", "zyada"]) else None

        if t == "box":
            sku, n = pd["sku"], pd["n"]
            if nums:
                self.pending = None
                if re.search(r"(box mein|per box|in a box|in one box|each box|ek box|1 box)", p.norm) and len(nums) >= 1:
                    per = nums[-1]
                    q = per * n
                else:
                    q = nums[-1]
                return self._apply(ItemReq(family=self.cat.family_of(sku), sku=sku, qty=q))
            return [self._t("box_clarify", n=n, unit=self._unit(sku, 2))]

        if t == "stock":
            sku, avail, rest = pd["sku"], pd["avail"], pd["rest"]
            if nums:
                self.pending = None
                return self._apply(ItemReq(family=self.cat.family_of(sku), sku=sku, qty=nums[-1]))
            if "yes" in I and "no" not in I:
                self.pending = None
                self.cart[sku] = avail
                self.focus_sku = sku
                self._event("backorder_followup", f"{rest} units of {self.cat.say(sku)} to follow when stock arrives",
                            due_at=(self.now + timedelta(days=3)).date().isoformat())
                return [self._t("added", item=self.cat.say(sku), qty=avail, unit=self._unit(sku, avail))]
            if "no" in I:
                self.pending = None
                return [self._t("cs_declined")]
            return None

        if t == "alt":
            sku, q = pd["sku"], pd["qty"]
            if nums:
                self.pending = None
                return self._apply(ItemReq(family=self.cat.family_of(sku), sku=sku, qty=nums[-1]))
            if "yes" in I and "no" not in I:
                self.pending = None
                return self._apply(ItemReq(family=self.cat.family_of(sku), sku=sku, qty=q))
            if "no" in I or "done" in I:
                self.pending = None
                return [self._t("cs_declined")]
            return None

        if t == "cross_sell":
            sku, q = pd["sku"], pd["qty"]
            if p.items and any((it.sku and it.sku != sku) or (it.family and it.family != self.cat.family_of(sku)) for it in p.items):
                self.pending = None
                self._summary_after_items = True
                return None
            if nums:
                self.pending = None
                out = self._apply(ItemReq(family=self.cat.family_of(sku), sku=sku, qty=nums[-1]))
                return out + ([] if self.pending else [self._summary()])
            if "yes" in I and "no" not in I:
                self.pending = None
                out = self._apply(ItemReq(family=self.cat.family_of(sku), sku=sku, qty=q))
                return out + ([] if self.pending else [self._summary()])
            if "no" in I or "done" in I or "not_interested" in I:
                self.pending = None
                return [self._t("cs_declined"), self._summary()]
            return None
        return None

    # ------------------------------------------------------------------ items
    def _drain_queue(self) -> list[str]:
        out = []
        while self.queue and not self.pending:
            it = self.queue.pop(0)
            out.extend(self._apply(it))
        return out

    def _apply(self, it: ItemReq) -> list[str]:
        if it.need == "family_unknown":
            self.pending = {"type": "product", "qty": it.qty}
            return [self._t("ask_product")]
        if it.need == "family":
            opts = ", ".join(FAMILIES[f]["say"] for f in it.brand_options[:4])
            brand = FAMILIES[it.brand_options[0]]["say"].split()[0] if it.brand_options else ""
            brand = "Set Wet" if brand == "Set" else brand
            self.pending = {"type": "family", "qty": it.qty}
            return [self._t("ask_family", brand=brand, opts=opts)]
        fam = it.family
        if it.need == "size" and fam and not it.size_hint:
            in_cart = [s for s in self.cart if self.cat.family_of(s) == fam]
            if len(in_cart) == 1:
                it.sku, it.need = in_cart[0], (None if (it.qty is not None or it.qty_kind != "exact" or it.op == "remove") else "qty")
        if it.need == "qty" and it.sku:
            it.need = None
        if it.need == "size":
            self.focus_family = fam
            hist = [s for s in FAMILIES[fam]["skus"] if s in self.r.history]
            hint = max(hist, key=lambda s: self.r.history[s].avg_monthly) if hist else None
            if len(hist) >= 2 and it.qty is None and it.qty_kind == "exact" and not it.size_hint:
                last = [self._item_line(s, self.r.history[s].last_qty) for s in hist]
                self.pending = {"type": "size", "family": fam, "qty": None, "kind": "exact", "box": None, "hint": hint}
                return [self._t("size_last", lines=self._join(last))]
            self.pending = {"type": "size", "family": fam, "qty": it.qty, "kind": it.qty_kind, "box": it.box_count, "hint": hint}
            out = [self._t("ask_size", family=FAMILIES[fam]["say"], sizes=self.cat.sizes_text(fam))]
            if hint:
                out.append(self._t("ask_size_hint", pack=self.ds.products[hint].pack))
            return out
        sku = it.sku
        self.focus_family, self.focus_sku = fam, sku
        if it.op == "remove":
            if sku and sku in self.cart:
                del self.cart[sku]
                return [self._t("removed", item=self.cat.say(sku))]
            if fam:
                gone = [s for s in list(self.cart) if self.cat.family_of(s) == fam]
                for s in gone:
                    del self.cart[s]
                if gone:
                    return [self._t("removed", item=FAMILIES[fam]["say"])]
            return []
        if it.qty_kind == "box":
            self.pending = {"type": "box", "sku": sku, "n": it.box_count}
            return [self._t("box_clarify", n=it.box_count, unit=self._unit(sku, 2))]
        if it.qty_kind == "same":
            h = self.r.history.get(sku)
            if h:
                it.qty = h.last_qty
            else:
                it.need = "qty"
        if it.qty_kind == "vague":
            self.pending = {"type": "qty", "sku": sku}
            out = [self._t("vague_qty", item=self.cat.say(sku), unit=self._unit(sku, 2))]
            if sku in self.r.history:
                out.append(self._t("ask_qty_last", last=self.r.history[sku].last_qty))
            return out
        if it.qty is None:
            self.pending = {"type": "qty", "sku": sku}
            out = [self._t("ask_qty", item=self.cat.say(sku), unit=self._unit(sku, 2))]
            if sku in self.r.history:
                out.append(self._t("ask_qty_last", last=self.r.history[sku].last_qty))
            return out
        qty = it.qty + (self.cart.get(sku, 0) if it.op == "inc" else 0)
        if qty <= 0:
            if sku in self.cart:
                del self.cart[sku]
                return [self._t("removed", item=self.cat.say(sku))]
            return []
        stock = self.ds.stock(self.r.distributor, sku)
        if stock <= 0:
            self._event("out_of_stock_demand", f"Asked for {qty} x {self.cat.say(sku)}; distributor {self.r.distributor} has 0")
            out = [self._t("oos", item=self.cat.say(sku))]
            alt = alternative_for(self.ds, self.cat, self.r, sku, self.cart)
            if alt:
                aq = min(qty, self.ds.stock(self.r.distributor, alt))
                self.pending = {"type": "alt", "sku": alt, "qty": aq}
                out.append(self._t("oos_alt", alt=self.cat.say(alt), price=_money(self.ds.products[alt].price), qty=aq, unit=self._unit(alt, aq)))
            else:
                out.append(self._t("oos_noalt"))
            return out
        if qty > stock:
            self.pending = {"type": "stock", "sku": sku, "avail": stock, "rest": qty - stock}
            return [self._t("over_stock", item=self.cat.say(sku), avail=stock, rest=qty - stock, unit=self._unit(sku, stock))]
        existed = sku in self.cart
        self.cart[sku] = qty
        if existed:
            return [self._t("updated", item=self.cat.say(sku), qty=qty, unit=self._unit(sku, qty))]
        self._added.append((sku, qty, self._t("litre_note", n=it.note) if it.note else ""))
        return [ADDED]

    def _finish_turn(self, parts: list[str]) -> dict:
        if self.closed:
            return self._reply(parts)
        if self.pending or self.state == "confirm":
            return self._reply(parts)
        if self.queue:
            parts.extend(self._drain_queue())
            if self.pending:
                return self._reply(parts)
        if self._summary_after_items and self.cart:
            self._summary_after_items = False
            parts.append(self._summary())
            return self._reply(parts)
        if self.cart:
            self.state = "ordering"
            parts.append(self._t("anything_else"))
        return self._reply(parts)

    # ------------------------------------------------------------------ closing steps
    def _wrap_up_parts(self) -> list[str]:
        if not self.cart:
            self._event("no_order", "Retailer had nothing to order")
            self._close("no_order")
            return [self._t("no_order_close", days=max(7, self.r.purchase_frequency_days // 2))]
        if not self.cross_sell_done:
            self.cross_sell_done = True
            s = cross_sell(self.ds, self.cat, self.r, self.cart)
            if s:
                self.state = "cross_sell"
                self.pending = {"type": "cross_sell", "sku": s.sku, "qty": s.qty}
                if "trade-up" in self.r.cross_sell.lower() and s.sku == "P001":
                    return [self._t("cs_tradeup", qty=s.qty)]
                if s.sku in self.r.history:
                    return [self._t("cs_history", item=self.cat.say(s.sku), last=s.last_qty, qty=s.qty, unit=self._unit(s.sku, s.qty))]
                return [self._t("cs_new", item=self.cat.say(s.sku), qty=s.qty, unit=self._unit(s.sku, s.qty))]
        return [self._summary()]

    def _wrap_up(self, parts: list[str]) -> dict:
        parts.extend(self._wrap_up_parts())
        return self._reply(parts)

    def _summary(self) -> str:
        self.state = "confirm"
        self.pending = None
        lines = [self._item_line(s, q) for s, q in self.cart.items()]
        total = sum(self.ds.products[s].price * q for s, q in self.cart.items())
        text = self._t("summary", lines=self._join(lines), total=_money(total))
        if is_high_value(self.r, total):
            text = self._t("high_value") + " " + text
        return text

    def _place(self, parts: list[str]) -> dict:
        lines = []
        for sku, q in self.cart.items():
            p = self.ds.products[sku]
            lines.append({"sku_id": sku, "brand": p.brand, "product": p.name, "pack_size": p.pack, "selling_unit": p.unit,
                          "quantity_units": q, "unit_price_inr": p.price, "line_value_inr": round(p.price * q, 2),
                          "mrp_inr": p.mrp, "stock_before_order": self.ds.stock(self.r.distributor, sku)})
        total = round(sum(l["line_value_inr"] for l in lines), 2)
        oid = _id("ORD")
        last_retailer = next((t["text"] for t in reversed(self.transcript) if t["speaker"] == "retailer"), "")
        self.order = {
            "order_id": oid, "created_at": oms.now_iso(), "channel": "AI_TELECALL", "call_id": self.call_id,
            "retailer_id": self.r.rid, "retailer_name": self.r.name, "city": self.r.city,
            "distributor_id": self.r.distributor, "language": self.lang_name,
            "lines": lines, "order_value_inr": total, "currency": "INR",
            "confirmation_status": "CONFIRMED_BY_RETAILER", "confirmation_utterance": last_retailer,
            "review_flag": "HIGH_VALUE_CHECK" if is_high_value(self.r, total) else None,
            "pricing_basis": "Distributor_Billing_Price_INR",
        }
        for l in lines:
            self.ds.reserve(self.r.distributor, l["sku_id"], l["quantity_units"])
        if self.persist:
            oms.save_order(self.order)
        self._event("order_placed", f"{oid}: {len(lines)} lines, value Rs {total:,.0f}")
        parts.append(self._t("placed", oid=_spoken(oid)))
        self._close("order_placed")
        return self._reply(parts)

    def _not_understood(self, parts: list[str]) -> dict:
        self.fails += 1
        if self.fails > MAX_MISUNDERSTANDINGS:
            return self._escalate_unclear()
        return self._reply(parts + [self._t("not_understood")])

    def _escalate_unclear(self) -> dict:
        self._event("escalation_unclear", f"{self.fails} unclear turns; human callback arranged")
        self._close("escalated_unclear")
        return self._reply([self._t("offer_human")])

    def _parse_when(self, norm: str) -> tuple[str, str]:
        now = self.now
        day = now.date()
        tomorrow = "kal" in norm.split() or "tomorrow" in norm
        if tomorrow:
            day = day + timedelta(days=1)
        hour = None
        m = re.search(r"(\d{1,2})\s*(baje|bje|pm|am|o clock|oclock|ke baad)", norm) or re.search(r"after (\d{1,2})", norm)
        if m:
            hour = int(m.group(1))
            if "am" not in norm and hour < 8:
                hour += 12
        elif re.search(r"\b(shaam|evening)\b", norm):
            hour = 17
        elif re.search(r"\b(subah|morning)\b", norm):
            hour = 10
        elif re.search(r"\b(dopahar|afternoon)\b", norm):
            hour = 13
        mh = re.search(r"(\d{1,2}) (ghante|hour|hours)", norm)
        if mh:
            dt = now + timedelta(hours=int(mh.group(1)))
        elif hour is not None:
            dt = datetime.combine(day, datetime.min.time()).replace(hour=min(hour, 20))
            if dt <= now:
                dt += timedelta(days=1)
        else:
            start = int(self.r.calling_window.split(":")[0]) if self.r.calling_window[:2].isdigit() else 17
            dt = datetime.combine(now.date(), datetime.min.time()).replace(hour=start)
            if dt <= now + timedelta(minutes=30):
                dt += timedelta(days=1)
        is_today = dt.date() == now.date()
        h12 = dt.hour % 12 or 12
        ampm = "AM" if dt.hour < 12 else "PM"
        if self.lang in REG_AND:
            txt = when_text(self.lang, is_today, h12)
        elif self.lang == "hi":
            txt = f"{'aaj' if is_today else 'kal'} {h12} baje"
        else:
            txt = f"{'today' if is_today else 'tomorrow'} at {h12} {ampm}"
        return dt.replace(second=0, microsecond=0).isoformat(), txt

    def _context(self) -> str:
        cart = ", ".join(f"{self.cat.say(s)} x{q}" for s, q in self.cart.items()) or "empty"
        return f"Selling Marico products (Parachute, Saffola, Livon, Set Wet, Nihar). Cart: {cart}. State: {self.state}."
