"""
Behavioural checks for the trading rules in paper_trader.algo_on_bar: the minimum hold,
the 1.5% trailing stop, and the cooldown after a stop. These mirror algo_core's constants
test but exercise the actual logic instead of just reading the numbers.
"""

import paper_trader as pt


def bar(price, side="HOLD", strength=0, ma_signal=True, ma_signal_short=False, time="t"):
    return {"price": price, "time": time, "side": side, "strength": strength,
            "ma_signal": ma_signal, "ma_signal_short": ma_signal_short}


def test_position_is_not_closed_before_the_minimum_hold_even_if_stop_would_trigger():
    acct = pt.Account()
    pt.algo_on_bar(acct, bar(100, side="LONG", strength=80))
    assert acct.d["position"] is not None

    # Price crashes hard (far past the 1.5% trailing stop) on the very next bar.
    for _ in range(4):  # bars 2..5, still under MIN_HOLD_BARS (6)
        pt.algo_on_bar(acct, bar(50))
        assert acct.d["position"] is not None, "closed before the minimum hold"


def test_trailing_stop_closes_the_position_and_starts_a_cooldown():
    acct = pt.Account()
    pt.algo_on_bar(acct, bar(100, side="LONG", strength=80))        # bar 1: open
    for _ in range(5):
        pt.algo_on_bar(acct, bar(100))                              # bars 2-6: hold at entry price
    assert acct.d["position"] is not None

    events = pt.algo_on_bar(acct, bar(98))                          # bar 7: -2%, past the 1.5% stop
    assert acct.d["position"] is None
    assert events and events[0]["reason"] == "TRAILING STOP"
    assert acct.d["cooldown"] == pt.core.COOLDOWN_BARS


def test_cooldown_blocks_a_new_entry_for_six_bars_after_a_stop():
    acct = pt.Account()
    pt.algo_on_bar(acct, bar(100, side="LONG", strength=80))
    for _ in range(5):
        pt.algo_on_bar(acct, bar(100))
    pt.algo_on_bar(acct, bar(98))                                   # stop hit, cooldown = 6
    assert acct.d["position"] is None

    for _ in range(5):                                              # cooldown still counting down
        pt.algo_on_bar(acct, bar(98, side="LONG", strength=80))
        assert acct.d["position"] is None, "opened a new trade during the cooldown"

    pt.algo_on_bar(acct, bar(98, side="LONG", strength=80))         # cooldown has now elapsed
    assert acct.d["position"] is not None
