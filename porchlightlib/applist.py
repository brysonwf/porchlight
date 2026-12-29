"""The list of apps, with an arrow for each way an app uses: up is out, down is in. On a phone's width every app has two lines
(rowlist.py) and a menu for the order. In a window wide enough for all of them it has columns: tap a heading to sort by it, again
to turn the order around. With the app's page
beside the list (layout.py) the list marks whose it is. Tap an app for its own page, where its switch is: nothing in the list itself
changes anything."""
import os, threading
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, GObject, Gtk, Pango
from . import apps, catalog, listening, rowlist, touch, who


class Row(GObject.Object):
    """One app. It stays the same object when something about it changes: a list whose lines are replaced jumps back to its top."""
    __gsignals__ = {"changed": (GObject.SignalFlags.RUN_FIRST, None, ())}

    def __init__(self, data):
        super().__init__()
        self.data = data

    def update(self, data):
        self.data = data
        self.emit("changed")


PLAIN = "application-x-executable-symbolic"       # for a program without an icon of its own


def picture(icon):
    """Not a ThemedIcon with PLAIN as its second name: GTK would take PLAIN from the theme in use before the app's own icon from the
    basic theme (hicolor), where nearly all apps put theirs."""
    if icon and icon.startswith("/"):
        return Gio.FileIcon.new(Gio.File.new_for_path(icon))
    theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
    return Gio.ThemedIcon.new(next((i for i in (icon, f"{icon}-symbolic") if icon and theme.has_icon(i)), PLAIN))


def way(r):
    """the arrows in words"""
    return "Out and in" if r["out"] and r["in"] else "In" if r["in"] else "Out"


def status(r):
    return ("Allowed" if r["allowed"] else "Blocked") if r["rule"] else "Listening"


# heading, sort key, text, width (the app's name takes what is left over)
APP = ("App", lambda r: r["name"].casefold(), lambda r: r["name"], 134)
COLUMNS = (("Way", lambda r: (r["in"], not r["out"]), lambda r: "\u2191" * r["out"] + "\u2193" * r["in"], 44),
           ("First", lambda r: r["first"], lambda r: apps.when(r["first"]), 102),
           ("Status", lambda r: ("Blocked", "Allowed", "Listening").index(status(r)), lambda r: status(r), 76),
           ("Came from", lambda r: r["origin"], lambda r: r["origin"], 112),
           ("Last", lambda r: r["last"], lambda r: apps.ago(r["last"]), 104),
           ("Times", lambda r: r["count"], lambda r: str(r["count"] or ""), 72),
           ("Where to", lambda r: "".join(r["hosts"][:1]).casefold(), lambda r: ", ".join(r["hosts"][:3]), 260),
           ("Program", lambda r: r["path"].casefold(), lambda r: r["path"], 240))
WIDE = APP[3] + sum(c[3] for c in COLUMNS)        # from here on all columns fit
# the menu on a phone: what it says, the column, which way
ORDERS = (("Newest first", "First", Gtk.SortType.DESCENDING), ("Last used", "Last", Gtk.SortType.DESCENDING),
          ("Name", "App", Gtk.SortType.ASCENDING), ("Blocked first", "Status", Gtk.SortType.ASCENDING))


class AppList(Gtk.Box):
    def __init__(self, on_open, on_change):
        """on_open(row): the app someone tapped. on_change(): more is known about the apps."""
        self.on_change = on_change
        self.on_open, self.beside, self.chosen, self.marking = on_open, False, None, False
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        intro = Gtk.Label(label="New apps are allowed and you get a notification. Tap an app to block it.\n"
                                "\u2191 connects out   \u2193 listens for others", xalign=0, wrap=True,
                          margin_top=12, margin_bottom=12, margin_start=12, margin_end=12, css_classes=["dim-label"])
        self.append(intro)
        self.touched = touch.Touched(self)
        self.orders = Gtk.DropDown.new_from_strings([o[0] for o in ORDERS])
        self.orders.add_css_class("order")
        self.orders.update_property([Gtk.AccessibleProperty.LABEL], ["Order of the list"])
        self.orders.connect("notify::selected", self._order)
        bar = Gtk.Box(margin_start=12, margin_end=12, margin_bottom=8)
        bar.append(self.orders)
        self.store = Gio.ListStore(item_type=Row)
        self.view = Gtk.ColumnView(show_row_separators=True, css_classes=["data-table"])
        self.sorted = Gtk.SortListModel(model=self.store, sorter=self.view.get_sorter())        # one order for both
        self.columns = []
        for spec in (APP,) + COLUMNS:
            self._column(*spec)
        self._order()
        self.views = [rowlist.rows(picture, status), self.view]
        for v in self.views:
            v.connect("activate", lambda _v, i: on_open(self.sorted.get_item(i).data))
        self.beside_it(False)
        narrow = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        narrow.append(bar)
        self.scrollers = [Gtk.ScrolledWindow(child=self.views[0], hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True),
                          Gtk.ScrolledWindow(child=self.view)]
        narrow.append(self.scrollers[0])
        self.shapes = Gtk.Stack(hhomogeneous=False)
        self.shapes.add_named(narrow, "rows")
        self.shapes.add_named(self.scrollers[1], "columns")
        fits = Adw.Breakpoint.new(Adw.BreakpointCondition.parse(f"min-width: {WIDE}sp"))
        fits.add_setter(self.shapes, "visible-child-name", "columns")
        fits.connect("unapply", self._order)              # back to the order its menu shows
        room = Adw.BreakpointBin(child=self.shapes, width_request=280, height_request=200, vexpand=True)
        room.add_breakpoint(fits)
        self.append(room)
        self.packages, self.asked, self.stamp, self.icons = {}, set(), None, {}
        self.groups = who.load_groups()

    def beside_it(self, beside, scale=1):
        """beside: the app's page stands next to the list, so the list marks whose it is, and choosing is enough to see it. Not both
        at once: with single_click_activate GTK marks whatever the mouse is over. scale: of the text, for the columns."""
        for column, width in self.columns:
            column.set_fixed_width(int(width * scale))
        if self.views[0].get_model() and beside == self.beside:
            return
        self.beside = beside
        self.marks = Gtk.SingleSelection(autoselect=False, can_unselect=True, model=self.sorted) if beside else Gtk.NoSelection(model=self.sorted)
        if beside:
            self.marks.connect("notify::selected-item", self._selected)
        for v in self.views:
            v.set_single_click_activate(not beside)
            v.set_model(self.marks)
        self.mark(self.chosen)

    def mark(self, gid):
        """gid: whose page is open"""
        self.chosen = gid
        if self.beside:
            self.marking = True
            at = next((i for i in range(self.sorted.get_n_items()) if self.sorted.get_item(i).data["gid"] == gid), Gtk.INVALID_LIST_POSITION)
            self.marks.set_selected(at)
            self.marking = False

    def _selected(self, marks, _what):
        if not self.marking and marks.get_selected_item():
            self.on_open(marks.get_selected_item().data)

    def first(self):
        """The app on top of the list, or None"""
        return self.sorted.get_item(0).data if self.sorted.get_n_items() else None

    def _order(self, *_a):
        _text, title, way_round = ORDERS[self.orders.get_selected()]
        self.view.sort_by_column(next(c for c in self.view.get_columns() if c.get_title() == title), way_round)

    def _column(self, title, key, text, width):
        factory = Gtk.SignalListItemFactory()
        if title == "App":
            factory.connect("setup", self._setup_app)
            rowlist.follow(factory, self._bind_app)
        else:
            two = title in ("Last", "First")          # a long date goes on a second line, a long address is cut
            factory.connect("setup", lambda _f, item: item.set_child(
                Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, height_request=40, wrap=two, lines=2 if two else 1,
                          wrap_mode=Pango.WrapMode.WORD_CHAR)))
            rowlist.follow(factory, lambda _f, item: self._bind_text(item, title, text))

        def compare(a, b, _data):
            x, y = key(a.data), key(b.data)
            return (x > y) - (x < y)
        column = Gtk.ColumnViewColumn(title=title, factory=factory, sorter=Gtk.CustomSorter.new(compare, None), resizable=True,
                                      expand=title == "App")
        self.view.append_column(column)
        if title != "App":
            self.columns.append((column, width))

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
        if self.touched.later(self.refresh):               # a line redrawn under a finger loses the tap
            return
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
            r["icon"] = apps.icon_of(gid, r["name"], self.icons, r["path"])
            r["origin"] = "…" if r["path"] in self.asked - set(self.packages) else apps.origin_of(gid, r["path"], pkg)
        tops = [a for s in self.scrollers if (a := s.get_vadjustment()).get_value() < 1]
        self.marking, moved = True, False                 # a line that comes or goes is not a choice of yours
        for i in reversed(range(self.store.get_n_items())):
            old = self.store.get_item(i).data
            new = rows.pop(old["gid"], None)
            if new is None:
                self.store.remove(i)
            elif new != old or new_minute:
                moved = moved or new != old
                self.store.get_item(i).update(new)
        if moved:
            self.view.get_sorter().changed(Gtk.SorterChange.DIFFERENT)
        self.store.splice(self.store.get_n_items(), 0, [Row(r) for r in rows.values()])
        self.mark(self.chosen)
        for top in tops:                                  # GTK holds on to the line it had on top; at the top the newest belongs there
            GLib.timeout_add(50, lambda top=top: self.touched.on or top.set_value(0))

    def _ask(self, paths):
        found, icons = apps.packages(paths), apps.icons()

        def done():
            self.icons = icons
            self.packages.update({p: found.get(p) for p in paths})
            self.stamp = None
            self.on_change()
            return False
        GLib.idle_add(done)
