# SPDX-License-Identifier: GPL-3.0-or-later
"""The Porchlight window, made as KDE's own programs are: Qt with Kirigami, its pages in qml/. Reads the catalog the service writes; the
switch writes the decision, the service pushes the rule."""
import os, sys, time
from PySide6.QtCore import QObject, Qt, QTimer, QUrl
from PySide6.QtGui import QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication
from . import backend, catalog, layout, single

APP = "org.altbryson.Porchlight"
WANDER = 19              # points, 3 mm on a phone: a finger that moves less than this is a tap. Qt's 10 are 1.7 mm


def program():
    """The Qt program itself: QApplication, not QGuiApplication, because KDE's desktop style draws with its widgets."""
    app = QApplication(sys.argv[:1])
    app.setApplicationName("porchlight")
    app.setApplicationDisplayName("Porchlight")
    app.setOrganizationDomain("altbryson.org")
    app.setDesktopFileName(APP)
    app.setWindowIcon(QIcon.fromTheme(APP))
    app.setStartDragDistance(WANDER)
    if not os.environ.get("QT_QUICK_CONTROLS_STYLE"):        # the phone's session names its own
        QQuickStyle.setStyle("org.kde.desktop")
        QQuickStyle.setFallbackStyle("Fusion")
    return app


class Window(QObject):
    def __init__(self):
        super().__init__()
        self.backend, self.left, self.drawn = backend.Backend(self), 0, False
        self.engine = QQmlApplicationEngine(self)
        width, height = layout.size(layout.expected())       # known before the pages are made: one or two of them
        self.engine.setInitialProperties({"backend": self.backend, "width": width, "height": height})
        self.backend.refresh()
        self.engine.load(QUrl.fromLocalFile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml", "Main.qml")))
        if not self.engine.rootObjects():
            sys.exit("porchlight: the window's files could not be loaded")
        self.view = self.engine.rootObjects()[0]
        self.layout = layout.Layout(self.view)
        self.view.activeChanged.connect(self._front)
        self.view.frameSwapped.connect(self._drawn, Qt.ConnectionType.QueuedConnection)
        self.look = QTimer(self, interval=1000)
        self.look.timeout.connect(self._looked)

    def show(self, token=""):
        if token:                                            # the desktop's yes to come to the front; Qt takes it from here
            os.environ["XDG_ACTIVATION_TOKEN"] = token
        self.view.show()
        self.view.raise_()
        self.view.requestActivate()
        self.backend.clock.start()
        self.look.start()

    def toggle(self, token=""):
        """A click on the tray icon. In front, or a moment ago: some panels take the focus with the click."""
        if self.view.isVisible() and (self.view.isActive() or time.monotonic() - self.left < .5):
            self.view.close()
        else:
            self.show(token)

    def _drawn(self):
        """The first picture is out: now the pages, behind the splash."""
        if not self.drawn:
            self.drawn = True
            self.view.frameSwapped.disconnect(self._drawn)
            self.view.prepare()

    def _front(self):
        self.left = 0 if self.view.isActive() else time.monotonic()

    def _looked(self):
        """In front of you: nothing waits for a look any more, and the tray icon turns gray."""
        if self.view.isActive():
            catalog.answered()


def run():
    app = program()
    token = os.environ.pop("XDG_ACTIVATION_TOKEN", "")
    if single.other(APP, token):
        return 0
    window = Window()
    alone = single.Single(APP, window.show, {"toggle": window.toggle, "quit": lambda _token: app.quit()})
    window.show(token)
    done = app.exec() if alone else 1
    single.said()
    sys.stdout.flush()
    os._exit(done)                                       # nothing is left to write, and Qt's taking apart of the pages only makes noise
