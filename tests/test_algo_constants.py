"""
Locks the numbers that define the trading rules, so they can't drift by accident while the
app is restyled or made more reliable for the exhibition.

Risk management (trailing stop, hold, cooldown, costs, position sizing) matches the locked
25-stock backtest exactly (see backtest_multi.py and results_summary.txt). The signal
thresholds (ADX_MIN and friends) were deliberately loosened after that backtest, to trade
more often for the live demo - see the comment above them in algo_core.py for why that's
honest (it doesn't change the win rate) rather than curve-fitting.

If one of these asserts fails, a real setting changed - update learn_content.py's ADX text
and this file together, deliberately, rather than letting it drift.
"""

import algo_core as core
import paper_trader as pt
import practice_trader as prac


def test_choppy_market_and_trend_thresholds():
    assert core.ADX_MIN == 20
    assert core.MA_SEPARATION_MIN == 0.35
    assert core.SWING_MIN_PCT == 0.007
    assert core.ATR_JUSTIFIED_MULT == 0.35
    assert core.MAX_MA20_CROSSES == 4


def test_trailing_stop_is_one_point_five_percent():
    assert core.TRAILING_STOP_PCT == 0.015


def test_minimum_hold_is_six_bars():
    assert core.MIN_HOLD_BARS == 6


def test_cooldown_after_a_stop_is_six_bars():
    assert core.COOLDOWN_BARS == 6


def test_simulated_cost_is_three_basis_points_per_side():
    assert pt.COST_PER_SIDE == 0.0003
    assert prac.COST_PER_SIDE == 0.0003


def test_position_sizing_range_is_20_to_80_percent():
    assert pt.MIN_ALLOC == 20.0
    assert pt.MAX_ALLOC == 80.0
    assert pt.allocation_pct(0) == 20.0
    assert pt.allocation_pct(100) == 80.0
    assert pt.allocation_pct(50) == 50.0


def test_starting_capital_is_one_lakh():
    assert pt.STARTING_CAPITAL == 100000.0
    assert prac.START_CASH == 100000.0
