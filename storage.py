"""Tiny JSON file storage. Everything the app remembers lives in the niftyalgo_data folder."""

import json
import os
import threading

DATA_DIR = os.environ.get(
    "NIFTYALGO_DATA",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "niftyalgo_data"),
)
os.makedirs(DATA_DIR, exist_ok=True)
_lock = threading.RLock()


def path(name):
    return os.path.join(DATA_DIR, name)


def load_json(name, default):
    with _lock:
        try:
            with open(path(name)) as f:
                return json.load(f)
        except Exception:
            return default


def save_json(name, obj):
    with _lock:
        tmp = path(name) + ".tmp"
        with open(tmp, "w") as f:
            json.dump(obj, f, indent=2)
        os.replace(tmp, path(name))


def lock():
    return _lock
