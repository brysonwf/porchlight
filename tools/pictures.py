#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""One picture of both layouts, with made-up apps: a monitor's window, and a phone's screen with the list and with an app's page.
  python3 tools/pictures.py OUT.png        needs xvfb-run, dbus-run-session, ImageMagick, GTK 4 and libadwaita"""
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
import subprocess, sys
root, kind, out = sys.argv[1:]
sys.path.insert(0, root)
from porchlightlib import layout, listening, phoneshape
listening.listening = lambda: []
if kind != "monitor":
    phoneshape.own_screen = layout.own_screen = lambda monitor: True
from porchlightlib.window import Window
from gi.repository import Adw, GLib

def shoot():
    subprocess.run(["import", "-window", "root", out])
    app.quit()

def start(app):
    Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
    win = Window(app)
    win.fullscreen()
    win.present()
    if kind == "page":
        GLib.timeout_add(2500, lambda: win.open_app(win.list.first()))
    GLib.timeout_add(4000, shoot)
app = Adw.Application(application_id="org.altbryson.PorchlightPicture")
app.connect("activate", start)
app.run([])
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
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_DATA_HOME")}
        env |= {"HOME": d, "XDG_RUNTIME_DIR": d, "ADW_DISABLE_PORTAL": "1", "GDK_DEBUG": "no-portals"}
        for kind, size in (("monitor", "1016x714"), ("list", "508x714"), ("page", "508x714")):
            subprocess.run(["xvfb-run", "-a", "-s", f"-screen 0 {size}x24", "dbus-run-session", "--", sys.executable, "-B", "-c", SHOW, HERE, kind,
                            f"{d}/{kind}.png"], env=env, check=True, stderr=subprocess.DEVNULL, timeout=60)

        def titled(text, *files):
            return ["(", "-background", "#77767b", "-fill", "white", "-font", "DejaVu-Sans-Bold", "-pointsize", "22", f"label:{text}",
                    "(", *(a for f in files for a in ("(", f"{d}/{f}.png", "-bordercolor", "#77767b", "-border", "12", ")")), "+append", ")",
                    "-gravity", "center", "-append", ")"]
        subprocess.run(["convert", *titled("On the monitor: one window, two panels", "monitor"),
                        *titled("On one phone screen: the list, then the app you tap", "list", "page"),
                        "-append", "-bordercolor", "#77767b", "-border", "12", out], check=True)


if __name__ == "__main__":
    main(sys.argv[1])
