"""The Porchlight window: Out (apps and where they connect, newest first, Allow/Deny per app) and In (what listens
on the phone). Reads the catalog the service writes; a switch writes the decision, the service pushes the rule."""
import collections
import os
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk
from . import catalog, listening, splash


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
        self.out_page = Adw.PreferencesPage()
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
        self._clear(self.out_page)
        self._clear(self.in_page)
        decided = catalog.decisions()
        summary = summarize(catalog.load())
        out = Adw.PreferencesGroup(title="Apps that connected",
                                   description="New apps are allowed and you get a notification. Switch one off to deny it.")
        for gid, g in summary.items():
            if g["direction"] != "out":
                continue
            row = Adw.ActionRow(title=GLib.markup_escape_text(g["app"] or g["title"]),
                                subtitle=GLib.markup_escape_text("%s · %d · %s" % (", ".join(g["hosts"][:3]), g["count"], g["last"][5:16])))
            sw = Gtk.Switch(valign=Gtk.Align.CENTER, active=decided.get(gid, {}).get("action", "allow") != "deny")
            sw.connect("state-set", lambda _s, on, gid=gid: (catalog.decide(gid, "allow" if on else "deny"), False)[1])
            row.add_suffix(sw)
            out.add(row)
        self._add(self.out_page, out)
        inn = Adw.PreferencesGroup(title="Listening on this phone", description="Programs other devices can reach.")
        for proto, ip, port, prog in listening.listening():
            inn.add(Adw.ActionRow(title=GLib.markup_escape_text(prog.rsplit("/", 1)[-1] or "unknown"),
                                  subtitle="%s %s port %d" % (proto.upper(), "any address" if ip in ("0.0.0.0", "::") else ip, port)))
        incoming = [g for g in summary.values() if g["direction"] == "in"]
        for g in incoming:
            inn.add(Adw.ActionRow(title=GLib.markup_escape_text(g["app"]), subtitle="came in: " + ", ".join(g["hosts"][:3])))
        self._add(self.in_page, inn)
        self.groups = [out, inn]
        return True
