"""Known devices: adding, finding again after a reboot, removing."""
import re
import secrets
import socket

from . import adb, health, mdns, store

KINDS = ("tv", "tablet", "phone")


def own_ip():
    """This phone's LAN address. Connecting a UDP socket sends nothing."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.168.255.254", 9))
            return s.getsockname()[0]
        except OSError:
            return None


def get(device_id):
    device = store.load()["devices"].get(device_id)
    if not device:
        raise adb.AdbError("Dispositivo sconosciuto.")
    return {**device, "id": device_id, "serial": f"{device['ip']}:{device.get('port') or 0}",
            "host": device["ip"] == own_ip()}


def all_devices():
    return [get(i) for i in store.load()["devices"]]


def add(name, kind, ip, port=None):
    name = re.sub(r"\s+", " ", str(name or "")).strip()[:30]
    if not name:
        raise adb.AdbError("Dai un nome al dispositivo.")
    if kind not in KINDS:
        raise adb.AdbError("Tipo di dispositivo non valido.")
    ip = adb.valid_ip(ip)
    with store.edit() as state:
        for known_id, known in state["devices"].items():
            if known["ip"] == ip:  # paired again: same device, not a copy
                known.update(name=name, kind=kind, port=port or known.get("port"))
                return known_id
        device_id = secrets.token_hex(4)
        state["devices"][device_id] = {"name": name, "kind": kind, "ip": ip, "port": port, "model": None, "scan": None}
    return device_id


def remove(device_id):
    device = get(device_id)
    adb.run(["disconnect", device["serial"]])
    with store.edit() as state:
        state["devices"].pop(device_id, None)


def _try(ip, ports):
    for port in ports:
        if port and adb.connect(ip, port):
            return port
    return None


def _model(ip, port):
    return adb.shell(f"{ip}:{port}", "getprop ro.product.model", timeout=10).strip()


def connect(device_id):
    """Find the device again: last port, then what the network announces, then a port scan."""
    device = get(device_id)
    ip = device["ip"]
    if adb.online().get(device["serial"]) == "device":
        return device
    port = _try(ip, [device.get("port")])
    if not port:
        seen = [s for s in mdns.discover() if s["kind"] == "connect"]
        port = _try(ip, [s["port"] for s in seen if s["ip"] == ip])
        if not port and device.get("model"):
            # The router may have handed out a new address: accept it only for the same model,
            # and never one that already belongs to another known device.
            taken = {d["ip"] for d in all_devices()}
            for s in seen:
                if s["ip"] not in taken and _try(s["ip"], [s["port"]]):
                    if _model(s["ip"], s["port"]) == device["model"]:
                        ip, port = s["ip"], s["port"]
                        break
                    adb.run(["disconnect", f"{s['ip']}:{s['port']}"])
    if not port:
        port = _try(ip, adb.open_ports(ip))
    if not port:
        raise adb.AdbError("Non lo trovo. Accendilo e controlla che Debug wireless sia attivo: si spegne a ogni riavvio.")
    with store.edit() as state:
        state["devices"][device_id].update(ip=ip, port=port)
    model = _model(ip, port)
    with store.edit() as state:
        state["devices"][device_id]["model"] = model
    return get(device_id)


def pair(ip, port, code, name, kind):
    """Pair, remember, connect. The device is kept even if the first connection fails."""
    adb.pair(ip, port, code)
    device_id = add(name, kind, ip)
    connect(device_id)
    return device_id


def scan(device_id):
    device = connect(device_id)
    result = health.scan(device["serial"], device["kind"])
    with store.edit() as state:
        state["devices"][device_id]["scan"] = result
    return result
