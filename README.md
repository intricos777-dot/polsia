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
cd polsia
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp config/default.yaml config/config.yaml
# Edit config.yaml — set PayPal credentials, email, schedules
.venv/bin/python polsia.py init
.venv/bin/python polsia.py start --daemon
```

## Payouts

Payouts require PayPal REST API credentials (Client ID + Secret).
Set them in `config/config.yaml` under `payouts.paypal`.
See `payouts.py` for the API flow.

## Cron

```cron
0 8 * * *  cd /home/sin/polsia && .venv/bin/python polsia.py run aggregator
0 9 * * *  cd /home/sin/polsia && .venv/bin/python polsia.py run content
0 10 * * * cd /home/sin/polsia && .venv/bin/python polsia.py run dealfinder
0 18 * * * cd /home/sin/polsia && .venv/bin/python polsia.py run payouts
```

## License

MIT — use at your own risk. Verify every payout before trusting.
