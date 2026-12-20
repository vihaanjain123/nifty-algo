"""Shared test helpers: synthetic NSE-grid candles and a scripted stand-in for analyze()."""

import numpy as np
import pandas as pd

import nse_calendar as cal

FILTER_KEYS = ["adx_strong", "ma_separated", "not_oscillating", "atr_justified", "swing_meaningful",
               "not_choppy", "not_recovering", "uptrend", "downtrend", "ma20_above_ma100", "ma20_below_ma100",
               "close_above_ma20", "close_below_ma20", "rsi_ok_long", "rsi_ok_short", "candle_ok_long",
               "candle_ok_short"]


def candles(first_day="2026-07-01", last_day="2026-12-18", price=25000.0, seed=1, flat=False):
    """Hourly candles on the real NSE grid (holidays and weekends skipped)."""
    times = cal.expected_bars(cal.to_ist(first_day + " 09:15"), cal.to_ist(last_day + " 15:15"))
    rng = np.random.default_rng(seed)
    n = len(times)
    close = np.full(n, price) if flat else price * np.exp(np.cumsum(rng.normal(0, 0.002, n)))
    open_ = np.r_[close[0], close[:-1]] * (1 + (0 if flat else 0.0002))
    high = np.maximum(open_, close) * 1.001
    low = np.minimum(open_, close) * 0.999
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close, "Volume": 0},
                        index=pd.DatetimeIndex(times))


def scripted_analyze(script, ma_flip_at=None):
    """
    Replacement for algo_core.analyze. `script` maps 'YYYY-MM-DD HH:MM' -> (side, strength).
    Every other candle is HOLD. MA20 stays above MA100 (so longs aren't closed by a reversal)
    unless the candle time is in `ma_flip_at`.
    """
    flips = set(ma_flip_at or [])

    def analyze(df, i=None):
        i = len(df) - 1 if i is None else i
        t = df.index[i].strftime("%Y-%m-%d %H:%M")
        side, strength = script.get(t, ("HOLD", 0))
        flip = t in flips
        price = round(float(df["Close"].iloc[i]), 2)
        return {"price": price, "side": side, "strength": strength,
                "alloc_pct": round(20 + 60 * strength / 100, 1) if strength else 0,
                "ma_signal": not flip, "ma_signal_short": flip,
                "ma20": price, "ma100": price, "ma400": price, "rsi": 50.0, "adx": 30.0, "atr10": 10.0,
                "ma_separation_pct": 1.0, "ma20_crosses": 0, "net_move_10": 50.0, "pattern": "test",
                "filters": {k: True for k in FILTER_KEYS}}
    return analyze
