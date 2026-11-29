"""Optional language-model layer: translation in and out of regional languages.

Design rule: the LLM never decides SKUs, quantities, stock or prices. It only
1) turns a retailer's Tamil / Telugu / Bengali / ... utterance into simple English, and
2) translates the agent's already-decided reply into the retailer's language.
The deterministic engine does everything else, so orders stay auditable.

Works with Google Gemini (free tier available) or any OpenAI-compatible endpoint.
Set environment variables before starting the server:
  LLM_PROVIDER=gemini   GEMINI_API_KEY=...   (optional GEMINI_MODEL, default gemini-2.5-flash)
  LLM_PROVIDER=openai   OPENAI_API_KEY=...   (optional OPENAI_BASE_URL, OPENAI_MODEL)
Without these, the agent runs fully offline in Hindi, Hinglish and English.
"""
from __future__ import annotations

import json
import os
import urllib.request

TIMEOUT = 12


def provider() -> str | None:
    p = os.environ.get("LLM_PROVIDER", "").lower().strip()
    if p == "gemini" and os.environ.get("GEMINI_API_KEY"):
        return "gemini"
    if p == "openai" and os.environ.get("OPENAI_API_KEY"):
        return "openai"
    return None


def enabled() -> bool:
    return provider() is not None


def _post(url: str, body: dict, headers: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode())


def _complete(system: str, user: str) -> str:
    p = provider()
    if p == "gemini":
        model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={os.environ['GEMINI_API_KEY']}"
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": 0.2},
        }
        out = _post(url, body, {})
        return out["candidates"][0]["content"]["parts"][0]["text"].strip()
    if p == "openai":
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        body = {"model": model, "temperature": 0.2,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        out = _post(f"{base}/chat/completions", body, {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"})
        return out["choices"][0]["message"]["content"].strip()
    raise RuntimeError("No LLM configured")


def to_simple_english(utterance: str, context: str) -> str | None:
    """Translate a retailer turn into short plain English, keeping numbers, units and product names exact."""
    if not enabled():
        return None
    system = (
        "You translate what an Indian shopkeeper says on a sales call into short, plain English. "
        "Keep every number, pack size and unit exactly (ml, litre, g, kg, pieces, boxes, dozen). "
        "Keep brand names: Parachute, Saffola, Livon, Set Wet, Nihar. Do not add anything. "
        "Output only the English sentence."
    )
    try:
        return _complete(system, f"Conversation context: {context}\nShopkeeper said: {utterance}")
    except Exception:
        return None


def translate_reply(text: str, language: str) -> str | None:
    """Translate the agent's reply into the retailer's language in a warm, natural shopkeeper register."""
    if not enabled():
        return None
    system = (
        f"Translate this sales assistant message into natural spoken {language}, as a polite Indian sales caller "
        "would say it to a shopkeeper. Keep brand names, numbers, pack sizes, prices and order IDs exactly. "
        "Use the native script. Output only the translation."
    )
    try:
        return _complete(system, text)
    except Exception:
        return None
