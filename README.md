<!-- Watermark: Living_Sin (intricos777-dot) + AI agents (Hermes, Lia, opencode) - collaborative work -->
# Polsia Portfolio — AI-Powered Income Automation

Consolidated business portfolio running all AI income tools daily,
with automated payouts to PayPal.

## Tools

| Tool | Module | Schedule | Description |
|------|--------|----------|-------------|
| Seeker's Lens ☿ | `aggregator.py` | Daily 8am | Scans Reddit/News feeds for paid micro-tasks & studies |
| Quill of Mercury 🜁 | `content_gen.py` | Daily 9am | SEO blog posts, product descriptions, social captions |
| Dowsing Rod 🜃 | `dealfinder.py` | Daily 10am | Reselling deal finder — underpriced listings flagged by margin |
| Income Ledger | `ledger.py` | Per-run | Logs all earnings and payouts |
| PayPal Payouts | `payouts.py` | Daily 6pm | Batch payouts to PayPal (requires Business API creds) |

## Setup

```bash
cd ~/Projects/_inventory/polsia
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp config/default.yaml config/config.yaml   # skip if config.yaml exists
cp .env.example .env                          # then fill in PayPal creds
.venv/bin/python polsia.py init
.venv/bin/python polsia.py start             # one pass of all tools
.venv/bin/python polsia.py start --daemon    # continuous loop (Ctrl+C to stop)
```

Do **not** run the daemon unattended until `payouts status` shows your own
recipient and sandbox mode.

## Payouts

Payouts require **your** PayPal REST API credentials (Client ID + Secret) and
your own recipient email. Both are REQUIRED USER INPUT — supply them in `.env`
(`PAYPAL_CLIENT_ID` / `PAYPAL_CLIENT_SECRET` / `PAYPAL_RECIPIENT`), not in git.
Get creds at https://developer.paypal.com/developer/applications

Safety rails built into this checkout:
- `polsia.py run payouts` is a no-op; it will never transfer money.
- Use `polsia.py payouts status` (read-only) and `polsia.py payouts run --dry-run`.
- `polsia-payouts.timer` ships **disabled**. Enable it only after a successful
  sandbox dry run.

## Schedule (systemd user units — no sudo)

```bash
systemctl --user daemon-reload
systemctl --user enable --now polsia-aggregator.timer polsia-content.timer polsia-dealfinder.timer
systemctl --user list-timers 'polsia-*'
```

Manual runs (equivalent to the old cron entries):

```bash
cd ~/Projects/_inventory/polsia
.venv/bin/python polsia.py run aggregator        # daily 08:00
.venv/bin/python polsia.py run content           # daily 09:00
.venv/bin/python polsia.py run dealfinder        # daily 10:00
.venv/bin/python polsia.py payouts run --dry-run  # daily 18:00, SIMULATED
```

## License

MIT — use at your own risk. Verify every payout before trusting.
