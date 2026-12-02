# Pehle

**A voice agent that calls a General Trade store before its shelf runs dry, takes the reorder in the retailer's own language, and posts a confirmed order to the distributor.**

*Pehle* is Hindi for "before". The agent calls before a product runs out, and raises a sales visit before a store drifts to a competitor. The voice on the phone is **Ira**. Every business decision behind her comes from a named, tested model.

Built for the Marico x IIT Madras IGNITE build challenge (AI-powered General Trade telecalling) by Pranay Saha, M.Tech Industrial Mathematics and Scientific Computing, IIT Madras. All data is the synthetic workbook supplied with the challenge.

| | |
|---|---|
| **Live demo** | **[pehle.onrender.com](https://pehle.onrender.com)** (free plan: first visit after a quiet spell takes about a minute to wake) |
| Tests | 32 of 32 pass: 19 workbook scenarios, 6 surprise scenarios, 3 regional-language calls, 4 model and safety checks |
| Languages | Built in, no language model: Hindi, Hinglish, English, **Tamil, Bengali, Odia**. Other regional languages through an optional language model layer |
| Voice | Two-way, hands-free, in the browser |
| Dependencies | Python 3.9+ and `openpyxl` (numpy and matplotlib only for the Drift Watch chart) |

---

## 1. Run it

```bash
pip install -r requirements.txt
python server.py
```

Open **http://localhost:8000** in Google Chrome or Microsoft Edge (Arc, Brave and Opera do not include browser speech recognition). Pick a store from the call plan, press **Start call**, then speak or type. R003 Friends Provisions (Hindi) is a good first call; R100 Sri Lakshmi Stores shows a Drift Watch flag.

```bash
python scripts/run_scenarios.py   # all 32 test scenarios -> outputs/scenario_report.md
python scripts/plan_calls.py      # today's call plan    -> outputs/call_plan.csv
python scripts/ews_demo.py        # Drift Watch chart    -> docs/ews_chart.png
```

**Tamil, Bengali and Odia** are built in (`agent/regional.py`): Ira speaks written Tamil, Bengali and Odia lines, and the retailer's words (yes, no, numbers in words or native digits, units, brands, busy, complaint, do-not-call) are mapped onto the same tested parser, so quantities never pass through a language model. Pick a store in one of these languages, or choose the call language next to **Start call**. Replies are spoken when the browser has a voice for that language (Microsoft Edge does).

**Other regional languages (optional).** Telugu, Kannada, Malayalam, Gujarati, Marathi and Assamese go through a language model, used only for translation:

```bash
export LLM_PROVIDER=gemini GEMINI_API_KEY=your_key      # or
export LLM_PROVIDER=openai OPENAI_API_KEY=your_key      # optional OPENAI_BASE_URL, OPENAI_MODEL
python server.py
```

On Windows use `set` instead of `export`.

---

## 2. The four models

The language model never decides SKUs, quantities, stock or prices. Those come from the models below (`agent/models.py`, standard library only), so every order traces back to a data point, a formula and a confirmed "yes".

| Model | Decision | Method |
|---|---|---|
| **Shelf Clock** | When to call, and whom first | Poisson stockout risk |
| **Fill Line** | How much to suggest | Newsvendor quantity |
| **Drift Watch** | Which store needs a person | Early warning signals (critical slowing down) |
| **Peak Pool** | How many lines at 5 lakh calls a day | Erlang C queue |

### Shelf Clock: when to call

Demand for a product at a store is a Poisson process with rate λ = average monthly quantity ÷ 30 per day. The shelf was filled with *q* units *t* days ago, and an order placed today arrives after L = 2 days.

```
P(stockout) = P(D(t + L) ≥ q) = 1 − F_Poisson(q − 1; λ(t + L))
```

A product is due when this is at least 0.5. Stores are ranked by expected lost sales if not called today, Σ price × E[(D(t + L) − q)⁺], and are called inside their preferred window. Example: R003 has 6 products due, a top risk of 94% and Rs 4,151 of sales at risk.

### Fill Line: how much

The agent suggests filling the shelf up to the demand level that balances the margin lost on a stockout (c_u, 20% of price) against the cost of holding an unsold unit for one cycle (c_o, 30% a year). From that it subtracts what is probably still on the shelf, and it never offers more than the distributor's stock.

```
Q = F⁻¹( c_u / (c_u + c_o) ; λ(R + L) ) − max(0, q − λt)
```

Example: Saffola Oats 1 kg at R003. The last order was 7; the critical ratio is 0.95, so Ira suggests 9.

### Drift Watch: who needs a visit

A store drifting to a competitor is modelled as a system close to a tipping point (a fold bifurcation), with competitor pressure *c(t)* rising slowly:

```
dx = [ r x (1 − x/K) − c(t) x² / (1 + x²) ] dt + σ dW
```

Before the switch, the store's sales recover more slowly from small shocks (critical slowing down), so the rolling variance and lag-1 autocorrelation of its sales rise. `ews_indicators` computes both, with a Kendall trend. In `scripts/ews_demo.py` the alarm fires 44 days before the drop (τ = 0.41 and 0.54).

The workbook has only last, previous and average quantities, not a weekly series. The prototype therefore uses a drift score: the value-weighted share of products whose last order is below both the previous and the average. A score of 0.25 or more raises a sales visit task when the call starts. Today 8 of 100 stores are flagged.

### Peak Pool: line sizing

The model finds the smallest number of channels *N* for a load *A* such that fewer than 5% of answered calls wait for a free channel: C(N, A) ≤ 5%. At the evening peak of 2 lakh calls this gives 4,280 channels, close to square-root staffing N ≈ A + 1.76√A. That is under 3% above the load, against a 25% rule of thumb. Details are in the scalability deck.

### Rules around the models

- **What to pitch:** up to three due products in stock at the store's own distributor, ranked by expected lost sales, with a boost for preferred brands.
- **When to cross-sell:** once, after the retailer says they are done, and only with a data signal and stock. One "no" ends it.
- **When to escalate:** the retailer asks for a person or complains, or two turns in a row are unclear. Orders above 3× the typical value are flagged for review. Discount requests are logged, never promised.

---

## 3. Conversation guardrails

- Confirms the store's identity before mentioning any purchase history.
- Never guesses. Unclear speech, vague quantities ("thoda zyada"), unknown box sizes and ambiguous pack sizes are always clarified.
- Never accepts more than the available stock. Offers what is available and logs a back-order for the rest.
- Never adds an out-of-stock SKU. Offers the closest in-stock alternative once and logs the lost demand.
- Reads back the full order with its value and needs an explicit yes before creating it.
- Honours do-not-call requests at once and blocks flagged numbers before dialling.

---

## 4. Architecture

| Layer | Prototype (built) | Production (Marico scale) |
|---|---|---|
| Telephony | Simulated call in the browser | Cloud telephony / SIP trunks with consent-based dialling |
| Speech to text | Browser Web Speech API (hi-IN, en-IN, ta-IN, ...) | Streaming Indic ASR tuned on brand names and pack sizes |
| Text to speech | Browser speech synthesis | Natural Indic voices, under 500 ms latency |
| Language model | Optional: translates 8 regional languages in and out | Same role; self-hosted translation for cost |
| Understanding | `agent/nlu.py`: products, pack sizes, quantities, 15 intents | Rules + small intent model trained on transcripts |
| Conversation | `agent/dialogue.py`: Ira's state machine | Same engine as a stateless service, session state in Redis |
| Decisions | `agent/models.py` + `agent/logic.py`: Shelf Clock, Fill Line, Drift Watch | Same models, with rates and lead times fitted per outlet |
| Data | Excel workbook (`agent/data.py`) | DMS / SFA APIs, nightly stock and history sync |
| Order output | JSON + CSV in `outputs/`; mock OMS endpoint `/api/oms/orders` | Distributor DMS API with idempotent order IDs |

---

## 5. Outputs

| File | Contents |
|---|---|
| `outputs/orders/ORD-*.json` | One structured order per confirmed call |
| `outputs/order_lines.csv` | Order lines in a flat format any DMS can import |
| `outputs/tasks_and_events.csv` | Callbacks, escalations, complaints, do-not-call, insights, back-orders, lost demand, Drift Watch visits |
| `outputs/transcripts/CALL-*.json` | Full transcript and final state of each call |
| `outputs/call_plan.csv` | Today's call plan: run-out risk, sales at risk, drift score, opening pitch |
| `outputs/scenario_report.md` | Pass or fail, with the full transcript, for every test scenario |

---

## 6. Project layout

```
server.py              web server and API (standard library only)
web/index.html         operator console with two-way voice
agent/models.py        Shelf Clock, Fill Line, Drift Watch, Peak Pool
agent/logic.py         call priority, pitch, cross-sell, escalation rules built on the models
agent/dialogue.py      Ira's call state machine
agent/nlu.py           intents, items, quantities
agent/text.py          Hindi / Hinglish / English normalisation, number words
agent/catalog.py       product and pack-size matching
agent/responses.py     what Ira says, in Hinglish and English
agent/regional.py      built-in Tamil, Bengali and Odia: word map in, written lines out
agent/llm.py           optional translation layer (Gemini or OpenAI-compatible)
agent/oms.py           order and task outputs
agent/data.py          workbook loader
scripts/               scenario tests, call planner, Drift Watch simulation
docs/                  Pehle_Solution_Presentation.pdf, Pehle_Scalability_Approach.pdf, slide sources
data/                  synthetic workbook
```

---

## 7. Notes on the data

- The README sheet says 20 call scenarios and 100 inventory rows. The workbook has 19 scenarios and 200 inventory rows (10 distributors × 20 SKUs). The loader reports these differences at start-up instead of failing.
- R001 Sharma Traders, the store in the brief's sample conversation, is flagged do-not-call, so Pehle blocks it. Use R003 or R002 for the demo.
- Quantities are in sellable units. Saffola Gold comes in 1-litre packs, so "10 litre" means 10 units, as the README sheet states.
- The margin, holding cost, lead time and per-call costs are planning assumptions, to be measured in the pilot.
