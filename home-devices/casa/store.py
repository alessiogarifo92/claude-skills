"""State on disk: devices, proposals, action log. Shared by the server and devctl, so it is locked."""
import contextlib
import fcntl
import json
import os
import pathlib
import secrets
import time

DEFAULT = {"devices": {}, "proposals": {}, "chat": None}


def data_dir():
    path = pathlib.Path(os.environ.get("CASA_DATA") or pathlib.Path.home() / ".casa")
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


def _read():
    try:
        return {**DEFAULT, **json.loads((data_dir() / "state.json").read_text())}
    except FileNotFoundError:
        return json.loads(json.dumps(DEFAULT))


def load():
    return _read()


@contextlib.contextmanager
def edit():
    """Read-modify-write under a lock; the file is replaced whole, never half written."""
    with open(data_dir() / "lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = _read()
        yield state
        tmp = data_dir() / "state.json.tmp"
        tmp.write_text(json.dumps(state, indent=1, ensure_ascii=False))
        tmp.replace(data_dir() / "state.json")


def token():
    path = data_dir() / "token"
    if not path.exists():
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_urlsafe(24))
    return path.read_text().strip()


def log(device, action, detail, ok, undo=None):
    row = {"at": int(time.time()), "device": device, "action": action, "detail": detail, "ok": ok, "undo": undo}
    with open(data_dir() / "log.jsonl", "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def history(limit=30):
    try:
        lines = (data_dir() / "log.jsonl").read_text().splitlines()
    except FileNotFoundError:
        return []
    return [json.loads(line) for line in lines[-limit:]][::-1]
