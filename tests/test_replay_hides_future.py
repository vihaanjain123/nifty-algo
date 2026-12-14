"""
The Practice replay is only interesting if you can't peek at the future. These tests check
that the server-side state the browser receives never contains bars beyond the current
cursor, and that dates stay masked as "Day N" until the round ends.
"""

import re

import replay


def test_public_state_only_includes_bars_up_to_the_cursor():
    state = replay.new_session()
    public = replay.public_state(state)
    cursor = public["cursor"]

    for series in public["bars"].values():
        assert len(series) == cursor + 1

    assert all(e["bar"] <= cursor for e in public["events"])


def test_dates_are_masked_until_the_round_ends():
    state = replay.new_session()
    public = replay.public_state(state)

    assert "reveal" not in public
    for label in public["bars"]["x"]:
        assert re.match(r"^Day \d+ \d{2}:\d{2}$", label), f"leaked a real date: {label}"


def test_stepping_forward_never_exposes_more_than_the_new_cursor():
    replay.new_session()
    state = replay.step(5)
    public = replay.public_state(state)
    cursor = public["cursor"]

    for series in public["bars"].values():
        assert len(series) == cursor + 1


def test_reveal_only_appears_once_the_round_is_done():
    state = replay.new_session()
    last_step = len(state["bars"]["x"]) - 1 - replay.HISTORY_BARS
    state = replay.step(last_step)
    public = replay.public_state(state)

    assert public["done"] is True
    assert "reveal" in public
    assert re.match(r"^\d{2} \w{3} \d{4} to \d{2} \w{3} \d{4}$", public["reveal"])
