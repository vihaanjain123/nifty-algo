"""market_is_open() decides whether to show the "markets are closed" note on the dashboard."""

import pandas as pd

import algo_core as core


def at(day, time):
    return pd.Timestamp(f"{day} {time}", tz="Asia/Kolkata")


def test_open_on_a_weekday_during_trading_hours():
    assert core.market_is_open(at("2026-12-14", "11:00")) is True  # a Monday


def test_closed_before_market_opens():
    assert core.market_is_open(at("2026-12-14", "09:00")) is False


def test_closed_after_market_closes():
    assert core.market_is_open(at("2026-12-14", "16:00")) is False


def test_closed_on_a_weekend():
    assert core.market_is_open(at("2026-12-12", "11:00")) is False  # a Saturday
    assert core.market_is_open(at("2026-12-13", "11:00")) is False  # a Sunday
