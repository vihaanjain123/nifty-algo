"""
Checks the "never show a blank page" promise: if Yahoo Finance is unreachable, get_data()
must still return real, usable candles instantly (from the saved snapshot) instead of
raising or hanging.
"""

import algo_core as core


def test_falls_back_to_the_saved_snapshot_when_yfinance_fails(monkeypatch):
    def boom(*a, **k):
        raise ConnectionError("no network")

    monkeypatch.setattr(core.yf, "download", boom)
    core.clear_cache()
    core._badge = None

    df, sample = core.get_data(force=True)

    assert sample is True
    assert len(df) > 600
    assert "Using saved data from" in core.data_badge()


def test_cold_cache_never_blocks_on_a_slow_or_dead_network(monkeypatch):
    def hangs_forever(*a, **k):
        raise TimeoutError("network is unreachable")

    monkeypatch.setattr(core.yf, "download", hangs_forever)
    core.clear_cache()

    df, sample = core.get_data()  # force=False: must not attempt a live call at all on a cold cache

    assert sample is True
    assert len(df) > 0
