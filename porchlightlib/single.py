# SPDX-License-Identifier: GPL-3.0-or-later
"""One window program at a time, reached the standard way (org.freedesktop.Application on the session bus, as KDE's and GNOME's programs do):
a second start only brings the first one to the front, and the tray icon can open, close and end it."""
from PySide6.QtCore import ClassInfo, QObject, Slot
from PySide6.QtDBus import QDBusConnection, QDBusMessage

INTERFACE = "org.freedesktop.Application"


def path(name):
    return "/" + name.replace(".", "/")


def other(name, token):
    """Another one runs already: it comes to the front, with the desktop's yes (the token). True if it did."""
    bus = QDBusConnection.sessionBus()
    if not bus.isConnected() or not bus.interface().isServiceRegistered(name).value():
        return False
    ask = QDBusMessage.createMethodCall(name, path(name), INTERFACE, "Activate")
    ask.setArguments([{"activation-token": token} if token else {}])
    return bus.call(ask).type() == QDBusMessage.MessageType.ReplyMessage


@ClassInfo({"D-Bus Interface": INTERFACE})
class Single(QObject):
    def __init__(self, name, show, actions):
        """show(token): to the front. actions: name -> function(token)"""
        super().__init__()
        self.name, self.show, self.actions = name, show, actions
        bus = QDBusConnection.sessionBus()
        bus.registerObject(path(name), self, QDBusConnection.RegisterOption.ExportAllSlots)
        bus.registerService(name)

    @Slot("QVariantMap")
    def Activate(self, about):                               # noqa: N802  the standard's names
        self.show(about.get("activation-token", ""))

    @Slot(str, "QVariantList", "QVariantMap")
    def ActivateAction(self, action, values, _about):        # noqa: N802
        if action in self.actions:
            self.actions[action](str(values[0]) if values else "")


def said():
    """Every answer given so far has left the program: the bus has replied to a question asked after them. Without it a click on the tray icon
    that closes the window now and then got no answer, and opened a new one."""
    bus = QDBusConnection.sessionBus()
    if bus.isConnected():
        bus.interface().isServiceRegistered("org.freedesktop.DBus")
