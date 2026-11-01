import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402
from services import ai_service  # noqa: E402

ANALYSIS = {"level": "high", "score": 90, "signals": [{"label": "Urgency pressure"}]}

GOOD_JSON = (
    '{"signals":[{"label":"Emotional pressure","why":"It plays on fear."}],'
    '"risk_adjustment":12,"explanation":"Be careful. This looks like pressure to pay fast.",'
    '"next_step":"Call them on a number you trust."}'
)


def _fake_response(text):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"content": [{"type": "text", "text": text}]}

    return FakeResponse()


def test_ai_disabled_returns_none(monkeypatch):
    monkeypatch.setattr(config, "AI_API_KEY", "")
    assert ai_service.assess("hello", ANALYSIS) is None


def test_ai_failure_falls_back_to_none(monkeypatch):
    monkeypatch.setattr(config, "AI_API_KEY", "test-key")

    def boom(*args, **kwargs):
        raise ai_service.requests.RequestException("network down")

    monkeypatch.setattr(ai_service.requests, "post", boom)
    assert ai_service.assess("hello", ANALYSIS) is None


def test_ai_returns_structured_assessment(monkeypatch):
    monkeypatch.setattr(config, "AI_API_KEY", "test-key")
    monkeypatch.setattr(ai_service.requests, "post", lambda *a, **k: _fake_response("```json\n" + GOOD_JSON + "\n```"))
    result = ai_service.assess("hello", ANALYSIS)
    assert result["risk_adjustment"] == 12
    assert result["signals"][0]["label"] == "Emotional pressure"
    assert result["next_step"].startswith("Call them")


def test_ai_adjustment_is_clamped(monkeypatch):
    monkeypatch.setattr(config, "AI_API_KEY", "test-key")
    wild = '{"signals":[],"risk_adjustment":9999,"explanation":"Careful.","next_step":""}'
    monkeypatch.setattr(ai_service.requests, "post", lambda *a, **k: _fake_response(wild))
    assert ai_service.assess("hello", ANALYSIS)["risk_adjustment"] == 30


def test_ai_garbage_reply_is_ignored(monkeypatch):
    monkeypatch.setattr(config, "AI_API_KEY", "test-key")
    monkeypatch.setattr(ai_service.requests, "post", lambda *a, **k: _fake_response("I cannot help with that"))
    assert ai_service.assess("hello", ANALYSIS) is None
