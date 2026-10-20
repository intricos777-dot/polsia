#!/usr/bin/env python3
# Watermark: Living_Sin (intricos777-dot) + AI agents (Hermes, Lia, opencode) - collaborative work
# Copyright (c) 2026 Living Sin (intricos777-dot) + AI agents (Hermes, Lia, opencode) - collaborative work
# Licensed under Living Sin Proprietary License (LSPL-1.0)
# See LICENSE file for details.
"""
Income Ledger — tracks all earnings, payouts, and events.

Each entry:
  {timestamp, type, amount, status, detail}

Types: aggregator_find, content_gen, deal_found, payout_sent, payout_failed,
       system_event, tool_error
"""

import json
from datetime import datetime, timezone
from pathlib import Path


class Ledger:
    def __init__(self, path: Path):
        self.path = path
        self.entries = []
        self._load()

    def _load(self):
        if self.path.exists():
            with open(self.path) as f:
                self.entries = json.load(f)
        else:
            self.entries = []

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w") as f:
            json.dump(self.entries, f, indent=2)

    def record(self, entry_type: str, amount: float, status: str, detail: dict = None):
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "type": entry_type,
            "amount": amount,
            "status": status,
            "detail": detail or {},
        }
        self.entries.append(entry)
        self.save()
        return entry

    def record_event(self, tool: str, status: str, detail: dict = None):
        """Record a tool run event (not necessarily a financial event)."""
        return self.record(f"tool_{tool}", 0.0, status, detail)

    def get_entries(self, last_n: int = 100):
        return self.entries[-last_n:]

    def get_balance(self):
        """Net income: all earnings minus payouts sent."""
        earnings = sum(e["amount"] for e in self.entries if e["status"] == "success" and e["type"] in ("aggregator_find", "content_gen", "deal_found"))
        payouts = sum(e["amount"] for e in self.entries if e["status"] == "success" and e["type"] == "payout_sent")
        return earnings - payouts

    def get_pending(self):
        """Amounts pending payout (successful earnings not yet paid out)."""
        earnings = sum(e["amount"] for e in self.entries if e["status"] == "success" and e["type"] in ("aggregator_find", "content_gen", "deal_found"))
        payouts = sum(e["amount"] for e in self.entries if e["status"] == "success" and e["type"] == "payout_sent")
        return earnings - payouts

    def get_last_event(self, tool: str):
        """Get last event for a specific tool."""
        for e in reversed(self.entries):
            if e["type"] == f"tool_{tool}":
                return e
        return None

    @classmethod
    def init_file(cls, path: Path):
        """Create ledger file if it doesn't exist."""
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_text("[]")
