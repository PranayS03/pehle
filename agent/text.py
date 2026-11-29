"""Text normalisation for Hindi, Hinglish and English retailer speech.

Browser speech recognition in Hindi returns Devanagari, while typed input is usually
romanised Hinglish. Everything is mapped to one lowercase romanised form so a single
set of rules can understand both.
"""
from __future__ import annotations

import re

DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# Devanagari word -> romanised token. Numbers map straight to digits,
# except दो, which can mean "two" or "give" and is resolved later.
DEV_WORDS = {
    "हाँ": "haan", "हां": "haan", "हा": "haan", "जी": "ji", "नहीं": "nahi", "नही": "nahi", "ना": "na",
    "ठीक": "theek", "है": "hai", "हैं": "hai", "कर": "kar", "करो": "karo", "करें": "karein", "कीजिए": "kijiye",
    "कीजिये": "kijiye", "दीजिए": "dijiye", "दीजिये": "dijiye", "दे": "de", "दो": "do", "देना": "dena",
    "भेज": "bhej", "भेजो": "bhejo", "भेजिए": "bhejiye", "भेजना": "bhejna", "के": "ke", "का": "ka", "की": "ki",
    "और": "aur", "भी": "bhi", "पीस": "piece", "पीसेस": "pieces", "डिब्बा": "dibba", "डिब्बे": "dibbe",
    "बॉक्स": "box", "बक्सा": "box", "पेटी": "peti", "कार्टन": "carton", "दर्जन": "dozen", "लीटर": "litre",
    "एमएल": "ml", "ग्राम": "gram", "किलो": "kilo", "पैकेट": "packet", "बोतल": "bottle",
    "पैराशूट": "parachute", "पैराशूट्स": "parachute", "सफोला": "saffola", "सफ़ोला": "saffola",
    "गोल्ड": "gold", "लिवॉन": "livon", "लिवोन": "livon", "लिवान": "livon", "सीरम": "serum", "सेट": "set",
    "वेट": "wet", "जेल": "gel", "डियो": "deo", "डिओ": "deo", "डियोड्रेंट": "deodorant", "निहार": "nihar",
    "ओट्स": "oats", "मसाला": "masala", "हनी": "honey", "शहद": "shahad", "पीनट": "peanut", "बटर": "butter",
    "एक्टिव": "active", "जैस्मिन": "jasmine", "चमेली": "chameli", "एलोवेरा": "aloe", "एलो": "aloe",
    "क्रीम": "cream", "हेयर": "hair", "तेल": "tel", "नारियल": "nariyal", "छोटा": "chhota", "छोटी": "chhoti",
    "छोटे": "chhote", "बड़ा": "bada", "बड़ी": "badi", "बड़े": "bade", "वाला": "wala", "वाली": "wali",
    "पिछली": "pichhli", "पिछले": "pichhle", "बार": "baar", "बाद": "baad", "में": "mein", "व्यस्त": "busy",
    "बिजी": "busy", "शाम": "shaam", "सुबह": "subah", "दोपहर": "dopahar", "बजे": "baje", "कल": "kal",
    "फोन": "phone", "फ़ोन": "phone", "कॉल": "call", "मत": "mat", "शिकायत": "shikayat", "गलत": "galat",
    "ग़लत": "galat", "कम": "kam", "ज्यादा": "zyada", "ज़्यादा": "zyada", "थोड़ा": "thoda", "थोड़े": "thode",
    "कुछ": "kuch", "चाहिए": "chahiye", "स्टॉक": "stock", "रेट": "rate", "दाम": "daam", "कितने": "kitne",
    "कितना": "kitna", "कीमत": "keemat", "डिस्काउंट": "discount", "स्कीम": "scheme", "ऑफर": "offer",
    "कन्फर्म": "confirm", "ऑर्डर": "order", "आर्डर": "order", "हटा": "hata", "हटाओ": "hatao", "हटा दो": "hata do",
    "बदल": "badal", "सही": "sahi", "बिल्कुल": "bilkul", "बिलकुल": "bilkul", "अंग्रेजी": "english",
    "अंग्रेज़ी": "english", "इंग्लिश": "english", "हिंदी": "hindi", "सेल्समैन": "salesman", "आदमी": "aadmi",
    "इंसान": "insaan", "मैनेजर": "manager", "बात": "baat", "वही": "wahi", "जितना": "jitna", "उतना": "utna",
    "हाफ": "half", "आधा": "aadha", "धन्यवाद": "dhanyavaad", "नंबर": "number", "रॉन्ग": "wrong", "बस": "bas",
    "इतना": "itna", "ही": "hi", "अभी": "abhi", "मैं": "main", "हम": "hum", "आप": "aap", "बोल": "bol",
    "रहा": "raha", "रही": "rahi", "हूं": "hoon", "हूँ": "hoon", "यह": "yeh", "ये": "ye", "दुकान": "dukaan",
    "मंगवाना": "mangwana", "चाहिये": "chahiye", "लेना": "lena", "लूंगा": "lunga", "लेंगे": "lenge",
    "पहले": "pehle", "वापस": "wapas", "खराब": "kharab", "ख़राब": "kharab", "टूटा": "toota", "आया": "aaya",
    "आए": "aaye", "प्रमोशन": "promotion", "कंपनी": "company", "ठीक है": "theek hai",
}
DEV_NUMBERS = {
    "एक": "1", "तीन": "3", "चार": "4", "पांच": "5", "पाँच": "5", "छह": "6", "छः": "6", "छे": "6", "सात": "7",
    "आठ": "8", "नौ": "9", "दस": "10", "ग्यारह": "11", "बारह": "12", "तेरह": "13", "चौदह": "14",
    "पंद्रह": "15", "पन्द्रह": "15", "सोलह": "16", "सत्रह": "17", "अठारह": "18", "उन्नीस": "19", "बीस": "20",
    "पच्चीस": "25", "तीस": "30", "चालीस": "40", "पचास": "50", "साठ": "60", "सौ": "100",
}

# Romanised and English number words (Hindi "do" is handled separately).
NUM_WORDS = {
    "ek": 1, "one": 1, "teen": 3, "three": 3, "char": 4, "chaar": 4, "four": 4, "paanch": 5, "panch": 5,
    "paach": 5, "five": 5, "chhe": 6, "chah": 6, "chhah": 6, "che": 6, "six": 6, "saat": 7, "seven": 7,
    "aath": 8, "eight": 8, "nau": 9, "nine": 9, "das": 10, "ten": 10, "gyarah": 11, "eleven": 11,
    "barah": 12, "baarah": 12, "twelve": 12, "terah": 13, "thirteen": 13, "chaudah": 14, "fourteen": 14,
    "pandrah": 15, "pandra": 15, "fifteen": 15, "solah": 16, "sixteen": 16, "satrah": 17, "seventeen": 17,
    "atharah": 18, "eighteen": 18, "unnis": 19, "nineteen": 19, "bees": 20, "twenty": 20, "pachees": 25,
    "pachchis": 25, "tees": 30, "thirty": 30, "chalis": 40, "chaalis": 40, "forty": 40, "pachas": 50,
    "pachaas": 50, "fifty": 50, "sau": 100, "hundred": 100, "two": 2,
}

UNIT_WORDS_AFTER_DO = {
    "piece", "pieces", "pcs", "pc", "packet", "packets", "pack", "packs", "box", "boxes", "dibba", "dibbe",
    "peti", "carton", "cartons", "dozen", "darjan", "litre", "litres", "liter", "liters", "ltr", "bottle",
    "bottles", "sachet", "sachets", "kilo", "kg", "unit", "units",
}

HINDI_MARKERS = {
    "haan", "nahi", "hai", "ke", "ka", "ki", "kar", "dijiye", "bhej", "bhejo", "aur", "chahiye", "theek",
    "thik", "pichhli", "baar", "baad", "mein", "kitna", "kitne", "wala", "wali", "abhi", "bata", "bataiye",
    "dena", "karo", "karna", "ji", "bhai", "acha", "accha", "achha", "haa", "nahin", "kuch", "bas", "hum",
    "main", "aap", "dukaan", "stock", "kal", "shaam", "baje", "galat", "zyada", "thoda", "bilkul",
}
ENGLISH_MARKERS = {
    "the", "please", "send", "want", "need", "i", "we", "my", "is", "are", "can", "could", "would",
    "what", "how", "much", "many", "yes", "no", "okay", "this", "that", "of", "and", "for", "give",
    "order", "call", "later", "busy", "price", "it", "make", "change", "speak", "english", "sure",
}

DEVANAGARI_RE = re.compile(r"[ऀ-ॿ]")
OTHER_INDIC_RE = re.compile(r"[ঀ-෿]")  # Bengali, Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam


def has_other_indic_script(text: str) -> bool:
    return bool(OTHER_INDIC_RE.search(text))


def normalise(text: str) -> str:
    """Lowercase romanised form with digits, ready for rule-based parsing."""
    t = text.translate(DEV_DIGITS).replace("'", "").replace("\u2019", "")
    # Multi-word Devanagari phrases first
    for k in sorted([k for k in DEV_WORDS if " " in k], key=len, reverse=True):
        t = t.replace(k, f" {DEV_WORDS[k]} ")
    tokens = re.findall(r"[ऀ-ॿ]+|[A-Za-z]+|\d+(?:\.\d+)?|[^\sA-Za-z\dऀ-ॿ]", t)
    out = []
    for tok in tokens:
        if DEVANAGARI_RE.match(tok):
            out.append(DEV_NUMBERS.get(tok) or DEV_WORDS.get(tok) or tok)
        else:
            out.append(tok.lower())
    t = " ".join(out)
    t = re.sub(r"\s+", " ", t)
    # Common spelling variants
    t = re.sub(r"\b(mili ?litre|milliliter|millilitre|mls)\b", "ml", t)
    t = re.sub(r"\b(liter|litres|liters|ltr|ltrs|lit)\b", "litre", t)
    t = re.sub(r"\b(gm|gms|grams|gram)\b", "g", t)
    t = re.sub(r"\b(kilo|kgs)\b", "kg", t)
    t = re.sub(r"\b(pcs|pc|peices|pieces|piece|packets|packet|bottles|bottle|units|unit|nag)\b", "piece", t)
    t = re.sub(r"\b(boxes|box|dibbe|dibba|dabba|dabbe|peti|carton|cartons)\b", "box", t)
    t = re.sub(r"\b(darjan|dozens)\b", "dozen", t)
    t = re.sub(r"\bset ?wet\b", "setwet", t)
    t = re.sub(r"\b(half|aadha|adha) dozen\b", "6 piece", t)
    t = re.sub(r"\b(half|aadha|adha) litre\b", "500 ml", t)
    t = re.sub(r"(\d)\s*(ml|g|kg|litre|l|lt)\b", r"\1 \2", t)
    t = re.sub(r"(\d) (l|lt)\b", r"\1 litre", t)
    return t.strip()


def words_to_digits(t: str) -> str:
    """Replace number words with digits. 'do' becomes 2 only next to a unit or after ke/ka/ki."""
    toks = t.split()
    out = []
    for i, tok in enumerate(toks):
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        prev = toks[i - 1] if i > 0 else ""
        if tok in NUM_WORDS:
            if tok == "one" and nxt in {"more", "of"}:
                out.append(tok)
                continue
            out.append(str(NUM_WORDS[tok]))
        elif tok == "do" and (nxt in UNIT_WORDS_AFTER_DO or prev in {"ke", "ka", "ki"} and nxt not in {"na", "ji"}):
            out.append("2")
        elif tok == "a" and nxt == "dozen":
            out.append("1")
        else:
            out.append(tok)
    t = " ".join(out)
    # "das 5" style tens + units are rare in speech; handle "bees paanch" -> 25 only for explicit pairs
    return t


def detect_language(raw: str, norm: str, current: str) -> str:
    """Return 'en' or 'hi' for this turn; keeps the current language if unclear."""
    if DEVANAGARI_RE.search(raw):
        return "hi"
    words = re.findall(r"[a-z]+", norm)
    if not words:
        return current
    hi = sum(w in HINDI_MARKERS for w in words)
    en = sum(w in ENGLISH_MARKERS for w in words)
    if "english" in words and any(w in words for w in ("speak", "talk", "mein", "me", "baat", "in")):
        return "en"
    if "hindi" in words and any(w in words for w in ("speak", "talk", "mein", "me", "baat", "in")):
        return "hi"
    if en >= 2 and en > hi:
        return "en"
    if hi >= 1 and hi >= en:
        return "hi"
    return current


def has_any(t: str, phrases) -> bool:
    for p in phrases:
        if re.search(r"(?<![a-z])" + re.escape(p) + r"(?![a-z])", t):
            return True
    return False
