"""The list on a phone's width: two lines per app, the name and below it, small, whether it is allowed, where it came from and when
it was last used. Nothing is cut off: a long text takes another line. The rest is on the app's own page."""
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Pango
from . import apps

CAME = {apps.PHONE: "from the phone", apps.LATER: "installed later"}
HEIGHT = 60                                       # about 10 mm on a Surface Duo: easy to hit with a finger


def below(r, status):
    """What the second line says after the status."""
    parts = [CAME.get(r["origin"]), "last used " + apps.ago(r["last"]) if r["last"] else "port " + ", ".join(r["ports"]) if r["ports"] else None]
    return " · ".join([status(r)] + [p for p in parts if p])


def text(*look):
    return Gtk.Label(xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, css_classes=list(look))


def follow(factory, bind):
    """bind(factory, item) when a line comes into sight, and again whenever its app changes."""
    on = {}

    def come(_factory, item):
        bind(factory, item)
        on[item] = item.get_item(), item.get_item().connect("changed", lambda _row: bind(factory, item))

    def go(_factory, item):
        row, handler = on.pop(item)
        row.disconnect(handler)
    factory.connect("bind", come)
    factory.connect("unbind", go)


def rows(picture, status):
    """The view; applist gives it the apps and listens for taps."""
    def setup(_factory, item):
        box = Gtk.Box(spacing=12, height_request=HEIGHT, margin_start=4, margin_end=4)
        box.append(Gtk.Image(pixel_size=36, accessible_role=Gtk.AccessibleRole.PRESENTATION))     # the name says it already
        words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER, hexpand=True)
        words.append(text("heading"))
        words.append(text("caption", "dim-label"))
        box.append(words)
        box.append(Gtk.Label(css_classes=["dim-label"]))
        item.set_child(box)

    def bind(_factory, item):
        r, image = item.get_item().data, item.get_child().get_first_child()
        words = image.get_next_sibling()
        name, more, arrows = words.get_first_child(), words.get_last_child(), words.get_next_sibling()
        image.set_from_gicon(picture(r["icon"]))
        name.set_label(r["name"])
        more.set_label(below(r, status))
        blocked = status(r) == "Blocked"
        more.set_css_classes(["caption", "error" if blocked else "dim-label"])
        arrows.set_label("↑" * r["out"] + "↓" * r["in"])

    factory = Gtk.SignalListItemFactory()
    factory.connect("setup", setup)
    follow(factory, bind)
    view = Gtk.ListView(factory=factory, show_separators=True)
    view.update_property([Gtk.AccessibleProperty.LABEL], ["Apps"])
    return view
