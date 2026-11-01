import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.risk_analyzer import analyze, merge_ai  # noqa: E402


def test_obvious_scam_is_high_risk():
    msg = "URGENT! Your account will be blocked. Pay a processing fee with gift cards and don't tell anyone."
    result = analyze(msg, 50)
    assert result["level"] == "high"
    assert result["cooling_off_seconds"] > 0
    assert len(result["signals"]) >= 3


def test_normal_message_is_low_risk():
    result = analyze("Hi! Here is the $12 for lunch, thanks for yesterday.", 12)
    assert result["level"] == "low"
    assert result["signals"] == []


def test_score_is_capped_at_100():
    msg = ("urgent police arrest refund prize scan this qr don't tell gift card otp "
           "i am your grandson new number")
    assert analyze(msg, 5000)["score"] == 100


def test_empty_and_bad_input_do_not_crash():
    assert analyze("", None)["level"] == "low"
    assert analyze(None, "not-a-number")["score"] == 0


def test_large_amount_adds_risk():
    low = analyze("Please send payment", 10)["score"]
    high = analyze("Please send payment", 2000)["score"]
    assert high > low


def test_merge_ai_adds_signal_and_raises_score():
    base = analyze("Please send money", 10)
    ai = {"signals": [{"label": "Unusual request", "why": "Out of character."}],
          "risk_adjustment": 30, "explanation": "Be careful.", "next_step": "Call them first."}
    merged = merge_ai(base, ai)
    assert merged["source"] == "rules+ai"
    assert merged["score"] >= 30
    assert merged["level"] in {"caution", "high"}
    assert any(s.get("by") == "ai" for s in merged["signals"])


def test_merge_ai_never_lowers_a_rule_warning():
    base = analyze("URGENT gift cards, don't tell anyone", 600)
    before = base["score"]
    ai = {"signals": [], "risk_adjustment": 0, "explanation": "Looks fine.", "next_step": ""}
    assert merge_ai(base, ai)["score"] >= before


def test_merge_ai_none_is_a_noop():
    base = analyze("hello", 0)
    assert merge_ai(base, None) is base and base["source"] == "rules"
