"""Swipe-down notifications (org.freedesktop.Notifications): "<app> connected to <host>" with a Deny button
(the design goal: show up in the swipe-down notifications with a chance to deny). The shell
calls ActionInvoked with the button's key; on_action(key, payload) runs on the GLib main loop."""
from gi.repository import Gio, GLib

NAME = "org.freedesktop.Notifications"
PATH = "/org/freedesktop/Notifications"


class Notifier:
    def __init__(self, on_action):
        self.on_action = on_action
        self.payload = {}                       # notification id -> what it was about
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.bus.signal_subscribe(NAME, NAME, "ActionInvoked", PATH, None, Gio.DBusSignalFlags.NONE, self._action)

    def _action(self, _bus, _sender, _path, _iface, _signal, params):
        nid, key = params.unpack()
        if nid in self.payload:
            self.on_action(key, self.payload[nid])

    def show(self, title, body, payload, actions=("deny", "Deny", "details", "Details"), icon=None):
        hints = {"desktop-entry": GLib.Variant("s", "porchlight"), "urgency": GLib.Variant("y", 1)}
        try:
            res = self.bus.call_sync(NAME, PATH, NAME, "Notify",
                                     GLib.Variant("(susssasa{sv}i)", ("Porchlight", 0, icon or "org.altbryson.Porchlight", title, body,
                                                                      list(actions), hints, -1)),
                                     GLib.VariantType("(u)"), Gio.DBusCallFlags.NONE, 3000, None)
        except GLib.Error as e:
            print("notification failed:", e.message, flush=True)
            return
        self.payload[res.unpack()[0]] = payload
