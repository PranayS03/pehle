# Marico AI Sales Caller: General Trade telecalling prototype

An AI sales agent that calls a General Trade retailer, confirms who it is speaking to, suggests a reorder from purchase history, checks distributor stock, takes the order in Hindi, Hinglish or English, reads it back, gets an explicit "yes" and writes a structured order for the distributor's order management system.

Built for the Marico x IIT Madras build challenge. All data is the synthetic workbook supplied with the challenge.

## Run it in 2 minutes

You need Python 3.9 or newer and Chrome or Edge (for voice).

```bash
pip install -r requirements.txt
python server.py
```

Open **http://localhost:8000**, pick a retailer from the call plan, press **Start call** and talk using the mic, or type. Hindi retailers work best for the demo, for example R003 Friends Provisions.

Run the automated tests (19 workbook scenarios + 6 surprise scenarios + 2 extra):

```bash
python scripts/run_scenarios.py      # writes outputs/scenario_report.md
python scripts/plan_calls.py         # writes outputs/call_plan.csv
```

## Regional languages (optional)

Without any API key the agent works fully offline in Hindi (Devanagari or romanised), Hinglish and English. For Tamil, Telugu, Kannada, Malayalam, Bengali, Gujarati, Marathi, Odia and Assamese, switch on the language model layer:

```bash
# Google Gemini (has a free tier)
export LLM_PROVIDER=gemini GEMINI_API_KEY=your_key
# or any OpenAI-compatible API
export LLM_PROVIDER=openai OPENAI_API_KEY=your_key   # optional OPENAI_BASE_URL, OPENAI_MODEL
python server.py
```

On Windows use `set LLM_PROVIDER=gemini` and so on.

## How it works

| Layer | Prototype | Production choice |
|---|---|---|
| Telephony | Browser (simulated call) | SIP trunk / cloud telephony (Exotel, Plivo, Twilio) with consent-based dialling |
| Speech to text | Browser Web Speech API (hi-IN, en-IN, ta-IN, ...) | Streaming Indic ASR (e.g. Sarvam, Google Chirp, AI4Bharat IndicConformer) |
| Text to speech | Browser speech synthesis | Natural Indic TTS voices with low latency |
| Language model | Optional: translates regional languages in and out | Same role, plus a fine-tuned small model for intent fallback |
| Conversation logic | `agent/dialogue.py` state machine | Same, as a stateless service with Redis session state |
| Understanding | `agent/nlu.py` rules: products, pack sizes, quantities, intents | Rules + LLM fallback for unseen phrasing |
| Recommendations | `agent/logic.py` rules on purchase history | Rules first, then a learned model per outlet cluster |
| Data | Excel workbook (`agent/data.py`) | DMS / SFA APIs, nightly stock and history sync |
| Order output | JSON + CSV in `outputs/`, mock OMS endpoint `/api/oms/orders` | Distributor DMS API with idempotent order IDs |

**Design rule:** the language model never decides SKUs, quantities, stock or prices. Those are handled by deterministic, tested rules, so every order can be traced and explained. The model is used only for language.

### Business logic

- **When to call:** a product is due when days since its last order reach 80% of the retailer's buying cycle. Retailers are ranked by the value of products due, called inside their preferred window, and never called if flagged do-not-call.
- **What to recommend:** due products that are in stock at the retailer's own distributor, ranked by expected value, with a boost for preferred brands. At most three in the opening.
- **How much:** average of the last order and one buying cycle's usual quantity (average monthly quantity x cycle / 30), capped at available stock.
- **When to cross-sell:** once per call, after the retailer says they are done, only if the data shows a cross-sell signal and the product is in stock. A "no" is accepted immediately.
- **When to escalate:** retailer asks for a person, complains, two unclear turns in a row, or the order is above 3x their typical value (flagged for review). Discount requests are never promised; they are logged for the sales team.

### Safety rules built in

- Confirms the retailer's identity before mentioning any purchase history.
- Never guesses: unclear speech, vague quantities ("thoda zyada"), unknown box sizes and ambiguous pack sizes are always clarified.
- Never accepts more than available stock; offers the available quantity and logs a follow-up for the rest.
- Never adds an out-of-stock SKU; offers the closest in-stock alternative once.
- Reads back the full order with value and needs an explicit yes before creating it.
- Respects do-not-call requests immediately and blocks flagged numbers before dialling.

## Outputs

| File | What it is |
|---|---|
| `outputs/orders/ORD-*.json` | One structured order per confirmed call |
| `outputs/order_lines.csv` | Order lines in a flat format any DMS can import |
| `outputs/tasks_and_events.csv` | Callbacks, escalations, complaints, do-not-call, insights, back-orders, lost demand |
| `outputs/transcripts/CALL-*.json` | Full transcript and final state of each call |
| `outputs/call_plan.csv` | Today's prioritised call list with the opening pitch |
| `outputs/scenario_report.md` | Pass/fail report with full transcripts for every test scenario |

## Project layout

```
server.py              web server and API (standard library only)
web/index.html         operator console with two-way voice
agent/data.py          loads the workbook
agent/text.py          Hindi / Hinglish / English normalisation, number words
agent/catalog.py       product and pack-size matching
agent/nlu.py           intents, items, quantities
agent/logic.py         call priority, recommendations, cross-sell, escalation rules
agent/dialogue.py      the call state machine
agent/responses.py     what the agent says, in Hinglish and English
agent/llm.py           optional translation layer (Gemini or OpenAI-compatible)
agent/oms.py           order and task outputs
scripts/               scenario tests and call planning
data/                  synthetic workbook
```

## Notes on the data

- The README sheet says 20 call scenarios and 100 inventory rows; the workbook has 19 scenarios and 200 inventory rows (10 distributors x 20 SKUs). The loader reports these differences at start-up instead of failing.
- R001 Sharma Traders, the retailer used in the brief's sample conversation, is flagged do-not-call, so the agent blocks it. Use R003 or R002 for the demo.
- Quantities are in sellable units; Saffola Gold is in 1-litre packs, so "10 litre" means 10 units, as the README sheet states.
