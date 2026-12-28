# SPDX-License-Identifier: GPL-3.0-or-later
"""Porchlight in the tray: gray, or green while a new app waits for your yes or no. It lives in the background part, so it is there
with the window closed. Quit closes the window and takes the icon away; the firewall goes on, and opening Porchlight brings it back."""
import shutil
from gi.repository import Gio, GLib
from . import catalog
from .tray import Tray

APP = "org.altbryson.Porchlight"


def open_window(token=None):
    """Through the user's service manager: it knows the desktop's screen, this program may have started before there was one."""
    env = ["--setenv=XDG_ACTIVATION_TOKEN=" + token] if token else []
    through = ["systemd-run", "--user", "--collect", "--quiet", *env] if shutil.which("systemd-run") else []
    try:
        Gio.Subprocess.new([*through, "porchlight"], Gio.SubprocessFlags.NONE)
    except GLib.Error as e:
        print("could not open the window:", e.message, flush=True)


class TrayIcon:
    def __init__(self, bus):
        self.bus = bus
        self.tray = Tray(bus, "porchlight", "Porchlight", (APP + "-tray", APP + "-tray-new"),
                         [("Open Porchlight", open_window), ("Quit", self.quit)], "SystemServices")
        self.look()
        self.tray.show()
        GLib.timeout_add_seconds(2, self.look)
        Gio.bus_watch_name_on_connection(bus, APP, Gio.BusNameWatcherFlags.NONE, lambda *_: self.tray.show(), None)

    def look(self):
        self.tray.set(bool(catalog.asked()))
        return True

    def quit(self, _token):
        self.bus.call(APP, "/org/altbryson/Porchlight", "org.gtk.Actions", "Activate", GLib.Variant("(sava{sv})", ("quit", [], {})),
                      None, Gio.DBusCallFlags.NO_AUTO_START, 3000, None, None)
        self.tray.hide()
