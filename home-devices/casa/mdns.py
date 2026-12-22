"""One-shot mDNS lookup for Android wireless debugging.

adb's own `adb mdns services` returns nothing inside PRoot. Asking from an ephemeral port makes
responders answer directly to us (RFC 6762, 6.7), so no multicast group membership is needed.
"""
import socket
import struct
import time

GROUP = ("224.0.0.251", 5353)
CONNECT = "_adb-tls-connect._tcp.local"
PAIRING = "_adb-tls-pairing._tcp.local"
A, PTR, SRV = 1, 12, 33


def build_query(names):
    msg = struct.pack("!6H", 0, 0, len(names), 0, 0, 0)
    for name in names:
        for label in name.split("."):
            msg += bytes([len(label)]) + label.encode()
        msg += b"\0" + struct.pack("!2H", PTR, 0x8001)  # top bit: unicast reply, please
    return msg


def _name(data, pos):
    labels, end, jumps = [], None, 0
    while True:
        n = data[pos]
        if n & 0xC0 == 0xC0:
            end = end or pos + 2
            pos = ((n & 0x3F) << 8) | data[pos + 1]
            jumps += 1
            if jumps > 20:
                raise ValueError("compression loop")
        elif n == 0:
            return ".".join(labels), end or pos + 1
        else:
            labels.append(data[pos + 1:pos + 1 + n].decode("utf-8", "replace"))
            pos += 1 + n


def parse(data, sender):
    """[{kind, ip, port, name}] found in one DNS message; [] for anything malformed."""
    try:
        _, _, qd, an, ns, ar = struct.unpack("!6H", data[:12])
        pos, services, hosts = 12, [], {}
        for _ in range(qd):
            pos = _name(data, pos)[1] + 4
        for _ in range(an + ns + ar):
            name, pos = _name(data, pos)
            rtype, _, _, size = struct.unpack("!2HIH", data[pos:pos + 10])
            pos += 10
            if rtype == SRV:
                port = struct.unpack("!H", data[pos + 4:pos + 6])[0]
                services.append((name, port, _name(data, pos + 6)[0]))
            elif rtype == A and size == 4:
                hosts[name] = socket.inet_ntoa(data[pos:pos + 4])
            pos += size
    except (IndexError, struct.error, ValueError, OSError):
        return []
    found = []
    for name, port, host in services:
        for kind, suffix in (("connect", CONNECT), ("pairing", PAIRING)):
            if name.endswith("." + suffix):
                found.append({"kind": kind, "ip": hosts.get(host, sender), "port": port,
                              "name": name[:-len(suffix) - 1]})
    return found


def discover(seconds=2.0):
    found = {}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(0.3)
        query, deadline, resend = build_query([CONNECT, PAIRING]), time.monotonic() + seconds, 0.0
        while time.monotonic() < deadline:
            if time.monotonic() >= resend:
                resend = time.monotonic() + 0.8
                try:
                    s.sendto(query, GROUP)
                except OSError:
                    return []  # no network: the port scan or the manual address still work
            try:
                data, addr = s.recvfrom(9000)
            except (TimeoutError, OSError):
                continue
            for item in parse(data, addr[0]):
                found[(item["kind"], item["ip"], item["port"])] = item
    return list(found.values())
