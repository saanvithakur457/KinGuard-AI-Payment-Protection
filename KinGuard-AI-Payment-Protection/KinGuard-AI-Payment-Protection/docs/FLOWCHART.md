# KinGuard file flowchart

## Runtime: how the files call each other

```mermaid
flowchart TD
  subgraph Browser
    IDX[templates/index.html]
    JS[static/js/main.js<br/>UI + PayPal buttons]
    CSS[static/css/style.css]
    EXT[extension/popup.js]
    DEMO[templates/demo.html<br/>simulated demo]
  end
  IDX --> JS
  IDX --> CSS
  JS -->|/api/*| APP[app.py]
  EXT -->|/api/analyze| APP
  ENV[.env secrets] --> CFG[config.py]
  CFG --> APP
  APP --> RISK[services/risk_analyzer.py]
  APP --> AI[services/ai_service.py]
  APP --> PP[services/paypal_service.py]
  APP --> DB[database/db.py]
  AI --> CLAUDE[(Claude API)]
  PP --> SBX[(PayPal Sandbox)]
  DB --> SQL[(kinguard.db)]
```

## One request, end to end

```mermaid
sequenceDiagram
  participant U as User (browser)
  participant A as app.py
  participant R as risk_analyzer
  participant AI as ai_service (Claude API)
  participant P as paypal_service (PayPal Sandbox)
  U->>A: POST /api/analyze (message, amount, consent)
  A->>R: analyze() rules
  A->>AI: assess() second opinion (only with consent)
  AI-->>A: structured signals + explanation
  A->>R: merge_ai()
  A-->>U: level, score, reasons, next step
  U->>U: Family Circle cooling-off, trusted person decides
  U->>A: POST /api/create-order
  A->>P: create order (Sandbox)
  U->>A: POST /api/capture-order
  A->>P: capture order
  A-->>U: COMPLETED (test money)
```

## Order to add the files (so every step runs)

1. `requirements.txt`, `requirements-dev.txt`, `.gitignore`, `.env.example`, `LICENSE`
2. `config.py`
3. `services/__init__.py`, `services/risk_analyzer.py`, `tests/test_risk.py`
4. `database/__init__.py`, `database/db.py`
5. `services/ai_service.py`, `tests/test_ai.py`
6. `services/paypal_service.py`, `tests/test_paypal.py`
7. `app.py`
8. `templates/index.html`, `static/css/style.css`, `static/js/main.js`, `static/images/kinguard-logo.png`
9. `templates/demo.html`
10. `extension/manifest.json`, `popup.html`, `popup.js`
11. `scripts/check_secrets.py`, `.github/workflows/ci.yml`
12. `run.sh`, `run.bat`, `Procfile`, `render.yaml`
13. `README.md`, `SECURITY.md`, `docs/`
