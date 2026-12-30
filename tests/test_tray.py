"""The tray icon, asked the way a desktop asks: it registers, turns green and gray, a click opens, the menu quits, and it comes back
with a new panel. Needs dbus-run-session and PyGObject."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRY = """
import sys
sys.path.insert(0, sys.argv[1])
from gi.repository import Gio, GLib
from porchlightlib import catalog, trayicon
W = "org.kde.StatusNotifierWatcher"
F = Gio.DBusConnectionFlags
desk = Gio.DBusConnection.new_for_address_sync(Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION),
                                                 F.AUTHENTICATION_CLIENT | F.MESSAGE_BUS_CONNECTION)
bus, came, did, signals = Gio.bus_get_sync(Gio.BusType.SESSION), [], [], []
node = Gio.DBusNodeInfo.new_for_xml('<node><interface name="%s"><method name="RegisterStatusNotifierItem">'
                                    '<arg type="s" direction="in"/></method></interface></node>' % W)
def register(_b, _s, _p, _i, _m, args, call):
    came.append(args.unpack()[0]); call.return_value(None)
desk.register_object("/StatusNotifierWatcher", node.interfaces[0], register, None, None)
desk.signal_subscribe(None, "org.kde.StatusNotifierItem", None, None, None, 0, lambda *a: signals.append(a[4]))
def wait(seconds=.4):
    loop = GLib.MainLoop(); GLib.timeout_add(int(seconds * 1000), loop.quit); loop.run()
def panel():
    return Gio.bus_own_name_on_connection(desk, W, 0, None, None)
def ask(path, interface, method, args=None):
    got = []
    desk.call(came[-1], path, interface, method, args, None, 0, 2000, None, lambda b, r: got.append(b.call_finish(r).unpack()))
    wait(); return got[0]
def icon():
    return ask("/StatusNotifierItem", "org.freedesktop.DBus.Properties", "GetAll", GLib.Variant("(s)", ("org.kde.StatusNotifierItem",)))[0]
trayicon.open_window = lambda token=None: did.append(token)
t = trayicon.TrayIcon(bus); wait()
assert came == [], "it must be quiet without a tray"
n = panel(); wait(); assert len(came) == 1, came
p = icon(); assert (p["Status"], p["IconName"], p["Menu"]) == ("Active", "org.altbryson.Porchlight-tray", "/MenuBar"), p
catalog.ask("app:x"); wait(2.3)
assert icon()["IconName"].endswith("-tray-new") and "NewIcon" in signals, signals
catalog.answered(); wait(2.3); assert icon()["IconName"].endswith("-tray")
M = "com.canonical.dbusmenu"
_rev, (_id, _props, rows) = ask("/MenuBar", M, "GetLayout", GLib.Variant("(iias)", (0, -1, [])))
assert [r[1]["label"] for r in rows] == ["Open Porchlight", "Quit"], rows
ask("/StatusNotifierItem", "org.kde.StatusNotifierItem", "ProvideXdgActivationToken", GLib.Variant("(s)", ("tok",)))
ask("/StatusNotifierItem", "org.kde.StatusNotifierItem", "Activate", GLib.Variant("(ii)", (1, 1)))
ask("/MenuBar", M, "Event", GLib.Variant("(isvu)", (1, "clicked", GLib.Variant("s", ""), 0)))
assert did == ["tok", None], did
Gio.bus_unown_name(n); wait(); n = panel(); wait(); assert len(came) == 2, "not back in the new panel"
ask("/MenuBar", M, "Event", GLib.Variant("(isvu)", (2, "clicked", GLib.Variant("s", ""), 0))); wait()
gone = desk.call_sync("org.freedesktop.DBus", "/", "org.freedesktop.DBus", "NameHasOwner", GLib.Variant("(s)", (came[-1],)), None, 0, 2000, None)
assert gone.unpack() == (False,), "Quit leaves the icon"
w = Gio.bus_own_name_on_connection(desk, trayicon.APP, 0, None, None); wait(); assert len(came) == 3, "opening Porchlight brings no icon"
print("all good")
"""
CLICK = """
import subprocess, sys, time
sys.path.insert(0, sys.argv[1])
from gi.repository import Gio, GLib
from porchlightlib import trayicon
started = []
def open_window(token=None):
    started.append(subprocess.Popen([sys.executable, sys.argv[1] + "/porchlight"]))
trayicon.open_window = open_window
bus = Gio.bus_get_sync(Gio.BusType.SESSION)
icon = trayicon.TrayIcon(bus)
def click(seconds):
    icon.click("")
    loop = GLib.MainLoop(); GLib.timeout_add(seconds * 1000, loop.quit); loop.run()
click(6); assert len(started) == 1 and started[0].poll() is None, "a click opens no window"
click(3); assert len(started) == 1 and started[0].poll() == 0, "the second click does not close it"
click(6); assert len(started) == 2 and started[1].poll() is None, "it does not open again"
started[1].terminate()
print("all good")
"""


@unittest.skipUnless(shutil.which("dbus-run-session"), "needs dbus-run-session")
class TrayTest(unittest.TestCase):
    def test_as_a_desktop_asks(self):
        env = dict(os.environ, XDG_DATA_HOME=tempfile.mkdtemp())
        done = subprocess.run(["dbus-run-session", "--", sys.executable, "-B", "-c", TRY, os.path.join(HERE, "..")],
                              env=env, capture_output=True, text=True, timeout=60)
        self.assertIn("all good", done.stdout, done.stdout + done.stderr)

    @unittest.skipUnless(importlib.util.find_spec("PySide6"), "needs PySide6")
    def test_a_click_opens_and_closes_the_window(self):
        """The real window: the click's action closes it when it is in front, and its program ends with it."""
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS")}
        env |= {"XDG_DATA_HOME": tempfile.mkdtemp(), "XDG_RUNTIME_DIR": tempfile.mkdtemp(), "QT_QPA_PLATFORM": "offscreen",
                "QT_QUICK_BACKEND": "software"}
        done = subprocess.run(["dbus-run-session", "--", sys.executable, "-B", "-c", CLICK, os.path.join(HERE, "..")],
                              env=env, capture_output=True, text=True, timeout=60)
        self.assertIn("all good", done.stdout, done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
