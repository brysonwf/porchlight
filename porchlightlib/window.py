"""The Porchlight window: one list of apps, what they connect to and what they listen on; a tap opens the app's page with its
switch, on a monitor beside the list (layout.py). Reads the catalog the service writes; the switch writes the decision, the service pushes the rule."""
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib
from . import applist, apppage, catalog, layout, phoneshape, splash, touch


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Porchlight")
        phoneshape.shape(self)
        touch.prepare()
        self.list = applist.AppList(self.open_app, self.refresh)
        view = Adw.ToolbarView(content=self.list)
        view.add_top_bar(phoneshape.header(title_widget=splash.title("Porchlight", "org.altbryson.Porchlight")))
        nobody = Adw.ToolbarView(content=Adw.StatusPage(title="No app has connected yet"))      # until the first one
        nobody.add_top_bar(phoneshape.header())
        self.split = Adw.NavigationSplitView(sidebar=Adw.NavigationPage(child=view, title="Porchlight"),
                                             content=Adw.NavigationPage(child=nobody, title="App"))
        self.layout = layout.Layout(self, self.split, self.arrange)
        self.layout.as_new()
        self.set_content(splash.wrap(self.split, "Porchlight"))
        self.refresh()
        GLib.timeout_add_seconds(5, self.refresh)
        GLib.timeout_add_seconds(1, self.looked)

    def open_app(self, row):
        page, alone = self.split.get_content(), self.split.get_collapsed()
        if alone and self.split.get_show_content():                             # not twice for a double tap
            return
        if alone or not isinstance(page, apppage.AppPage) or page.gid != row["gid"]:
            self.show_app(row)
        self.split.set_show_content(True)

    def show_app(self, row):
        self.split.set_content(apppage.AppPage(row))
        self.list.mark(row["gid"])

    def arrange(self):
        """One page or two, and the size of the text"""
        self.list.beside_it(not self.split.get_collapsed(), self.layout.scale if hasattr(self, "layout") else 1)

    def looked(self):
        """In front of you: nothing waits for a look any more, and the tray icon turns gray."""
        if self.is_active():
            catalog.answered()
        return True

    def refresh(self):
        self.list.refresh()
        page = self.split.get_content()
        if isinstance(page, apppage.AppPage):
            row = self.list.row(page.gid)
            if row:
                page.update(row)
        elif self.list.first():                           # the page beside the list is never empty
            self.show_app(self.list.first())
        return True
