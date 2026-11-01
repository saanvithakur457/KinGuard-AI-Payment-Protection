import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

import config  # noqa: E402
from services import paypal_service  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "test.db"))
    import app as app_module
    app_module.database.init_db()
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_not_configured_raises(monkeypatch):
    monkeypatch.setattr(config, "PAYPAL_CLIENT_ID", "")
    with pytest.raises(paypal_service.PayPalError):
        paypal_service.create_order(10)


def test_create_order_route_rejects_zero_amount(client):
    assert client.post("/api/create-order", json={"amount": 0}).status_code == 400


def test_create_order_route_returns_clean_error_without_keys(client, monkeypatch):
    monkeypatch.setattr(config, "PAYPAL_CLIENT_ID", "")
    assert client.post("/api/create-order", json={"amount": 10}).status_code == 502


def test_capture_route_rejects_bad_order_id(client):
    assert client.post("/api/capture-order", json={"order_id": "../x"}).status_code == 400


def test_status_never_leaks_secrets(client, monkeypatch):
    monkeypatch.setattr(config, "PAYPAL_CLIENT_SECRET", "super-secret-value-123")
    monkeypatch.setattr(config, "AI_API_KEY", "another-secret-key-456")
    body = client.get("/api/status").get_data(as_text=True)
    assert "super-secret-value-123" not in body and "another-secret-key-456" not in body


def test_live_paypal_url_is_refused(monkeypatch):
    monkeypatch.setattr(config, "PAYPAL_CLIENT_ID", "id")
    monkeypatch.setattr(config, "PAYPAL_CLIENT_SECRET", "secret")
    monkeypatch.setattr(config, "PAYPAL_BASE_URL", "https://api-m.paypal.com")
    assert config.paypal_enabled() is False


def test_selftest_reports_not_configured(client, monkeypatch):
    monkeypatch.setattr(config, "AI_API_KEY", "")
    monkeypatch.setattr(config, "PAYPAL_CLIENT_ID", "")
    data = client.post("/api/selftest").get_json()
    assert data["ai"]["configured"] is False and data["paypal"]["configured"] is False
