"""
NSE calendar, and the signal rules in algo_core.analyze checked against real saved candles:
every LONG/SHORT must satisfy every filter, strength stays in range, candle patterns work.
"""

import pandas as pd
import pytest

import algo_core as core
import nse_calendar as cal
import strategy_config as cfg


def ts(s):
    return cal.to_ist(s)


# ------------------------------------------------------------ calendar
def test_last_candle_of_the_day_closes_at_15_30_not_16_15():
    assert cal.bar_close(ts("2026-12-14 15:15")) == ts("2026-12-14 15:30")
    assert cal.bar_close(ts("2026-12-14 10:15")) == ts("2026-12-14 11:15")


def test_market_hours_and_holidays():
    assert cal.market_is_open(ts("2026-12-14 09:15"))
    assert cal.market_is_open(ts("2026-12-14 15:30"))
    assert not cal.market_is_open(ts("2026-12-14 15:31"))
    assert not cal.market_is_open(ts("2026-12-25 11:00"))        # Christmas
    assert not cal.market_is_open(ts("2026-11-10 11:00"))        # Diwali Balipratipada
    assert core.market_is_open(ts("2026-12-25 11:00")) is False


def test_expected_bars_skip_weekends_and_holidays():
    bars = cal.expected_bars(ts("2026-12-24 09:15"), ts("2026-12-28 15:15"))
    days = sorted({b.date().isoformat() for b in bars})
    assert days == ["2026-12-24", "2026-12-28"]
    assert len(bars) == 14


def test_last_closed_and_previous_bar_cross_weekends():
    assert cal.last_closed_bar(ts("2026-12-14 11:20")) == ts("2026-12-14 10:15")
    assert cal.last_closed_bar(ts("2026-12-14 09:30")) == ts("2026-12-11 15:15")
    assert cal.previous_bar(ts("2026-12-14 09:15")) == ts("2026-12-11 15:15")


def test_holiday_list_matches_the_real_data():
    df = pd.read_csv(core.SNAPSHOT_FILE, index_col=0, parse_dates=True)
    traded = {t.date() for t in pd.DatetimeIndex(df.index).tz_convert(cal.IST)}
    for d, name in cal.HOLIDAYS.items():
        assert d not in traded, f"{d} ({name}) is listed as a holiday but candles exist"


def test_incomplete_last_candle_is_dropped():
    idx = pd.DatetimeIndex([ts("2026-12-14 09:15"), ts("2026-12-14 10:15")])
    df = pd.DataFrame({"Close": [1, 2]}, index=idx)
    assert len(core._drop_incomplete(df, now=ts("2026-12-14 11:00"))) == 1
    assert len(core._drop_incomplete(df, now=ts("2026-12-14 11:15"))) == 2


# ------------------------------------------------------------ signal rules on real data
@pytest.fixture(scope="module")
def real():
    df = pd.read_csv(core.SNAPSHOT_FILE, index_col=0, parse_dates=True)
    df = core.add_indicators(df)
    out = [a for a in (core.analyze(df, i) for i in range(cfg.MA_SLOW + 20, len(df))) if a]
    assert len(out) > 2000
    return df, out


def test_every_long_signal_passes_every_long_filter(real):
    _, rows = real
    longs = [a for a in rows if a["side"] == "LONG"]
    assert longs, "no long signals in two years of data - something is wrong"
    for a in longs:
        f = a["filters"]
        assert f["ma20_above_ma100"] and f["uptrend"] and f["rsi_ok_long"] and f["close_above_ma20"]
        assert f["candle_ok_long"] and f["not_choppy"]
        assert a["adx"] > cfg.ADX_MIN and cfg.RSI_LONG[0] < a["rsi"] < cfg.RSI_LONG[1]


def test_every_short_signal_passes_every_short_filter_including_bounce_back(real):
    _, rows = real
    for a in (a for a in rows if a["side"] == "SHORT"):
        f = a["filters"]
        assert f["ma20_below_ma100"] and f["downtrend"] and f["rsi_ok_short"] and f["close_below_ma20"]
        assert f["candle_ok_short"] and f["not_choppy"] and f["not_recovering"]


def test_choppy_market_filter_is_all_five_checks(real):
    _, rows = real
    for a in rows:
        f = a["filters"]
        five = f["adx_strong"] and f["ma_separated"] and f["not_oscillating"] and f["atr_justified"] and f["swing_meaningful"]
        assert f["not_choppy"] == five
        assert f["adx_strong"] == (a["adx"] > cfg.ADX_MIN)
        if abs(a["ma_separation_pct"] - cfg.MA_SEPARATION_MIN) > 0.001:   # logged value is rounded
            assert f["ma_separated"] == (a["ma_separation_pct"] > cfg.MA_SEPARATION_MIN)
        assert f["not_oscillating"] == (a["ma20_crosses"] <= cfg.MAX_MA20_CROSSES)


def test_hold_whenever_any_required_filter_fails(real):
    _, rows = real
    for a in rows:
        f = a["filters"]
        long_ok = (f["ma20_above_ma100"] and f["uptrend"] and f["rsi_ok_long"] and f["close_above_ma20"]
                   and f["candle_ok_long"] and f["not_choppy"])
        short_ok = (f["ma20_below_ma100"] and f["downtrend"] and f["rsi_ok_short"] and f["close_below_ma20"]
                    and f["candle_ok_short"] and f["not_choppy"] and f["not_recovering"])
        expected = "LONG" if long_ok else "SHORT" if short_ok else "HOLD"
        assert a["side"] == expected


def test_strength_and_allocation_ranges(real):
    _, rows = real
    for a in rows:
        if a["side"] == "HOLD":
            assert a["strength"] == 0 and a["alloc_pct"] == 0
        else:
            assert 0 <= a["strength"] <= 100
            assert cfg.MIN_ALLOC <= a["alloc_pct"] <= cfg.MAX_ALLOC


def test_moving_averages_rsi_and_adx_match_their_definitions(real):
    df, _ = real
    i = len(df) - 1
    c = df["Close"]
    assert abs(df["MA20"].iloc[i] - c.iloc[i - 19:i + 1].mean()) < 1e-6
    assert abs(df["MA400"].iloc[i] - c.iloc[i - 399:i + 1].mean()) < 1e-6
    assert 0 <= df["RSI"].iloc[i] <= 100
    assert 0 <= df["ADX"].iloc[i] <= 100


def _with_last_candles(df, candles):
    """Overwrite the last len(candles) OHLC rows, keeping the indicators of the real data."""
    df = df.copy()
    for k, (o, h, l, c) in enumerate(candles, start=len(df) - len(candles)):
        df.iloc[k, df.columns.get_indexer(["Open", "High", "Low", "Close"])] = [o, h, l, c]
    return df


def test_candlestick_patterns_are_recognised(real):
    df, _ = real
    base = df.iloc[:-1]
    p = float(base["Close"].iloc[-1])
    lean_long = core.analyze(base)["lean"] == "Long"
    if lean_long:
        engulf = _with_last_candles(base, [(p, p + 5, p - 5, p), (p + 10, p + 12, p - 2, p), (p - 3, p + 15, p - 4, p + 14)])
        hammer = _with_last_candles(base, [(p, p + 5, p - 5, p), (p, p + 5, p - 5, p), (p, p + 2.1, p - 20, p + 2)])
        assert core.analyze(engulf)["pattern"] == "bullish engulfing"
        assert core.analyze(hammer)["pattern"] == "hammer"
    else:
        engulf = _with_last_candles(base, [(p, p + 5, p - 5, p), (p - 10, p + 2, p - 12, p), (p + 3, p + 4, p - 15, p - 14)])
        star = _with_last_candles(base, [(p, p + 5, p - 5, p), (p, p + 5, p - 5, p), (p, p + 20, p - 2.1, p - 2)])
        assert core.analyze(engulf)["pattern"] == "bearish engulfing"
        assert core.analyze(star)["pattern"] == "shooting star"
