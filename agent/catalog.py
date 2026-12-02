"""Maps what a retailer says ("Parachute chhota wala", "Saffola Gold 5 litre") to SKUs."""
from __future__ import annotations

import re

from .regional import UNIT as REG_UNIT

from .data import DataStore

# Product families: SKUs that differ only by pack size. Aliases are in normalised text form.
FAMILIES = {
    "parachute_oil": {"skus": ["P001", "P002", "P003"], "aliases": ["parachute coconut oil", "parachute oil", "parachute tel", "parachute"], "say": "Parachute"},
    "parachute_jasmine": {"skus": ["P004"], "aliases": ["advansed jasmine", "advanced jasmine", "jasmine", "chameli"], "say": "Parachute Advansed Jasmine"},
    "parachute_aloe": {"skus": ["P005"], "aliases": ["aloe vera", "aloevera", "aloe"], "say": "Parachute Advansed Aloe Vera"},
    "parachute_cream": {"skus": ["P016"], "aliases": ["parachute hair cream", "hair cream", "cream"], "say": "Parachute Hair Cream"},
    "saffola_gold": {"skus": ["P006", "P007"], "aliases": ["saffola gold", "gold"], "say": "Saffola Gold"},
    "saffola_active": {"skus": ["P008"], "aliases": ["saffola active", "active"], "say": "Saffola Active"},
    "saffola_masala_oats": {"skus": ["P011"], "aliases": ["masala oats", "masala oat"], "say": "Saffola Masala Oats"},
    "saffola_oats": {"skus": ["P009", "P010"], "aliases": ["saffola oats", "oats", "oat"], "say": "Saffola Oats"},
    "saffola_honey": {"skus": ["P019"], "aliases": ["saffola honey", "honey", "shahad"], "say": "Saffola Honey"},
    "saffola_pb": {"skus": ["P020"], "aliases": ["peanut butter", "peanut"], "say": "Saffola Peanut Butter"},
    "livon": {"skus": ["P012", "P013"], "aliases": ["livon serum", "livon", "serum"], "say": "Livon Serum"},
    "setwet_gel": {"skus": ["P014"], "aliases": ["setwet hair gel", "setwet gel", "hair gel", "gel"], "say": "Set Wet Hair Gel"},
    "setwet_deo": {"skus": ["P015"], "aliases": ["setwet deodorant", "setwet deo", "deodorant", "deo"], "say": "Set Wet Deodorant"},
    "nihar": {"skus": ["P017", "P018"], "aliases": ["nihar naturals", "nihar"], "say": "Nihar Naturals"},
}
# Brand words that point to several families: the agent must ask which one.
BRAND_ONLY = {
    "saffola": ["saffola_gold", "saffola_active", "saffola_oats", "saffola_masala_oats", "saffola_honey", "saffola_pb"],
    "setwet": ["setwet_gel", "setwet_deo"],
}
SMALL_WORDS = {"chhota", "chhoti", "chhote", "small", "smaller", "chota", "choti"}
BIG_WORDS = {"bada", "badi", "bade", "big", "bigger", "large", "bara", "bari"}

SIZE_RE = re.compile(r"(\d+(?:\.\d+)?) (ml|g|kg|litre)\b")
ALL_ALIASES = sorted(
    [(a, fid) for fid, f in FAMILIES.items() for a in f["aliases"]] + [(b, "BRAND:" + b) for b in BRAND_ONLY],
    key=lambda x: -len(x[0]),
)


def pack_to_base(pack: str) -> tuple[str, float] | None:
    """'500 ml' -> ('ml', 500); '1 litre' -> ('ml', 1000); '1 kg' -> ('g', 1000)."""
    m = re.match(r"\s*(\d+(?:\.\d+)?)\s*(ml|g|kg|litre|liter|l)\b", pack.lower())
    if not m:
        return None
    v, u = float(m.group(1)), m.group(2)
    if u in ("litre", "liter", "l"):
        return ("ml", v * 1000)
    if u == "kg":
        return ("g", v * 1000)
    return (u, v)


class Catalog:
    def __init__(self, ds: DataStore):
        self.ds = ds
        self.sku_family = {s: fid for fid, f in FAMILIES.items() for s in f["skus"]}
        self.base = {sku: pack_to_base(p.pack) for sku, p in ds.products.items()}

    def family_of(self, sku: str) -> str:
        return self.sku_family.get(sku, "")

    def find_families(self, t: str) -> list[tuple[int, str]]:
        """All product mentions as (position, family_id or 'BRAND:x'), longest alias wins."""
        taken = [False] * (len(t) + 1)
        found = []
        for alias, fid in ALL_ALIASES:
            for m in re.finditer(r"(?<![a-z])" + re.escape(alias) + r"(?![a-z])", t):
                if any(taken[m.start():m.end()]):
                    continue
                for i in range(m.start(), m.end()):
                    taken[i] = True
                found.append((m.start(), fid))
        found.sort()
        # "parachute" next to jasmine / aloe / cream refers to those, not to the coconut oil
        fams = [f for _, f in found]
        if "parachute_oil" in fams and any(f in fams for f in ("parachute_jasmine", "parachute_aloe", "parachute_cream")):
            found = [x for x in found if x[1] != "parachute_oil"]
        if any(f.startswith("BRAND:saffola") for f in fams) and any(f.startswith("saffola_") for f in fams):
            found = [x for x in found if x[1] != "BRAND:saffola"]
        if any(f.startswith("BRAND:setwet") for f in fams) and any(f.startswith("setwet_") for f in fams):
            found = [x for x in found if x[1] != "BRAND:setwet"]
        return found

    def sizes_in(self, t: str) -> list[tuple[int, int, tuple[str, float]]]:
        out = []
        for m in SIZE_RE.finditer(t):
            v, u = float(m.group(1)), m.group(2)
            base = ("ml", v * 1000) if u == "litre" else ("g", v * 1000) if u == "kg" else (u, v)
            out.append((m.start(), m.end(), base))
        return out

    def sku_for_size(self, family: str, base: tuple[str, float]) -> str | None:
        for sku in FAMILIES[family]["skus"]:
            if self.base.get(sku) == base:
                return sku
        return None

    def sizes_text(self, family: str) -> str:
        return " / ".join(self.ds.products[s].pack for s in FAMILIES[family]["skus"])

    def say(self, sku: str) -> str:
        p = self.ds.products[sku]
        return f"{FAMILIES[self.family_of(sku)]['say']} {p.pack}"

    def unit_word(self, sku: str, qty: int, lang: str) -> str:
        u = self.ds.products[sku].unit.lower()
        kind = "sachet" if "sachet" in u else "pack" if "pack" in u else "piece"
        if lang in REG_UNIT:
            return REG_UNIT[lang][kind]
        return kind if qty == 1 else kind + "s"
