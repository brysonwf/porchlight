"""The rows of the "Apps that connected" list, from the catalog: a readable name, where the app came from, when it first
and last connected, how often and where to. No GTK in here."""
import datetime, glob, gzip, os, re, subprocess, time
from . import who

PHONE, LATER, UNKNOWN = "Phone", "Installed later", "Unknown"
# programs without an app entry of their own, by the name people know them by
NAMES = {"tailscaled": "Tailscale", "sshd": "SSH server", "ssh": "SSH", "syncthing": "Syncthing", "geoclue": "Location service",
         "systemd-resolved": "Name lookup (DNS)", "dnsmasq": "Name lookup (DNS)", "wpa_supplicant": "Wi-Fi",
         "goa-daemon": "Online accounts", "gvfsd-http": "File manager (web)", "pipewire": "Sound", "code": "Visual Studio Code"}
USER_DIRS = ("/home/", "/root/", "/opt/", "/usr/local/", "/var/lib/flatpak/", "/app/", "/snap/")
OS_PRIORITIES = ("required", "important", "standard")
DPKG_LOG = "/var/log/dpkg.log"


def rows(entries, seen, decided):
    """group -> row, for the groups that connected out. entries: oldest first (catalog.load)."""
    out = {}
    for e in entries:
        if e.get("direction", "out") != "out":
            continue
        r = out.setdefault(e["group"], {"gid": e["group"], "first": e["time"], "last": e["time"], "count": 0, "hosts": []})
        r["first"], r["last"] = min(r["first"], e["time"]), max(r["last"], e["time"])
        r["count"] += 1
        r["title"], r["path"] = e["title"], e.get("path", "")
        host = "%s:%s" % (e["host"], e["port"])
        if host in r["hosts"]:
            r["hosts"].remove(host)
        r["hosts"].insert(0, host)              # newest first
    for gid, r in out.items():
        s = seen.get(gid, {})
        r["last"] = max(r["last"], s.get("last", ""))
        r["count"] = max(r["count"], s.get("count", 0))
        r["allowed"] = decided.get(gid, {}).get("action") != "deny"
    return out


def name_of(gid, title, path, app_name=None):
    """app_name: the name in the app entry of the package the program came with, if any."""
    if gid.startswith("app:"):
        return gid[4:]
    if not gid.startswith("unknown"):           # a group: "Your carrier (AT&T) wants to connect"
        return title.replace(" wants to connect", "")
    prog = os.path.basename(path)
    if who.INTERPRETERS.match(prog):            # the entry covers every script it runs, so no script to name
        return "Script (%s)" % re.sub(r"[0-9.]+$", "", prog).capitalize()
    return NAMES.get(prog) or app_name or prog or "Unknown program"


def origin_of(gid, path, package=None):
    """Did it come with the phone's system? package: from packages(), or None when no package has the file."""
    if gid in ("carrier", "system"):
        return PHONE
    if gid.startswith("unknown") and who.INTERPRETERS.match(os.path.basename(path)):
        return UNKNOWN
    if path.startswith(USER_DIRS):
        return LATER
    if package:
        born = package[3]
        if born is None:                        # not in the log: guess
            born = package[0] in OS_PRIORITIES or package[1]
        return PHONE if born else LATER
    return PHONE if path.startswith(("/usr/", "/bin/", "/sbin/", "/lib")) else UNKNOWN


def _run(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30, env=dict(os.environ, LC_ALL="C")).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def auto_installed(text):
    """The packages apt installed only because another one needed them (/var/lib/apt/extended_states)."""
    return {m.group(1) for part in text.split("\n\n") if "Auto-Installed: 1" in part
            for m in [re.search(r"^Package: (\S+)", part, re.M)] if m}


def installs(text):
    """package -> when it was first installed, from dpkg's log. It also knows packages that are gone by now. The first time
    counts: an app of the system that was removed and put back is still one of the system."""
    out = {}
    for m in re.finditer(r"^(\S+ \S+) install ([^\s:]+)", text, re.M):
        out.setdefault(m[2], m[1])
    return out


def _dpkg_log():
    out = []
    for f in sorted(glob.glob(DPKG_LOG + "*"), key=os.path.getmtime):       # oldest first
        try:
            with (gzip.open if f.endswith(".gz") else open)(f, "rt", errors="replace") as d:
                out.append(d.read())
        except (OSError, EOFError):
            continue
    return "\n".join(out)


def built_until(born):
    """The last moment that counts as building the system: its disk was made at born (seconds, 0 = not known). An image
    is packed after its packages are in, and its log may be in another time zone, so 14 hours are added."""
    return (datetime.datetime.fromtimestamp(born) + datetime.timedelta(hours=14)).strftime("%Y-%m-%d %H:%M:%S") if born > 0 else ""


def _app_entry(files):
    """The name of the first app a package puts in the app list."""
    for f in files:
        if not re.search(r"/applications/[^/]+\.desktop$", f):
            continue
        try:
            with open(f, errors="replace") as d:
                main = d.read().split("\n[Desktop Action")[0]
        except OSError:
            continue
        name = re.search(r"^Name=(.+)$", main, re.M)
        if name and not re.search(r"^NoDisplay=true", main, re.M):
            return name.group(1).strip()
    return None


def packages(paths):
    """path -> (priority, came along with another package, app name or None, came with the system or None) for the files Debian
    packages own, or owned before they were removed. Asks dpkg, which is slow on a phone: not for the main loop."""
    ask = {}
    for p in paths:
        if p.startswith("/"):
            ask[p] = p                          # packages may still list /usr/bin/x as /bin/x
            if p.startswith("/usr/"):
                ask[p[4:]] = p
    owner = {}
    for line in (_run("dpkg-query", "-S", *(glob.escape(p) for p in ask)) if ask else "").splitlines():
        pkg, _, f = line.partition(": ")
        if f in ask and not pkg.startswith("diversion"):
            owner[ask[f]] = pkg.split(",")[0].split(":")[0]
    log = installs(_dpkg_log())
    born = _run("stat", "-c", "%W", "/").strip()
    until = built_until(int(born) if born.isdigit() else 0)
    # a removed app: the log still has the package, if that is named like the program
    with_system = {n: t <= until for n, t in log.items()} if until else {}
    gone = {p: ("", False, None, with_system[n]) for p in paths for n in [os.path.basename(p)]
            if p.startswith("/usr/") and p not in owner and n in with_system and not os.path.exists(p)}
    if not owner:
        return gone
    try:
        with open("/var/lib/apt/extended_states") as f:
            auto = auto_installed(f.read())
    except OSError:
        auto = set()
    names = set(owner.values())
    prio = dict(line.split("\t") for line in _run("dpkg-query", "-W", "-f", "${Package}\t${Priority}\n", *names).splitlines())
    entry = {n: _app_entry(_run("dpkg-query", "-L", n).splitlines()) for n in names}
    return {**gone, **{p: (prio.get(n, ""), n in auto, entry[n], with_system.get(n)) for p, n in owner.items()}}


def ago(stamp, now=None):
    """"2026-12-21 14:05:09" -> "just now", "23 min ago", "5 hours ago", "3 days ago", "2 months ago"."""
    try:
        secs = (now or time.time()) - time.mktime(time.strptime(stamp, "%Y-%m-%d %H:%M:%S"))
    except ValueError:
        return stamp
    if secs < 60:
        return "just now"
    if secs < 3600:
        return "%d min ago" % (secs // 60)
    for size, unit in ((365 * 86400, "year"), (30 * 86400, "month"), (86400, "day"), (3600, "hour")):
        if secs >= size:
            n = int(secs // size)
            return "%d %s%s ago" % (n, unit, "" if n == 1 else "s")


def when(stamp, now=None):
    """"2026-12-21 14:05:09" -> "Today 14:05", "Dec 21 14:05", "Dec 21 2025": short enough for a phone's column."""
    try:
        t = time.strptime(stamp, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return stamp
    now = now or time.localtime()
    if t[:3] == now[:3]:
        return time.strftime("Today %H:%M", t)
    return time.strftime("%b ", t) + str(t.tm_mday) + time.strftime(" %H:%M" if t.tm_year == now.tm_year else " %Y", t)
