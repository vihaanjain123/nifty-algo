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
import smtplib
import threading
import traceback
from collections import deque
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from urllib.parse import quote

import jinja2
from apscheduler.schedulers.background import BackgroundScheduler
from flask import Flask, jsonify, redirect, render_template, request
from markupsafe import Markup
from werkzeug.exceptions import HTTPException

import algo_core as core
import learn_content as lc
import paper_trader as pt
import practice_trader as pr
import replay
import storage
import ui
import ui_assets

# ---------------------------------------------------------------- app setup
app = Flask(__name__)
app.jinja_env.loader = jinja2.DictLoader(ui.TEMPLATES)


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
    NAV=ui.NAV, DISCLAIMER=core.DISCLAIMER, t=term)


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
    s = storage.load_json(SETTINGS_FILE, {})
    env = {k: os.environ.get(k, "") for k in ("EMAIL_SENDER", "EMAIL_PASSWORD", "EMAIL_RECEIVER")}
    sender = env["EMAIL_SENDER"] or s.get("sender", "")
    password = env["EMAIL_PASSWORD"] or s.get("password", "")
    receiver = env["EMAIL_RECEIVER"] or s.get("receiver", "")
    return {"sender": sender, "password": password, "receiver": receiver,
            "ready": bool(sender and password and receiver), "from_env": any(env.values()),
            "has_password": bool(password), "daily": bool(s.get("daily", False)),
            "daily_time": s.get("daily_time", "15:45")}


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
    algo = pt.get_portfolio_status(a["price"])
    ps = pr.status()
    day = datetime.now().timetuple().tm_yday
    term_name = list(lc.GLOSSARY)[day % len(lc.GLOSSARY)]
    body = "\n".join([
        f"NIFTY 50 today: {a['label']} at {a['price']:,.2f} ({a['passed']} of 6 checks pass).", "",
        f"Algorithm account: Rs{algo['portfolio_value']:,.0f} ({algo['total_return']:+.2f}%), {algo['closed_trades']} closed trades.",
        f"Your practice portfolio: Rs{ps['total']:,.0f} ({ps['return_pct']:+.2f}%).", "",
        f"Word of the day: {term_name}. {lc.GLOSSARY[term_name][0]}"])
    send_email(f"NiftyAlgo daily summary: {a['label']}", body)


# ---------------------------------------------------------------- the hourly check
signal_history = deque(storage.load_json("signal_history.json", []), maxlen=60)
_check_lock = threading.Lock()


def run_check(force=False):
    """Read the latest closed hourly candle once, let the algorithm account act, and email on a new signal."""
    with _check_lock:
        a, _ = core.current_analysis(force)
        if not a:
            return None
        pt.process_bar(a)
        st = storage.load_json("state.json", {})
        if st.get("last_bar") != a["time"]:
            prev = st.get("last_side", "HOLD")
            signal_history.append({"time": a["time_short"], "price": a["price"], "label": a["label"], "strength": a["strength"]})
            storage.save_json("signal_history.json", list(signal_history))
            if a["side"] != prev and a["side"] in ("LONG", "SHORT"):
                subject, body = signal_email(a)
                threading.Thread(target=send_email, args=(subject, body), daemon=True).start()
            st.update(last_bar=a["time"], last_side=a["side"])
            storage.save_json("state.json", st)
        return a


def scheduled_check():
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M')}] Hourly check running...")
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
@app.route("/")
def dashboard():
    a = run_check()
    df, _ = core.get_data()
    price = a["price"] if a else float(df["Close"].iloc[-1])
    return render_template("dashboard.html", title="Dashboard", active="dashboard", a=a,
                           chart=core.chart_payload(df), algo=pt.get_portfolio_status(price),
                           history=list(reversed(signal_history))[:12])


@app.route("/refresh")
def refresh():
    core.get_data(force=True)  # the one place that actually waits for a fresh attempt at live data
    return redirect("/")


@app.route("/practice")
def practice():
    a, _ = core.current_analysis()
    ps = pr.status()
    prices = {n: pr.price_of(n)[0] for n in pr.SYMBOLS}
    algo = pt.get_portfolio_status(a["price"] if a else 0)
    return render_template("practice.html", title="Practice", active="practice", a=a, ps=ps, prices=prices, algo=algo)


@app.route("/practice/buy", methods=["POST"])
def practice_buy():
    try:
        qty = int(request.form.get("qty", "0"))
    except ValueError:
        qty = 0
    ok, msg = pr.buy(request.form.get("name", ""), qty)
    return back("/practice#portfolio", msg, ok)


@app.route("/practice/sell", methods=["POST"])
def practice_sell():
    try:
        qty = int(request.form.get("qty", "0"))
    except ValueError:
        qty = 0
    ok, msg = pr.sell(request.form.get("name", ""), qty)
    return back("/practice#portfolio", msg, ok)


@app.route("/practice/reset", methods=["POST"])
def practice_reset():
    pr.reset()
    return back("/practice#portfolio", "Practice portfolio reset to Rs1,00,000.")


@app.route("/practice/algo-reset", methods=["POST"])
def practice_algo_reset():
    pt.reset_live()
    return back("/practice#algo", "Algorithm account reset to Rs1,00,000.")


# ---- replay API
@app.route("/api/replay/state")
def api_replay_state():
    return jsonify(replay.public_state(replay.get_state()))


@app.route("/api/replay/new", methods=["POST"])
def api_replay_new():
    try:
        return jsonify(replay.public_state(replay.new_session()))
    except Exception as e:
        traceback.print_exc()
        return jsonify({"active": False, "error": f"Could not start a round: {e}"})


@app.route("/api/replay/step", methods=["POST"])
def api_replay_step():
    n = (request.get_json(silent=True) or {}).get("n", 1)
    return jsonify(replay.public_state(replay.step(n)))


@app.route("/api/replay/act", methods=["POST"])
def api_replay_act():
    body = request.get_json(silent=True) or {}
    state, msg = replay.act(str(body.get("action", "")), body.get("pct", 50))
    ok = bool(state) and not msg.startswith(("You already", "You have no", "This round", "Unknown", "Start a"))
    return jsonify({"ok": ok, "message": msg, "state": replay.public_state(state)})


@app.route("/learn")
def learn():
    patterns = [dict(p, svg=lc.candle_svg(p["candles"], p["bias"])) for p in lc.PATTERNS]
    return render_template("learn.html", title="Learn", active="learn", lessons=lc.LESSONS, patterns=patterns,
                           glossary=list(lc.GLOSSARY.items()), quiz=lc.QUIZ)


@app.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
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
    return render_template("settings.html", title="Settings", active="settings", cfg=cfg)


@app.route("/settings/test", methods=["POST"])
def settings_test():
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


if __name__ == "__main__":
    scheduler.add_job(scheduled_check, "interval", hours=1, id="hourly")
    schedule_daily()
    scheduler.start()
    print("Scheduler started: checking the NIFTY signal every hour")
    threading.Thread(target=scheduled_check, daemon=True).start()
    port = int(os.environ.get("PORT", 5000))
    print(f"NiftyAlgo is running at http://127.0.0.1:{port}")
    app.run(debug=False, port=port, host="0.0.0.0")
