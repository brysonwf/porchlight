"""One app's own page: may it connect out, what it listens on, and what is known about it. There is no switch for the way
in: the firewall is only asked about connections that go out. The switch is here and not in the list, where a
finger that scrolls could touch it. It sits above the part that scrolls, and only the switch itself reacts to a tap."""
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk, Pango
from . import apps, catalog, phoneshape, touch
from .applist import picture, way

def listens(r):
    came = "\nCame in from " + ", ".join(r["visitors"][:10]) if r["visitors"] else ""
    if not r["ports"]:
        return came.strip()
    return "Listens on port " + ", ".join(r["ports"]) + ". Porchlight cannot block the way in." + came


# a fact without a text is left out
FACTS = (("Direction", way), ("Listening", listens), ("Came from", lambda r: r["origin"]), ("First connected", lambda r: apps.when(r["first"])),
         ("Last connected", lambda r: apps.ago(r["last"])), ("Times", lambda r: str(r["count"] or "")),
         ("Program", lambda r: r["path"] or "Unknown"), ("Where to", lambda r: "\n".join(r["hosts"][:30])))


class AppPage(Adw.NavigationPage):
    def __init__(self, row):
        super().__init__(title=row["name"])
        self.gid = row["gid"]
        self.icon = Gtk.Image(pixel_size=64, accessible_role=Gtk.AccessibleRole.PRESENTATION)
        self.state = Gtk.Label(xalign=0, wrap=True, hexpand=True, css_classes=["title-4"])
        self.switch = Gtk.Switch(valign=Gtk.Align.CENTER, sensitive=False, css_classes=["roomy"])
        self.switch.update_property([Gtk.AccessibleProperty.LABEL], ["Allow %s to connect out" % row["name"]])
        touch.only_taps(self.switch)
        self.handler = self.switch.connect("state-set", self._decide)
        self.connect("shown", lambda _p: self.switch.set_sensitive(True))        # the second tap of a double tap does nothing
        top = Gtk.Box(spacing=16, margin_top=18, margin_bottom=18, margin_start=18, margin_end=18)
        for w in (self.icon, self.state, self.switch):
            top.append(w)
        self.facts = []
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin_top=18, margin_bottom=24, margin_start=18, margin_end=18)
        for name, _text in FACTS:
            fact = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            fact.append(Gtk.Label(label=name, xalign=0, css_classes=["dim-label", "caption"]))
            value = Gtk.Label(xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR)
            fact.append(value)
            box.append(fact)
            self.facts.append(value)
        view = Adw.ToolbarView(content=Gtk.ScrolledWindow(child=box, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True),
                               top_bar_style=Adw.ToolbarStyle.RAISED)
        name = Gtk.Label(label=row["name"], css_classes=["title"], wrap=True, wrap_mode=Pango.WrapMode.WORD, lines=2,
                         natural_wrap_mode=Gtk.NaturalWrapMode.NONE, ellipsize=Pango.EllipsizeMode.END,
                         justify=Gtk.Justification.CENTER)       # a long one takes two lines
        view.add_top_bar(phoneshape.header(title_widget=name))
        view.add_top_bar(top)
        self.set_child(view)
        self.update(row)

    def update(self, row):
        self.icon.set_from_gicon(picture(row["icon"]))
        for value, (_name, text) in zip(self.facts, FACTS):
            if value.get_label() != text(row):
                value.set_label(text(row))
            value.get_parent().set_visible(bool(text(row)))
        if self.switch.get_active() != row["allowed"]:
            self.switch.handler_block(self.handler)
            self.switch.set_active(row["allowed"])
            self.switch.handler_unblock(self.handler)
        self.switch.set_visible(row["rule"])
        self._say(row["allowed"], row["rule"])

    def _say(self, allowed, rule=True):
        self.state.set_label("Only listens" if not rule else "May connect out" if allowed else "Blocked from connecting out")
        (self.state.remove_css_class if allowed else self.state.add_css_class)("error")

    def _decide(self, _switch, on):
        catalog.decide(self.gid, "allow" if on else "deny")
        self._say(on)
        GLib.idle_add(self._known)
        return False

    def _known(self):
        """The list shows it at once, not at its next look in up to five seconds."""
        window = self.get_root()
        if window:
            window.refresh()
        return False
