"""verify_log.py catches edits, gaps and rule breaks; record.stats reports neutral numbers."""

import os
import shutil
import subprocess

import pandas as pd
import pytest

import forward_engine as fe
import nse_calendar as cal
import record
import verify_log
from helpers import candles, scripted_analyze

START = "2026-12-01 09:15"


@pytest.fixture
def rec(tmp_path, monkeypatch):
    data = candles(flat=True)
    monkeypatch.setattr(fe.core, "analyze", scripted_analyze(
        {"2026-12-01 11:15": ("LONG", 75), "2026-12-04 10:15": ("LONG", 20)},
        ["2026-12-02 15:15", "2026-12-07 14:15"]))
    out = str(tmp_path / "rec")
    for b in cal.expected_bars(cal.to_ist(START), cal.to_ist("2026-12-08 15:15")):
        fe.run_check(now=cal.bar_close(b) + pd.Timedelta(minutes=5), out_dir=out,
                     fetch=lambda n: data[data.index <= n], record_type="test", forward_start=START)
    return out


def result(out):
    return {name: ok for name, ok, _ in verify_log.verify(out, use_git=False).rows}


def test_a_clean_record_passes(rec):
    assert len(pd.read_csv(os.path.join(rec, "trades.csv"))) == 2
    assert all(v is not False for v in result(rec).values())


def test_an_edited_pnl_and_a_short_hold_are_caught(rec):
    p = os.path.join(rec, "trades.csv")
    d = pd.read_csv(p, dtype=str)
    d.loc[0, "pnl_inr"] = "5000.00"
    d.loc[1, "bars_held"] = "2"
    d.to_csv(p, index=False)
    assert result(rec)["trading rules followed on every trade"] is False


def test_a_position_size_outside_20_to_80_is_caught(rec):
    p = os.path.join(rec, "trades.csv")
    d = pd.read_csv(p, dtype=str)
    d.loc[0, "position_size_pct"] = "95.0"
    d.to_csv(p, index=False)
    assert result(rec)["trading rules followed on every trade"] is False


def test_a_same_candle_fill_look_ahead_is_caught(rec):
    p = os.path.join(rec, "trades.csv")
    d = pd.read_csv(p, dtype=str)
    d.loc[0, "entry_time_ist"] = d.loc[0, "signal_time_ist"]
    d.to_csv(p, index=False)
    assert result(rec)["trading rules followed on every trade"] is False


def test_a_deleted_check_and_a_duplicated_trade_are_caught(rec):
    p = os.path.join(rec, "signals_log.csv")
    d = pd.read_csv(p, dtype=str, keep_default_na=False)
    d.drop(index=[10]).to_csv(p, index=False)
    p2 = os.path.join(rec, "trades.csv")
    t = pd.read_csv(p2, dtype=str)
    pd.concat([t, t.iloc[[0]]]).to_csv(p2, index=False)
    r = result(rec)
    assert r["no gaps in hourly checks"] is False and r["no duplicated trades"] is False


def test_git_history_detects_a_rewritten_past_row(rec, tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    folder = repo / "data" / "forward" / "v1.0"
    shutil.copytree(rec, folder)
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)
    git("init", "-q")
    git("-c", "user.email=t@t", "-c", "user.name=t", "add", ".")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "record")
    monkeypatch.setattr(verify_log, "ROOT", str(repo))
    rep = verify_log.Report()
    verify_log.check_git_append_only(rep, str(folder), ["trades.csv"])
    assert rep.rows[0][1] is True, rep.rows
    text = (folder / "trades.csv").read_text().replace("TRAILING STOP", "TRAILING STOP").replace(",LONG,", ",SHORT,", 1)
    (folder / "trades.csv").write_text(text)
    rep = verify_log.Report()
    verify_log.check_git_append_only(rep, str(folder), ["trades.csv"])
    assert rep.rows[0][1] is False


def test_stats_are_neutral_and_flag_too_few_trades():
    trades = pd.DataFrame({"pnl_inr": ["100", "-50", "-50"], "fees_inr": ["1", "1", "1"]})
    equity = pd.DataFrame({"equity_inr": ["100000", "100100", "99950", "100000"],
                           "buy_hold_inr": ["100000", "101000", "102000", "103000"]})
    s = record.stats(trades, equity)
    assert s["trades"] == 3 and s["wins"] == 1 and s["win_rate"] == 33.3
    assert s["avg_win"] == 100 and s["avg_loss"] == -50 and s["profit_factor"] == 1.0
    assert s["too_few"] is True
    assert s["buy_hold_return"] == 3.0 and s["max_drawdown"] == -0.15
    assert record.stats(pd.DataFrame(columns=["pnl_inr"]), pd.DataFrame(columns=["equity_inr"]))["win_rate"] is None


def test_health_turns_red_after_two_missed_checks():
    st = {"last_success_ist": "2026-12-14 11:20"}
    assert record.health(st, cal.to_ist("2026-12-14 12:25"))[0] == "ok"
    assert record.health(st, cal.to_ist("2026-12-14 14:25"))[0] == "late"
    assert record.health({"last_success_ist": None}, cal.to_ist("2026-12-01 10:00"))[0] in ("waiting", "late")
