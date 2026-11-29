"""Rule-based understanding of retailer turns: intents and order items.

Kept deterministic on purpose: anything that touches SKUs, quantities or money is parsed
by rules that can be tested and explained. The optional LLM only translates other
languages into simple text that these rules understand.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .catalog import BIG_WORDS, BRAND_ONLY, FAMILIES, SMALL_WORDS, Catalog
from .text import has_any, words_to_digits

YES = ["haan", "haa", "han", "ha", "yes", "yeah", "yep", "ok", "okay", "theek hai", "thik hai", "theek", "thik",
       "sahi hai", "sahi", "confirm", "kar do", "kar dijiye", "kar dena", "place", "done", "bilkul", "sure",
       "ji haan", "haanji", "haan ji", "chalega", "perfect", "correct", "right", "go ahead", "bhej do",
       "bhej dijiye", "de do", "de dijiye", "accha", "acha", "achha", "hmm", "ji", "boliye", "bataiye", "speaking",
       "haan bolo", "yes please", "please do", "absolutely", "fine", "alright", "all right", "wahi bhej do"]
NO = ["nahi", "nahin", "no", "nope", "na", "mat", "nako", "not really", "dont", "don't"]
DONE = ["bas", "itna hi", "bas itna", "that's all", "thats all", "that is all", "nothing else", "aur kuch nahi",
        "no more", "enough", "bas yahi", "itna kaafi", "kuch aur nahi", "nothing more", "that will be all",
        "that's it", "thats it", "bas itna hi", "aur nahi", "nothing", "only this", "itna hi"]
BUSY = ["busy", "baad mein", "baad me", "later", "call back", "callback", "phir se call", "phir call",
        "dobara call karna", "abhi nahi", "abhi time nahi", "time nahi", "shaam ko", "kal call", "call karna",
        "call kijiye", "call me", "not now", "after some time", "thodi der", "ghante baad", "evening",
        "call later", "kal baat", "baad me baat", "baad mein baat", "call kar lena", "call kar dena", "call karo",
        "phone karna", "phone kar lena", "call me back", "ring me", "kal subah", "kal shaam"]
DNC = ["call mat", "phone mat", "do not call", "don't call", "dont call", "never call", "call nahi karna",
       "mat karna call", "dobara call mat", "band karo call", "stop calling", "no more calls", "call band",
       "phone mat karna", "phone nahi karna", "remove my number", "number hata"]
NOT_INTERESTED = ["nahi chahiye", "kuch nahi chahiye", "not interested", "no order", "order nahi", "stock full",
                  "stock hai", "maal hai", "maal pada", "sab hai", "zarurat nahi", "zaroorat nahi", "need nahi",
                  "don't need", "dont need", "no need", "not required", "nothing needed", "order nahi dena",
                  "abhi order nahi", "stocked up", "enough stock", "have stock", "already have"]
HUMAN = ["salesman", "sales man", "sales rep", "representative", "insaan", "human", "real person", "manager",
         "aadmi se", "kisi se baat", "sales officer", "officer", "executive", "person se", "sales wale",
         "salesperson", "sales person", "talk to someone", "person", "supervisor", "your senior"]
COMPLAINT = ["galat", "wrong", "complaint", "shikayat", "kam aaya", "kam aya", "kam aaye", "short", "damaged",
             "kharab", "toota", "tuta", "leak", "late aaya", "missing", "nahi aaya", "nahi aya", "defective",
             "expired", "incorrect", "galti", "mistake", "problem tha", "issue"]
WRONG_PERSON = ["wrong number", "galat number", "rong number", "not the shop", "this is not", "i am not",
                "main nahi hoon", "yeh nahi hai", "yahan nahi", "koi nahi", "ye dukaan nahi", "aap galat",
                "who is this", "kaun", "no such shop", "wrong person"]
DISCOUNT = ["discount", "chhoot", "chhut", "scheme", "rate kam", "kam karo", "kam kar do", "margin badha",
            "extra off", "offer do", "free", "bonus", "kuch kam", "price kam", "sasta", "cheaper", "less price"]
COMPETITOR = ["dabur", "emami", "bajaj", "patanjali", "fortune", "vatika", "clinic plus", "navratna",
              "keo karpin", "dhara", "sundrop", "gemini", "quaker", "kelloggs", "kellogg", "doosri company",
              "dusri company", "other company", "competitor", "dusre brand", "other brand", "competition"]
PROMO = ["scheme", "offer", "promotion", "discount", "deal", "free", "chhoot", "chhut", "margin"]
PRICE = ["rate", "price", "kitne ka", "kitne ki", "kitne mein", "daam", "keemat", "mrp", "cost", "kitna padega",
         "how much is", "how much does"]
REMOVE = ["hata do", "hata", "hatao", "remove", "cancel", "nikal do", "mat bhejo", "nahi chahiye", "drop"]
INCREMENT = ["more", "extra", "add", "aur bhi", "aur add", "zyada bhejo"]
VAGUE_QTY = ["few more", "thoda zyada", "thode zyada", "kuch zyada", "some more", "a few", "thoda", "thode",
             "kuch", "zyada", "more than last", "pehle se zyada", "jitna theek lage", "aap dekh lo",
             "you decide", "a bit more", "little more", "jitna sahi", "as usual"]
SAME_AS_LAST = ["same as last", "pichhli baar jitna", "pichhli baar wala", "pichhle baar jitna", "utna hi",
                "same quantity", "last time jitna", "pehle jitna", "same as before", "same as previous",
                "last time wala", "pichhli baar ki tarah", "jitna pichhli"]
REPEAT = ["repeat", "dobara bolo", "phir se boliye", "phir se bolo", "samjha nahi", "pardon", "kya bola",
          "kya kaha", "say again", "dobara boliye"]


TIME_WORDS = {"baje", "bje", "pm", "am", "oclock", "ghante", "ghanta", "hour", "hours", "minute", "minutes", "min",
              "mins", "din", "days", "day", "percent", "%", "tarikh", "date", "baj", "saal", "year", "years"}


@dataclass
class ItemReq:
    family: str | None = None
    sku: str | None = None
    qty: int | None = None
    qty_kind: str = "exact"       # exact | box | vague | same
    box_count: int | None = None
    op: str = "set"               # set | inc | remove
    need: str | None = None       # size | family | qty | None
    brand_options: list[str] = field(default_factory=list)
    size_hint: str | None = None  # small | big
    note: str = ""
    inherited: bool = False       # product taken from conversation context, not said in this segment


@dataclass
class Parse:
    intents: set[str]
    items: list[ItemReq]
    norm: str


def _split_segments(t: str) -> list[str]:
    parts = re.split(r"\s(?:aur|and|plus|also|tatha|as well as)\s|[,;+]", f" {t} ")
    return [p.strip() for p in parts if p and p.strip()]


def _subsplit_on_new_product(seg: str, cat: Catalog) -> list[str]:
    """'parachute 10 saffola gold 5' -> two segments, when a second product follows a quantity."""
    mentions = cat.find_families(seg)
    if len(mentions) < 2:
        return [seg]
    cuts = [0]
    for pos, _ in mentions[1:]:
        before = seg[cuts[-1]:pos]
        if re.search(r"\d", before):
            cuts.append(pos)
    cuts.append(len(seg))
    return [seg[a:b].strip() for a, b in zip(cuts, cuts[1:]) if seg[a:b].strip()]


def parse(norm: str, cat: Catalog, history: dict, focus_family: str | None, focus_sku: str | None) -> Parse:
    t = words_to_digits(norm)
    intents: set[str] = set()

    for name, phrases in [("dnc", DNC), ("human", HUMAN), ("wrong_person", WRONG_PERSON), ("busy", BUSY),
                          ("not_interested", NOT_INTERESTED), ("price", PRICE), ("repeat", REPEAT)]:
        if has_any(t, phrases):
            intents.add(name)
    if has_any(t, COMPETITOR) or (has_any(t, PROMO) and has_any(t, ["company", "brand", "wale", "dusre", "doosre", "other", "unka", "woh log", "they"])):
        intents.add("insight")
    elif has_any(t, DISCOUNT):
        intents.add("discount")
    if has_any(t, COMPLAINT) and "wrong_person" not in intents:
        intents.add("complaint")
    if has_any(t, DONE):
        intents.add("done")
    if has_any(t, YES):
        intents.add("yes")
    if has_any(t, NO):
        intents.add("no")
    if "dnc" in intents:
        intents.discard("busy")
    if re.search(r"\b(order|lena|chahiye|bhej|bhejo|send|need|want|de do|dijiye)\b", t):
        intents.add("order_intent")

    items: list[ItemReq] = []
    if not ({"dnc", "wrong_person"} & intents):
        segs = []
        for s in _split_segments(t):
            segs.extend(_subsplit_on_new_product(s, cat))
        seg_focus_family = focus_family
        for seg in segs:
            it = _parse_segment(seg, cat, history, seg_focus_family, focus_sku)
            if not it:
                continue
            prev = items[-1] if items else None
            # "Parachute 500 ml ka stock kam hai, 12 bhej do": a bare number completes the previous item
            if prev and it.inherited and prev.qty is None and prev.qty_kind == "exact" and prev.op == "set" \
                    and (it.qty is not None or it.qty_kind != "exact"):
                prev.qty, prev.qty_kind, prev.box_count = it.qty, it.qty_kind, it.box_count
                if prev.need == "qty":
                    prev.need = None
                continue
            items.append(it)
            if it.family:
                seg_focus_family = it.family
    # A bare "nahi chahiye" with no product is a refusal, not a remove request
    return Parse(intents, items, t)


def _parse_segment(seg: str, cat: Catalog, history: dict, focus_family: str | None, focus_sku: str | None) -> ItemReq | None:
    mentions = cat.find_families(seg)
    sizes = cat.sizes_in(seg)
    it = ItemReq()

    # numbers outside pack-size spans
    blocked = [(a, b) for a, b, _ in sizes]
    nums = []
    for m in re.finditer(r"\d+(?:\.\d+)?", seg):
        if any(a <= m.start() < b for a, b in blocked):
            continue
        after = seg[m.end():m.end() + 12].strip().split(" ")[0] if m.end() < len(seg) else ""
        if after in TIME_WORDS or seg[max(0, m.start() - 6):m.start()].strip().endswith(("after", "at")):
            continue  # "5 baje", "10 percent", "after 5": not quantities
        nums.append((m.start(), float(m.group()), after))

    words = set(re.findall(r"[a-z]+", seg))
    if words & SMALL_WORDS:
        it.size_hint = "small"
    elif words & BIG_WORDS:
        it.size_hint = "big"

    # ---- which family
    specific = [f for _, f in mentions if not f.startswith("BRAND:")]
    brands = [f.split(":", 1)[1] for _, f in mentions if f.startswith("BRAND:")]
    if specific:
        it.family = specific[-1]
    elif brands:
        opts = BRAND_ONLY[brands[-1]]
        bought = [f for f in opts if any(s in history for s in FAMILIES[f]["skus"])]
        it.brand_options = bought or opts
        it.need = "family"
    elif sizes:
        base = sizes[-1][2]
        if focus_family and cat.sku_for_size(focus_family, base):
            it.family = focus_family
        else:
            fams = [f for f in FAMILIES if cat.sku_for_size(f, base)]
            fams_hist = [f for f in fams if any(s in history for s in FAMILIES[f]["skus"])]
            if len(fams) == 1:
                it.family = fams[0]
            elif len(fams_hist) == 1:
                it.family = fams_hist[0]
            elif focus_family:
                it.family = focus_family
    elif nums and (focus_sku or focus_family):
        it.family = focus_family or cat.family_of(focus_sku)
        it.inherited = True
        if focus_sku and cat.family_of(focus_sku) == it.family:
            it.sku = focus_sku

    is_remove = has_any(seg, REMOVE) and (it.family or it.brand_options)
    vague = has_any(seg, VAGUE_QTY) and not has_any(seg, ["kuch nahi", "nothing"])
    same = has_any(seg, SAME_AS_LAST) or bool(re.search(r"\b(wahi|same)\b", seg) and not nums)

    if not (it.family or it.brand_options) and not nums:
        return None
    if not (it.family or it.brand_options) and nums and not focus_family and not focus_sku:
        it.need = "family_unknown"

    # ---- which SKU (pack size)
    if it.family and not it.sku:
        skus = FAMILIES[it.family]["skus"]
        if sizes:
            base = sizes[-1][2]
            sku = cat.sku_for_size(it.family, base)
            if sku:
                it.sku = sku
            elif base[0] == "ml" and base[1] >= 1000 and it.family in ("saffola_gold", "saffola_active"):
                # README unit rule: Saffola in 1-litre packs, so 10 litres = 10 units
                it.sku = cat.sku_for_size(it.family, ("ml", 1000.0))
                if not nums:
                    nums.append((0, base[1] / 1000, "litre"))
                    it.note = str(int(base[1] / 1000))
            else:
                it.need = "size"
        if not it.sku and len(skus) == 1:
            it.sku = skus[0]
        if not it.sku and not it.need:
            # bare pack value without a unit, e.g. "Parachute 500 wala 15"
            for i, (_, v, after) in enumerate(nums):
                for s in skus:
                    b = cat.base.get(s)
                    if b and (v == b[1] or (b[0] == "ml" and b[1] == 1000 and v == 1 and after == "litre")):
                        if len(nums) >= 2 or after in ("wala", "wali", "vala", "ml", "g"):
                            it.sku = s
                            nums.pop(i)
                            break
                if it.sku:
                    break
        if not it.sku and not it.need:
            it.need = "size"

    # ---- quantity
    if is_remove:
        it.op = "remove"
        if it.sku:
            it.need = None
        return it
    if has_any(seg, INCREMENT) and nums:
        it.op = "inc"
    if nums:
        _, v, after = nums[-1]
        if after == "box":
            it.qty_kind, it.box_count = "box", int(v)
        elif after == "dozen":
            it.qty = int(v * 12)
        else:
            it.qty = int(round(v))
        if len(nums) >= 2 and re.search(r"\b(nahi|not|no|instead|se|to|change)\b", seg):
            it.qty = int(round(nums[-1][1]))
    elif same:
        it.qty_kind = "same"
    elif vague:
        it.qty_kind = "vague"
    elif re.search(r"\bdozen\b", seg):
        it.qty = 12
    if it.qty is None and it.qty_kind == "exact" and not it.need:
        it.need = "qty"
    return it
