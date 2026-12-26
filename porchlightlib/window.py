"""The Porchlight window: Out (apps and where they connect, newest first, Allow/Deny per app) and In (what listens
on the phone). Reads the catalog the service writes; a switch writes the decision, the service pushes the rule."""
import collections
import os
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk
from . import applist, catalog, listening, splash


def summarize(entries):
    """group -> {title, app, hosts (newest first, unique), count, last, direction}"""
    out = collections.OrderedDict()
    for e in reversed(entries):
        g = out.setdefault(e["group"], {"title": e["title"], "app": e.get("app", ""), "hosts": [], "count": 0,
                                        "last": e["time"], "direction": e.get("direction", "out")})
        g["count"] += 1
        host = "%s:%s" % (e["host"], e["port"])
        if host not in g["hosts"]:
            g["hosts"].append(host)
    return out


# On an X11 desktop (MATE) the desktop draws the title bar and its buttons; on a phone the app has its own.
DESKTOP = bool(os.environ.get("DISPLAY")) and not os.environ.get("WAYLAND_DISPLAY")


class Window(Gtk.ApplicationWindow if DESKTOP else Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Porchlight", default_width=360, default_height=720)
        self.stack = Adw.ViewStack()
        header = Adw.HeaderBar(title_widget=Adw.ViewSwitcher(stack=self.stack, policy=Adw.ViewSwitcherPolicy.WIDE))
        header.set_show_start_title_buttons(not DESKTOP)
        header.set_show_end_title_buttons(not DESKTOP)
        view = Adw.ToolbarView(content=self.stack)
        view.add_top_bar(header)
        (self.set_child if DESKTOP else self.set_content)(splash.wrap(view, "Porchlight"))
        self.out_page = applist.AppList()
        self.in_page = Adw.PreferencesPage()
        self.stack.add_titled_with_icon(self.out_page, "out", "Out", "network-transmit-symbolic")
        self.stack.add_titled_with_icon(self.in_page, "in", "In", "network-receive-symbolic")
        self.groups = []
        self.refresh()
        GLib.timeout_add_seconds(5, self.refresh)

    def _clear(self, page):
        for g in self.groups:
            if g.get_parent() is not None and g in getattr(page, "_mine", []):
                page.remove(g)
        page._mine = []

    def _add(self, page, group):
        page.add(group)
        page._mine = getattr(page, "_mine", []) + [group]

    def refresh(self):
        self.out_page.refresh()
        self._clear(self.in_page)
        summary = summarize(catalog.load())
        inn = Adw.PreferencesGroup(title="Listening on this phone", description="Programs other devices can reach.")
        for proto, ip, port, prog in listening.listening():
            inn.add(Adw.ActionRow(title=GLib.markup_escape_text(prog.rsplit("/", 1)[-1] or "unknown"),
                                  subtitle="%s %s port %d" % (proto.upper(), "any address" if ip in ("0.0.0.0", "::") else ip, port)))
        incoming = [g for g in summary.values() if g["direction"] == "in"]
        for g in incoming:
            inn.add(Adw.ActionRow(title=GLib.markup_escape_text(g["app"]), subtitle="came in: " + ", ".join(g["hosts"][:3])))
        self._add(self.in_page, inn)
        self.groups = [inn]
        return True
