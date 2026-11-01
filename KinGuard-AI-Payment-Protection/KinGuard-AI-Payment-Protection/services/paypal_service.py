"""PayPal Orders API helpers (Sandbox). Secrets stay on the server."""
import requests

import config

TIMEOUT_SECONDS = 20


class PayPalError(Exception):
    pass


def _access_token() -> str:
    if not config.paypal_enabled():
        raise PayPalError("PayPal Sandbox is not configured. Add keys to .env.")
    try:
        response = requests.post(
            f"{config.PAYPAL_BASE_URL}/v1/oauth2/token",
            auth=(config.PAYPAL_CLIENT_ID, config.PAYPAL_CLIENT_SECRET),
            data={"grant_type": "client_credentials"},
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json()["access_token"]
    except (requests.RequestException, KeyError, ValueError) as exc:
        raise PayPalError("Could not authenticate with PayPal Sandbox.") from exc


def create_order(amount: float, currency: str = "USD") -> dict:
    token = _access_token()
    body = {
        "intent": "CAPTURE",
        "purchase_units": [{
            "description": "KinGuard sandbox test payment",
            "amount": {"currency_code": currency, "value": f"{amount:.2f}"},
        }],
    }
    try:
        response = requests.post(
            f"{config.PAYPAL_BASE_URL}/v2/checkout/orders",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json=body,
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        raise PayPalError("PayPal could not create the order.") from exc


def capture_order(order_id: str) -> dict:
    token = _access_token()
    try:
        response = requests.post(
            f"{config.PAYPAL_BASE_URL}/v2/checkout/orders/{order_id}/capture",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise PayPalError("PayPal could not capture the order.") from exc

    # Return only what the UI needs.
    capture = {}
    try:
        capture = data["purchase_units"][0]["payments"]["captures"][0]
    except (KeyError, IndexError, TypeError):
        pass
    return {
        "id": data.get("id"),
        "status": data.get("status"),
        "amount": (capture.get("amount") or {}).get("value"),
        "currency": (capture.get("amount") or {}).get("currency_code"),
    }
