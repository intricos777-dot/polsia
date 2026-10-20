#!/usr/bin/env python3
# Watermark: Living_Sin (intricos777-dot) + AI agents (Hermes, Lia, opencode) - collaborative work
# Copyright (c) 2026 Living Sin (intricos777-dot) + AI agents (Hermes, Lia, opencode) - collaborative work
# Licensed under Living Sin Proprietary License (LSPL-1.0)
# See LICENSE file for details.
"""
PayPal Payouts — batch payouts from ledger balance to PayPal account.

Requirements:
  - PayPal Business account with REST API app credentials
  - Client ID + Secret from https://developer.paypal.com/developer/applications
  - Account must be verified (personal accounts have limited payout APIs)

Flow:
  1. OAuth2: POST /v1/oauth2/token (client_credentials)
  2. Payouts: POST /v1/payments/payouts (BATCH_PAYMENT)
  3. Record to ledger

Sandbox testing: use sandbox credentials at https://developer.paypal.com/developer/applications
Switch to live when ready.

SECURITY NOTE:
  - Never commit client_secret to git
  - Use environment variables or a separate secrets file for production
  - Always verify payout status before considering complete
"""

import base64
import json
import requests
from pathlib import Path
from typing import Optional


class PayPalAuthError(Exception):
    pass


class PayPalPayoutError(Exception):
    pass


class PayPalPayoutProcessor:
    """Processes batch payouts via PayPal Payouts API."""

    BASE_URLS = {
        "sandbox": "https://api.sandbox.paypal.com",
        "live": "https://api.paypal.com",
    }

    def __init__(self, paypal_config: dict):
        self.client_id = paypal_config.get("client_id", "")
        self.client_secret = paypal_config.get("client_secret", "")
        self.mode = paypal_config.get("mode", "sandbox")
        self.recipient_email = paypal_config.get("recipient_email", "")
        self.base_url = self.BASE_URLS.get(self.mode, self.BASE_URLS["sandbox"])

        if not self.client_id or not self.client_secret:
            raise PayPalAuthError("PayPal client_id and client_secret are required")

    def _oauth_token(self) -> str:
        """Get OAuth2 access token via client_credentials grant."""
        auth = base64.b64encode(f"{self.client_id}:{self.client_secret}".encode()).decode()
        resp = requests.post(
            f"{self.base_url}/v1/oauth2/token",
            headers={
                "Authorization": f"Basic {auth}",
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={"grant_type": "client_credentials"},
            timeout=30,
        )
        if resp.status_code != 200:
            raise PayPalAuthError(f"OAuth failed: {resp.status_code} {resp.text[:200]}")
        return resp.json()["access_token"]

    def _verify_token(self, token: str) -> bool:
        """Verify the access token is valid."""
        resp = requests.get(
            f"{self.base_url}/v1/oauth2/token/verify",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        return resp.status_code == 200

    def payout(self, amount: float, ledger: Optional[object] = None) -> dict:
        """
        Send a batch payout to the configured recipient email.

        Args:
            amount: Amount to payout (USD)
            ledger: Ledger instance for recording the payout

        Returns:
            Payout response dict from PayPal API
        """
        if amount <= 0:
            raise PayPalPayoutError(f"Invalid payout amount: ${amount:.2f}")

        token = self._oauth_token()

        payout_batch = {
            "sender_batch_header": {
                "sender_batch_id": f"polsia_{int(__import__('time').time())}",
                "email_subject": "You have a payout from Polsia Portfolio",
            },
            "items": [
                {
                    "recipient_type": "EMAIL",
                    "amount": {
                        "value": f"{amount:.2f}",
                        "currency": "USD",
                    },
                    "receiver": self.recipient_email,
                    "note": "Polsia Portfolio — automated AI income payout",
                    "sender_item_id": f"item_{int(__import__('time').time())}",
                }
            ],
        }

        resp = requests.post(
            f"{self.base_url}/v1/payments/payouts",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "PayPal-Request-Id": f"polsia_{int(__import__('time').time())}",
            },
            json=payout_batch,
            timeout=30,
        )

        if resp.status_code not in (200, 201):
            raise PayPalPayoutError(f"Payout failed: {resp.status_code} {resp.text[:300]}")

        result = resp.json()
        batch_id = result.get("batch_header", {}).get("payout_batch_id", "unknown")

        # Record to ledger if provided
        if ledger is not None:
            ledger.record(
                entry_type="payout_sent",
                amount=amount,
                status="success",
                detail={"batch_id": batch_id, "recipient": self.recipient_email, "amount": amount},
            )

        return {
            "batch_id": batch_id,
            "amount": amount,
            "recipient": self.recipient_email,
            "status": "sent",
            "mode": self.mode,
        }

    def get_payout_status(self, batch_id: str) -> dict:
        """Check the status of a payout batch."""
        token = self._oauth_token()
        resp = requests.get(
            f"{self.base_url}/v1/payments/payouts/{batch_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if resp.status_code != 200:
            raise PayPalPayoutError(f"Status check failed: {resp.status_code}")
        return resp.json()


def test_credentials(paypal_config: dict) -> bool:
    """Test PayPal API credentials without sending money."""
    try:
        processor = PayPalPayoutProcessor(paypal_config)
        token = processor._oauth_token()
        valid = processor._verify_token(token)
        return valid
    except Exception as e:
        print(f"Credential test failed: {e}")
        return False


if __name__ == "__main__":
    import yaml
    from pathlib import Path

    cfg_path = Path(__file__).parent / "config" / "config.yaml"
    if cfg_path.exists():
        with open(cfg_path) as f:
            cfg = yaml.safe_load(f)
        paypal_cfg = cfg.get("payouts", {}).get("paypal", {})
        if paypal_cfg.get("client_id"):
            print("Testing PayPal credentials...")
            ok = test_credentials(paypal_cfg)
            print(f"Credentials valid: {ok}")
        else:
            print("No PayPal credentials configured. Edit config/config.yaml")
    else:
        print("No config found. Run: python polsia.py init")
