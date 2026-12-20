"""
The forward-test engine: next-open execution (no look-ahead), sizing, trailing stop, minimum
hold, cooldown, fees, shorting, bad-data skips and the append-only record.
"""

import csv
import os

import pandas as pd
import pytest

import forward_engine as fe
import nse_calendar as cal
import strategy_config as cfg
from helpers import candles, scripted_analyze

START = "2026-12-01 09:15"


def ts(s):
    return cal.to_ist(s)


def run_through(tmp_path, data, until, script, flips=None, monkeypatch=None, start=START):
    """Run the hourly checks (5 min after each candle closes) from START until `until`."""
    monkeypatch.setattr(fe.core, "analyze", scripted_analyze(script, flips))
    out = str(tmp_path / "rec")
    last = None
    for b in cal.expected_bars(ts(start), ts(until)):
        last = fe.run_check(now=cal.bar_close(b) + pd.Timedelta(minutes=5), out_dir=out,
                            fetch=lambda n: data[data.index <= n], record_type="test", forward_start=start)
    return out, last


def read(out, name):
    with open(os.path.join(out, name), newline="") as f:
        return list(csv.DictReader(f))


# ------------------------------------------------------------ no look-ahead
def test_entry_fills_at_the_next_candles_open_never_the_signal_candles_close(tmp_path, monkeypatch):
    data = candles()
    out, _ = run_through(tmp_path, data, "2026-12-02 15:15", {"2026-12-01 11:15": ("LONG", 50)},
                         monkeypatch=monkeypatch)
    st = fe.load_state(out)
    pos = st["position"]
    signal_bar, next_bar = ts("2026-12-01 11:15"), ts("2026-12-01 12:15")
    assert pos["signal_time"] == "2026-12-01 11:15"
    assert pos["entry_time"] == "2026-12-01 12:15"
    assert pos["entry_price"] == round(float(data.loc[next_bar, "Open"]), 2)
    assert pos["entry_price"] != round(float(data.loc[signal_bar, "Close"]), 2)


def test_order_fills_as_soon_as_the_next_candle_has_started(tmp_path, monkeypatch):
    data = candles()
    monkeypatch.setattr(fe.core, "analyze", scripted_analyze({"2026-12-01 11:15": ("LONG", 50)}))
    out = str(tmp_path / "rec")
    for b in cal.expected_bars(ts(START), ts("2026-12-01 11:15")):
        fe.run_check(now=cal.bar_close(b) + pd.Timedelta(minutes=5), out_dir=out,
                     fetch=lambda n: data[data.index <= n], record_type="test", forward_start=START)
    pos = fe.load_state(out)["position"]
    assert pos is not None and pos["entry_time"] == "2026-12-01 12:15"   # the 12:15 open is known at 12:20


def test_a_candle_that_has_not_closed_is_never_evaluated(tmp_path, monkeypatch):
    data = candles()
    monkeypatch.setattr(fe.core, "analyze", scripted_analyze({}))
    out = str(tmp_path / "rec")
    fe.run_check(now=ts("2026-12-01 10:50"), out_dir=out, fetch=lambda n: data[data.index <= n],
                 record_type="test", forward_start=START)
    rows = read(out, "signals_log.csv")
    assert [r["bar_time_ist"] for r in rows] == ["2026-12-01 09:15"]   # 10:15 candle still open


def test_analyze_on_a_bar_does_not_change_when_future_bars_are_added():
    import algo_core as core
    df = core.add_indicators(fe.clean_candles(pd.read_csv(core.SNAPSHOT_FILE, index_col=0, parse_dates=True)))
    for i in range(len(df) - 300, len(df) - 1, 37):
        full = core.analyze(df, i)
        cut = core.analyze(core.add_indicators(df.iloc[:i + 1][["Open", "High", "Low", "Close"]]), i)
        assert full == cut


# ------------------------------------------------------------ sizing, fees, P&L
@pytest.mark.parametrize("strength,expected", [(0, 20.0), (50, 50.0), (100, 80.0), (120, 80.0), (-5, 20.0), (None, 20.0)])
def test_position_size_is_20_plus_60_times_strength(strength, expected):
    assert fe.allocation_pct(strength) == expected


def _open(st, direction, price, strength=50):
    st["pending"] = {"type": "ENTRY", "direction": direction, "strength": strength,
                     "alloc_pct": fe.allocation_pct(strength), "signal_time": "x"}
    fe.fill_pending(st, ts("2026-12-01 10:15"), price, "test")
    return st["position"]


def test_fees_are_0_03_percent_per_side_on_capital_used_and_pnl_includes_them():
    st = fe.fresh_state()
    pos = _open(st, "LONG", 100.0)
    assert pos["invested"] == 50000.0
    st["pending"] = {"type": "EXIT", "reason": "TRAILING STOP", "signal_time": "y", "stop_level": 0}
    _, row = fe.fill_pending(st, ts("2026-12-02 10:15"), 110.0, "test")
    assert row["fees_inr"] == round(50000 * cfg.COST_PER_SIDE * 2, 2) == 30.0
    assert row["pnl_inr"] == round(10 * 500 - 30, 2)
    assert row["running_capital_inr"] == 100000 + row["pnl_inr"]


def test_short_trade_profits_when_price_falls_and_loses_when_it_rises():
    st = fe.fresh_state()
    _open(st, "SHORT", 100.0)
    st["pending"] = {"type": "EXIT", "reason": "SIGNAL", "signal_time": "y", "stop_level": 0}
    _, win = fe.fill_pending(st, ts("2026-12-02 10:15"), 90.0, "test")
    assert win["pnl_inr"] > 0
    _open(st, "SHORT", 100.0)
    st["pending"] = {"type": "EXIT", "reason": "SIGNAL", "signal_time": "y", "stop_level": 0}
    _, loss = fe.fill_pending(st, ts("2026-12-03 10:15"), 110.0, "test")
    assert loss["pnl_inr"] < 0


# ------------------------------------------------------------ stop, hold, cooldown
def bar(price, side="HOLD", strength=0, flip=False):
    return {"price": price, "side": side, "strength": strength, "ma_signal": not flip, "ma_signal_short": flip}


def test_trailing_stop_level_is_1_5_percent_from_the_best_price_and_only_ratchets():
    st = fe.fresh_state()
    pos = _open(st, "LONG", 100.0)
    assert fe.stop_level(pos) == 98.5
    fe.decide_on_close(st, ts("2026-12-01 10:15"), bar(110))
    assert fe.stop_level(st["position"]) == round(110 * 0.985, 2)
    fe.decide_on_close(st, ts("2026-12-01 11:15"), bar(108.9))       # dips but above the stop
    assert fe.stop_level(st["position"]) == round(110 * 0.985, 2)   # stop never moves down
    st2 = fe.fresh_state()
    short = _open(st2, "SHORT", 100.0)
    assert fe.stop_level(short) == 101.5


def test_minimum_hold_blocks_exits_for_the_first_six_bars():
    st = fe.fresh_state()
    _open(st, "LONG", 100.0)
    for k in range(1, cfg.MIN_HOLD_BARS):
        action = fe.decide_on_close(st, ts("2026-12-01 10:15"), bar(50))   # far below the stop
        assert st["pending"] is None, f"exit ordered on bar {k}"
        assert "minimum hold" in action
    action = fe.decide_on_close(st, ts("2026-12-01 10:15"), bar(50))
    assert st["pending"]["type"] == "EXIT" and st["pending"]["reason"] == "TRAILING STOP"
    assert "next candle's open" in action


def test_stop_starts_a_six_bar_cooldown_but_a_signal_reversal_does_not():
    st = fe.fresh_state()
    _open(st, "LONG", 100.0)
    for _ in range(cfg.MIN_HOLD_BARS - 1):
        fe.decide_on_close(st, ts("2026-12-01 10:15"), bar(100))
    fe.decide_on_close(st, ts("2026-12-01 10:15"), bar(97))
    assert st["cooldown"] == cfg.COOLDOWN_BARS
    fe.fill_pending(st, ts("2026-12-01 11:15"), 97, "test")
    for _ in range(cfg.COOLDOWN_BARS - 1):
        fe.decide_on_close(st, ts("2026-12-01 12:15"), bar(97, "LONG", 80))
        assert st["pending"] is None, "entry ordered during the cooldown"
    fe.decide_on_close(st, ts("2026-12-01 12:15"), bar(97, "LONG", 80))
    assert st["pending"]["type"] == "ENTRY"

    st = fe.fresh_state()
    _open(st, "LONG", 100.0)
    for _ in range(cfg.MIN_HOLD_BARS - 1):
        fe.decide_on_close(st, ts("2026-12-01 10:15"), bar(100))
    fe.decide_on_close(st, ts("2026-12-01 10:15"), bar(100, flip=True))
    assert st["pending"]["reason"].startswith("SIGNAL REVERSAL")
    assert st["cooldown"] == 0


def test_full_trade_through_the_live_path_is_logged_with_every_column(tmp_path, monkeypatch):
    data = candles(flat=True)          # flat market: the stop never triggers
    out, _ = run_through(tmp_path, data, "2026-12-03 15:15",
                         {"2026-12-01 11:15": ("LONG", 75)}, flips=["2026-12-02 15:15"], monkeypatch=monkeypatch)
    trades = read(out, "trades.csv")
    assert len(trades) == 1
    t = trades[0]
    assert set(fe.TRADE_COLS) == set(t)
    assert t["strategy_version"] == cfg.VERSION and t["record_type"] == "test"
    assert t["signal_time_ist"] == "2026-12-01 11:15" and t["entry_time_ist"] == "2026-12-01 12:15"
    assert t["exit_signal_time_ist"] == "2026-12-02 15:15" and t["exit_time_ist"] == "2026-12-03 09:15"
    assert t["exit_reason"].startswith("SIGNAL REVERSAL")
    assert float(t["position_size_pct"]) == 65.0
    assert int(t["bars_held"]) >= cfg.MIN_HOLD_BARS


# ------------------------------------------------------------ bad data and the calendar
def test_empty_data_is_skipped_and_nothing_is_traded(tmp_path, monkeypatch):
    monkeypatch.setattr(fe.core, "analyze", scripted_analyze({}))
    out = str(tmp_path / "rec")
    s = fe.run_check(now=ts("2026-12-01 11:20"), out_dir=out, fetch=lambda n: pd.DataFrame(),
                     record_type="test", forward_start=START)
    assert s["status"] == "SKIPPED"
    rows = read(out, "signals_log.csv")
    assert rows[-1]["status"] == "SKIPPED" and rows[-1]["note"].startswith("SKIPPED: empty data")
    assert read(out, "trades.csv") == [] and read(out, "equity_curve.csv") == []


def test_download_failure_retries_with_backoff_then_skips(tmp_path):
    calls, waits = [], []

    def boom(start, end):
        calls.append(1)
        raise ConnectionError("no network")

    with pytest.raises(fe.BadData):
        fe.fetch_candles(ts("2026-12-01 11:20"), download=boom, sleep=waits.append)
    assert len(calls) == 3 and waits == [2, 4]

    out = str(tmp_path / "rec")
    s = fe.run_check(now=ts("2026-12-01 11:20"), out_dir=out,
                     fetch=lambda n: fe.fetch_candles(n, download=boom, sleep=lambda x: None),
                     record_type="test", forward_start=START)
    assert s["status"] == "SKIPPED" and "failed after 3 tries" in s["headline"]


def test_yfinance_multiindex_columns_and_utc_timestamps_are_normalised():
    data = candles().iloc[:20]
    multi = data.copy()
    multi.columns = pd.MultiIndex.from_product([multi.columns, ["^NSEI"]])
    multi.index = multi.index.tz_convert("UTC")
    clean = fe.clean_candles(multi)
    assert list(clean.columns) == ["Open", "High", "Low", "Close"]
    assert str(clean.index.tz) == "Asia/Kolkata"
    assert clean.index[0] == data.index[0]


def test_nan_rows_are_dropped_and_impossible_candles_or_huge_jumps_are_rejected():
    data = candles().iloc[:20].copy()
    data.iloc[5, data.columns.get_loc("Close")] = float("nan")
    assert len(fe.clean_candles(data)) == 19
    broken = candles().iloc[:20].copy()
    broken.iloc[3, broken.columns.get_loc("High")] = broken.iloc[3]["Low"] * 0.5
    with pytest.raises(fe.BadData):
        fe.clean_candles(broken)
    jump = candles().iloc[:20].copy()
    jump.iloc[10:, :4] *= 1.2
    with pytest.raises(fe.BadData):
        fe.clean_candles(jump)


def test_duplicate_timestamps_are_collapsed():
    data = candles().iloc[:10]
    assert len(fe.clean_candles(pd.concat([data, data.iloc[[4]]]))) == 10


def test_holidays_and_weekends_are_skipped_without_fetching(tmp_path):
    def must_not_fetch(n):
        raise AssertionError("fetched on a closed day")
    out = str(tmp_path / "rec")
    s = fe.run_check(now=ts("2026-12-25 11:20"), out_dir=out, fetch=must_not_fetch, record_type="test",
                     forward_start=START)
    assert s["status"] == "SKIPPED" and "Christmas" in s["headline"]
    s = fe.run_check(now=ts("2026-12-19 11:20"), out_dir=out, fetch=must_not_fetch, record_type="test",
                     forward_start=START)
    assert "weekend" in s["headline"]


def test_stale_data_is_skipped(tmp_path, monkeypatch):
    data = candles()
    out, _ = run_through(tmp_path, data, "2026-12-01 12:15", {}, monkeypatch=monkeypatch)
    old = data[data.index <= ts("2026-12-01 12:15")]
    s = fe.run_check(now=ts("2026-12-01 15:35"), out_dir=out, fetch=lambda n: old, record_type="test",
                     forward_start=START)
    assert s["status"] == "SKIPPED" and "stale" in s["headline"]


def test_a_missing_candle_inside_a_session_blocks_new_entries(tmp_path, monkeypatch):
    data = candles().drop(index=ts("2026-12-01 11:15"))
    out, _ = run_through(tmp_path, data, "2026-12-01 13:15", {"2026-12-01 12:15": ("LONG", 60)},
                         monkeypatch=monkeypatch)
    row = [r for r in read(out, "signals_log.csv") if r["bar_time_ist"] == "2026-12-01 12:15"][0]
    assert "missing candle" in row["note"] and row["action"] == "NO TRADE"
    assert fe.load_state(out)["position"] is None


# ------------------------------------------------------------ the record
def test_records_are_append_only_and_checks_are_idempotent(tmp_path, monkeypatch):
    data = candles(flat=True)
    out, _ = run_through(tmp_path, data, "2026-12-02 15:15", {"2026-12-01 11:15": ("LONG", 75)},
                         flips=["2026-12-02 10:15"], monkeypatch=monkeypatch)
    before = {n: open(os.path.join(out, n)).read() for n in ("trades.csv", "signals_log.csv", "equity_curve.csv")}
    # the same check again: nothing new to process, nothing duplicated
    fe.run_check(now=ts("2026-12-02 15:35"), out_dir=out, fetch=lambda n: data[data.index <= n],
                 record_type="test", forward_start=START)
    assert open(os.path.join(out, "trades.csv")).read() == before["trades.csv"]
    assert open(os.path.join(out, "equity_curve.csv")).read() == before["equity_curve.csv"]
    # later checks only ever add to the end
    run_through(tmp_path, data, "2026-12-04 15:15", {}, monkeypatch=monkeypatch, start=START)
    for n, old in before.items():
        assert open(os.path.join(out, n)).read().startswith(old)


def test_missed_checks_are_caught_up_in_order(tmp_path, monkeypatch):
    data = candles()
    monkeypatch.setattr(fe.core, "analyze", scripted_analyze({}))
    out = str(tmp_path / "rec")
    fe.run_check(now=ts("2026-12-01 15:35"), out_dir=out, fetch=lambda n: data[data.index <= n],
                 record_type="test", forward_start=START)
    bars = [r["bar_time_ist"] for r in read(out, "signals_log.csv")]
    assert bars == [b.strftime("%Y-%m-%d %H:%M") for b in cal.bars_on("2026-12-01")]


def test_buy_and_hold_baseline_starts_with_the_same_capital_at_the_first_open(tmp_path, monkeypatch):
    data = candles()
    out, _ = run_through(tmp_path, data, "2026-12-01 09:15", {}, monkeypatch=monkeypatch)
    st = fe.load_state(out)
    first_open = float(data.loc[ts(START), "Open"])
    assert st["bh_units"] == round(cfg.STARTING_CAPITAL * (1 - cfg.COST_PER_SIDE) / first_open, 6)
    eq = read(out, "equity_curve.csv")[0]
    assert float(eq["equity_inr"]) == cfg.STARTING_CAPITAL


def test_a_record_from_another_strategy_version_is_refused(tmp_path):
    out = tmp_path / "rec"
    out.mkdir()
    (out / "state.json").write_text('{"strategy_version": "0.9"}')
    with pytest.raises(RuntimeError):
        fe.load_state(str(out))


def test_nothing_happens_before_the_forward_start_date(tmp_path):
    s = fe.run_check(now=ts("2026-11-30 11:20"), out_dir=str(tmp_path / "rec"),
                     fetch=lambda n: (_ for _ in ()).throw(AssertionError("fetched")), record_type="test",
                     forward_start=START)
    assert s["status"] == "SKIPPED" and "before forward-test start" in s["headline"]


def test_commit_message_and_email_describe_the_check():
    s = {"status": "OK", "now": "2027-01-12 11:20", "signal": "HOLD", "events": []}
    assert fe.commit_message(s) == "Signal check 2027-01-12 11:20 IST: HOLD"
    assert fe.email_for(s) is None
    s["events"] = [{"type": "EXIT", "trade_id": 3, "direction": "LONG", "price": 25000.0, "time": "t",
                    "reason": "TRAILING STOP", "pnl": -120.5, "pnl_pct": -0.4, "capital": 99879.5}]
    subject, body = fe.email_for(s)
    assert "Exit" in subject and "-120.50" in body
    assert "exit LONG #3" in fe.commit_message(s)


def test_signal_flicker_during_a_trade_is_logged_but_not_emailed():
    flicker = {"status": "OK", "now": "t", "signal": "HOLD",
               "events": [{"type": "SIGNAL", "from": "LONG", "to": "HOLD", "time": "t", "price": 1.0, "in_position": True}]}
    assert fe.email_for(flicker) is None
    flicker["events"][0]["in_position"] = False
    assert "Signal change" in fe.email_for(flicker)[0]
