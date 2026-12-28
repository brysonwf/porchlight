"""The connection catalog: every connection Porchlight saw, newest last, one JSON object per line in
~/.local/share/porchlight/connections.jsonl, and the groups' decisions in decisions.json ("allow" until denied).
The firewall asks about an app only until a rule answers for it, so the log holds its first connections; the later
ones arrive as the daemon's own reports and are only counted, in seen.json (group -> last time, count)."""
import json, os, threading, time

DIR = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "porchlight")
LOG = os.path.join(DIR, "connections.jsonl")
DECISIONS = os.path.join(DIR, "decisions.json")
SEEN = os.path.join(DIR, "seen.json")
ASKED = os.path.join(DIR, "asked.json")
_lock = threading.Lock()


def record(entry):
    """entry: group, title, app, path, host, ip, port, protocol, direction, action. Adds the time."""
    os.makedirs(DIR, exist_ok=True)
    entry = dict(entry, time=time.strftime("%Y-%m-%d %H:%M:%S"))
    with _lock, open(LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")


def load(limit=2000):
    try:
        with open(LOG) as f:
            lines = f.readlines()[-limit:]
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def _read(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _write(path, data):
    os.makedirs(DIR, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)


def decisions():
    return _read(DECISIONS)


def seen():
    return _read(SEEN)


def save_seen(data):
    _write(SEEN, data)


def asked():
    """New apps you have not looked at yet (group -> since when): they are allowed already, and wait for your yes or no."""
    return _read(ASKED)


def ask(group):
    with _lock:
        _write(ASKED, dict(asked(), **{group: time.strftime("%Y-%m-%d %H:%M:%S")}))


def answered(group=None):
    """This one is decided; without a name: you have the list in front of you."""
    with _lock:
        waiting = asked()
        if waiting and (group is None or group in waiting):
            _write(ASKED, {g: when for g, when in waiting.items() if group and g != group})


def decide(group, action, title=""):
    """Remember a group's answer ("allow" / "deny"); returns whether this group was new."""
    with _lock:
        d = decisions()
        new = group not in d
        d[group] = {"action": action, "title": title or d.get(group, {}).get("title", group),
                    "since": time.strftime("%Y-%m-%d %H:%M:%S")}
        _write(DECISIONS, d)
    return new
