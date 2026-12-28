"""The Porchlight window: one list of apps, what they connect to and what they listen on; a tap opens the app's page with its
switch. Reads the catalog the service writes; the switch writes the decision, the service pushes the rule."""
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib
from . import applist, apppage, catalog, phoneshape, splash


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Porchlight")
        phoneshape.shape(self)
        self.list = applist.AppList(self.open_app)
        view = Adw.ToolbarView(content=self.list)
        view.add_top_bar(phoneshape.header(title_widget=splash.title("Porchlight", "org.altbryson.Porchlight")))
        self.nav = Adw.NavigationView()
        self.nav.add(Adw.NavigationPage(child=view, title="Porchlight", tag="list"))
        self.set_content(splash.wrap(self.nav, "Porchlight"))
        self.refresh()
        GLib.timeout_add_seconds(5, self.refresh)
        GLib.timeout_add_seconds(1, self.looked)

    def open_app(self, row):
        if self.nav.get_visible_page().get_tag() == "list":                     # not twice for a double tap
            self.nav.push(apppage.AppPage(row))

    def looked(self):
        """In front of you: nothing waits for a look any more, and the tray icon turns gray."""
        if self.is_active():
            catalog.answered()
        return True

    def refresh(self):
        self.list.refresh()
        page = self.nav.get_visible_page()
        row = isinstance(page, apppage.AppPage) and self.list.row(page.gid)
        if row:
            page.update(row)
        return True
