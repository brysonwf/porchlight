"""One screen or two: on a phone's screen one page at a time, on a monitor the apps on the left and the chosen app's page on the right,
with a close button. With sample data. Needs xvfb-run, GTK 4 and libadwaita. Pictures go to $PICTURES, if set."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace as Some

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
from test_list import sample

USE = """
import os, subprocess, sys
sys.path.insert(0, sys.argv[1])
from porchlightlib import catalog, layout, phoneshape
kind = sys.argv[2]
if kind == "phone":                                       # as if it were the phone's own screen
    phoneshape.own_screen = layout.own_screen = lambda monitor: True
if kind == "fine":                                        # Xvfb does not say how many millimeters: 27 inches
    layout.text_scale = lambda monitor: 1.5
from porchlightlib.window import Window
from gi.repository import Adw, GLib, Gtk
wrong = []

def check(ok, what):
    ok or wrong.append(str(what))

def wait(ms=700):
    loop = GLib.MainLoop()
    GLib.timeout_add(ms, loop.quit)
    loop.run()

def under(widget, kind):
    found, child = [widget] if isinstance(widget, kind) and widget.get_mapped() else [], widget.get_first_child()
    while child:
        found, child = found + under(child, kind), child.get_next_sibling()
    return found

def closers(win):
    return [c for c in under(win, Gtk.WindowControls) if not c.get_empty()]

def picture(name):
    if os.environ.get("PICTURES"):
        subprocess.run(["import", "-window", "root", "%s/%s-%s.png" % (os.environ["PICTURES"], sys.argv[2], name)])

def choose(win, n):
    # as a click does it: marked where the list marks, else activated
    if win.list.beside:
        win.list.marks.set_selected(n)
    else:
        under(win.list, Gtk.ListView)[0].emit("activate", n)
    return win.list.sorted.get_item(n).data

def marked(win):
    item = win.list.marks.get_selected_item() if win.list.beside else None
    return item and item.data["gid"]

def use(app):
    Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
    win = Window(app)
    if kind == "squeezed":                                # as KWin does when the phone's own screen was used last
        win.set_default_size(508, 714)
    win.present()
    wait(3000)
    split, two = win.split, kind != "phone"
    scale = win.layout.scale
    size = (int(1016 * scale), int(714 * scale)) if two else (508, 714)
    check((win.get_surface().get_width(), win.get_surface().get_height()) == size and win.get_resizable(), (win.get_width(), win.get_height()))
    check(len(closers(win)) == two, "close buttons: %d" % len(closers(win)))
    check(split.get_collapsed() is not two and not split.get_show_content(), "one page or two")
    check(scale == (1.5 if kind == "fine" else 1), "text %s" % scale)
    first = win.list.first()
    check("\u2026" not in [f.get_label() for f in split.get_content().facts], "its page is up to date")
    check(split.get_content().gid == first["gid"] and marked(win) == (first["gid"] if two else None), "the first app is chosen")
    if two:
        check(split.get_content().switch.get_sensitive(), "its switch works")
    picture("open")
    row = choose(win, 2)
    wait()
    page = split.get_content()
    check(page.gid == row["gid"] and split.get_show_content() and page.switch.get_sensitive(), "another app's page")
    check(marked(win) == (row["gid"] if two else None), "marked")
    page.switch.activate()
    wait()
    check(catalog.decisions()[row["gid"]]["action"] == "deny", "its switch blocks")
    win.refresh()
    check(split.get_content() is page and marked(win) == (row["gid"] if two else None), "a refresh changes nothing")
    if two:
        win.list.orders.set_selected(2)
        wait(200)
        check(marked(win) == row["gid"] and split.get_content() is page, "another order, the same app")
        win.set_default_size(508, 714)                    # made narrow by hand
        wait()
        check(split.get_collapsed() and split.get_content() is page and split.get_show_content(), "narrow: one page")
    picture("page")
    split.set_show_content(False)                         # back
    wait()
    row = choose(win, 0)
    choose(win, 1)                                        # a double tap that hits another one
    wait()
    check(split.get_content().gid == row["gid"] and split.get_content().switch.get_sensitive(), "its page, once")
    print("all good" if not wrong else wrong, flush=True)
    os._exit(0)

app = Adw.Application(application_id="org.altbryson.PorchlightTest")
app.connect("activate", lambda a: GLib.idle_add(use, a) and None)
app.hold()
app.run([])
"""


class LayoutTest(unittest.TestCase):
    def test_which_monitor_gets_what(self):
        from porchlightlib import layout

        def monitor(name, width, height, mm):
            return Some(get_connector=lambda: name, get_geometry=lambda: Some(width=width, height=height), get_width_mm=lambda: mm)
        for m, wide, scale in ((monitor("DSI-1", 508, 714, 85), False, 1), (monitor("DP-1", 3840, 2160, 600), True, 1.5),     # 27 inches
                               (monitor("DP-1", 3840, 2160, 940), True, 1), (monitor("DP-1", 1920, 1080, 530), True, 1),      # 42 and 24
                               (monitor("DP-1", 3840, 2160, 0), True, 1), (monitor("DP-1", 800, 600, 0), False, 1)):
            self.assertEqual((layout.wide(m), layout.text_scale(m)), (wide, scale), m.get_geometry())


@unittest.skipUnless(shutil.which("xvfb-run"), "needs xvfb-run")
class WindowTest(unittest.TestCase):
    def test_using_it(self):
        for name, screen in (("monitor", "1280x1024x24"), ("fine", "3840x2160x24"), ("phone", "508x714x24"),
                             ("squeezed", "1280x1024x24")):
            with self.subTest(name):
                home = tempfile.mkdtemp()
                sample(home)
                env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_DATA_HOME")}
                env |= {"HOME": home, "XDG_RUNTIME_DIR": tempfile.mkdtemp(), "ADW_DISABLE_PORTAL": "1", "GDK_DEBUG": "no-portals"}
                done = subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 " + screen, "dbus-run-session", "--", sys.executable, "-B", "-c", USE,
                                       os.path.join(HERE, ".."), name], env=env, capture_output=True, text=True, timeout=60)
                self.assertIn("all good", done.stdout, done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
