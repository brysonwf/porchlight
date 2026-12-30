# SPDX-License-Identifier: GPL-3.0-or-later
"""Porchlight in the tray: gray, or green while a new app waits for your yes or no. It lives in the background part, so it is there
with the window closed. Quit closes the window and takes the icon away; the firewall goes on, and opening Porchlight brings it back."""
import shutil
import subprocess
from gi.repository import Gio, GLib
from . import catalog
from .tray import Tray

APP = "org.altbryson.Porchlight"


def window_action(bus, name, values=(), failed=None):
    """An action of the window's program, if it runs; else failed()."""
    def done(b, result):
        try:
            b.call_finish(result)
        except GLib.Error:
            failed and failed()
    bus.call(APP, "/org/altbryson/Porchlight", "org.freedesktop.Application", "ActivateAction", GLib.Variant("(sava{sv})", (name, list(values), {})),
             None, Gio.DBusCallFlags.NO_AUTO_START, 3000, None, done)


def open_window(token=None):
    """Through the user's service manager: it knows the desktop's screen, this program may have started before there was one.
    Not with Gio.Subprocess: it forks, and gRPC in this same program then waits for ever. subprocess uses vfork."""
    env = ["--setenv=XDG_ACTIVATION_TOKEN=" + token] if token else []
    through = ["systemd-run", "--user", "--collect", "--quiet", *env] if shutil.which("systemd-run") else []
    try:
        subprocess.Popen([*through, "porchlight"], stdin=subprocess.DEVNULL)
    except OSError as e:
        print("could not open the window:", e, flush=True)


class TrayIcon:
    def __init__(self, bus):
        self.bus = bus
        self.tray = Tray(bus, "porchlight", "Porchlight", (APP + "-tray", APP + "-tray-new"),
                         [("Open Porchlight", open_window), ("Quit", self.quit)], "SystemServices", self.click)
        self.look()
        self.tray.show()
        GLib.timeout_add_seconds(2, self.look)
        Gio.bus_watch_name_on_connection(bus, APP, Gio.BusNameWatcherFlags.NONE, lambda *_: self.tray.show(), None)

    def look(self):
        self.tray.set(bool(catalog.asked()))
        return True

    def click(self, token):
        """Opens the window; in front already, closes it."""
        window_action(self.bus, "toggle", [GLib.Variant("s", token or "")], lambda: open_window(token))

    def quit(self, _token):
        window_action(self.bus, "quit")
        self.tray.hide()
