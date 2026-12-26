"""The list: one line per app, in columns, with an arrow for each way it uses: up is out, down is in. Tap a column's heading to sort by it, again to turn
the order around; on a narrow screen the later columns are a swipe to the left. Tap a line for the app's own page, where
its switch is: nothing in the list itself changes anything."""
import os, threading
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, GObject, Gtk, Pango
from . import apps, catalog, listening, who


class Row(GObject.Object):
    def __init__(self, data):
        super().__init__()
        self.data = data


PLAIN = "application-x-executable-symbolic"       # for a program without an icon of its own


def picture(icon):
    if icon and icon.startswith("/"):
        return Gio.FileIcon.new(Gio.File.new_for_path(icon))
    return Gio.ThemedIcon.new_from_names([icon, PLAIN] if icon else [PLAIN])


def way(r):
    """the arrows in words"""
    return "Out and in" if r["out"] and r["in"] else "In" if r["in"] else "Out"


def status(r):
    return ("Allowed" if r["allowed"] else "Blocked") if r["rule"] else "Listening"


# heading, sort key, text, width (the app's name takes what is left over)
APP = ("App", lambda r: r["name"].casefold(), lambda r: r["name"], 134)
COLUMNS = (("Way", lambda r: (r["in"], not r["out"]), lambda r: "\u2191" * r["out"] + "\u2193" * r["in"], 44),
           ("First", lambda r: r["first"], lambda r: apps.when(r["first"]), 102),
           ("Status", lambda r: status(r), lambda r: status(r), 76),
           ("Came from", lambda r: r["origin"], lambda r: r["origin"], 112),
           ("Last", lambda r: r["last"], lambda r: apps.ago(r["last"]), 104),
           ("Times", lambda r: r["count"], lambda r: str(r["count"] or ""), 72),
           ("Where to", lambda r: "".join(r["hosts"][:1]).casefold(), lambda r: ", ".join(r["hosts"][:3]), 260),
           ("Program", lambda r: r["path"].casefold(), lambda r: r["path"], 240))


class AppList(Gtk.Box):
    def __init__(self, on_open):
        """on_open(row): the app someone tapped"""
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        intro = Gtk.Label(label="New apps are allowed and you get a notification. Tap an app to block it.\n"
                                "\u2191 connects out   \u2193 listens for others", xalign=0, wrap=True,
                          margin_top=12, margin_bottom=12, margin_start=12, margin_end=12, css_classes=["dim-label"])
        self.append(intro)
        self.store = Gio.ListStore(item_type=Row)
        self.view = Gtk.ColumnView(show_row_separators=True, single_click_activate=True, css_classes=["data-table"])
        self.view.set_model(Gtk.NoSelection(model=Gtk.SortListModel(model=self.store, sorter=self.view.get_sorter())))
        for spec in (APP,) + COLUMNS:
            self._column(*spec)
        self.view.sort_by_column(self.view.get_columns().get_item(2), Gtk.SortType.DESCENDING)   # newest app first
        self.view.connect("activate", lambda v, i: on_open(v.get_model().get_item(i).data))
        self.append(Gtk.ScrolledWindow(child=self.view, vexpand=True))
        self.packages, self.asked, self.stamp, self.icons = {}, set(), None, {}
        self.groups = who.load_groups()

    def _column(self, title, key, text, width):
        factory = Gtk.SignalListItemFactory()
        if title == "App":
            factory.connect("setup", self._setup_app)
            factory.connect("bind", self._bind_app)
        else:
            two = title in ("Last", "First")          # a long date goes on a second line, a long address is cut
            factory.connect("setup", lambda _f, item: item.set_child(
                Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, height_request=40, wrap=two, lines=2 if two else 1,
                          wrap_mode=Pango.WrapMode.WORD_CHAR)))
            factory.connect("bind", lambda _f, item: self._bind_text(item, title, text))

        def compare(a, b, _data):
            x, y = key(a.data), key(b.data)
            return (x > y) - (x < y)
        self.view.append_column(Gtk.ColumnViewColumn(title=title, factory=factory, sorter=Gtk.CustomSorter.new(compare, None),
                                                     resizable=True, fixed_width=-1 if title == "App" else width,
                                                     expand=title == "App"))

    @staticmethod
    def _setup_app(_factory, item):
        box = Gtk.Box(spacing=8, width_request=APP[3] - 12)
        box.append(Gtk.Image(pixel_size=28, accessible_role=Gtk.AccessibleRole.PRESENTATION))   # the name says it already
        box.append(Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, height_request=40, wrap=True, lines=2, hexpand=True,
                             wrap_mode=Pango.WrapMode.WORD_CHAR))
        item.set_child(box)

    @staticmethod
    def _bind_app(_factory, item):
        row, image = item.get_item().data, item.get_child().get_first_child()
        image.set_from_gicon(picture(row["icon"]))
        image.get_next_sibling().set_label(row["name"])

    @staticmethod
    def _bind_text(item, title, text):
        row, label = item.get_item().data, item.get_child()
        label.set_label(text(row))
        if title == "Way":
            label.update_property([Gtk.AccessibleProperty.LABEL], [way(row)])
        (label.add_css_class if title == "Status" and status(row) == "Blocked" else label.remove_css_class)("error")

    def row(self, gid):
        """What the list knows about one app now, or None"""
        return next((r.data for r in self.store if r.data["gid"] == gid), None)

    def refresh(self):
        """Reads the catalog again when it changed; only the lines that differ are touched, so the place in the list stays."""
        stamp = [os.stat(f).st_mtime_ns if os.path.exists(f) else 0 for f in (catalog.LOG, catalog.DECISIONS, catalog.SEEN)]
        listeners = listening.listening()
        stamp.append(listeners)
        stamp.append(GLib.DateTime.new_now_local().format("%F %H:%M"))      # "23 min ago" moves on
        if stamp == self.stamp:
            return
        new_minute = self.stamp is None or stamp[-1] != self.stamp[-1]
        self.stamp = stamp
        rows = apps.rows(catalog.load(limit=1000000), catalog.seen(), catalog.decisions(), listeners, self.groups)
        paths = {r["path"] for r in rows.values()} - self.asked
        if paths:
            self.asked |= paths
            threading.Thread(target=self._ask, args=(paths,), daemon=True).start()
        for gid, r in rows.items():
            pkg = self.packages.get(r["path"])
            r["name"] = apps.name_of(gid, r["title"], r["path"], pkg and pkg[2])
            r["icon"] = apps.icon_of(gid, r["name"], self.icons)
            r["origin"] = "…" if r["path"] in self.asked - set(self.packages) else apps.origin_of(gid, r["path"], pkg)
        for i in reversed(range(self.store.get_n_items())):
            old = self.store.get_item(i).data
            new = rows.pop(old["gid"], None)
            if new is None:
                self.store.remove(i)
            elif new != old or new_minute:
                self.store.splice(i, 1, [Row(new)])
        for r in rows.values():
            self.store.append(Row(r))

    def _ask(self, paths):
        found, icons = apps.packages(paths), apps.icons()

        def done():
            self.icons = icons
            self.packages.update({p: found.get(p) for p in paths})
            self.stamp = None
            self.refresh()
            return False
        GLib.idle_add(done)
