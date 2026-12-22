"""Run from home-devices/:  python3 -m unittest discover -s tests -t ."""
import http.client, json, os, pathlib, socket, struct, subprocess, sys, tempfile, threading, unittest
from unittest import mock

from casa import actions, adb, assistant, devices, health, mdns, proposals, server, store
from tests import world

TV, TAB = "192.168.1.95", "192.168.1.21"


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        env = mock.patch.dict(os.environ); env.start(); self.addCleanup(env.stop)
        world.install(tmp.name); self.tmp = pathlib.Path(tmp.name)
        for target, value in (("casa.mdns.discover", []), ("casa.adb.open_ports", []), ("casa.devices.own_ip", "192.168.1.135")):
            p = mock.patch(target, return_value=value); setattr(self, target.rsplit(".", 1)[1], p.start()); self.addCleanup(p.stop)

    def db(self): return json.loads((self.tmp / "adb.json").read_text())
    def tablet(self):
        i = devices.add("Tablet", "tablet", TAB, 42000); return devices.connect(i)
    def tv(self):
        self.open_ports.return_value = [37001, 41000]
        return devices.get(devices.pair(TV, 37001, "482 913", "TV", "tv"))


class Validation(Base):
    def test_only_home_network_addresses(self):
        for bad in ("8.8.8.8", "127.0.0.1", "0.0.0.0", "224.0.0.251", "-s", "192.168.1.1;reboot", "", None):
            with self.subTest(bad), self.assertRaises(adb.AdbError): adb.valid_ip(bad)
        self.assertEqual(adb.valid_ip(TV), TV)

    def test_ports_and_packages(self):
        for bad in ("x", 0, 80, 70000, None):
            with self.subTest(bad), self.assertRaises(adb.AdbError): adb.valid_port(bad)
        for bad in ("a b.c", "com.x; reboot", "com.x\nreboot", "$(id).x", "nodots", None):
            with self.subTest(bad), self.assertRaises(adb.AdbError): adb.valid_package(bad)

    def test_adb_missing_and_hanging(self):
        with mock.patch("shutil.which", return_value=None), self.assertRaisesRegex(adb.AdbError, "non è installato"): adb.run(["devices"])
        with mock.patch("subprocess.run", side_effect=subprocess.TimeoutExpired("adb", 1)), self.assertRaisesRegex(adb.AdbError, "non risponde"): adb.run(["devices"])

    def test_open_ports_finds_a_listener(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0)); s.listen(); port = s.getsockname()[1]
            self.assertTrue(adb._is_open("127.0.0.1", port, 1))
        self.assertFalse(adb._is_open("127.0.0.1", port, 1))


class Mdns(unittest.TestCase):
    def packet(self):
        def name(n): return b"".join(bytes([len(x)]) + x.encode() for x in n.split(".")) + b"\0"
        svc = name("adb-ABC._adb-tls-pairing._tcp.local"); host = name("Android.local")
        srv = struct.pack("!3H", 0, 0, 37001) + host
        msg = struct.pack("!6H", 0, 0x8400, 0, 1, 0, 1) + svc + struct.pack("!2HIH", 33, 1, 120, len(srv)) + srv
        at = len(msg) - len(host)
        return msg + struct.pack("!H", 0xC000 | at) + struct.pack("!2HIH", 1, 1, 120, 4) + socket.inet_aton(TV)

    def test_reads_service_with_compressed_host(self):
        self.assertEqual(mdns.parse(self.packet(), "10.0.0.9"), [{"kind": "pairing", "ip": TV, "port": 37001, "name": "adb-ABC"}])

    def test_malformed_packets_are_ignored(self):
        p = self.packet()
        for bad in (b"", b"\0" * 5, p[:40], p[:-3] , struct.pack("!6H", 0, 0, 1, 0, 0, 0) + b"\xc0\x0c"):
            self.assertIsInstance(mdns.parse(bad, TV), list)

    def test_no_network(self):
        with mock.patch("socket.socket.sendto", side_effect=OSError): self.assertEqual(mdns.discover(0.1), [])


class Connecting(Base):
    def test_pair_connect_and_repair_keeps_one_device(self):
        d = self.tv()
        self.assertEqual((d["port"], d["model"], d["host"]), (41000, "MiTV-MZTU0", False))
        self.tv(); self.assertEqual(len(devices.all_devices()), 1)

    def test_wrong_code_adds_nothing(self):
        with self.assertRaisesRegex(adb.AdbError, "codice scade"): devices.pair(TV, 37001, "111111", "TV", "tv")
        with self.assertRaisesRegex(adb.AdbError, "6 cifre"): devices.pair(TV, 37001, "12", "TV", "tv")
        self.assertEqual(devices.all_devices(), [])

    def test_unreachable_says_what_to_do(self):
        with self.assertRaisesRegex(adb.AdbError, "Debug wireless"): devices.connect(devices.add("X", "tv", "192.168.1.50"))

    def test_new_port_from_mdns(self):
        i = devices.add("Tablet", "tablet", TAB, 39999)
        self.discover.return_value = [{"kind": "connect", "ip": TAB, "port": 42000, "name": "x"}]
        self.assertEqual(devices.connect(i)["port"], 42000); self.open_ports.assert_not_called()

    def test_new_address_only_for_the_same_model(self):
        i = devices.add("Tablet", "tablet", "192.168.1.77", 42000)
        self.discover.return_value = [{"kind": "connect", "ip": TAB, "port": 42000, "name": "x"}]
        with store.edit() as s: s["devices"][i]["model"] = "OTHER"
        with self.assertRaises(adb.AdbError): devices.connect(i)
        self.assertEqual(self.db()["online"], [])
        with store.edit() as s: s["devices"][i]["model"] = "SM-X230"
        self.assertEqual(devices.connect(i)["ip"], TAB)

    def test_bad_device_data(self):
        for args in (("", "tv", TV), ("TV", "fridge", TV), ("TV", "tv", "1.1.1.1")):
            with self.subTest(args), self.assertRaises(adb.AdbError): devices.add(*args)


class Health(Base):
    def test_tv_findings(self):
        r = devices.scan(self.tv()["id"])
        self.assertEqual([f["action"] for f in r["findings"]], ["clear_cache", "free_memory", "reboot", "faster_animations"])
        self.assertIsNone(r["battery"]); self.assertEqual(r["apps"], 3)

    def test_healthy_tablet(self):
        r = devices.scan(self.tablet()["id"])
        self.assertEqual(r["findings"], []); self.assertEqual((r["battery"], r["battery_temp"], r["apps_off"]), (81, 29.0, 1))

    def test_missing_sections_do_not_crash(self):
        r = health.parse("@@model\nX\n@@mem\n@@disk\ndf: error"); self.assertIsNone(r["disk_free"]); self.assertEqual(health.findings(r, "tv")[0]["level"], "tip")

    def test_last_used_takes_latest_and_1970_is_never(self):
        got = health.parse_last_used('package=a.b x lastTimeUsed="2026-01-01 10:00:00"\npackage=a.b x lastTimeUsed="2026-03-01 10:00:00"\npackage=c.d x lastTimeUsed="1970-01-01 01:00:00"\npackage=e.f x lastTimeUsed="junk"')
        self.assertGreater(got["a.b"], 1772000000); self.assertIsNone(got["c.d"]); self.assertNotIn("e.f", got)


class Actions(Base):
    def test_cache_reports_what_was_really_freed(self):
        d = self.tv()
        self.assertEqual(actions.run(d, "clear_cache"), "Liberati 645 MB."); self.assertIn("già pulito", actions.run(d, "clear_cache"))
        self.assertIn(["-s", d["serial"], "shell", "pm trim-caches 4G"], self.db()["calls"])

    def test_disable_verifies_logs_and_can_be_undone(self):
        d = self.tv(); app = "com.crunchyroll.crunchyroid"
        actions.run(d, "disable_app", app)
        self.assertEqual(store.history()[0]["undo"], {"action": "enable_app", "package": app})
        actions.run(d, "enable_app", app); self.assertNotIn(app, self.db()["devices"][d["serial"]]["off"])

    def test_silent_refusal_is_reported_as_failure(self):
        with self.assertRaisesRegex(adb.AdbError, "non lo permette"): actions.run(self.tablet(), "disable_app", "org.videolan.vlc")
        self.assertFalse(store.history()[0]["ok"]); self.assertIsNone(store.history()[0]["undo"])

    def test_refused(self):
        d = self.tablet(); before = len(self.db()["calls"])
        for action, pkg in (("disable_app", "com.ing.mobile"), ("disable_app", "com.google.android.gms"), ("stop_app", "com.termux"), ("disable_app", "x; rm"), ("disable_app", None), ("wipe", None)):
            with self.subTest(pkg), self.assertRaises(adb.AdbError): actions.run(d, action, pkg)
        for action in ("reboot", "free_memory"):
            with self.assertRaisesRegex(adb.AdbError, "questo telefono"): actions.run({**d, "host": True}, action)
        self.assertEqual(len(self.db()["calls"]), before)
        with self.assertRaisesRegex(adb.AdbError, "installate da te"): actions.run(d, "disable_app", "org.vendor.system")

    def test_apps_order(self):
        rows = {r["package"]: r for r in actions.apps(self.tablet())}
        self.assertEqual(list(rows), ["org.videolan.vlc", "com.ing.mobile", "com.duolingo"])
        self.assertEqual((rows["org.videolan.vlc"]["days"], rows["com.ing.mobile"]["protected"], rows["com.duolingo"]["days"]), (95, True, None))


class Proposals(Base):
    def test_nothing_changes_until_approved_and_runs_once(self):
        d = self.tv(); app = "com.crunchyroll.crunchyroid"
        key = proposals.create(d["id"], "disable_app", app, "Non la usi")
        self.assertEqual(proposals.create(d["id"], "disable_app", app, "di nuovo"), key)
        self.assertEqual(self.db()["devices"][d["serial"]]["off"], [])
        proposals.resolve(key, True); self.assertEqual(self.db()["devices"][d["serial"]]["off"], [app])
        with self.assertRaisesRegex(adb.AdbError, "già usata"): proposals.resolve(key, True)

    def test_rejected_and_expired(self):
        d = self.tv(); proposals.resolve(proposals.create(d["id"], "reboot", None, "x"), False); self.assertIn(d["serial"], self.db()["online"])
        key = proposals.create(d["id"], "reboot", None, "x")
        with mock.patch("time.time", return_value=9e9), self.assertRaises(adb.AdbError): proposals.resolve(key, True)

    def test_protected_app_cannot_even_be_proposed(self):
        with self.assertRaises(adb.AdbError): proposals.create(self.tablet()["id"], "disable_app", "com.ing.mobile", "x")


class Devctl(Base):
    def ctl(self, *a): return subprocess.run([sys.executable, str(assistant.ROOT / "devctl"), *a], capture_output=True, text=True)

    def test_reads_and_proposes_but_never_changes(self):
        d = self.tablet()
        self.assertEqual(json.loads(self.ctl("list").stdout)[0]["name"], "Tablet")
        self.assertIn("Total PSS", self.ctl("read", d["id"], "memory").stdout)
        self.assertIn("nothing has been changed", self.ctl("propose", d["id"], "clear_cache", "--", "Tanta", "cache").stdout)
        self.assertEqual(self.db()["devices"][d["serial"]]["cache"], 4 * world.GB)

    def test_no_way_to_run_something_else(self):
        d = self.tablet(); before = self.db()["calls"]
        for a in (["shell", d["id"], "reboot"], ["read", d["id"], "memory; reboot"], ["run", d["id"], "reboot"], ["propose", d["id"], "reboot"]):
            self.assertTrue(self.ctl(*a).stdout.startswith("devctl list"))
        self.assertEqual(self.db()["calls"], before)
        self.assertIn("error:", self.ctl("propose", d["id"], "disable_app", "com.ing.mobile", "--", "x").stderr)


FAKE_CLAUDE = """#!/usr/bin/env python3
import json, os, sys
q = sys.stdin.read(); open(os.environ["CASA_DATA"] + "/args", "w").write(json.dumps([sys.argv, q, "ANDROID_ROOT" in os.environ]))
if "rompi" in q: sys.exit(1)
p = lambda x: print(json.dumps(x), flush=True)
print("not json")
p({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "devctl scan 1"}}]}})
p({"type": "assistant", "message": {"content": [{"type": "text", "text": "Tutto bene."}]}})
p({"type": "result", "session_id": "s1", "is_error": False, "result": "Tutto bene."})
"""


class Assistant(Base):
    def setUp(self):
        super().setUp(); exe = self.tmp / "bin" / "claude"; exe.write_text(FAKE_CLAUDE); exe.chmod(0o755)

    def test_answers_and_resumes(self):
        os.environ["ANDROID_ROOT"] = "/system"
        self.assertEqual([e["type"] for e in assistant.ask("Come va?")], ["step", "text"])
        self.assertEqual(store.load()["chat"], "s1"); list(assistant.ask("E ora?", "TV (id 1)"))
        argv, prompt, android_root = json.loads((self.tmp / "data" / "args").read_text())
        self.assertEqual(argv[-2:], ["--resume", "s1"]); self.assertIn("TV (id 1)", prompt); self.assertNotIn("E ora?", " ".join(argv)); self.assertFalse(android_root)

    def test_found_through_the_login_shell(self):
        exe = str(self.tmp / "bin" / "claude")
        with mock.patch("shutil.which", return_value=None), mock.patch.object(assistant, "CANDIDATES", ()), mock.patch.object(assistant, "_login", None), \
                mock.patch("subprocess.run", return_value=mock.Mock(stdout=f"Welcome!\n{exe}\n")) as run:
            self.assertEqual((assistant.binary(), assistant.binary()), (exe, exe)); run.assert_called_once()

    def test_locked_down(self):
        cmd = assistant.command("claude", None); self.assertEqual(cmd[cmd.index("--tools") + 1], "Bash"); self.assertIn("dontAsk", cmd)
        self.assertEqual([c for c in cmd if c.startswith("Bash(")], ["Bash(devctl)", "Bash(devctl *)"])

    def test_failure_clears_the_session_and_the_lock(self):
        with store.edit() as s: s["chat"] = "old"
        self.assertEqual(list(assistant.ask("rompi"))[-1]["type"], "error"); self.assertIsNone(store.load()["chat"])
        self.assertEqual(len(list(assistant.ask("Come va?"))), 2)

    def test_one_question_at_a_time_and_closing_frees_it(self):
        first = assistant.ask("a"); next(first)
        with self.assertRaises(assistant.Busy): next(assistant.ask("b"))
        first.close(); self.assertEqual(len(list(assistant.ask("c"))), 2)


class Web(Base):
    def setUp(self):
        super().setUp(); self.srv = server.Server(("127.0.0.1", 0), server.Handler); self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start(); self.addCleanup(self.srv.server_close); self.addCleanup(self.srv.shutdown)

    def call(self, method, path, body=None, **over):
        me = f"127.0.0.1:{self.port}"
        headers = {"Host": me, "Cookie": f"casa={store.token()}", "Origin": f"http://{me}", **over}
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request(method, path, None if body is None else body if isinstance(body, str) else json.dumps(body), {k: v for k, v in headers.items() if v is not None})
        r = c.getresponse(); data = r.read(); c.close()
        return r, data

    def test_who_may_talk_to_it(self):
        self.assertEqual(self.call("GET", "/api/state")[0].status, 200)
        self.assertEqual(self.call("GET", "/api/state", Cookie=None)[0].status, 401); self.assertEqual(self.call("GET", "/api/state", Cookie="casa=é".encode().decode("latin1"))[0].status, 401)
        self.assertEqual(self.call("GET", "/health", Host="evil.example")[0].status, 403)
        self.assertEqual(self.call("POST", "/api/add", {}, Origin="https://evil.example")[0].status, 403); self.assertEqual(self.call("POST", "/api/add", {}, Origin=None)[0].status, 403)

    def test_key_becomes_cookie(self):
        r, _ = self.call("GET", f"/?k={store.token()}", Cookie=None); self.assertEqual((r.status, r.getheader("Location")), (302, "/"))
        self.assertIn("HttpOnly; SameSite=Lax", r.getheader("Set-Cookie")); self.assertEqual(self.call("GET", "/?k=wrong", Cookie=None)[0].status, 401)

    def test_files(self):
        self.assertIn("text/html", self.call("GET", "/")[0].getheader("Content-Type")); self.assertEqual(self.call("GET", "/manifest.webmanifest", Cookie=None)[0].status, 200)
        for p in ("/../casa/store.py", "/%2e%2e/run.py", "/nope", "/fonts"): self.assertEqual(self.call("GET", p)[0].status, 404)

    def test_flow(self):
        self.open_ports.return_value = [41000]
        _, d = self.call("POST", "/api/pair", {"ip": TV, "port": "37001", "code": "482913", "name": "TV", "kind": "tv"}); i = json.loads(d)["id"]
        self.assertEqual(self.call("POST", f"/api/devices/{i}/scan", {})[0].status, 200)
        self.assertEqual(json.loads(self.call("POST", f"/api/devices/{i}/action", {"action": "clear_cache"})[1])["text"], "Liberati 645 MB.")
        s = json.loads(self.call("GET", "/api/state")[1]); self.assertTrue(s["devices"][0]["online"]); self.assertEqual(s["history"][0]["name"], "TV")
        self.assertEqual(self.call("POST", f"/api/devices/{i}/remove", {})[0].status, 200); self.assertEqual(json.loads(self.call("GET", "/api/state")[1])["devices"], [])

    def test_bad_requests(self):
        for path, body, code in (("/api/devices/00000000/scan", {}, 409), ("/api/devices/00000000/nope", {}, 404), ("/api/x", {}, 404), ("/api/pair", {}, 409), ("/api/pair", "[1]", 400), ("/api/pair", "{", 400), ("/api/chat", {}, 400), ("/api/proposals/00000000", {"approve": True}, 409)):
            with self.subTest(path): self.assertEqual(self.call("POST", path, body)[0].status, code)
        self.assertEqual(self.call("POST", "/api/pair", "{}", **{"Content-Length": "999999"})[0].status, 413)


if __name__ == "__main__":
    unittest.main()
