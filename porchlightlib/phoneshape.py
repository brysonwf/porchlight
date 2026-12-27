"""The window rule shared by two phone apps, Porchlight and Doorman: one column; a close button on a monitor, none on a phone. It opens
at the size a window has on one screen of a Surface Duo, on a monitor too; there it can be resized, and the next opening is that size
again. On a phone's own screen the phone decides the size. Ctrl+W and Alt+F4 close it."""
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk

WIDE, TALL = 538, 709       # measured on OpenDuo: a screen is 538 x 757 at its scale of 2.5, the bar on top takes 48


def own_screen(monitor):
    """The phone's own panel, not a monitor plugged into it."""
    return (monitor.get_connector() or "").startswith(("DSI", "eDP"))


def closable(header):
    """GTK's own close button while the window is on a monitor; none on the phone's own screen. Which buttons, and on which side:
    the desktop's setting for all programs."""
    def look():
        native = header.get_native()
        surface = native and native.get_surface()
        monitor = surface and header.get_display().get_monitor_at_surface(surface)
        if monitor:                                   # none while it is hidden
            header.set_show_start_title_buttons(not own_screen(monitor))
            header.set_show_end_title_buttons(not own_screen(monitor))
        return False

    def realized(_header):
        surface = header.get_native().get_surface()
        for signal in ("enter-monitor", "leave-monitor"):
            surface.connect(signal, lambda *_a: GLib.idle_add(look))
        GLib.idle_add(look)
    header.connect("realize", realized)
    return header


def header(**more):
    return closable(Adw.HeaderBar(show_start_title_buttons=False, show_end_title_buttons=False, **more))


def shape(window):
    window.set_default_size(WIDE, TALL)
    keys = Gtk.ShortcutController(scope=Gtk.ShortcutScope.GLOBAL)
    keys.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string("<Control>w"),
                                       Gtk.CallbackAction.new(lambda *_: window.close() or True)))
    window.add_controller(keys)
