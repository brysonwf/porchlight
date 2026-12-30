# SPDX-License-Identifier: GPL-3.0-or-later
"""How big the window opens: one screen of a Surface Duo on the phone's own panel, both screens side by side on a monitor. One page or two is
the QML's part and follows the window's width; the frame with its close button is KWin's: it draws one on a monitor and none on a panel."""
import math
from PySide6.QtCore import QObject, QTimer
from PySide6.QtGui import QGuiApplication

PANEL = 508, 714            # one screen of a Surface Duo 2, in points: 1344 x 1892 pixels at scale 2.65


def own_screen(screen):
    """The phone's own panel, not a monitor plugged into it."""
    return screen.name().startswith(("DSI", "eDP"))


def wide(screen):
    """Room for both screens?"""
    room = screen.geometry()
    return not own_screen(screen) and room.width() >= 2 * PANEL[0] and room.height() >= PANEL[1]


def size(screen):
    return (2 * PANEL[0], PANEL[1]) if screen and wide(screen) else PANEL


def expected():
    """The monitor it will open on: a window cannot know, but one plugged into the phone is the main desktop."""
    screens = QGuiApplication.screens()
    return next((s for s in screens if wide(s)), screens[0] if screens else None)


def where(window, screens=None):
    """The screen the window is really on. KWin can name a panel and the monitor in one breath when a window comes up, and Qt 6.8 then stays with
    the first; the scale KWin gave the window is right. A screen tells its own scale only as a whole number, rounded up."""
    said, scale = window.screen(), math.ceil(window.devicePixelRatio() - .01)
    if not said or said.devicePixelRatio() == scale:
        return said
    return next((s for s in screens or QGuiApplication.screens() if s.devicePixelRatio() == scale), said)


class Layout(QObject):
    """Every opening as big as the first one; after that its size is the owner's."""
    def __init__(self, window):
        super().__init__(window)
        self.window, self.opening, self.tries = window, True, 0
        self.timer = QTimer(self, interval=300, singleShot=True)       # it can touch the wrong screen for a moment: wait until it has settled
        self.timer.timeout.connect(self.settled)
        window.resize(*size(expected()))
        window.screenChanged.connect(lambda *_: self.timer.start())
        window.visibleChanged.connect(lambda *_: self.timer.start())

    def settled(self):
        window, screen = self.window, where(self.window)
        if not window.isVisible() or not screen:
            return
        if own_screen(screen):                                         # one page; it can still move on to the monitor: not settled yet
            if window.width() > PANEL[0]:
                window.resize(*PANEL)
            return
        if self.opening and self.tries < 2 and wide(screen) and window.width() < size(screen)[0] - 20:
            self.again(size(screen))
            return
        self.opening = False

    def again(self, big):
        """KWin tells a new window the limits of the screen used last. Was that the phone's own, and the window then came up on the
        monitor, it is as small as the phone. Its next opening is measured by the monitor, for that is the screen used last now."""
        self.tries += 1
        QGuiApplication.setQuitOnLastWindowClosed(False)               # it is only away for a moment
        self.window.hide()
        self.window.resize(*big)
        self.window.show()
        QTimer.singleShot(0, lambda: QGuiApplication.setQuitOnLastWindowClosed(True))
