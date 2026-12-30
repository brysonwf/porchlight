#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""One picture of both layouts, with made-up apps: a monitor's window, and a phone's screen with the list and with an app's page.
  python3 tools/pictures.py OUT.png        needs ImageMagick, the breeze icons and what the window needs"""
import json, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# name, color, sign, program, connected first and last (hours ago), times, where to
APPS = (("Weather", "#3584e4", "W", "/opt/weather/weather", 2, .1, 14, ("api.weather.example:443", "maps.weather.example:443")),
        ("Web Browser", "#e66100", "B", "/usr/bin/web-browser", 30, .02, 812, ("news.example:443", "shop.example:443", "video.example:443")),
        ("Podcasts", "#9141ac", "P", "/opt/podcasts/podcasts", 52, 20, 96, ("feeds.example:443", "audio.example:443")),
        ("Flashlight Free", "#c01c28", "F", "/opt/flashlight/flashlight", 75, 74, 3, ("ads.example:443", "tracker.example:443")),
        ("Mail", "#2ec27e", "M", "/usr/bin/mail-app", 170, 1, 430, ("imap.mail.example:993", "smtp.mail.example:587")),
        ("Chess", "#865e3c", "C", "/opt/chess/chess", 200, 100, 9, ("play.chess.example:443",)),
        ("Notes", "#e5a50a", "N", "/opt/notes/notes", 260, 5, 61, ("sync.notes.example:443",)),
        ("Bus Times", "#1a5fb4", "T", "/opt/bus/bus", 300, 29, 40, ("transit.example:443",)))
SHOW = """
import os, sys
root, kind, out = sys.argv[1:]
sys.path.insert(0, root)
from PySide6.QtCore import QTimer
from porchlightlib import listening, window
listening.listening = lambda: []
app = window.program()
win = window.Window()
win.show()

def shoot():
    win.view.grabWindow().save(out)
    os._exit(0)

if kind == "page":
    QTimer.singleShot(2500, lambda: win.view.open(win.backend.first()))
QTimer.singleShot(4000, shoot)
app.exec()
"""


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def sample(home):
    def stamp(hours):
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - hours * 3600))
    share, log, seen = home + "/.local/share", [], {}
    for name, color, sign, path, first, last, times, hosts in APPS:
        gid = "app:" + name
        seen[gid] = {"last": stamp(last), "count": times}
        for host in hosts:
            log.append({"group": gid, "title": name, "path": path, "host": host.split(":")[0], "port": int(host.split(":")[1]), "time": stamp(first)})
        put(f"{share}/applications/{sign}.desktop", f"[Desktop Entry]\nName={name}\nIcon=made-up-{sign.lower()}\nExec={path}\n")
        put(f"{share}/icons/hicolor/scalable/apps/made-up-{sign.lower()}.svg",
            f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect x="4" y="4" width="56" height="56" rx="14" fill="{color}"/>'
            f'<text x="32" y="44" font-size="34" font-weight="bold" font-family="sans-serif" text-anchor="middle" fill="#fff">{sign}</text></svg>')
    os.makedirs(f"{share}/icons/hicolor/128x128/apps")
    os.symlink(f"{HERE}/icons/128.png", f"{share}/icons/hicolor/128x128/apps/org.altbryson.Porchlight.png")
    put(share + "/porchlight/connections.jsonl", "".join(json.dumps(e) + "\n" for e in sorted(log, key=lambda e: e["time"])))
    put(share + "/porchlight/seen.json", json.dumps(seen))
    put(share + "/porchlight/decisions.json", json.dumps({"app:Flashlight Free": {"action": "deny"}}))


def main(out):
    with tempfile.TemporaryDirectory() as d:
        sample(d)
        with open("/usr/share/color-schemes/BreezeDark.colors", encoding="utf-8") as scheme:
            put(d + "/.config/kdeglobals", scheme.read() + "\n[Icons]\nTheme=breeze-dark\n")
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_DATA_HOME")}
        env |= {"HOME": d, "XDG_RUNTIME_DIR": d, "QT_QUICK_BACKEND": "software", "QT_QPA_PLATFORMTHEME": "KDE"}
        for kind, name in (("monitor", "DP-1"), ("list", "DSI-1"), ("page", "DSI-1")):
            put(d + "/screens.json", json.dumps({"screens": [{"name": name, "x": 0, "y": 0, "width": 1920, "height": 1080}]}))
            subprocess.run([sys.executable, "-B", "-c", SHOW, HERE, kind, f"{d}/{kind}.png"], check=True, stderr=subprocess.DEVNULL, timeout=60,
                           env=env | {"QT_QPA_PLATFORM": f"offscreen:configfile={d}/screens.json"})

        def titled(text, *files):
            return ["(", "-background", "#77767b", "-fill", "white", "-font", "DejaVu-Sans-Bold", "-pointsize", "22", f"label:{text}",
                    "(", *(a for f in files for a in ("(", f"{d}/{f}.png", "-bordercolor", "#77767b", "-border", "12", ")")), "+append", ")",
                    "-gravity", "center", "-append", ")"]
        subprocess.run(["convert", *titled("On the monitor: one window, two panels", "monitor"),
                        *titled("On one phone screen: the list, then the app you tap", "list", "page"),
                        "-append", "-bordercolor", "#77767b", "-border", "12", out], check=True)


if __name__ == "__main__":
    main(sys.argv[1])
