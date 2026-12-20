"""
NiftyAlgo: a NIFTY 50 algorithmic-trading learning app.

Pages:  Dashboard (live signal and why), Practice (your portfolio, the algorithm's account and a
        replay where you trade against the algorithm), Learn (lessons, glossary, quiz),
        Settings (email).

Run:    python3 app.py        then open http://127.0.0.1:5000
Email:  set it up on the Settings page, or use environment variables EMAIL_SENDER, EMAIL_PASSWORD,
        EMAIL_RECEIVER (recommended on a web host).

Educational tool - not financial advice.
"""

import os
import secrets
import smtplib
import threading
import time
import traceback
from collections import deque
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from urllib.parse import quote

import jinja2
from apscheduler.schedulers.background import BackgroundScheduler
from flask import Flask, jsonify, redirect, render_template, request, session
from markupsafe import Markup
from werkzeug.exceptions import HTTPException

import algo_core as core
import forward_engine as fe
import learn_content as lc
import nse_calendar as cal
import record
import strategy_config as strategy
import practice_trader as pr
import replay
import storage
import ui
import ui_assets

# ---------------------------------------------------------------- app setup
app = Flask(__name__)
app.jinja_env.loader = jinja2.DictLoader(ui.TEMPLATES)

# A random key is fine here: it only signs the session cookie that carries each visitor's
# practice/replay id, and losing it on restart just gives everyone a fresh practice account.
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

# Render (and most hosts) set RENDER; set NIFTYALGO_PUBLIC_SITE=1 yourself on any other host.
# On the public site, email settings come only from environment variables - see /settings.
PUBLIC_SITE = bool(os.environ.get("RENDER") or os.environ.get("NIFTYALGO_PUBLIC_SITE"))


def sid():
    """A random id for this visitor's browser, used to keep practice/replay accounts separate."""
    if "sid" not in session:
        session["sid"] = secrets.token_hex(8)
        session.permanent = True
    return session["sid"]


def term(name, label=None):
    """Dotted word with a hover definition."""
    definition = lc.short_definition(name)
    text = label or name
    if not definition:
        return Markup.escape(text)
    return Markup('<abbr class="term" tabindex="0" data-def="%s">%s</abbr>') % (definition, text)


app.jinja_env.globals.update(
    CSS=ui_assets.CSS, JS_COMMON=ui_assets.JS_COMMON, JS_PRACTICE=ui_assets.JS_PRACTICE,
    JS_REPLAY=ui_assets.JS_REPLAY, JS_LEARN=ui_assets.JS_LEARN,
    NAV=ui.NAV, DISCLAIMER=core.DISCLAIMER, t=term, STRATEGY=strategy,
    FILTER_NAMES=[("uptrend", "Big trend up (price and MA100 above MA400)"),
                  ("downtrend", "Big trend down (price and MA100 below MA400)"),
                  ("ma20_above_ma100", "MA20 above MA100"), ("ma20_below_ma100", "MA20 below MA100"),
                  ("close_above_ma20", "Close above MA20"), ("close_below_ma20", "Close below MA20"),
                  ("rsi_ok_long", "RSI in the long zone"), ("rsi_ok_short", "RSI in the short zone"),
                  ("candle_ok_long", "Candle agrees with a long"), ("candle_ok_short", "Candle agrees with a short"),
                  ("adx_strong", f"ADX above {strategy.ADX_MIN:g}"), ("ma_separated", "MA20/MA100 far enough apart"),
                  ("not_oscillating", "Price not whipsawing around MA20"), ("atr_justified", "Net move beats ATR"),
                  ("swing_meaningful", "Recent swing big enough"), ("not_choppy", "All 5 choppy-market checks pass"),
                  ("not_recovering", "Not bouncing back (shorts only)")])


@app.context_processor
def inject_globals():
    try:
        a, sample = core.current_analysis()
    except Exception:
        a, sample = None, False
    ticker = {"price": a["price"], "css": a["css"], "label": a["label"]} if a else None
    return {"ticker": ticker, "sample": sample, "badge": core.data_badge(),
            "market_open": core.market_is_open()}


# ---------------------------------------------------------------- email
SETTINGS_FILE = "settings.json"


def email_cfg():
    # On the public site, email only ever comes from this server's own environment variables -
    # a visitor can never type in credentials that get saved and used for everyone.
    s = {} if PUBLIC_SITE else storage.load_json(SETTINGS_FILE, {})
    env = {k: os.environ.get(k, "") for k in ("EMAIL_SENDER", "EMAIL_PASSWORD", "EMAIL_RECEIVER")}
    sender = env["EMAIL_SENDER"] or s.get("sender", "")
    password = env["EMAIL_PASSWORD"] or s.get("password", "")
    receiver = env["EMAIL_RECEIVER"] or s.get("receiver", "")
    daily = os.environ.get("EMAIL_DAILY_SUMMARY", "").lower() in ("1", "true", "yes") if PUBLIC_SITE \
        else bool(s.get("daily", False))
    return {"sender": sender, "password": password, "receiver": receiver,
            "ready": bool(sender and password and receiver), "from_env": any(env.values()),
            "has_password": bool(password), "daily": daily,
            "daily_time": os.environ.get("EMAIL_DAILY_TIME", "15:45") if PUBLIC_SITE else s.get("daily_time", "15:45")}


def send_email(subject, body):
    cfg = email_cfg()
    if not cfg["ready"]:
        print("Email skipped: sender, app password or receiver is not set")
        return False, "Email is not set up yet. Fill in all three fields on the Settings page."
    msg = MIMEMultipart()
    msg["From"], msg["To"], msg["Subject"] = cfg["sender"], cfg["receiver"], subject
    msg.attach(MIMEText(body + "\n\n" + core.DISCLAIMER, "plain"))
    try:
        server = smtplib.SMTP("smtp.gmail.com", 587, timeout=20)
        server.starttls()
        server.login(cfg["sender"], cfg["password"])
        server.sendmail(cfg["sender"], [x.strip() for x in cfg["receiver"].split(",") if x.strip()], msg.as_string())
        server.quit()
        print(f"Email sent: {subject}")
        return True, "Email sent. Check the inbox (and spam)."
    except Exception as e:
        print(f"Email failed: {e}")
        return False, f"Email failed: {e}. Check the address and the 16-character app password."


def signal_email(a):
    lines = [f"NIFTY 50 signal: {a['label']}", f"Level: {a['price']:,.2f}   Time: {a['time']} IST",
             f"Signal strength: {a['strength']}/100, so the paper trader would use {a['alloc_pct']}% of its capital.", "",
             "Why:"]
    lines += [f"  [{'yes' if c['ok'] else 'no '}] {c['title']}: {c['value']}" for c in a["conditions"]]
    return f"NIFTY signal: {a['label']}", "\n".join(lines)


def daily_summary():
    a, _ = core.current_analysis()
    if not a:
        return
    s = record.stats(record.table("trades.csv"), record.table("equity_curve.csv"))
    ps = pr.status()
    day = datetime.now().timetuple().tm_yday
    term_name = list(lc.GLOSSARY)[day % len(lc.GLOSSARY)]
    body = "\n".join([
        f"NIFTY 50 today: {a['label']} at {a['price']:,.2f} ({a['passed']} of 6 checks pass).", "",
        f"Forward test (v{strategy.VERSION}): Rs{s['equity']:,.0f} ({s['total_return']:+.2f}%), {s['trades']} completed trades; "
        f"NIFTY buy-and-hold {s['buy_hold_return']:+.2f}%.",
        f"Your practice portfolio: Rs{ps['total']:,.0f} ({ps['return_pct']:+.2f}%).", "",
        f"Word of the day: {term_name}. {lc.GLOSSARY[term_name][0]}"])
    send_email(f"NiftyAlgo daily summary: {a['label']}", body)


# ---------------------------------------------------------------- the hourly check
signal_history = deque(storage.load_json("signal_history.json", []), maxlen=60)
_check_lock = threading.Lock()


def run_check(force=False):
    """Read the latest closed hourly candle for the live display.

    This website never trades or records anything. The real forward-test record is written
    only by the GitHub Actions workflow (run_forward.py) and read here through record.py, so
    the Render site, the local app and the repo always show the same trades."""
    with _check_lock:
        a, _ = core.current_analysis(force)
        if not a:
            return None
        st = storage.load_json("state.json", {})
        if st.get("last_bar") != a["time"]:
            signal_history.append({"time": a["time_short"], "price": a["price"], "label": a["label"], "strength": a["strength"]})
            storage.save_json("signal_history.json", list(signal_history))
            st.update(last_bar=a["time"], last_side=a["side"])
            storage.save_json("state.json", st)
        return a


def watchdog(now=None):
    """Email if the forward-test record has had no successful check for 3+ market hours.

    GitHub Actions cannot warn that GitHub Actions itself stopped, so this second, independent
    check runs on the web server (and on any page view). At most one email per 3 hours."""
    now = cal.to_ist(now) if now is not None else cal.now_ist()
    if not cal.market_is_open(now):
        return False
    st = record.state()
    last = st.get("last_success_ist")
    if not last or cal.to_ist(last) < cal.to_ist(strategy.FORWARD_START + " 09:15"):
        if now < cal.to_ist(strategy.FORWARD_START + " 11:30"):
            return False
    missed = len(cal.expected_bars(cal.to_ist(last), now - fe.pd.Timedelta(hours=1))) if last else 99
    if missed < fe.ALERT_GAP_HOURS:
        return False
    sent = storage.load_json("watchdog.json", {})
    if sent.get("last") and (now - cal.to_ist(sent["last"])).total_seconds() < 3 * 3600:
        return False
    storage.save_json("watchdog.json", {"last": now.isoformat()})
    threading.Thread(target=send_email, daemon=True, args=(
        f"NiftyAlgo v{strategy.VERSION}: no successful check for {missed} market hours",
        f"The forward-test record's last successful hourly check was {last or 'never'} IST.\n"
        f"It is now {now.strftime('%Y-%m-%d %H:%M')} IST and NSE is open.\n\n"
        "Check the GitHub Actions tab of the repository for failed or missing runs.")).start()
    return True


def proof_context():
    """Everything the Proof page (and the record summaries) show, read from the shared record."""
    tr, eq, sig = record.table("trades.csv"), record.table("equity_curve.csv"), record.table("signals_log.csv")
    st = record.state()
    _, source = record.raw_text("state.json")
    stats = record.stats(tr, eq)
    why = record.why_rows(sig, set(tr.get("signal_time_ist", [])) | set(tr.get("exit_signal_time_ist", [])))
    trades = []
    for _, t in tr.iloc[::-1].iterrows():
        row = t.to_dict()
        pnl = float(row["pnl_inr"] or 0)
        row["css"] = "win" if pnl > 0 else "loss" if pnl < 0 else "flat"
        row["why_entry"], row["why_exit"] = why.get(row["signal_time_ist"]), why.get(row["exit_signal_time_ist"])
        trades.append(row)
    pos = st.get("position")
    if pos:
        pos = dict(pos, stop=fe.stop_level(pos))
    start = st.get("forward_start") or strategy.FORWARD_START
    now = cal.now_ist()
    started = now >= cal.to_ist(start + " 09:15")
    health, health_text = record.health(st, now)
    ok_rows = sig[sig["status"] == "OK"] if len(sig) else sig
    return {
        "version": strategy.VERSION, "frozen": strategy.FROZEN_DATE, "start": start, "repo": record.REPO,
        "days": (now.normalize() - cal.to_ist(start)).days + 1 if started else 0,
        "checks": int(st.get("checks_completed") or 0),
        "skipped": int((sig["status"] == "SKIPPED").sum()) if len(sig) else 0,
        "last_checked": st.get("last_run_ist"), "health": health, "health_text": health_text, "source": source,
        "capital0": strategy.STARTING_CAPITAL, "cost": f"{strategy.COST_PER_SIDE * 100:g}%",
        "stats": stats, "trades": trades, "position": pos, "pending": st.get("pending"),
        "equity": {"x": list(eq["bar_time_ist"]), "strategy": [float(x) for x in eq["equity_inr"]],
                   "buy_hold": [float(x) for x in eq["buy_hold_inr"]]},
        "recent": [r for _, r in sig.iloc[::-1].head(12).iterrows()],
        "heartbeat": list(reversed(record.heartbeat_lines(n=12))),
        "checks_ok": int(len(ok_rows)),
    }


def scheduled_check():
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M')}] Hourly check running...")
    try:
        watchdog()
    except Exception:
        traceback.print_exc()
    try:
        a = run_check(force=True)
        if a:
            print(f"Signal: {a['label']} | Level: {a['price']:,.2f} | Strength: {a['strength']}")
        else:
            print("No signal yet (not enough data)")
    except Exception:
        traceback.print_exc()


try:
    scheduler = BackgroundScheduler(timezone="Asia/Kolkata")   # daily summary times are Indian time, wherever the app runs
except Exception:
    scheduler = BackgroundScheduler(timezone="UTC")


def schedule_daily():
    cfg = email_cfg()
    try:
        scheduler.remove_job("daily")
    except Exception:
        pass
    if cfg["daily"]:
        try:
            hh, mm = [int(x) for x in cfg["daily_time"].split(":")]
            scheduler.add_job(daily_summary, "cron", day_of_week="mon-fri", hour=hh, minute=mm,
                              id="daily", replace_existing=True)
        except Exception as e:
            print(f"Could not schedule the daily summary: {e}")


def back(path, msg, ok=True):
    sep = "&" if "?" in path else "?"
    anchor = ""
    if "#" in path:
        path, anchor = path.split("#", 1)
        anchor = "#" + anchor
    return redirect(f"{path}{sep}msg={quote(msg)}&ok={1 if ok else 0}{anchor}")


# ---------------------------------------------------------------- pages
def _tour_now(a):
    """One plain sentence for the "what would it do right now" step of the 60-second tour."""
    if not a:
        return "The algorithm is still warming up - it needs about 420 hourly candles before it can read the market."
    if a["side"] == "HOLD":
        return (f"Right now: Hold. Only {a['passed']} of the six checks for a {a['lean'].lower()} pass, "
                f"so the algorithm stays in cash rather than guess.")
    verb = "buy" if a["side"] == "LONG" else "short"
    return (f"Right now: all six checks line up for a {verb}, with a signal strength of {a['strength']}/100 - "
            f"so the algorithm would put {a['alloc_pct']}% of its capital to work.")


@app.route("/")
def home():
    a = run_check()
    return render_template("home.html", title="NiftyAlgo", active="home", a=a,
                           candlestick_def=lc.GLOSSARY["Candlestick"][0], tour_now=_tour_now(a))


@app.route("/dashboard")
def dashboard():
    a = run_check()
    df, _ = core.get_data()
    price = a["price"] if a else float(df["Close"].iloc[-1])
    return render_template("dashboard.html", title="Dashboard", active="dashboard", a=a,
                           chart=core.chart_payload(df), rec=proof_context(),
                           history=list(reversed(signal_history))[:12])


_last_forced_refresh = 0.0
REFRESH_COOLDOWN = 30  # seconds - stops a crowd hammering Yahoo Finance and getting the server rate-limited


@app.route("/refresh")
def refresh():
    global _last_forced_refresh
    now = time.time()
    if now - _last_forced_refresh >= REFRESH_COOLDOWN:
        _last_forced_refresh = now
        core.get_data(force=True)  # the one place that actually waits for a fresh attempt at live data
    return redirect("/")


@app.route("/practice")
def practice():
    a, _ = core.current_analysis()
    ps = pr.status(sid())
    prices = {n: pr.price_of(n)[0] for n in pr.SYMBOLS}
    return render_template("practice.html", title="Practice", active="practice", a=a, ps=ps, prices=prices,
                           rec=proof_context())


@app.route("/practice/buy", methods=["POST"])
def practice_buy():
    try:
        qty = int(request.form.get("qty", "0"))
    except ValueError:
        qty = 0
    ok, msg = pr.buy(sid(), request.form.get("name", ""), qty)
    return back("/practice#portfolio", msg, ok)


@app.route("/practice/sell", methods=["POST"])
def practice_sell():
    try:
        qty = int(request.form.get("qty", "0"))
    except ValueError:
        qty = 0
    ok, msg = pr.sell(sid(), request.form.get("name", ""), qty)
    return back("/practice#portfolio", msg, ok)


@app.route("/practice/reset", methods=["POST"])
def practice_reset():
    pr.reset(sid())
    return back("/practice#portfolio", "Practice portfolio reset to Rs1,00,000.")


# ---- replay API (each visitor's round is kept separate by sid(), see replay.py)
@app.route("/api/replay/state")
def api_replay_state():
    return jsonify(replay.public_state(replay.get_state(sid())))


@app.route("/api/replay/new", methods=["POST"])
def api_replay_new():
    try:
        return jsonify(replay.public_state(replay.new_session(sid())))
    except Exception as e:
        traceback.print_exc()
        return jsonify({"active": False, "error": f"Could not start a round: {e}"})


@app.route("/api/replay/step", methods=["POST"])
def api_replay_step():
    n = (request.get_json(silent=True) or {}).get("n", 1)
    return jsonify(replay.public_state(replay.step(n, sid())))


@app.route("/api/replay/act", methods=["POST"])
def api_replay_act():
    body = request.get_json(silent=True) or {}
    state, msg = replay.act(str(body.get("action", "")), body.get("pct", 50), sid())
    ok = bool(state) and not msg.startswith(("You already", "You have no", "This round", "Unknown", "Start a"))
    return jsonify({"ok": ok, "message": msg, "state": replay.public_state(state)})


@app.route("/proof")
def proof():
    return render_template("proof.html", title="Proof", active="proof", rec=proof_context(), light_default=True)


@app.route("/proof/<name>.csv")
def proof_csv(name):
    """The raw record files, exactly as committed, for the Export CSV buttons."""
    if name not in ("trades", "signals_log", "equity_curve"):
        return "Not found", 404
    text, _ = record.raw_text(f"{name}.csv")
    if text is None:
        text = ",".join({"trades": fe.TRADE_COLS, "signals_log": fe.SIGNAL_COLS, "equity_curve": fe.EQUITY_COLS}[name]) + "\n"
    return app.response_class(text, mimetype="text/csv", headers={
        "Content-Disposition": f"attachment; filename=niftyalgo_v{strategy.VERSION}_{name}.csv"})


@app.route("/learn")
def learn():
    patterns = [dict(p, svg=lc.candle_svg(p["candles"], p["bias"])) for p in lc.PATTERNS]
    return render_template("learn.html", title="Learn", active="learn", lessons=lc.LESSONS, patterns=patterns,
                           glossary=list(lc.GLOSSARY.items()), quiz=lc.QUIZ)


@app.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        if PUBLIC_SITE:
            return back("/settings", "Email settings are fixed by this server's environment on the public site.", False)
        s = storage.load_json(SETTINGS_FILE, {})
        s["sender"] = request.form.get("sender", "").strip()
        s["receiver"] = request.form.get("receiver", "").strip()
        if request.form.get("password"):
            s["password"] = request.form["password"].replace(" ", "")
        s["daily"] = bool(request.form.get("daily"))
        s["daily_time"] = request.form.get("daily_time") or "15:45"
        storage.save_json(SETTINGS_FILE, s)
        schedule_daily()
        return back("/settings", "Settings saved.")
    cfg = email_cfg()
    cfg.pop("password")
    return render_template("settings.html", title="Settings", active="settings", cfg=cfg, public_site=PUBLIC_SITE)


@app.route("/settings/test", methods=["POST"])
def settings_test():
    if PUBLIC_SITE:
        return back("/settings", "Email settings are fixed by this server's environment on the public site.", False)
    s = storage.load_json(SETTINGS_FILE, {})
    s["sender"] = request.form.get("sender", "").strip()
    s["receiver"] = request.form.get("receiver", "").strip()
    if request.form.get("password"):
        s["password"] = request.form["password"].replace(" ", "")
    s["daily"] = bool(request.form.get("daily"))
    s["daily_time"] = request.form.get("daily_time") or "15:45"
    storage.save_json(SETTINGS_FILE, s)
    schedule_daily()
    ok, msg = send_email("NiftyAlgo test email", "This is a test. If you can read it, email alerts are working.")
    return back("/settings", msg, ok)


@app.route("/health")
@app.route("/healthz")
def healthz():
    return "ok"


@app.errorhandler(Exception)
def handle_error(e):
    if isinstance(e, HTTPException):
        return e
    traceback.print_exc()  # the full error goes to the server log, never to the visitor
    return render_template(
        "error.html", title="Error", active="",
        message="Something went wrong loading this page. This is usually Yahoo Finance being slow "
                "or unreachable. Try refreshing in a few seconds."), 500


_scheduler_started = False


def start_scheduler():
    """Starts the hourly check once. Runs at import time so it works the same under
    `python app.py` and under gunicorn (which never executes `if __name__ == "__main__"`).
    Guarded so a second import, or a stray reload, can't start a second scheduler - run the
    Procfile's single worker, not several, or each worker would still get its own."""
    global _scheduler_started
    if _scheduler_started:
        return
    _scheduler_started = True
    scheduler.add_job(scheduled_check, "interval", hours=1, id="hourly")
    schedule_daily()
    scheduler.start()
    print("Scheduler started: checking the NIFTY signal every hour")
    threading.Thread(target=scheduled_check, daemon=True).start()


start_scheduler()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"NiftyAlgo is running at http://127.0.0.1:{port}")
    app.run(debug=False, port=port, host="0.0.0.0")
