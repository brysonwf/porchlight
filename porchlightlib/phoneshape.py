"""The window rule shared by two phone apps, Porchlight and Doorman: one column, and no minimize, maximize or close button. It opens
at the size a window has on one screen of a Surface Duo, on a monitor too; there it can be resized, and the next opening is that size
again. On a phone's own screen the phone decides the size. Ctrl+W and Alt+F4 close it."""
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk

WIDE, TALL = 538, 709       # measured on OpenDuo: a screen is 538 x 757 at its scale of 2.5, the bar on top takes 48


def header(**more):
    return Adw.HeaderBar(show_start_title_buttons=False, show_end_title_buttons=False, **more)


def shape(window):
    window.set_default_size(WIDE, TALL)
    keys = Gtk.ShortcutController(scope=Gtk.ShortcutScope.GLOBAL)
    keys.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string("<Control>w"),
                                       Gtk.CallbackAction.new(lambda *_: window.close() or True)))
    window.add_controller(keys)
