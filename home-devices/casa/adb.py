"""Thin, validated wrapper around the adb binary."""
import concurrent.futures
import ipaddress
import re
import shutil
import socket
import subprocess

PACKAGE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+$")
CODE = re.compile(r"^\d{6}$")
# Android picks the wireless debugging port in this range; some TVs also keep the fixed 5555.
SCAN_PORTS = [5555, *range(30000, 50001)]


class AdbError(Exception):
    """An adb failure with a message meant for the user (Italian)."""


def valid_ip(value):
    """Only private LAN addresses: the app must never reach out to the internet."""
    try:
        ip = ipaddress.IPv4Address(str(value))
    except ValueError:
        raise AdbError("Indirizzo IP non valido.") from None
    if not ip.is_private or ip.is_loopback or ip.is_unspecified or ip.is_multicast:
        raise AdbError("L'indirizzo deve essere della rete di casa (di solito 192.168.…).")
    return str(ip)


def valid_port(value):
    try:
        port = int(value)
    except (TypeError, ValueError):
        raise AdbError("Porta non valida.") from None
    if not 1024 <= port <= 65535:
        raise AdbError("Porta non valida.")
    return port


def valid_package(value):
    if not isinstance(value, str) or not PACKAGE.match(value):
        raise AdbError("Nome app non valido.")
    return value


def run(args, timeout=30):
    exe = shutil.which("adb")
    if not exe:
        raise AdbError("adb non è installato su questo telefono.")
    try:
        p = subprocess.run([exe, *args], capture_output=True, text=True, errors="replace",
                           timeout=timeout, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise AdbError("Il dispositivo non risponde. È acceso e sullo stesso Wi-Fi?") from None
    return p.returncode, (p.stdout + p.stderr).strip()


def shell(serial, command, timeout=30):
    code, out = run(["-s", serial, "shell", command], timeout)
    if code and re.search(r"device .*(not found|offline)|no devices|unauthorized|closed", out):
        raise AdbError("Dispositivo scollegato. Tocca Ricollega.")
    return out


def online():
    """{serial: state} as adb sees it now."""
    _, out = run(["devices"])
    rows = [line.split("\t") for line in out.splitlines() if "\t" in line]
    return {r[0].strip(): r[1].strip() for r in rows}


def connect(ip, port):
    """`adb connect` exits 0 even when it fails, so the text decides."""
    serial = f"{valid_ip(ip)}:{valid_port(port)}"
    try:
        _, out = run(["connect", serial], timeout=10)
    except AdbError:
        out = ""
    if "connected to" in out and online().get(serial) == "device":
        return serial
    run(["disconnect", serial], timeout=10)
    return None


def pair(ip, port, code):
    code = str(code).replace(" ", "")
    if not CODE.match(code):
        raise AdbError("Il codice è di 6 cifre.")
    _, out = run(["pair", f"{valid_ip(ip)}:{valid_port(port)}", code], timeout=30)
    if "Successfully paired" not in out:
        raise AdbError("Associazione non riuscita. Il codice scade quando chiudi la schermata: "
                       "riaprila e usa quello nuovo.")


def _is_open(ip, port, timeout):
    with socket.socket() as s:
        s.settimeout(timeout)
        if s.connect_ex((ip, port)) != 0:
            return False
        # A device scanning itself can connect a socket to itself: not a listening port.
        return s.getsockname() != s.getpeername()


def open_ports(ip, ports=None, timeout=0.4, workers=200):
    """Open ports among the ones wireless debugging uses, on one known device."""
    ip = valid_ip(ip)
    ports = SCAN_PORTS if ports is None else ports
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        hits = pool.map(lambda p: p if _is_open(ip, p, timeout) else None, ports)
        return [p for p in hits if p]
