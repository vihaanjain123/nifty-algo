# Archive

Early scripts from the build of this project, kept to show how it progressed rather than
deleted. None of these are imported by the live app (`app.py`) — the current algorithm lives
in [`algo_core.py`](../algo_core.py).

- `day1.py`, `day2.py`, `day3.py` — first exercises (June 2026): variables, lists of dictionaries,
  then the first real `yfinance` download.
- `algo_v1.py` — the first full version of the trading rules, before they were rewritten into
  `algo_core.py` for the web app.
- `backtest.py`, `rsi_backtest.py` — early one-off backtests used while designing the rules.
- `signal_checker.py` — an early standalone script that printed the day's signal to the terminal,
  before there was a dashboard.

The real backtests used to test and validate the final rules are `backtest_hourly.py` and
`backtest_multi.py` in the project root.
