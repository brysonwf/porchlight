"""The connection catalog: every connection Porchlight saw, newest last, one JSON object per line in
~/.local/share/porchlight/connections.jsonl, and the groups' decisions in decisions.json ("allow" until denied)."""
import json, os, threading, time

DIR = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "porchlight")
LOG = os.path.join(DIR, "connections.jsonl")
DECISIONS = os.path.join(DIR, "decisions.json")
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


def decisions():
    try:
        with open(DECISIONS) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def decide(group, action, title=""):
    """Remember a group's answer ("allow" / "deny"); returns whether this group was new."""
    with _lock:
        d = decisions()
        new = group not in d
        d[group] = {"action": action, "title": title or d.get(group, {}).get("title", group),
                    "since": time.strftime("%Y-%m-%d %H:%M:%S")}
        os.makedirs(DIR, exist_ok=True)
        tmp = DECISIONS + ".tmp"
        with open(tmp, "w") as f:
            json.dump(d, f, indent=1)
        os.replace(tmp, DECISIONS)
    return new
