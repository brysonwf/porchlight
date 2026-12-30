"""The window: one page at a time on a phone's screen, the apps on the left and the chosen app's page on the right on a monitor, columns in a
very wide window. Nothing cut off, the app's own icon, the order, the switch, and back. With sample data on pretended screens (Qt's
"offscreen"). Needs PySide6 and Kirigami. Pictures go to $PICTURES, if set."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace as Some

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
from sample import sample  # noqa: E402

SCREENS = {"phone": ("DSI-1", 508, 714), "monitor": ("DP-1", 1920, 1080), "wide": ("DP-1", 3840, 2160), "squeezed": ("DP-1", 1920, 1080)}
USE = """
import os, sys, time
sys.path.insert(0, sys.argv[1])
kind = sys.argv[2]
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtQml import QQmlProperty
from porchlightlib import catalog, listening, rowmodel, window
listening.listening = lambda: []
wrong, app = [], window.program()

def check(ok, what):
    ok or wrong.append(str(what))

def wait(seconds=.7):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        app.processEvents(); QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value); time.sleep(.002)

def under(item, kind):
    found = [item] if item.inherits(kind) and item.isVisible() else []
    for child in item.childItems():
        found += under(child, kind) if child.isVisible() else []
    return found

def words(kind="QQuickText"):
    return [t for t in under(view.contentItem(), kind) if t.property("text")]

def picture(name):
    if os.environ.get("PICTURES"):
        view.grabWindow().save("%s/%s-%s.png" % (os.environ["PICTURES"], kind, name))

def names():
    return [line["name"] for line in win.backend.model.lines]

win = window.Window()
view, both = win.view, kind != "phone"
if kind == "squeezed":                                    # as KWin does when the phone's own screen was used last
    view.resize(508, 714)
open_page, to_list = view.open, view.toList
win.show()
wait(2.5)
check((view.width(), view.height()) == ((1016, 714) if both else (508, 714)), "%d x %d" % (view.width(), view.height()))
if kind == "wide":
    view.resize(2500, 1200); wait()
picture("open")
row = win.backend
check(view.property("both") == both and not view.property("pageOpen"), "one page or two")
check(row.gid == (row.first() if both else ""), "the first app is chosen where its page is in sight: " + row.gid)
check(names()[0] == "ping", "newest first: %s" % names())
check(rowmodel.picture("sample-app") == "sample-app" and rowmodel.picture("not-there") == rowmodel.PLAIN, "icons")
if kind != "wide":
    for text in words():
        check(not text.property("truncated"), "cut: " + text.property("text"))
    high = [r.height() for r in under(view.contentItem(), "QQuickItemDelegate") if r.property("background")]
    check(high and min(high) >= 42, "lines only %s high" % high)
else:
    check(any(t.property("text") == "Where to" for t in words()), "columns")
row.sort(3); check(names()[0] == "Blocked App", "blocked first: %s" % names())
row.sort(2); check(names() == sorted(names(), key=str.casefold), "by name")
row.sortBy(0); check(names() == sorted(names(), key=str.casefold, reverse=True) and row.order == -1, "by name, turned around")
row.sort(0)
gid = row.gidAt(2)
open_page(gid)
open_page(row.gidAt(3)) if not both else None             # a double tap that hits another one
wait()
check(row.gid == gid and view.property("pageOpen"), "its page, once")
row.allow(False); wait(.3)
check(catalog.decisions()[gid]["action"] == "deny", "its switch blocks")
check(row.model.lines[row.rowOf(gid)]["status"] == "Blocked" and not row.allowed, "the list shows it at once")
picture("page")
row.sort(2); wait(.2)
check(row.gid == gid, "another order, the same app")
if both:
    view.resize(508, 714); wait()
    check(not view.property("both") and view.property("pageOpen") and row.gid == gid, "made narrow by hand: its page")
row.touched(True); row.allow(True); wait(.2)
check(row.model.lines[row.rowOf(gid)]["status"] == "Blocked", "nothing changes under a finger")
row.touched(False); wait(.3)
check(row.model.lines[row.rowOf(gid)]["status"] == "Allowed", "and then it does")
to_list(); wait()
check(not view.property("pageOpen"), "back")
picture("back")
print("all good" if not wrong else wrong, flush=True)
sys.stdout.flush(); os._exit(0)
"""
MOVED = """
import os, sys, time
sys.path.insert(0, sys.argv[1])
from porchlightlib import listening, window
listening.listening = lambda: []
app = window.program()
win = window.Window()
sizes = []

def look(seconds=1.5):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        app.processEvents(); time.sleep(.002)
    sizes.append((win.view.screen().name(), win.view.width()))

win.view.setPosition(0, 0); win.show(); look()             # it comes up on the phone's panel and rests there
win.view.setPosition(2100, 100); look()                    # and only then goes to the monitor
win.view.resize(600, 714); look()                          # from here on its size is the owner's
print(sizes, flush=True); os._exit(0)
"""


def run(kind):
    home = tempfile.mkdtemp()
    sample(home)
    screens, x = [], 0
    for name, width, height in [SCREENS["phone"], SCREENS["monitor"]] if kind == "moved" else [SCREENS[kind]]:
        screens.append({"name": name, "x": x, "y": 0, "width": width, "height": height})
        x += 2000
    with open(home + "/screens.json", "w", encoding="utf-8") as f:
        json.dump({"screens": screens}, f)
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_DATA_HOME")}
    env |= {"HOME": home, "XDG_RUNTIME_DIR": tempfile.mkdtemp(), "QT_QPA_PLATFORM": f"offscreen:configfile={home}/screens.json",
            "QT_QUICK_BACKEND": "software", "QT_QPA_PLATFORMTHEME": "KDE", "QT_QUICK_CONTROLS_STYLE": "org.kde.breeze", "LANG": "C.UTF-8"}
    script = MOVED if kind == "moved" else USE
    return subprocess.run([sys.executable, "-B", "-c", script, os.path.join(HERE, ".."), kind], env=env, capture_output=True, text=True, timeout=60)


@unittest.skipUnless(importlib.util.find_spec("PySide6"), "needs PySide6")
class WindowTest(unittest.TestCase):
    def test_which_screen_gets_what(self):
        from porchlightlib import layout

        def screen(name, width, height):
            return Some(name=lambda: name, geometry=lambda: Some(width=lambda: width, height=lambda: height))
        for s, size in ((screen("DSI-1", 508, 714), (508, 714)), (screen("DP-1", 3840, 2160), (1016, 714)), (screen("DP-1", 800, 600), (508, 714)),
                        (screen("DSI-1", 2000, 2000), (508, 714))):
            self.assertEqual(layout.size(s), size, s.name())

    def test_where_it_really_is(self):
        from porchlightlib import layout
        panel, monitor = Some(devicePixelRatio=lambda: 3.0), Some(devicePixelRatio=lambda: 1.0)
        for said, scale, really in ((panel, 2.65, panel), (panel, 1.0, monitor), (monitor, 1.0, monitor), (monitor, 2.65, panel), (monitor, 2.0, monitor)):
            window = Some(screen=lambda said=said: said, devicePixelRatio=lambda scale=scale: scale)
            self.assertIs(layout.where(window, [panel, monitor]), really, (said, scale))

    def test_from_the_panel_to_the_monitor(self):
        done = run("moved")
        self.assertIn("[('DSI-1', 508), ('DP-1', 1016), ('DP-1', 600)]", done.stdout, done.stdout + done.stderr)

    def test_using_it(self):
        for kind in SCREENS:
            with self.subTest(kind):
                done = run(kind)
                self.assertIn("all good", done.stdout, done.stdout + done.stderr)
                self.assertNotIn("porchlightlib/qml", done.stderr)


if __name__ == "__main__":
    unittest.main()
