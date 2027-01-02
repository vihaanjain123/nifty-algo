# Forward paper-test record (the real one)

`v1.0/` is the forward record of strategy v1.0 (rules: `strategy_config.json`, git tag
`strategy-v1.0-frozen`). It starts empty and is written ONLY by the GitHub Actions workflow
`.github/workflows/forward-check.yml`, once an hour while NSE is open, from the start date
in `strategy_config.json` (`forward_start`).

| File | What it is | Changes allowed |
|---|---|---|
| `trades.csv` | one row per completed trade, written once when it closes | append only |
| `signals_log.csv` | one row per hourly candle checked, plus one per skipped check (with its reason) | append only |
| `equity_curve.csv` | portfolio value after every candle, next to NIFTY buy-and-hold | append only |
| `heartbeat.log` | one line per workflow run | append only |
| `state.json` | open position, pending order, counters | overwritten each run |

Never edit these files by hand. Run `python verify_log.py` to check them against the rules
and against every earlier commit. A new strategy version gets a new folder (`v1.1/`, ...),
with its own start date; this folder is never rewritten.
