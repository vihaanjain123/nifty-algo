"""
Refreshes data/nifty_hourly_snapshot.csv: a real, recent save of NIFTY 50 hourly candles.

The app falls back to this file whenever Yahoo Finance can't be reached (bad wifi, rate
limiting, a network block at the exhibition venue), so the site still shows a real chart
and real signal instead of a blank page. It is not live data - the dashboard says so with
a "Using saved data from <date>" badge whenever this file is being used.

Run before the exhibition to refresh it:
    python3 scripts/update_snapshot.py
"""

import os
import sys
from datetime import datetime, timedelta

import yfinance as yf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import algo_core as core  # noqa: E402

OUT_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "data", "nifty_hourly_snapshot.csv")


def main():
    end = datetime.now().date() + timedelta(days=1)
    start = end - timedelta(days=725)
    df = yf.download("^NSEI", start=start, end=end, interval="1h", progress=False, timeout=20)
    df = core._flatten(df).dropna(subset=["Open", "High", "Low", "Close"])
    df = core._drop_incomplete(df)
    if len(df) < 600:
        raise SystemExit(f"Only got {len(df)} bars - too little to save as the fallback snapshot.")
    df[["Open", "High", "Low", "Close", "Volume"]].to_csv(OUT_FILE)
    print(f"Saved {len(df)} hourly bars up to {df.index[-1]} to {OUT_FILE}")


if __name__ == "__main__":
    main()
