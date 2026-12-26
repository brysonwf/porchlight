"""The "Apps that connected" list: one line per app, in columns. Tap a column's heading to sort by it, again to turn
the order around; on a narrow screen the columns after the switch are a swipe to the left."""
import os, threading
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, GObject, Gtk, Pango
from . import apps, catalog


class Row(GObject.Object):
    def __init__(self, data):
        super().__init__()
        self.data = data


# heading, sort key, text, width (the app's name takes what is left over)
APP = ("App", lambda r: r["name"].casefold(), lambda r: r["name"], 110)
COLUMNS = (("Came from", lambda r: r["origin"], lambda r: r["origin"], 112),
           ("First", lambda r: r["first"], lambda r: apps.when(r["first"]), 104),
           ("Allow", lambda r: r["allowed"], None, 60),
           ("Last", lambda r: r["last"], lambda r: apps.ago(r["last"]), 104),
           ("Times", lambda r: r["count"], lambda r: str(r["count"]), 72),
           ("Where to", lambda r: r["hosts"][0].casefold(), lambda r: ", ".join(r["hosts"][:3]), 260),
           ("Program", lambda r: r["path"].casefold(), lambda r: r["path"], 240))


class AppList(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        intro = Gtk.Label(label="New apps are allowed and you get a notification. Switch one off to deny it.", xalign=0, wrap=True,
                          margin_top=12, margin_bottom=12, margin_start=12, margin_end=12, css_classes=["dim-label"])
        self.append(intro)
        self.store = Gio.ListStore(item_type=Row)
        self.view = Gtk.ColumnView(show_row_separators=True, css_classes=["data-table"])
        self.view.set_model(Gtk.NoSelection(model=Gtk.SortListModel(model=self.store, sorter=self.view.get_sorter())))
        for spec in (APP,) + COLUMNS:
            self._column(*spec)
        self.view.sort_by_column(self.view.get_columns().get_item(2), Gtk.SortType.DESCENDING)   # newest app first
        self.append(Gtk.ScrolledWindow(child=self.view, vexpand=True))
        self.packages, self.asked, self.stamp = {}, set(), None

    def _column(self, title, key, text, width):
        factory = Gtk.SignalListItemFactory()
        if text:
            two = title in ("App", "Last", "First")   # a long name or date goes on a second line, a long address is cut
            factory.connect("setup", lambda _f, item: item.set_child(
                Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, height_request=40, wrap=two, lines=2 if two else 1,
                          wrap_mode=Pango.WrapMode.WORD_CHAR, width_request=width - 12 if title == "App" else -1)))
            factory.connect("bind", lambda _f, item: item.get_child().set_label(text(item.get_item().data)))
        else:
            factory.connect("setup", lambda _f, item: item.set_child(
                Gtk.Switch(valign=Gtk.Align.CENTER, halign=Gtk.Align.START)))
            factory.connect("bind", self._bind_switch)
            factory.connect("unbind", lambda _f, item: item.get_child().disconnect(item.get_child().handler))

        def compare(a, b, _data):
            x, y = key(a.data), key(b.data)
            return (x > y) - (x < y)
        self.view.append_column(Gtk.ColumnViewColumn(title=title, factory=factory, sorter=Gtk.CustomSorter.new(compare, None),
                                                     resizable=True, fixed_width=-1 if title == "App" else width,
                                                     expand=title == "App"))

    def _bind_switch(self, _factory, item):
        row, sw = item.get_item().data, item.get_child()
        sw.set_active(row["allowed"])
        sw.update_property([Gtk.AccessibleProperty.LABEL], ["Allow " + row["name"]])
        sw.handler = sw.connect("state-set", lambda _s, on: (catalog.decide(row["gid"], "allow" if on else "deny"), False)[1])

    def refresh(self):
        """Reads the catalog again when it changed; only the lines that differ are touched, so the place in the list stays."""
        stamp = [os.stat(f).st_mtime_ns if os.path.exists(f) else 0 for f in (catalog.LOG, catalog.DECISIONS, catalog.SEEN)]
        stamp.append(GLib.DateTime.new_now_local().format("%F %H:%M"))      # "23 min ago" moves on
        if stamp == self.stamp:
            return
        new_minute = self.stamp is None or stamp[-1] != self.stamp[-1]
        self.stamp = stamp
        rows = apps.rows(catalog.load(limit=1000000), catalog.seen(), catalog.decisions())
        paths = {r["path"] for r in rows.values()} - self.asked
        if paths:
            self.asked |= paths
            threading.Thread(target=self._ask, args=(paths,), daemon=True).start()
        for gid, r in rows.items():
            pkg = self.packages.get(r["path"])
            r["name"] = apps.name_of(gid, r["title"], r["path"], pkg and pkg[2])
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
        found = apps.packages(paths)

        def done():
            self.packages.update({p: found.get(p) for p in paths})
            self.stamp = None
            self.refresh()
            return False
        GLib.idle_add(done)
