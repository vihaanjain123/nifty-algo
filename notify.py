"""
Email alerts for the forward test, sent through Gmail SMTP.

Credentials come ONLY from environment variables (GitHub Actions secrets or a local .env):
EMAIL_SENDER, EMAIL_PASSWORD (a Gmail app password), EMAIL_RECEIVER. They are never printed,
logged or written to any file. If any of the three is missing, email is silently off.
"""

import os
import smtplib
from email.mime.text import MIMEText

DISCLAIMER = "Educational paper trading only - not financial advice. No real money is involved."


def configured():
    return all(os.environ.get(k) for k in ("EMAIL_SENDER", "EMAIL_PASSWORD", "EMAIL_RECEIVER"))


def send(subject, body):
    """Send one email. Returns True/False and never raises (an email problem must not stop a check)."""
    if not configured():
        print("Email: not configured, skipped")
        return False
    sender = os.environ["EMAIL_SENDER"]
    receivers = [x.strip() for x in os.environ["EMAIL_RECEIVER"].split(",") if x.strip()]
    msg = MIMEText(body + "\n\n" + DISCLAIMER, "plain", "utf-8")
    msg["From"], msg["To"], msg["Subject"] = sender, ", ".join(receivers), subject
    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
            server.starttls()
            server.login(sender, os.environ["EMAIL_PASSWORD"])
            server.sendmail(sender, receivers, msg.as_string())
        print(f"Email sent: {subject}")
        return True
    except Exception as e:  # message only - never the credentials
        print(f"Email failed: {type(e).__name__}")
        return False
