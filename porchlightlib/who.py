"""Who is asking: the built-in groups (carrier, system, Android), the installed desktop apps a connection belongs to,
and the rule's match for a whole group. Moved unchanged from Porchlight 0.1."""
import glob, json, os, re, shlex, subprocess

# --- who is asking --------------------------------------------------------------------------------------------------
# Built-in groups: (id, title template, matcher). A matcher sees the connection and returns True when it belongs.
CARRIER_PROCS = ("ModemManager", "qmicli", "mbimcli", "ofonod", "rmtfs", "tqftpserv", "pd-mapper", "imsd")
SYSTEM_PROCS = ("apt", "apt-get", "http", "https", "unattended-upgrade", "systemd-timesyncd", "NetworkManager",
                "avahi-daemon", "fwupd", "packagekitd", "flatpak", "snapd", "chronyd", "ntpd", "cupsd",
                "waydroid")   # Waydroid's own tool (image updates); Android apps themselves are the "android" group
DEFAULT_GROUPS = {
    "carrier": {"title": "Your carrier ({carrier}) wants to connect",
                "why": "Mobile network services: the modem, SMS/MMS, voice over LTE, carrier settings.",
                "processes": list(CARRIER_PROCS)},
    "system": {"title": "The system wants to connect",
               "why": "Updates, the clock, network checks and local name discovery.",
               "processes": list(SYSTEM_PROCS)},
    # Android apps' traffic is FORWARDED from Waydroid's bridge, not sent by a local program: OpenSnitch does not see
    # it yet. This group is for when the bridge is queued too (the Android uid -> package name).
    "android": {"title": "An Android app wants to connect",
                "why": "An app inside Waydroid (the Android container).",
                "processes": []},
}

def load_groups():
    groups = json.loads(json.dumps(DEFAULT_GROUPS))
    for p in ("/etc/porchlight/groups.json", os.path.expanduser("~/.config/porchlight/groups.json")):
        try:
            for k, v in json.load(open(p)).items():
                groups.setdefault(k, {}).update(v)
        except (OSError, ValueError):
            pass
    return groups

def carrier_name():
    """the operator name the SIM / network reports (ModemManager), else a neutral word"""
    try:
        out = subprocess.run(["mmcli", "-m", "any", "--output-keyvalue"], capture_output=True, text=True, timeout=3).stdout
        for line in out.splitlines():
            if line.startswith("modem.3gpp.operator-name"):
                name = line.split(":", 1)[1].strip()
                if name and name != "--":
                    return name
    except (OSError, subprocess.SubprocessError):
        pass
    return "mobile network"

_apps = None
def desktop_apps():
    """executable (resolved) -> (app name, icon) from the installed .desktop files"""
    global _apps
    if _apps is not None:
        return _apps
    _apps = {}
    for d in ("/usr/share/applications", "/usr/local/share/applications", os.path.expanduser("~/.local/share/applications")):
        for f in glob.glob(d + "/*.desktop"):
            name = icon = exe = None; nodisplay = False
            try:
                for line in open(f, errors="replace"):
                    if line.startswith("[") and line.strip() != "[Desktop Entry]" and name:
                        break
                    if line.startswith("Name=") and not name: name = line[5:].strip()
                    elif line.startswith("Icon="): icon = line[5:].strip()
                    elif line.startswith("Exec=") and not exe:
                        try: exe = shlex.split(line[5:].strip())[0]
                        except ValueError: exe = line[5:].split()[0]
                        if exe == "env":   # Exec=env VAR=x prog ...
                            exe = next((w for w in shlex.split(line[5:].strip())[1:] if "=" not in w), None)
                    elif line.startswith("NoDisplay=true"): nodisplay = True
            except OSError:
                continue
            if not exe or not name:
                continue
            path = exe if exe.startswith("/") else (subprocess.run(["sh", "-c", 'command -v "$0"', exe],
                                                                   capture_output=True, text=True).stdout.strip())
            if path:
                real = os.path.realpath(path)
                for k in {path, real}:
                    if k not in _apps or not nodisplay:
                        _apps[k] = (name, icon)
    return _apps

def app_for(conn):
    """the desktop app a connection belongs to: the process itself, or the app whose files it runs from"""
    apps = desktop_apps()
    p = conn.process_path
    if p in apps:
        return apps[p]
    # helper processes of an app (chromium's network service, code's utility process): same install folder
    for exe, info in apps.items():
        base = os.path.dirname(os.path.realpath(exe))
        if base not in ("/usr/bin", "/bin", "/usr/sbin", "/usr/local/bin") and p.startswith(base + "/"):
            return info
    # launchers that are wrapper scripts (/usr/bin/chromium -> /usr/lib/chromium/chromium): same program name
    for exe, info in apps.items():
        if os.path.basename(exe) == os.path.basename(p):
            return info
    return None

INTERPRETERS = re.compile(r"^(python[0-9.]*|perl|ruby|node|sh|bash|dash)$")

def classify(conn, groups):
    """-> (group id, title, why, (operand, regexp) or None): the rule the answer becomes for the whole group.
    Scripts (python, sh, ...) are named by their script, and their rules match the command line - a rule on the
    interpreter's path would cover every script."""
    name = os.path.basename(conn.process_path)
    words = list(conn.process_args)          # a repeated field (argv), not a string
    script = None
    if INTERPRETERS.match(name):
        it = iter(words[1:])
        for w in it:
            if w == "-c":                       # inline code: no script to name
                break
            if w == "-m":                       # python -m module
                script = next(it, None); break
            if not w.startswith("-"):
                script = os.path.basename(w); break
    who = script or name
    for gid, g in groups.items():
        procs = g.get("processes", [])
        if who in procs:
            title = g["title"].format(carrier=carrier_name() if gid == "carrier" else "", app=who)
            alt = "|".join(re.escape(x) for x in sorted(set(procs)))
            if script:
                return gid, title, g.get("why", ""), ("process.command", r"^\S*/?(%s)( |$)|^\S+ (\S*/)?(%s)( |$)" % (alt, alt))
            return gid, title, g.get("why", ""), ("process.path", r"^(.*/)?(%s)$" % alt)
    app = app_for(conn)
    if app:
        return "app:" + app[0], "%s wants to connect" % app[0], "An app you installed.", None
    return "unknown", "Something unknown wants to connect", "A program that is not an installed app: %s" % who, None

def remembered(gid, groups, entries):
    """(match, path) of a group the firewall no longer asks about since we started: from what was written down before"""
    path = next((e.get("path") for e in reversed(entries) if e["group"] == gid), None)
    procs = groups.get(gid, {}).get("processes")
    match = ("process.path", r"^(.*/)?(%s)$" % "|".join(re.escape(x) for x in sorted(set(procs)))) if procs else None
    return match, path
