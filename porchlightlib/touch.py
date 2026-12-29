"""What a finger needs and GTK does not do by itself (measured with a robot finger, 2026-12-29)."""
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk

WANDER = 19              # points, 3 mm on a phone: a finger that moves less than this is a tap. GTK's 8 are 1.3 mm
# 42 points are 7 mm on a Surface Duo: what a finger hits. The switch is drawn as before, with an unseen edge around it that counts
CSS = """
headerbar button.back, headerbar .back button, .order > button { min-width: 42px; min-height: 42px; }
switch.roomy { border: 9px solid transparent; background-clip: padding-box; border-radius: 100px; }
"""


def prepare():
    """For the whole program."""
    Gtk.Settings.get_default().set_property("gtk-dnd-drag-threshold", WANDER)
    css = Gtk.CssProvider()
    css.load_from_data(CSS, -1)
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)


def only_taps(switch):
    """A finger that wanders sideways on a switch drags it, mostly back to where it was: nothing happens. Here a tap turns it over."""
    for watch in list(switch.observe_controllers()):
        if isinstance(watch, Gtk.GesturePan):
            watch.set_propagation_phase(Gtk.PropagationPhase.NONE)


class Touched:
    """Is a finger on this widget? later(what): False if not; else True, and `what` is done once it is gone: nothing changes under it."""
    def __init__(self, widget):
        self.on, self.waiting = False, None
        watch = Gtk.EventControllerLegacy(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        watch.connect("event", self._event)
        widget.add_controller(watch)

    def _event(self, watch, _event):
        event = watch.get_current_event()                     # PyGObject hands over None as the argument
        kind = event.get_event_type() if event else None
        if kind in (Gdk.EventType.TOUCH_BEGIN, Gdk.EventType.BUTTON_PRESS):
            self.on = True
        elif kind in (Gdk.EventType.TOUCH_END, Gdk.EventType.TOUCH_CANCEL, Gdk.EventType.BUTTON_RELEASE) and self.on:
            self.on = False
            GLib.timeout_add(50, self._go)                    # the tap itself comes first
        return False

    def _go(self):
        if self.waiting and not self.on:
            do, self.waiting = self.waiting, None
            do()
        return False

    def later(self, do):
        if self.on:
            self.waiting = do
        return self.on
