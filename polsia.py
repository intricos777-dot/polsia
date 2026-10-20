#!/usr/bin/env python3
# Watermark: Living_Sin (intricos777-dot) + AI agents (Hermes, Lia, opencode) - collaborative work
# Copyright (c) 2026 Living Sin (intricos777-dot) + AI agents (Hermes, Lia, opencode) - collaborative work
# Licensed under Living Sin Proprietary License (LSPL-1.0)
# See LICENSE file for details.
"""
Polsia Portfolio — Unified AI Income Automation CLI

Consolidates:
  - Seeker's Lens  (aggregator.py) — micro-task & study finder
  - Quill of Mercury (content_gen.py) — SEO content generator
  - Dowsing Rod    (dealfinder.py) — reselling deal scanner
  - Income Ledger  (ledger.py) — earnings & payout tracking
  - PayPal Payouts (payouts.py) — automated PayPal batch payouts

Usage:
  python polsia.py init                    # configure business profile
  python polsia.py run aggregator          # run one tool
  python polsia.py run all                 # run all tools once
  python polsia.py start --daemon          # run continuously
  python polsia.py payouts status          # show payout queue
  python polsia.py ledger                  # show income ledger
  python polsia.py dashboard               # live dashboard
"""

import json
import os
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path

import click
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

BASE_DIR = Path(__file__).parent.resolve()
DATA_DIR = BASE_DIR / "data"
CONFIG_DIR = BASE_DIR / "config"
LOGS_DIR = BASE_DIR / "logs"
CONFIG_FILE = CONFIG_DIR / "config.yaml"

console = Console()

# ─── Lazy imports from portfolio modules ─────────────────────────────
def _import_aggregator():
    sys.path.insert(0, str(BASE_DIR))
    import aggregator
    return aggregator

def _import_content():
    sys.path.insert(0, str(BASE_DIR))
    import content_gen
    return content_gen

def _import_dealfinder():
    sys.path.insert(0, str(BASE_DIR))
    import dealfinder
    return dealfinder

def _import_ledger():
    sys.path.insert(0, str(BASE_DIR))
    import ledger
    return ledger

def _import_payouts():
    sys.path.insert(0, str(BASE_DIR))
    import payouts
    return payouts


def load_config():
    """Load YAML config or return defaults, with env-var overlay for secrets."""
    import os
    import yaml
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            cfg = yaml.safe_load(f) or {}
    else:
        cfg = {}

    # Secrets live in .env (git-ignored), never in config.yaml
    # Load .env first (simple KEY=VALUE parser, no dependency needed)
    env_file = BASE_DIR / ".env"
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, _, v = line.partition("=")
                    os.environ.setdefault(k.strip(), v.strip())

    env_overlay = {
        "client_id": os.environ.get("PAYPAL_CLIENT_ID", ""),
        "client_secret": os.environ.get("PAYPAL_CLIENT_SECRET", ""),
        "mode": os.environ.get("PAYPAL_MODE", ""),
        "recipient_email": os.environ.get("PAYPAL_RECIPIENT", ""),
    }
    if any(env_overlay.values()):
        paypal = cfg.setdefault("payouts", {}).setdefault("paypal", {})
        for key, val in env_overlay.items():
            if val:
                paypal[key] = val

    return cfg


def ensure_dirs():
    for d in [DATA_DIR, CONFIG_DIR, LOGS_DIR, BASE_DIR / "output"]:
        d.mkdir(parents=True, exist_ok=True)


@click.group()
@click.version_option(version="0.2.0")
def cli():
    """Polsia Portfolio — AI-powered income automation."""
    ensure_dirs()


# ─── Init ────────────────────────────────────────────────────────────
@cli.command()
def init():
    """Initialize Polsia Portfolio with default config."""
    ensure_dirs()
    if not CONFIG_FILE.exists():
        import shutil
        shutil.copy(CONFIG_DIR / "default.yaml", CONFIG_FILE)
        console.print("[green]✓ Created config/config.yaml[/green]")
    else:
        console.print("[yellow]Config already exists at config/config.yaml[/yellow]")

    # Init ledger
    ld = _import_ledger()
    ld.Ledger.init_file(DATA_DIR / "ledger.json")
    console.print("[green]✓ Initialized income ledger[/green]")

    console.print("\n[bold]Next steps:[/bold]")
    console.print("  1. Edit config/config.yaml — set PayPal credentials")
    console.print("  2. Run: python polsia.py run aggregator  (test)")
    console.print("  3. Run: python polsia.py start --daemon  (run continuously)")


# ─── Run individual tools ────────────────────────────────────────────
@cli.command()
@click.argument("tool", type=click.Choice(["aggregator", "content", "dealfinder", "payouts", "all"]))
@click.option("--daemon", is_flag=True, help="Run continuously")
@click.option("--once", is_flag=True, help="Run once and exit (default)")
@click.option("--dry-run", is_flag=True, help="For tool=payouts: simulate without sending money")
def run(tool, daemon, once, dry_run):
    """Run one or all income tools."""
    cfg = load_config()

    if tool == "aggregator":
        _run_aggregator(cfg)
    elif tool == "content":
        _run_content(cfg)
    elif tool == "dealfinder":
        _run_dealfinder(cfg)
    elif tool == "payouts":
        # 'run payouts' must never move money; the explicit payouts group is
        # the only path to a real transfer.
        console.print("[yellow]'run payouts' is disabled — it will never send money.[/yellow]")
        console.print("Use: polsia.py payouts status   (read-only)")
        console.print("     polsia.py payouts run --dry-run  (simulate)")
    elif tool == "all":
        _run_all(cfg, daemon)


@cli.command("start")
@click.option("--daemon", is_flag=True, help="Run continuously (loop until Ctrl+C)")
def start(daemon):
    """Start the portfolio. Without --daemon, runs one pass of all tools."""
    cfg = load_config()
    if daemon:
        _run_all(cfg, daemon=True)
    else:
        _run_all(cfg, daemon=False)


def _run_aggregator(cfg):
    agg = _import_aggregator()
    ensure_dirs()
    min_payout = cfg.get("aggregator", {}).get("min_payout", 0.50)
    console.print("[cyan]▶ Seeker's Lens: scanning for paid opportunities...[/cyan]")
    # aggregator.py uses CLI args; call its main logic directly
    agg.main_standalone(min_payout=min_payout)
    _log_run("aggregator", "success")

def _run_content(cfg):
    ensure_dirs()
    console.print("[cyan]▶ Quill of Mercury: generating content drafts...[/cyan]")
    cg = _import_content()
    cg.main_standalone()
    _log_run("content", "success")

def _run_dealfinder(cfg):
    ensure_dirs()
    console.print("[cyan]▶ Dowsing Rod: scanning for deals...[/cyan]")
    df = _import_dealfinder()
    df.main_standalone()
    _log_run("dealfinder", "success")

def _run_all(cfg, daemon):
    tools = ["aggregator", "content", "dealfinder"]
    if daemon:
        import time
        console.print(f"[cyan]Polsia daemon — running tools on loop[/cyan]")
        while True:
            for t in tools:
                try:
                    cli.main(["run", t], standalone_mode=False)
                except Exception as e:
                    console.print(f"[red]✗ {t} failed: {e}[/red]")
                    _log_run(t, "failed", str(e))
            _log_run("all", "cycle_complete", {"tools": len(tools)})
            interval = cfg.get("schedules", {}).get("interval_seconds", 3600)
            console.print(f"[dim]Next cycle in {interval}s. Ctrl+C to stop.[/dim]")
            time.sleep(interval)
    else:
        for t in tools:
            try:
                cli.main(["run", t], standalone_mode=False)
            except Exception as e:
                console.print(f"[red]✗ {t} failed: {e}[/red]")
                _log_run(t, "failed", str(e))
        _log_run("all", "success", {"tools": len(tools)})


def _log_run(tool, status, detail=None):
    """Log tool run to ledger."""
    ld = _import_ledger()
    ledger = ld.Ledger(DATA_DIR / "ledger.json")
    ledger.record_event(tool, status, detail or {})


# ─── Payouts ─────────────────────────────────────────────────────────
@cli.group()
def payouts():
    """PayPal payout management."""
    pass

@payouts.command("status")
def payouts_status():
    """Show pending payouts and PayPal config status."""
    pt = _import_payouts()
    cfg = load_config()
    paypal_cfg = cfg.get("payouts", {}).get("paypal", {})

    table = Table(title="Polsia Payouts — Status")
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="yellow")

    table.add_row("Recipient", paypal_cfg.get("recipient_email", "(not set)"))
    table.add_row("Mode", paypal_cfg.get("mode", "(not set)"))
    table.add_row("Client ID", paypal_cfg.get("client_id", "(not set)")[:8] + "..." if paypal_cfg.get("client_id") else "(not set)")
    table.add_row("Min Payout", f"${paypal_cfg.get('min_payout', 1.00)}")

    # Ledger balance
    ld = _import_ledger()
    ledger = ld.Ledger(DATA_DIR / "ledger.json")
    balance = ledger.get_balance()
    table.add_row("Ledger Balance", f"${balance:.2f}")
    table.add_row("Pending Payout", f"${ledger.get_pending():.2f}")

    console.print(table)

    if not paypal_cfg.get("client_id"):
        console.print("\n[red]⚠ PayPal credentials not set.[/red]")
        console.print("Edit config/config.yaml → payouts.paypal.client_id and client_secret")
        console.print("Get API creds at: https://developer.paypal.com/developer/applications")


@payouts.command("run")
@click.option("--dry-run", is_flag=True, help="Simulate without sending")
def payouts_run(dry_run):
    """Execute batch PayPal payouts."""
    pt = _import_payouts()
    cfg = load_config()
    paypal_cfg = cfg.get("payouts", {}).get("paypal", {})

    if not paypal_cfg.get("client_id"):
        console.print("[red]✗ PayPal credentials not configured.[/red]")
        console.print("Set payouts.paypal.client_id and client_secret in config/config.yaml")
        return

    ld = _import_ledger()
    ledger = ld.Ledger(DATA_DIR / "ledger.json")
    balance = ledger.get_balance()
    min_payout = paypal_cfg.get("min_payout", 1.00)
    fee_reserve = paypal_cfg.get("fee_reserve", 0.50)

    if balance < min_payout + fee_reserve:
        console.print(f"[yellow]⏳ Balance ${balance:.2f} below minimum payout threshold (${min_payout + fee_reserve:.2f})[/yellow]")
        return

    console.print(f"[cyan]▶ Processing PayPal payout: ${balance:.2f} → {paypal_cfg.get('recipient_email')}[/cyan]")
    if dry_run:
        console.print("[yellow]DRY RUN — no actual payout sent.[/yellow]")
        return

    try:
        result = pt.PayPalPayoutProcessor(paypal_cfg).payout(balance - fee_reserve, ledger)
        console.print(f"[green]✓ Payout sent: {result}[/green]")
        _log_run("payouts", "success", {"amount": balance - fee_reserve})
    except Exception as e:
        console.print(f"[red]✗ Payout failed: {e}[/red]")
        _log_run("payouts", "failed", str(e))


# ─── Ledger ──────────────────────────────────────────────────────────
@cli.command()
def ledger():
    """Show income ledger."""
    ld = _import_ledger()
    ledger = ld.Ledger(DATA_DIR / "ledger.json")
    entries = ledger.get_entries()

    if not entries:
        console.print("[dim]No entries yet.[/dim]")
        return

    table = Table(title="Polsia Income Ledger")
    table.add_column("Timestamp", style="dim")
    table.add_column("Type", style="cyan")
    table.add_column("Amount", style="green")
    table.add_column("Status", style="yellow")

    for e in entries[-30:]:
        table.add_row(
            e.get("timestamp", "")[:19],
            e.get("type", ""),
            f"${e.get('amount', 0):.2f}",
            e.get("status", ""),
        )

    console.print(table)
    console.print(f"\nTotal: ${ledger.get_balance():.2f}  |  Pending: ${ledger.get_pending():.2f}")


# ─── Dashboard ───────────────────────────────────────────────────────
@cli.command()
def dashboard():
    """Live dashboard."""
    cfg = load_config()
    ld = _import_ledger()
    ledger = ld.Ledger(DATA_DIR / "ledger.json")

    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="body"),
        Layout(name="footer", size=3),
    )

    with Live(layout, refresh_per_second=1, screen=True) as live:
        try:
            while True:
                header_text = Text("Polsia Portfolio — AI Income Automation", style="bold cyan")
                layout["header"].update(Panel(header_text))

                table = Table(title="Tools", box=None)
                table.add_column("Tool", style="cyan", width=20)
                table.add_column("Last Run", style="yellow", width=22)
                table.add_column("Status", style="green", width=12)

                for tool_name in ["aggregator", "content", "dealfinder", "payouts"]:
                    state = ledger.get_last_event(tool_name)
                    last_run = state.get("timestamp", "—")[:19] if state else "—"
                    status = state.get("status", "idle") if state else "idle"
                    table.add_row(tool_name.replace("_", " ").title(), last_run, status)

                layout["body"].update(table)

                events = ledger.get_entries()
                if events:
                    last = events[-1]
                    footer_text = Text(f"[{last['timestamp'][:19]}] {last['type']}: {last.get('detail','')}", style="dim")
                else:
                    footer_text = Text("No events yet", style="dim")
                layout["footer"].update(Panel(footer_text, title="Activity"))

                import time
                for _ in range(2):
                    time.sleep(1)
        except KeyboardInterrupt:
            live.stop()


if __name__ == "__main__":
    cli()