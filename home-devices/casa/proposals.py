"""Changes suggested by Claude. They wait here until the user taps Esegui."""
import secrets
import time

from . import actions, adb, devices, store

LIFETIME = 24 * 3600


def create(device_id, action, package, reason):
    device = devices.get(device_id)
    actions.check(device, action, package)
    with store.edit() as state:
        fresh = {k: p for k, p in state["proposals"].items() if time.time() - p["at"] < LIFETIME}
        for key, p in fresh.items():
            if (p["device"], p["action"], p["package"]) == (device_id, action, package):
                state["proposals"] = fresh
                return key
        key = secrets.token_hex(4)
        fresh[key] = {"device": device_id, "action": action, "package": package,
                      "reason": str(reason)[:300], "at": int(time.time())}
        state["proposals"] = fresh
    return key


def take(key):
    """Remove and return: a proposal can run once, even on a double tap."""
    with store.edit() as state:
        proposal = state["proposals"].pop(key, None)
    if not proposal or time.time() - proposal["at"] >= LIFETIME:
        raise adb.AdbError("Proposta scaduta o già usata.")
    return proposal


def resolve(key, approve):
    p = take(key)
    if not approve:
        return "Lasciato com'è."
    return actions.run(devices.connect(p["device"]), p["action"], p["package"])
