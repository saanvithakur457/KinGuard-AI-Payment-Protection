# KinGuard: AI Payment Protection

> **Pause. Protect. Together.** The AI that stops a scam before the money leaves, and brings your family in when it matters.

![PayPal](https://img.shields.io/badge/PayPal-Sandbox%20Orders%20API-1F4E9C)
![AI](https://img.shields.io/badge/AI-Claude%20API-FF7A59)
![Python](https://img.shields.io/badge/Python-Flask-0B1F3A)
![License](https://img.shields.io/badge/License-MIT-2BB673)

Built for the **PayPal AI Hackathon**.

## Built with PayPal and AI

| | What it does in KinGuard | Where in the code | How to see it work |
|---|---|---|---|
| **PayPal** (Sandbox) | After a payment request is verified, the user pays through **PayPal JS SDK buttons**. The server creates and captures the order with the **PayPal Orders API**. Test money only. | [`services/paypal_service.py`](services/paypal_service.py), [`static/js/main.js`](static/js/main.js), routes `/api/create-order` and `/api/capture-order` in [`app.py`](app.py) | Click **Run integration self-test**, or pay in step 3 with a sandbox buyer account |
| **AI** (Claude API) | **AI Shield** gives a second opinion on the pasted message: it adds signals the rules missed, raises the risk score when warranted, and explains the risk in plain language. | [`services/ai_service.py`](services/ai_service.py), merged in [`services/risk_analyzer.py`](services/risk_analyzer.py) | Tick "Let the AI helper read this message", then **Check before I pay**. AI-added signals are tagged `(AI)` |

The page header shows live status for both ("Connected" or "Not configured"), so you can always tell whether the real integrations are on.

## For judges: run it in 2 minutes

**Option A. No keys, nothing to install: simulated demo**
Open the hosted simulation: https://claude.ai/artifact/5dxZXz1WQtpYj1oDaj31Xy
It walks through a scam, the AI Shield, the Family Circle and a simulated sandbox checkout. It is a simulation: no real PayPal or AI calls.

**Option B. Run the real app (Mac, Linux, Windows)**

```bash
git clone https://github.com/<your-username>/KinGuard-AI-Payment-Protection.git
cd KinGuard-AI-Payment-Protection
./run.sh          # Windows: run.bat
```

Open http://127.0.0.1:5000. Without keys you get the rule-based Shield and the `/demo` simulation. With keys (below) you get live PayPal Sandbox and AI.

**Option C. Deploy your own hosted copy (free)**
Render reads [`render.yaml`](render.yaml): New > Blueprint > pick this repo > add the three secret variables. You get a public URL such as `https://kinguard.onrender.com`. Free instances sleep when idle, so open the link once before a demo.

> Hosted app URL: _add your Render URL here after deploying_

## Turn on the real PayPal Sandbox and AI

1. `cp .env.example .env` (the run scripts do this for you).
2. **PayPal:** developer.paypal.com > Apps & Credentials > **Sandbox** > create an app. Put the Client ID and Secret in `.env`.
3. **AI:** create a key in the Claude console (console.anthropic.com) and set `AI_API_KEY`. Change `AI_MODEL` if you prefer another model.
4. Restart. The header shows both as **Connected**. Click **Run integration self-test**: it makes one real AI call and creates one real PayPal Sandbox order.
5. Check a scam message **with an amount**, click **I have verified this request**, and pay with a sandbox buyer account from the PayPal developer dashboard.

## Your API keys stay hidden

- Keys live only in `.env` (listed in `.gitignore`) or in your host's environment variables. They are never in code, the browser, or the extension.
- The browser only receives the public sandbox client ID. The PayPal secret and AI key are used server-side in `services/`.
- `python scripts/check_secrets.py` fails if a key-like string or a tracked `.env` is found. It also runs in CI.
- A non-sandbox PayPal URL is refused in `config.py`.
- Before recording a video or taking screenshots, hide `.env` and your terminal history.

## How the files connect

```mermaid
flowchart TD
  IDX[templates/index.html] --> JS[static/js/main.js]
  JS --> APP[app.py]
  EXT[extension/popup.js] --> APP
  DEMO[templates/demo.html] -.simulation.- APP
  ENV[.env] --> CFG[config.py]
  CFG --> APP
  APP --> RISK[services/risk_analyzer.py]
  APP --> AI[services/ai_service.py]
  APP --> PP[services/paypal_service.py]
  APP --> DB[database/db.py]
  AI --> CLAUDE[(Claude API)]
  PP --> SBX[(PayPal Sandbox)]
  DB --> SQL[(SQLite file)]
  TESTS[tests + CI secret scan] --> RISK
```

More detail in [`docs/FLOWCHART.md`](docs/FLOWCHART.md).

## Folder map

```
KinGuard-AI-Payment-Protection/
├── app.py                    Flask routes: ties everything together
├── config.py                 Loads .env (secrets never in code)
├── requirements.txt          Runtime dependencies
├── requirements-dev.txt      + pytest
├── .env.example / .env       Key template / your local keys (never commit .env)
├── run.sh / run.bat          One-command setup and run
├── Procfile / render.yaml    Hosting config
├── templates/                index.html (app), demo.html (simulation at /demo)
├── static/                   css/style.css, js/main.js, images/kinguard-logo.png
├── services/
│   ├── risk_analyzer.py      Transparent scam rules + merge with AI
│   ├── ai_service.py         AI second opinion (Claude API)
│   └── paypal_service.py     PayPal Sandbox create / capture order
├── database/db.py            SQLite: trusted people, opt-in history
├── extension/                Chrome/Edge popup (Manifest V3)
├── scripts/check_secrets.py  Secret scanner
├── tests/                    test_ai.py, test_risk.py, test_paypal.py
├── .github/workflows/ci.yml  Tests + secret scan on every push
└── docs/                     FLOWCHART.md, DEVPOST_SUBMISSION.md, VIDEO_SCRIPT.md, screenshots/
```

## API

| Route | Purpose |
|---|---|
| `GET /api/status` | Which integrations are live (no secrets) |
| `POST /api/selftest` | Real AI call + real PayPal Sandbox order |
| `POST /api/analyze` | Rules check, plus AI second opinion if the user consents |
| `GET/POST/DELETE /api/contacts`, `POST /api/review-request` | Family Circle (review request is saved only, nothing is sent) |
| `POST /api/create-order`, `POST /api/capture-order` | PayPal Sandbox Orders API |
| `GET /demo`, `GET /health` | Simulated demo, health check |

## Browser extension

Start the server, open `chrome://extensions`, enable Developer mode, **Load unpacked**, and choose the `extension/` folder. The popup only analyzes text you paste.

## Tests

```bash
pip install -r requirements-dev.txt
python scripts/check_secrets.py
pytest -q
```

## Publish to GitHub

```bash
git init
python scripts/check_secrets.py        # must say "Safe to commit"
git add .
git status                             # confirm .env is NOT listed
git commit -m "KinGuard: AI payment protection with PayPal Sandbox and AI"
git branch -M main
git remote add origin https://github.com/<your-username>/KinGuard-AI-Payment-Protection.git
git push -u origin main
```

## Honest limitations

- Prototype, not production fraud detection. Not independently security audited. Risk scores can be wrong and never guarantee safety.
- The Family Circle saves a review request in-app only. It does not send real SMS or email alerts.
- PayPal runs in **Sandbox** only. The extension cannot pause external payments.
- PayPal and AI results are only live when you add your own keys.

## License

MIT. See [LICENSE](LICENSE).
