"""
DRY RUN (backtest) - NOT part of the forward record.

Replays the last N trading days of real NIFTY hourly candles through the exact live code path
(forward_engine.run_check), calling it once per hourly check time just as GitHub Actions will,
with a simulated clock. Each simulated check only sees candles that had started by that time.

Output goes to data/dry_run/v1.0/ (wiped and rebuilt every time), with record_type
"backtest/dry-run" on every row, so it can never be confused with the forward record in
data/forward/v1.0/.

    python dry_run.py              # last 5 trading days, live Yahoo data
    python dry_run.py --days 10
    python dry_run.py --snapshot   # use data/nifty_hourly_snapshot.csv instead of downloading
"""

import argparse
import os
import shutil

import pandas as pd

import algo_core as core
import forward_engine as fe
import nse_calendar as cal

RECORD_TYPE = "backtest/dry-run"


def load_data(use_snapshot):
    if use_snapshot:
        return fe.clean_candles(pd.read_csv(core.SNAPSHOT_FILE, index_col=0, parse_dates=True)), "saved snapshot"
    return fe.clean_candles(fe.fetch_candles(cal.now_ist())), "Yahoo Finance (live download)"


def check_times(days):
    """GitHub Actions' schedule: 5 minutes after every candle closes."""
    out = []
    for d in days:
        out += [cal.bar_close(b) + pd.Timedelta(minutes=5) for b in cal.bars_on(d)]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=5)
    ap.add_argument("--snapshot", action="store_true")
    ap.add_argument("--out", help="output folder (default data/dry_run/v1.0)")
    args = ap.parse_args(argv)

    data, source = load_data(args.snapshot)
    now = cal.now_ist()
    complete = data[[cal.bar_close(t) <= now for t in data.index]]
    days = sorted({t.normalize() for t in complete.index})[-args.days:]
    start = days[0] + pd.Timedelta(hours=9, minutes=15)

    out = os.path.abspath(args.out) if args.out else fe.DRY_RUN_DIR
    if os.path.abspath(out).startswith(os.path.abspath(os.path.join(fe.ROOT, "data", "forward"))):
        raise SystemExit("Refusing to write a dry run into the forward record.")
    if os.path.isdir(out):
        shutil.rmtree(out)
    print(f"DRY RUN (backtest) using {source}: {days[0].date()} to {days[-1].date()}, output {os.path.relpath(out, fe.ROOT)}")

    for t in check_times(days):
        s = fe.run_check(now=t, out_dir=out, fetch=lambda n: data[data.index <= n],
                         record_type=RECORD_TYPE, forward_start=start)
        flag = "  <-- " + "; ".join(f"{e['type']} {e.get('direction', '')}".strip() for e in s["events"]) if s["events"] else ""
        print(f"  check {s['now']}: {s['status']:7} {s.get('headline', '')}{flag}")

    trades = pd.read_csv(os.path.join(out, "trades.csv"))
    st = fe.load_state(out)
    print(f"\nCompleted trades: {len(trades)}")
    if len(trades):
        print(trades.to_string(index=False))
    if st["position"]:
        p = st["position"]
        print(f"Still open at the end: #{p['trade_id']} {p['direction']} from {p['entry_time']} at {p['entry_price']:,.2f}")
    if st["pending"]:
        print(f"Order waiting for the next open: {st['pending']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
