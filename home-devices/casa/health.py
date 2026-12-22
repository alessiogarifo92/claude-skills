"""Read-only checks: one shell round trip, a parser, and plain-language findings."""
import re
import time

from . import adb

MARK = "@@"
SECTIONS = {
    "model": "getprop ro.product.model",
    "android": "getprop ro.build.version.release",
    "mem": "grep -E 'MemTotal|MemAvailable' /proc/meminfo",
    "disk": "df -k /data | tail -1",
    "uptime": "cat /proc/uptime",
    "battery": "dumpsys battery | grep -E 'present|level|temperature'",
    "apps": "pm list packages -3",
    "off": "pm list packages -d",
    "anim": "settings get global window_animation_scale",
}
MB, GB = 1024, 1024 * 1024  # in kB, the unit /proc/meminfo and df -k use


def command():
    return "; ".join(f"echo {MARK}{k}; {v}" for k, v in SECTIONS.items())


def packages(text):
    return sorted(re.findall(r"^package:(\S+)$", text, re.M))


def _num(pattern, text):
    m = re.search(pattern, text)
    return float(m.group(1)) if m else None


def parse(raw):
    parts = {}
    for chunk in raw.replace("\r", "").split(MARK)[1:]:
        key, _, body = chunk.partition("\n")
        parts[key.strip()] = body.strip()
    g = lambda k: parts.get(k, "")
    disk = g("disk").split()
    nums = [int(x) for x in disk if x.isdigit()]
    level, temp = _num(r"level: (\d+)", g("battery")), _num(r"temperature: (\d+)", g("battery"))
    has_battery = "present: false" not in g("battery")
    return {
        "model": g("model"), "android": g("android"),
        "mem_total": _num(r"MemTotal:\s+(\d+)", g("mem")), "mem_free": _num(r"MemAvailable:\s+(\d+)", g("mem")),
        "disk_total": nums[0] if len(nums) >= 3 else None, "disk_free": nums[2] if len(nums) >= 3 else None,
        "uptime_days": round((_num(r"^([\d.]+)", g("uptime")) or 0) / 86400, 1),
        "battery": level if has_battery else None, "battery_temp": temp / 10 if has_battery and temp else None,
        "apps": len(packages(g("apps"))), "apps_off": len(packages(g("off"))),
        "animations": g("anim") or "1",
    }


def findings(r, kind):
    """What is worth doing, most useful first. `action` is a key of actions.ACTIONS."""
    out = []
    free, total = r["disk_free"], r["disk_total"]
    if free is not None and total:
        low = free < (1 * GB if total < 16 * GB else total * 0.10)
        if low:
            out.append({"level": "warn", "text": f"Spazio quasi finito: {free / GB:.1f} GB liberi.".replace("0.", "0,", 1) if free < GB else f"Spazio quasi finito: {free / GB:.0f} GB liberi.", "action": "clear_cache"})
    if r["mem_free"] and r["mem_total"] and r["mem_free"] / r["mem_total"] < 0.15:
        out.append({"level": "warn", "text": f"Poca memoria libera: {r['mem_free'] / MB:.0f} MB.", "action": "free_memory"})
    if r["uptime_days"] >= 7:
        out.append({"level": "tip", "text": f"Acceso da {r['uptime_days']:.0f} giorni senza riavvio.", "action": "reboot"})
    if r["battery_temp"] and r["battery_temp"] >= 42:
        out.append({"level": "warn", "text": f"Batteria calda: {r['battery_temp']:.0f} °C. Lascialo raffreddare.", "action": None})
    if r["animations"] in ("1", "1.0", "null") and kind == "tv":
        out.append({"level": "tip", "text": "Animazioni a velocità piena: accorciarle rende i menu più pronti.", "action": "faster_animations"})
    return out


def scan(serial, kind):
    raw = adb.shell(serial, command(), timeout=60)
    if MARK + "model" not in raw:
        raise adb.AdbError("Controllo non riuscito. Tocca Ricollega e riprova.")
    result = parse(raw)
    result["at"] = int(time.time())
    result["findings"] = findings(result, kind)
    return result


def parse_last_used(text):
    """{package: epoch or None}. dumpsys repeats a package per interval: keep the latest."""
    last = {}
    for pkg, when in re.findall(r'package=(\S+) .*?lastTimeUsed="([^"]+)"', text):
        try:
            t = time.mktime(time.strptime(when[:19], "%Y-%m-%d %H:%M:%S"))
        except (ValueError, OverflowError):
            continue
        last[pkg] = max(last.get(pkg, 0), t)
    return {p: (int(t) if t > 86400 * 365 else None) for p, t in last.items()}  # 1970 = never used
