# Submission text (copy into Devpost)

## Project name
KinGuard: AI Payment Protection

## Elevator pitch
KinGuard is the AI that stops a scam before the money leaves, then brings your family in when it matters, with checkout through PayPal Sandbox.

## Inspiration
Every family has someone who has been scammed or nearly scammed: a fake refund, a QR code trick, a "your grandson is in trouble" call. By the time people realise, the money is gone and shame stops them from telling anyone. We wanted a tool that works at the moment of payment, explains the risk in plain words, and keeps the person in control.

## What it does
KinGuard sits between a person and a payment, using **AI** and **PayPal**:

1. **AI Shield (Claude API).** The user pastes a suspicious message and an amount. Transparent rules flag urgency, impersonation, refund tricks, QR instructions and hard-to-trace payment methods. With the user's consent, an **AI second opinion from the Claude API** adds signals the rules missed, can raise the risk score, and explains the risk in calm, plain language with a safer next step.
2. **Family Circle.** For high-risk requests KinGuard pauses the payment with a cooling-off timer and offers a trusted-person review (Approve or Block). In this prototype the review is saved in-app and no real alert is sent.
3. **PayPal Sandbox checkout.** After verification the user pays with **PayPal JavaScript SDK buttons**, while our server creates and captures the order with the **PayPal Orders API** (Sandbox, test money).

A live status band in the app shows PayPal and AI as Connected, and a one-click **integration self-test** makes a real AI call and creates a real PayPal Sandbox order.

## How we built it
Python and Flask on the backend, with `services/` for the risk rules, the **Claude API** client and the **PayPal Orders API** client. SQLite stores trusted people and opt-in history (never the message text). The front end is plain HTML, CSS and JavaScript with accessible warning states (colour is always paired with text and icons). A Manifest V3 browser extension analyzes pasted text. Secrets live only in environment variables, and a CI step scans for committed keys.

## Challenges
- Making the AI useful but safe: it returns structured JSON, can only add signals and raise the score (never lower a rule-based warning), and treats the pasted message as untrusted data.
- Keeping keys off the client: the PayPal secret and AI key never leave the server.
- Explaining risk without shaming people.

## Accomplishments
Explainable warnings, a working Sandbox checkout flow, an AI second opinion with a safe fallback, a self-test that proves both integrations, tests, CI and a simulated demo anyone can try without keys.

## What we learned
People need a reason they understand, not just a red warning, and a trusted human in the loop makes protection feel supportive instead of controlling.

## What's next
Real family alerts (SMS or push), voice read-out for older users, more languages, and validating the rules against real scam datasets.

## Honest status
Prototype. Not production fraud detection and not independently security audited. Scores can be wrong. PayPal runs in Sandbox only.

## Built With
`python` `flask` `paypal-sandbox` `paypal-orders-api` `paypal-javascript-sdk` `claude-api` `anthropic` `sqlite` `javascript` `html5` `css3` `chrome-extension-manifest-v3` `gunicorn` `render` `github-actions`

## Try it out
- Code: https://github.com/<your-username>/KinGuard-AI-Payment-Protection
- Hosted simulated demo (no keys): https://claude.ai/artifact/5dxZXz1WQtpYj1oDaj31Xy
- Hosted app: _add your Render URL_
- Run locally: `./run.sh` (Windows: `run.bat`), then open http://127.0.0.1:5000

## Judges' checklist
- PayPal named in description, Built With and video: yes
- AI named in description, Built With and video: yes
- Run instructions in the repo: README, "For judges"
- Keys hidden: `.env` ignored, `scripts/check_secrets.py`, CI scan
