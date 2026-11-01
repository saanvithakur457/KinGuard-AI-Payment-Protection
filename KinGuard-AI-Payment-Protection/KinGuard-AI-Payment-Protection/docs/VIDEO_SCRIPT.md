# Demo video script (target 2:40, hard limit 3:00, English, public link)

Put the link in `docs/demo-video-link.txt`. Show PayPal and AI working, and name both out loud and on screen. Before recording: add your sandbox keys and AI key to `.env`, then **hide `.env` and clear your terminal** so no key is visible.

| Time | On screen | Say | Caption to show |
|---|---|---|---|
| 0:00 | Logo, title card | "Every family knows someone who nearly got scammed. KinGuard stops it before the money leaves." | **KinGuard: built with PayPal + AI** |
| 0:12 | Fake refund message from the pitch deck | "Urgency, a fake refund, a QR code. By the time you notice, it is too late." | |
| 0:25 | App header: both status dots show Connected | "KinGuard runs on two integrations: the Claude API for AI, and PayPal Sandbox for payments." | **AI: Claude API · Payments: PayPal Sandbox** |
| 0:35 | Click **Run integration self-test** and wait for the output | "One click makes a real AI call and creates a real PayPal Sandbox order." | **AI [OK] · PayPal [OK]** |
| 0:55 | Paste the grandson message, amount 500, tick the AI consent box, click Check | "Our rules flag the warning signs, and the AI second opinion adds what the rules missed." | **AI Shield** |
| 1:25 | Result: HIGH risk, signals, some tagged (AI), plain-language explanation | "Every warning comes with a reason a person can understand." | |
| 1:40 | Family Circle: cooling-off timer, pick Maya, Ask them to review | "High-risk payments pause, and a trusted person gets the final say." | **Family Circle** |
| 2:00 | Switch to a safe or verified request, click **I have verified**, PayPal buttons appear, pay with a sandbox buyer | "After verification, checkout runs through PayPal." | **PayPal JS SDK + Orders API** |
| 2:20 | Success message with order ID, then PayPal developer dashboard showing the sandbox transaction | "The server created and captured the order with the PayPal Orders API." | **PayPal Sandbox: COMPLETED** |
| 2:35 | Repo page: README, `.env` not listed, CI passing | "Run it in two minutes with run.sh. Our keys stay in environment variables, never in Git." | **github.com/<you>/KinGuard-AI-Payment-Protection** |
| 2:50 | Closing card | "KinGuard: pause, protect, together." | **PayPal + AI** |

Tips: record at 1080p, speak slowly, and say "PayPal" and "AI" each at least twice. Only claim what you show working. Mention that the Family Circle alert is saved in-app and not sent for real.
