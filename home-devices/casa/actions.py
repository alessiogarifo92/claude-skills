"""The only changes the app can make. Anything not in ACTIONS cannot be run, by the UI or by Claude."""
import time

from . import adb, health, store

# Never switched off or stopped: the system, and apps whose loss locks the user out of something.
PROTECTED_PREFIX = ("android", "com.android.", "com.google.", "com.samsung.", "com.sec.", "com.mediatek.",
                    "com.xiaomi.", "com.miui.", "com.mitv.", "com.termux", "com.anthropic.")
PROTECTED_WORD = ("bank", "banca", "banco", "intesa", "unicredit", "abnamro", "rabo", "ing.mobile", "bunq", "revolut",
                  "paypal", "satispay", "itsme", "digid", "spid", "poste", "authenticator", "wallet", "keyboard", "launcher")

ACTIONS = {
    "clear_cache": {"label": "Svuota la cache", "note": "Cancella i file temporanei. Foto, app e accessi restano."},
    "free_memory": {"label": "Libera memoria", "note": "Chiude le app ferme in secondo piano."},
    "faster_animations": {"label": "Menu più rapidi", "note": "Dimezza la durata delle animazioni.", "undo": "normal_animations"},
    "normal_animations": {"label": "Animazioni normali", "note": "Rimette le animazioni come in origine.", "undo": "faster_animations"},
    "stop_app": {"label": "Chiudi app", "note": "Ferma l'app adesso. Si riapre normalmente.", "app": True},
    "disable_app": {"label": "Metti a riposo", "note": "L'app sparisce e non consuma più, ma dati e accessi restano. Si riattiva quando vuoi.",
                    "app": True, "undo": "enable_app"},
    "enable_app": {"label": "Riattiva", "note": "Rimette l'app com'era.", "app": True, "undo": "disable_app"},
    "reboot": {"label": "Riavvia", "note": "Dopo il riavvio dovrai riaccendere Debug wireless sul dispositivo."},
}


def protected(package):
    p = package.lower()
    return p.startswith(PROTECTED_PREFIX) or any(w in p for w in PROTECTED_WORD)


def check(device, action, package=None):
    """Raise unless this exact change is allowed on this device."""
    spec = ACTIONS.get(action)
    if not spec:
        raise adb.AdbError("Operazione non prevista.")
    if device.get("host") and action in ("reboot", "free_memory"):
        raise adb.AdbError("Su questo telefono no: chiuderebbe anche questa app.")
    if spec.get("app"):
        adb.valid_package(package)
        if protected(package):
            raise adb.AdbError("Questa app è protetta: è di sistema, bancaria o di identità.")
    return spec


def _animations(serial, scale):
    keys = ("window_animation_scale", "transition_animation_scale", "animator_duration_scale")
    adb.shell(serial, "; ".join(f"settings put global {k} {scale}" for k in keys))
    got = adb.shell(serial, f"settings get global {keys[0]}")
    return got.strip() == str(scale)


def _free(serial):
    disk = [int(x) for x in adb.shell(serial, "df -k /data | tail -1").split() if x.isdigit()]
    return disk[2] if len(disk) >= 3 else 0


def run(device, action, package=None):
    """Apply one change and verify it took effect. Returns the sentence shown to the user."""
    spec = check(device, action, package)
    serial = device["serial"]
    ok, text = True, ""
    if action == "clear_cache":
        before = _free(serial)
        # The argument is the free space to aim for: small on a TV, or every cache is wiped on each run.
        adb.shell(serial, f"pm trim-caches {'4G' if device['kind'] == 'tv' else '100G'}", timeout=300)
        gained = max(0, _free(serial) - before) / health.MB
        text = f"Liberati {gained:.0f} MB." if gained >= 1 else "Era già pulito: niente da liberare."
    elif action == "free_memory":
        adb.shell(serial, "am kill-all")
        text = "App in secondo piano chiuse."
    elif action in ("faster_animations", "normal_animations"):
        ok = _animations(serial, "0.5" if action == "faster_animations" else "1.0")
        text = "Fatto." if ok else "Il dispositivo non ha accettato la modifica."
    elif action == "stop_app":
        adb.shell(serial, f"am force-stop {package}")
        text = "App chiusa."
    elif action in ("disable_app", "enable_app"):
        off = action == "disable_app"
        if off and package not in health.packages(adb.shell(serial, "pm list packages -3")):
            raise adb.AdbError("Si possono mettere a riposo solo le app installate da te.")
        adb.shell(serial, f"pm disable-user --user 0 {package}" if off else f"pm enable {package}")
        ok = (package in health.packages(adb.shell(serial, "pm list packages -d"))) == off
        text = ("App a riposo." if off else "App riattivata.") if ok else "Il dispositivo non lo permette per questa app."
    elif action == "reboot":
        adb.run(["-s", serial, "reboot"], timeout=20)
        text = "Riavvio in corso."
    undo = {"action": spec["undo"], "package": package} if ok and spec.get("undo") else None
    store.log(device["id"], action, " · ".join(x for x in (package, text) if x), ok, undo)
    if not ok:
        raise adb.AdbError(text)
    return text


def apps(device):
    """Apps the user installed, longest unused first, with what can be done about each."""
    serial = device["serial"]
    mine = health.packages(adb.shell(serial, "pm list packages -3"))
    off = set(health.packages(adb.shell(serial, "pm list packages -d")))
    used = health.parse_last_used(adb.shell(serial, "dumpsys usagestats", timeout=60))
    now = time.time()
    rows = [{"package": p, "off": p in off, "protected": protected(p),
             "days": int((now - used[p]) / 86400) if used.get(p) else None} for p in mine]
    # Never seen in the stats is not proof of never used (Android drops old records): shown as unknown.
    return sorted(rows, key=lambda r: (r["off"], r["protected"], -(r["days"] if r["days"] is not None else 99999)))
