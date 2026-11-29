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

Run the automated tests (19 workbook scenarios + 6 surprise scenarios + 4 model and safety checks):

```bash
python scripts/run_scenarios.py      # writes outputs/scenario_report.md
python scripts/plan_calls.py         # writes outputs/call_plan.csv
python scripts/ews_demo.py           # early warning simulation, docs/ews_chart.png (needs numpy, matplotlib)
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
| Recommendations | `agent/logic.py` + `agent/models.py`: Poisson stockout risk, newsvendor quantity, early warning | Same models with rates and lead times fitted per outlet from DMS data |
| Data | Excel workbook (`agent/data.py`) | DMS / SFA APIs, nightly stock and history sync |
| Order output | JSON + CSV in `outputs/`, mock OMS endpoint `/api/oms/orders` | Distributor DMS API with idempotent order IDs |

**Design rule:** the language model never decides SKUs, quantities, stock or prices. Those are handled by deterministic, tested rules, so every order can be traced and explained. The model is used only for language.

### Business logic

Every rule comes from a model in `agent/models.py` (standard library only).

- **When to call: stockout risk.** Demand for each product at an outlet is a Poisson process with rate λ = average monthly quantity / 30 per day. The shelf was filled with `last_qty` units `t` days ago and an order placed today arrives after L = 2 days, so P(stockout) = P(D(t + L) ≥ last_qty) = 1 − F(last_qty − 1; λ(t + L)). A product is due when this is at least 0.5. Retailers are ranked by expected lost sales, Σ price × E[(D(t + L) − last_qty)⁺], and called inside their preferred window. Do-not-call numbers are never dialled.
- **How much: newsvendor.** Order up to the smallest S with F(S; λ(R + L)) ≥ c_u / (c_u + c_o), where R is the buying cycle, c_u the retailer margin lost per unit short (20% of price) and c_o the cost of holding a unit for one cycle (30% a year). Subtract the expected shelf stock, max(0, last_qty − λt), and cap at distributor stock.
- **What to recommend:** up to three due products in stock at the retailer's own distributor, ranked by expected lost sales, with a boost for preferred brands.
- **When to cross-sell:** once per call, after the retailer says they are done, only if the data shows a cross-sell signal and the product is in stock. A "no" is accepted immediately.
- **When to escalate:** retailer asks for a person, complains, two unclear turns in a row, or the order is above 3x their typical value (flagged for review). Discount requests are never promised; they are logged for the sales team.
- **Who needs a visit: early warning.** A retailer drifting to a competitor behaves like a system approaching a fold bifurcation: before the switch it recovers more slowly from shocks (critical slowing down), so order variance and lag-1 autocorrelation rise. `ews_indicators` computes both with their Kendall trend for weekly order series; `scripts/ews_demo.py` shows the effect on a simulated outlet (alarm 44 days before the switch). The workbook only has last, previous and average quantities, so the prototype uses a drift score (value-weighted share of products whose last order is below both the previous and the average). Drift ≥ 0.25 raises a sales visit task at the start of the call; 8 of 100 retailers are flagged.
- **Line sizing at scale: Erlang C.** `lines_needed` sizes call channels so fewer than 5% of answered calls wait: 4,280 channels for the 2 lakh calls in the evening peak (see the scalability deck).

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
| `outputs/tasks_and_events.csv` | Callbacks, escalations, complaints, do-not-call, insights, back-orders, lost demand, early-warning visits |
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
agent/models.py        Poisson stockout risk, newsvendor, early warning signals, Erlang C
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
