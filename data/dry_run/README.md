# BACKTEST / DRY RUN - NOT the forward record

These folders were produced by `python dry_run.py` on 20 Dec 2026, before the forward test
began. They replay past real NIFTY hourly candles (downloaded from Yahoo Finance) through the
exact live code path (`forward_engine.run_check`) with a simulated clock, to sanity-check the
rules and the CSV format. Every row says `record_type = backtest/dry-run`.

- `v1.0/` - the last 5 trading days (14-18 Dec 2026): 35 checks, no trades (every candle HOLD;
  the MA20/MA100 separation check passed only 11% of the time in that sideways week).
- `v1.0-30days/` - the last 30 trading days (5 Nov - 18 Dec 2026): 3 trades, so the trade
  rows can be inspected.

The real, forward record is in `data/forward/v1.0/` and starts empty on its stated start date.
Nothing here is ever counted in the Proof page or the evidence packs.
