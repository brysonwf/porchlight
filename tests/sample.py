"""Made-up apps for the window's tests: long names, a blocked one, one that also listens, one with an icon."""
import json
import os
import time

WORD = "a-program-with-a-very-long-name-and-no-spaces-in-it-at-all-really"
LONG = "Events and Tasks Reminders of the Extraordinarily Long Winded Calendar Company, Incorporated"


def sample(home):
    def put(path, text):
        os.makedirs(os.path.dirname(os.path.join(home, path)), exist_ok=True)
        with open(os.path.join(home, path), "w", encoding="utf-8") as f:
            f.write(text)
    apps = [("app:Sample", "/opt/sample/sample"), ("app:" + LONG, "/usr/libexec/reminders"), ("app:Blocked App", "/opt/b/b"),
            ("unknown:" + WORD, "/usr/lib/x/" + WORD),
            ("system", "/usr/bin/apt"), ("unknown:lpstat", "/usr/bin/lpstat"), ("unknown:frob", "/usr/bin/frob"), ("unknown:ping", "/usr/bin/ping")]
    stamps = [time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - 86400 * 2 * (len(apps) - i) + 3600)) for i in range(len(apps))]
    log = [{"group": g, "title": "The system wants to connect" if g == "system" else g, "path": p, "host": "updates.%d.example.com" % i,
            "port": 443, "time": stamps[i], "direction": "out"} for i, (g, p) in enumerate(apps)]
    log.append(dict(log[1], direction="in"))
    put(".local/share/porchlight/connections.jsonl", "".join(json.dumps(e) + "\n" for e in log))
    put(".local/share/porchlight/decisions.json", json.dumps({"app:Blocked App": {"action": "deny"}}))
    put(".local/share/applications/sample.desktop", "[Desktop Entry]\nName=Sample\nIcon=sample-app\nExec=sample\n")
    put(".local/share/icons/hicolor/scalable/apps/sample-app.svg",
        '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48"><rect width="48" height="48" rx="12" fill="#e66100"/></svg>')
