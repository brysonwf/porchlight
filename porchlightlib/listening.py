"""Inbound: what on the phone is listening (TCP LISTEN / UDP bound sockets), from /proc/net, with the owning program."""
import os, socket, struct

def _addr(hexaddr, v6):
    ip, port = hexaddr.split(":")
    raw = bytes.fromhex(ip)
    if v6:
        raw = b"".join(raw[i:i + 4][::-1] for i in range(0, 16, 4))
        return socket.inet_ntop(socket.AF_INET6, raw), int(port, 16)
    return socket.inet_ntop(socket.AF_INET, raw[::-1]), int(port, 16)

def _owners():
    owners = {}
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            exe = os.readlink("/proc/%s/exe" % pid)
            for fd in os.listdir("/proc/%s/fd" % pid):
                t = os.readlink("/proc/%s/fd/%s" % (pid, fd))
                if t.startswith("socket:["):
                    owners[t[8:-1]] = exe
        except OSError:
            continue
    return owners

def listening():
    """[(protocol, address, port, program or "")], loopback-only sockets left out (nothing outside can reach them)."""
    owners, out = _owners(), []
    for name, proto, v6 in (("tcp", "tcp", False), ("tcp6", "tcp", True), ("udp", "udp", False), ("udp6", "udp", True)):
        try:
            lines = open("/proc/net/" + name).read().splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            f = line.split()
            if proto == "tcp" and f[3] != "0A":          # LISTEN
                continue
            if proto == "udp" and f[2] != "00000000:0000" and not f[2].endswith(":0000"):
                continue
            ip, port = _addr(f[1], v6)
            if ip.startswith("127.") or ip == "::1":
                continue
            out.append((proto, ip, port, owners.get(f[9], "")))
    return sorted(set(out), key=lambda r: (r[2], r[0]))
