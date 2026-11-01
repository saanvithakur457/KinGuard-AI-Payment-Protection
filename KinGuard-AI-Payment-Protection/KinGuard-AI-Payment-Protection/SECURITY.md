# Security notes

- **No secrets in Git.** API keys and PayPal credentials live only in `.env` (ignored by Git) or in your host's environment variables.
- `python scripts/check_secrets.py` runs locally and in CI and fails if a key-like string or a tracked `.env` is found.
- PayPal is **Sandbox only**: a non-sandbox `PAYPAL_BASE_URL` is refused in `config.py`.
- The PayPal client **secret** and the AI key are used only on the server (`services/`). The browser receives only the public sandbox client ID.
- Pasted messages are never stored. Opt-in history keeps only level, score, signal names and amount.
- AI and self-test calls are rate limited per IP.
- This is a hackathon prototype, not production fraud detection, and has not been independently security audited.

If you ever commit a key by mistake: revoke it in the PayPal or AI console first, then remove it from Git history.
