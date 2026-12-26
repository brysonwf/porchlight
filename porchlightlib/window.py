"""The Porchlight window: one list of apps, what they connect to and what they listen on; a tap opens the app's page with its
switch. Reads the catalog the service writes; the switch writes the decision, the service pushes the rule."""
import os
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk
from . import applist, apppage, splash


# On an X11 desktop (MATE) the desktop draws the title bar and its buttons; on a phone the app has its own.
DESKTOP = bool(os.environ.get("DISPLAY")) and not os.environ.get("WAYLAND_DISPLAY")


class Window(Gtk.ApplicationWindow if DESKTOP else Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Porchlight", default_width=360, default_height=720)
        header = Adw.HeaderBar()
        header.set_show_start_title_buttons(not DESKTOP)
        header.set_show_end_title_buttons(not DESKTOP)
        self.list = applist.AppList(self.open_app)
        view = Adw.ToolbarView(content=self.list)
        view.add_top_bar(header)
        self.nav = Adw.NavigationView()
        self.nav.add(Adw.NavigationPage(child=view, title="Porchlight", tag="list"))
        (self.set_child if DESKTOP else self.set_content)(splash.wrap(self.nav, "Porchlight"))
        self.refresh()
        GLib.timeout_add_seconds(5, self.refresh)

    def open_app(self, row):
        if self.nav.get_visible_page().get_tag() == "list":                     # not twice for a double tap
            self.nav.push(apppage.AppPage(row, not DESKTOP))

    def refresh(self):
        self.list.refresh()
        page = self.nav.get_visible_page()
        row = isinstance(page, apppage.AppPage) and self.list.row(page.gid)
        if row:
            page.update(row)
        return True
