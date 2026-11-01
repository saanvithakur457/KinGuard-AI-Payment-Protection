"""Rule-based scam signal checker.

Transparent on purpose: every point in the score comes from a named signal
with a plain-language reason, so users can learn to spot scams themselves.
This is NOT production fraud detection. A low score never guarantees safety.
"""
import re

HIGH_THRESHOLD = 55
CAUTION_THRESHOLD = 25
HIGH_RISK_COOLING_OFF_SECONDS = 600  # 10 minutes

SIGNALS = [
    {
        "id": "urgency",
        "label": "Urgency pressure",
        "why": "Scammers rush you so you have no time to think or ask anyone.",
        "pattern": r"\b(urgent(ly)?|immediately|right now|act now|asap|last chance|within \d+ ?(minutes?|mins?|hours?))\b",
        "points": 25,
    },
    {
        "id": "threat",
        "label": "Threat or fear",
        "why": "Real banks and offices do not threaten arrest or account closure over chat or phone.",
        "pattern": r"\b(arrest(ed)?|police|legal action|lawsuit|account (will be )?(closed|suspended|blocked|frozen)|penalty|warrant)\b",
        "points": 25,
    },
    {
        "id": "refund",
        "label": "Refund or overpayment trick",
        "why": "'We overpaid you, send the difference back' is a classic way to steal real money.",
        "pattern": r"\b(refund|overpaid|overpayment|send back the difference|sent too much)\b",
        "points": 20,
    },
    {
        "id": "advance_fee",
        "label": "Fee or prize before you receive anything",
        "why": "Genuine prizes and loans never ask you to pay a fee first.",
        "pattern": r"\b(processing fee|release fee|clearance fee|you have won|you won|prize|lottery|claim your|pre-?approved loan)\b",
        "points": 25,
    },
    {
        "id": "impersonation",
        "label": "Possible impersonation",
        "why": "Scammers pretend to be a relative, bank, or support team. Verify on a number you already trust.",
        "pattern": r"\b(i am your (son|daughter|grandson|granddaughter|nephew|niece)|this is your (son|daughter|grandson|granddaughter)|new number|bank officer|customer care|support team|tech support)\b",
        "points": 20,
    },
    {
        "id": "qr",
        "label": "QR code payment instruction",
        "why": "Scanning a QR code to RECEIVE money is a trick. QR codes only send money out.",
        "pattern": r"\b(scan (this|the|my) qr|qr code|scan to receive)\b",
        "points": 15,
    },
    {
        "id": "secrecy",
        "label": "Request for secrecy",
        "why": "Scammers ask you to keep quiet so nobody can warn you.",
        "pattern": r"\b(don'?t tell|do not tell|keep (this|it) (a )?secret|between us|tell no one)\b",
        "points": 20,
    },
    {
        "id": "payment_method",
        "label": "Hard-to-trace payment method",
        "why": "Gift cards, crypto and wire transfers are hard to reverse, so scammers prefer them.",
        "pattern": r"\b(gift ?cards?|crypto(currency)?|bitcoin|wire transfer|western union|moneygram)\b",
        "points": 25,
    },
    {
        "id": "link_or_credentials",
        "label": "Asks for login, OTP or card details",
        "why": "No genuine company asks for your password, OTP or PIN.",
        "pattern": r"\b(otp|one[- ]time (password|code)|password|pin number|cvv|card number|verify your account)\b",
        "points": 25,
    },
]

_COMPILED = [(s, re.compile(s["pattern"], re.IGNORECASE)) for s in SIGNALS]


def _clean_amount(amount):
    try:
        value = float(amount or 0)
    except (TypeError, ValueError):
        return 0.0
    return max(value, 0.0)


def _classify(score):
    """Map a 0-100 score to (level, safer next step, cooling-off seconds)."""
    if score >= HIGH_THRESHOLD:
        return ("high",
                "Pause. Do not pay yet. Call the person or company on a number you already trust, "
                "or ask a family member to review this request.",
                HIGH_RISK_COOLING_OFF_SECONDS)
    if score >= CAUTION_THRESHOLD:
        return "caution", "Take a moment. Confirm who is asking and why before you send any money.", 0
    return "low", "No strong warning signs found, but a low score never guarantees safety. Trust your instincts.", 0


def analyze(text, amount=0):
    """Return a risk assessment for a pasted message and optional amount."""
    text = (text or "")[:5000]
    amount = _clean_amount(amount)

    found = []
    score = 0
    for signal, regex in _COMPILED:
        if regex.search(text):
            found.append({"id": signal["id"], "label": signal["label"], "why": signal["why"]})
            score += signal["points"]

    if amount >= 1000:
        found.append({
            "id": "large_amount",
            "label": "Large amount",
            "why": "Bigger payments deserve a second pair of eyes before they leave your account.",
        })
        score += 20
    elif amount >= 500:
        found.append({
            "id": "sizeable_amount",
            "label": "Sizeable amount",
            "why": "Take extra care with payments of this size.",
        })
        score += 10

    score = min(score, 100)

    level, next_step, cooling_off = _classify(score)

    if found:
        names = ", ".join(s["label"].lower() for s in found)
        explanation = f"This request shows {len(found)} warning sign{'s' if len(found) != 1 else ''}: {names}."
    else:
        explanation = "No common scam patterns were found in this message."

    return {
        "score": score,
        "level": level,
        "signals": found,
        "explanation": explanation,
        "next_step": next_step,
        "cooling_off_seconds": cooling_off,
        "source": "rules",
    }


def merge_ai(analysis, ai):
    """Combine the rule result with the AI's structured second opinion.

    The AI can only ADD signals and RAISE the score (max +30). It can never
    lower a rule-based warning. Returns the same dict, updated.
    """
    if not ai:
        return analysis

    have = {s["label"].lower() for s in analysis["signals"]}
    for sig in ai.get("signals", []):
        if sig["label"].lower() not in have:
            analysis["signals"].append({"id": "ai", "label": sig["label"], "why": sig["why"], "by": "ai"})
            have.add(sig["label"].lower())

    analysis["score"] = min(100, analysis["score"] + ai.get("risk_adjustment", 0))
    level, next_step, cooling_off = _classify(analysis["score"])
    analysis["level"], analysis["cooling_off_seconds"] = level, cooling_off
    analysis["explanation"] = ai["explanation"]
    analysis["next_step"] = ai.get("next_step") or next_step
    analysis["source"] = "rules+ai"
    return analysis
