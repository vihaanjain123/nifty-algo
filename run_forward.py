"""
Run ONE forward-test check now. This is what the GitHub Actions workflow calls every hour.

    python run_forward.py                 # check, append to data/forward/v1.0/, email events
    python run_forward.py --no-email
    python run_forward.py --message-file commit_msg.txt   # write the git commit message here

It never crashes on bad data: problems become a "SKIPPED: reason" row. Any unexpected error is
logged to heartbeat.log, emailed (if email is set up) and the process exits with code 1 so the
GitHub run shows red - but nothing is written to trades.csv.
"""

import argparse
import os
import sys
import traceback

import forward_engine as fe
import notify


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-email", action="store_true")
    ap.add_argument("--message-file")
    args = ap.parse_args(argv)
    try:
        summary = fe.run_check()
    except Exception as e:
        traceback.print_exc()
        os.makedirs(fe.FORWARD_DIR, exist_ok=True)
        fe.append_line(os.path.join(fe.FORWARD_DIR, "heartbeat.log"),
                       f"{fe.cal.now_ist().strftime('%Y-%m-%d %H:%M:%S')} IST | v{fe.cfg.VERSION} | forward | ERROR | "
                       f"{type(e).__name__}: {e}")
        if not args.no_email:
            notify.send(f"NiftyAlgo v{fe.cfg.VERSION}: ERROR in hourly check",
                        f"The hourly check failed with {type(e).__name__}: {e}\nNo trade was recorded. "
                        "See the GitHub Actions run log for details.")
        if args.message_file:
            with open(args.message_file, "w") as f:
                f.write(f"Signal check {fe.cal.now_ist().strftime('%Y-%m-%d %H:%M')} IST: ERROR ({type(e).__name__})")
        return 1

    print(f"[{summary['status']}] {summary.get('headline', '')}")
    for e in summary["events"]:
        print("  event:", e)
    if args.message_file:
        with open(args.message_file, "w") as f:
            f.write(fe.commit_message(summary))
    mail = fe.email_for(summary)
    if mail and not args.no_email:
        notify.send(*mail)
    return 0


if __name__ == "__main__":
    sys.exit(main())
