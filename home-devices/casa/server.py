"""Local web server: the UI and its JSON API. Listens on this phone only."""
import hmac
import http.cookies
import json
import mimetypes
import pathlib
import re
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import actions, adb, assistant, devices, mdns, proposals, store

WEB = pathlib.Path(__file__).resolve().parent.parent / "web"
PORT = 8765
COOKIE = "casa"
# Needed before the browser has the cookie (the install prompt fetches these without it). No data in them.
PUBLIC = re.compile(r"^/(manifest\.webmanifest|icon-\d+\.png|fonts/[a-z]+\.woff2|health)$")
CSP = "default-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
_locks, _locks_guard = {}, threading.Lock()


def device_lock(device_id):
    """One operation at a time per device: adb on a slow TV does not like overlaps."""
    with _locks_guard:
        return _locks.setdefault(device_id, threading.Lock())


def state():
    data = store.load()
    try:
        online, problem = adb.online(), None
    except adb.AdbError as e:
        online, problem = {}, str(e)
    known = devices.all_devices()
    names = {d["id"]: d["name"] for d in known}
    return {
        "problem": problem,
        "claude": bool(assistant.binary()),
        "chatting": bool(data["chat"]),
        "devices": [{**d, "online": online.get(d["serial"]) == "device"} for d in known],
        "actions": actions.ACTIONS,
        "proposals": [{**p, "id": k, "name": names[p["device"]]} for k, p in data["proposals"].items() if p["device"] in names],
        "history": [{**h, "name": names.get(h["device"], "Rimosso")} for h in store.history()],
    }


def act(device_id, body):
    device = devices.connect(device_id)
    return {"text": actions.run(device, body.get("action"), body.get("package"))}


POST = {
    "connect": lambda i, b: {"device": devices.connect(i)["name"]},
    "scan": lambda i, b: devices.scan(i),
    "apps": lambda i, b: {"apps": actions.apps(devices.connect(i))},
    "action": act,
    "remove": lambda i, b: devices.remove(i) or {},
}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "casa"

    def log_message(self, *args):
        pass  # the access URL carries the key: never print it

    def _send(self, code, body, ctype="application/json", headers=()):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in (("Content-Type", ctype), ("Content-Length", str(len(data))), ("Cache-Control", "no-cache"),
                     ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"),
                     ("Content-Security-Policy", CSP), *headers):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _guard(self, path):
        """Other apps and any website can reach localhost: check who is asking."""
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if self.headers.get("Host") not in hosts:  # DNS rebinding
            self._send(403, {"error": "Host non valido."})
            return False
        if self.command == "POST" and self.headers.get("Origin") not in {f"http://{h}" for h in hosts}:
            self._send(403, {"error": "Origine non valida."})
            return False
        if PUBLIC.match(path):
            return True
        try:
            jar = http.cookies.SimpleCookie(self.headers.get("Cookie", ""))
        except http.cookies.CookieError:
            jar = {}
        given = jar[COOKIE].value if COOKIE in jar else ""
        if hmac.compare_digest(given.encode(), store.token().encode()):
            return True
        self._send(401, "Apri l'app dall'icona Casa di Termux.".encode(), "text/plain; charset=utf-8")
        return False

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        key = urllib.parse.parse_qs(url.query).get("k", [""])[0]
        if url.path == "/" and hmac.compare_digest(key.encode(), store.token().encode()):
            # Lax, not Strict: Chrome opened by another app (Termux) counts as cross-site and would withhold it.
            # Changes are still safe from other sites: every POST needs our own Origin.
            cookie = f"{COOKIE}={store.token()}; Path=/; HttpOnly; SameSite=Lax; Max-Age=31536000"
            return self._send(302, b"", "text/plain", (("Location", "/"), ("Set-Cookie", cookie)))
        if not self._guard(url.path):
            return None
        if url.path == "/health":
            return self._send(200, {"ok": True})
        if url.path == "/api/state":
            return self._send(200, state())
        if url.path == "/api/discover":
            return self._send(200, {"found": mdns.discover()})
        file = (WEB / (url.path.lstrip("/") or "index.html")).resolve()
        if not file.is_relative_to(WEB) or not file.is_file():
            return self._send(404, {"error": "Non trovato."})
        ctype = "application/manifest+json" if file.suffix == ".webmanifest" else mimetypes.guess_type(file.name)[0]
        if ctype and ctype.startswith("text/"):
            ctype += "; charset=utf-8"
        return self._send(200, file.read_bytes(), ctype or "application/octet-stream")

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = -1
        if not 0 <= length <= 65536:
            self.close_connection = True
            return self._send(413, {"error": "Richiesta troppo grande."})
        raw = self.rfile.read(length)
        path = urllib.parse.urlsplit(self.path).path
        if not self._guard(path):
            return None
        try:
            body = json.loads(raw or b"{}")
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            return self._send(400, {"error": "Richiesta non valida."})
        if path == "/api/chat":
            return self._chat(body)
        try:
            return self._send(200, self._route(path, body))
        except adb.AdbError as e:
            return self._send(409, {"error": str(e)})
        except KeyError:
            return self._send(404, {"error": "Non trovato."})

    def _route(self, path, body):
        if path == "/api/pair":
            return {"id": devices.pair(body.get("ip"), body.get("port"), body.get("code", ""), body.get("name"), body.get("kind"))}
        if path == "/api/add":  # already paired earlier from this phone: no code needed
            device_id = devices.add(body.get("name"), body.get("kind"), body.get("ip"))
            devices.connect(device_id)
            return {"id": device_id}
        if path == "/api/chat/reset":
            return assistant.reset() or {}
        m = re.fullmatch(r"/api/proposals/([0-9a-f]{8})", path)
        if m:
            return {"text": proposals.resolve(m[1], body.get("approve") is True)}
        m = re.fullmatch(r"/api/devices/([0-9a-f]{8})/([a-z]+)", path)
        if not m or m[2] not in POST:
            raise KeyError(path)
        with device_lock(m[1]):
            return POST[m[2]](m[1], body)

    def _chat(self, body):
        message = str(body.get("message") or "").strip()[:4000]
        if not message:
            return self._send(400, {"error": "Scrivi una domanda."})
        focus = body.get("device")
        try:
            focus = f"{devices.get(focus)['name']} (id {focus})" if focus else None
        except adb.AdbError:
            focus = None
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        stream = assistant.ask(message, focus)
        try:
            for event in stream:
                self.wfile.write(json.dumps(event, ensure_ascii=False).encode() + b"\n")
                self.wfile.flush()
        except assistant.Busy:
            self.wfile.write(json.dumps({"type": "error", "text": "Claude sta già lavorando a una domanda."}).encode() + b"\n")
        except (BrokenPipeError, ConnectionResetError):
            pass  # the page was closed
        finally:
            stream.close()
        return None


class Server(ThreadingHTTPServer):
    daemon_threads = True


def main(port=PORT):
    server = Server(("127.0.0.1", port), Handler)
    print("Casa è attiva. Lascia aperta questa finestra.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
