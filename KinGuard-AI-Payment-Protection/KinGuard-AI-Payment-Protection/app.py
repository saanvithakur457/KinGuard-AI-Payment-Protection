"""KinGuard Flask app. Wires the UI to the risk engine, AI, PayPal Sandbox and SQLite."""
import os
import time

from flask import Flask, jsonify, render_template, request, send_from_directory

import config
from database import db as database
from services import ai_service, paypal_service as paypal_client
from services.risk_analyzer import analyze, merge_ai

app = Flask(__name__)
database.init_db()


_HITS = {}


def rate_limited() -> bool:
    """Tiny per-IP limiter so a public demo cannot burn your AI or PayPal quota."""
    now, ip = time.time(), request.remote_addr or "?"
    recent = [t for t in _HITS.get(ip, []) if now - t < 60]
    limited = len(recent) >= config.RATE_LIMIT_PER_MINUTE
    if not limited:
        recent.append(now)
    _HITS[ip] = recent
    return limited


def _json_body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _amount(value) -> float:
    try:
        return min(max(float(value or 0), 0.0), config.MAX_AMOUNT)
    except (TypeError, ValueError):
        return 0.0


@app.after_request
def allow_extension_calls(response):
    # The browser extension popup calls /api/analyze from another origin.
    if request.path == "/api/analyze":
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
    return response


# ---------- pages ----------
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/demo")
def demo():
    """Self-contained simulated live demo (no real payments, AI calls or alerts)."""
    return send_from_directory(os.path.join(app.root_path, "templates"), "demo.html")


@app.route("/health")
def health():
    return jsonify({"ok": True})


# ---------- config for the frontend (public values only) ----------
@app.route("/api/config")
def public_config():
    return jsonify({
        "paypal_enabled": config.paypal_enabled(),
        "paypal_client_id": config.PAYPAL_CLIENT_ID if config.paypal_enabled() else "",
        "ai_enabled": config.ai_enabled(),
    })


@app.route("/api/status")
def status():
    """Which integrations are live. Never returns a secret."""
    return jsonify({
        "ai": {"configured": config.ai_enabled(), "provider": "Claude API (Anthropic)", "model": config.AI_MODEL},
        "paypal": {
            "configured": config.paypal_enabled(),
            "mode": "sandbox" if config.paypal_is_sandbox() else "BLOCKED: not a sandbox URL",
        },
    })


@app.route("/api/selftest", methods=["POST"])
def selftest():
    """Proves both integrations work: one real AI call and one real PayPal Sandbox order."""
    if rate_limited():
        return jsonify({"error": "Too many tests. Wait a minute and try again."}), 429

    sample = "URGENT: your refund is ready. Pay a $50 processing fee with gift cards and don't tell anyone."
    rules = analyze(sample, 50)
    out = {"sample": sample, "rules": {"level": rules["level"], "score": rules["score"]}}

    if not config.ai_enabled():
        out["ai"] = {"ok": False, "configured": False, "detail": "Not configured. Add AI_API_KEY to .env."}
    else:
        ai = ai_service.assess(sample, rules)
        out["ai"] = {"ok": bool(ai), "configured": True, "model": config.AI_MODEL,
                     "detail": ai["explanation"] if ai else "AI call failed, so KinGuard fell back to rules only."}

    if not config.paypal_enabled():
        out["paypal"] = {"ok": False, "configured": False, "detail": "Not configured. Add sandbox keys to .env."}
    else:
        try:
            order = paypal_client.create_order(1.00)
            out["paypal"] = {"ok": True, "configured": True, "order_id": order.get("id"),
                             "detail": "Created a PayPal Sandbox order for $1.00 (test money)."}
        except paypal_client.PayPalError as exc:
            out["paypal"] = {"ok": False, "configured": True, "detail": str(exc)}
    return jsonify(out)


# ---------- AI Shield ----------
@app.route("/api/analyze", methods=["POST"])
def analyze_route():
    body = _json_body()
    text = str(body.get("text", ""))[: config.MAX_MESSAGE_CHARS]
    amount = _amount(body.get("amount"))
    share_with_ai = bool(body.get("share_with_ai"))
    save_history = bool(body.get("save_history"))

    if not text.strip():
        return jsonify({"error": "Paste the message or payment request first."}), 400

    result = analyze(text, amount)

    if share_with_ai and config.ai_enabled():
        if rate_limited():
            return jsonify({"error": "Too many AI checks. Wait a minute and try again."}), 429
        result = merge_ai(result, ai_service.assess(text, result))

    if save_history:
        database.save_check(result, amount)

    return jsonify(result)


# ---------- Family Circle ----------
@app.route("/api/contacts", methods=["GET"])
def contacts_list():
    return jsonify(database.list_contacts())


@app.route("/api/contacts", methods=["POST"])
def contacts_add():
    body = _json_body()
    name = str(body.get("name", "")).strip()[:60]
    if not name:
        return jsonify({"error": "Enter a name for your trusted person."}), 400
    relation = str(body.get("relation", "")).strip()[:40]
    contact = str(body.get("contact", "")).strip()[:80]
    new_id = database.add_contact(name, relation, contact)
    return jsonify({"id": new_id, "name": name, "relation": relation, "contact": contact}), 201


@app.route("/api/contacts/<int:contact_id>", methods=["DELETE"])
def contacts_delete(contact_id):
    database.delete_contact(contact_id)
    return jsonify({"deleted": contact_id})


@app.route("/api/review-request", methods=["POST"])
def review_request():
    """Demo only: records a pending review. No real message is sent."""
    body = _json_body()
    try:
        contact_id = int(body.get("contact_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "Choose a trusted person first."}), 400
    contact = database.get_contact(contact_id)
    if not contact:
        return jsonify({"error": "That trusted person was not found."}), 404
    level = str(body.get("level", "high"))[:10]
    review_id = database.add_review(contact_id, level)
    return jsonify({"review_id": review_id, "name": contact["name"], "status": "pending (demo)"})


@app.route("/api/history")
def history():
    return jsonify(database.recent_checks())


# ---------- PayPal Sandbox ----------
@app.route("/api/create-order", methods=["POST"])
def create_order():
    amount = _amount(_json_body().get("amount"))
    if amount < 0.01:
        return jsonify({"error": "Enter an amount of at least 0.01 to use sandbox checkout."}), 400
    try:
        order = paypal_client.create_order(amount)
    except paypal_client.PayPalError as exc:
        return jsonify({"error": str(exc)}), 502
    return jsonify({"id": order.get("id")})


@app.route("/api/capture-order", methods=["POST"])
def capture_order():
    order_id = str(_json_body().get("order_id", "")).strip()
    if not order_id or not order_id.replace("-", "").isalnum():
        return jsonify({"error": "Missing or invalid order id."}), 400
    try:
        return jsonify(paypal_client.capture_order(order_id))
    except paypal_client.PayPalError as exc:
        return jsonify({"error": str(exc)}), 502


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1", port=int(os.getenv("PORT", "5000")))
