"""One screen or two. A phone's own screen shows one page at a time. A monitor shows both screens of a Surface Duo as one window: the
apps on the left, the chosen app's page on the right (as in Doorman). libadwaita's split view does it by the window's width, so a window made
narrow by hand, or moved to the phone, is the one-screen app again."""
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk
from .phoneshape import own_screen

PANEL = 508, 714            # one screen of a Surface Duo 2, in points: 1344 x 1892 pixels at scale 2.65
NARROW = 799                # up to here one page at a time (in sp: it grows with the text)
DPI = 96 * 1024             # GTK's text size, unless the desktop says otherwise


def wide(monitor):
    """Room for both screens?"""
    room = monitor.get_geometry()
    return not own_screen(monitor) and room.width >= 2 * PANEL[0] and room.height >= PANEL[1]


def text_scale(monitor):
    """A monitor is read from a desk, twice as far away as a phone. One with fine points and no scale of its own gets larger text:
    in quarters, up to half as much again."""
    room, millimeters = monitor.get_geometry(), monitor.get_width_mm()
    if own_screen(monitor) or not millimeters:
        return 1
    return min(1.5, max(1, round(room.width / millimeters / 3.8 * 4) / 4))          # 3.8 points per mm = 96 dpi


def expected(display):
    """The monitor it will open on: a window cannot know, but one plugged into the phone is the main desktop."""
    monitors = list(display.get_monitors())
    return next((m for m in monitors if wide(m)), monitors[0] if monitors else None)


class Layout:
    def __init__(self, window, split, changed):
        """changed(): from one page to two, or back, or another text size."""
        self.window, self.split, self.changed = window, split, changed
        self.dpi, self.scale = Gtk.Settings.get_default().get_property("gtk-xft-dpi"), 1
        self.dpi = self.dpi if self.dpi > 0 else DPI
        window.set_size_request(340, 400)                     # breakpoints want to know the smallest
        split.set_min_sidebar_width(300)
        split.set_max_sidebar_width(10000)                    # always half: in a very wide window the list has room for its columns
        split.set_sidebar_width_fraction(.5)
        narrow = Adw.Breakpoint.new(Adw.BreakpointCondition.parse(f"max-width: {NARROW}sp"))
        narrow.add_setter(split, "collapsed", True)
        window.add_breakpoint(narrow)
        split.connect("notify::collapsed", lambda *_: changed())
        self.opening = False
        window.connect("realize", self._realized)
        window.connect("map", lambda *_: GLib.timeout_add(1500, self._opened))
        changed()

    def size(self, monitor):
        width, height = PANEL
        if monitor and wide(monitor):
            room, scale = monitor.get_geometry(), text_scale(monitor)
            width, height = min(int(2 * width * scale), room.width), min(int(height * scale), room.height)
        return width, height

    def as_new(self):
        """Every opening as big as the first one: GTK keeps the last size."""
        monitor = expected(self.window.get_display())
        self._text(monitor)
        self.window.unmaximize()
        self.opening = True
        self.window.set_default_size(*self.size(monitor))

    def _text(self, monitor):
        scale = text_scale(monitor) if monitor else 1
        if scale != self.scale:
            self.scale = scale
            Gtk.Settings.get_default().set_property("gtk-xft-dpi", int(self.dpi * scale))
            self.changed()

    def _realized(self, window):
        window.get_surface().connect("enter-monitor", lambda _s, monitor: GLib.idle_add(self._moved, monitor))

    def _opened(self):
        self.opening = False                                  # from here on its size is the owner's
        return False

    def _again(self, size):
        """KWin tells a new window the limits of the screen used last. Was that the phone's own, and the window then came up on the
        monitor, it is as small as the phone. Its next opening is measured by the monitor, for that is the screen used last now."""
        self.opening = False
        self.window.set_visible(False)
        self.window.set_default_size(*size)
        self.window.present()

    def _moved(self, monitor):
        """It opened somewhere else than expected, or was moved: the phone's own screen has no room for two."""
        if isinstance(monitor, Gdk.Monitor) and monitor.is_valid():
            self._text(monitor)
            if own_screen(monitor) and self.window.get_width() > PANEL[0]:
                self.window.set_default_size(*PANEL)
            elif self.opening and wide(monitor) and self.window.get_width() < self.size(monitor)[0] - 20:       # X11's frame: 10
                self._again(self.size(monitor))
        return False
