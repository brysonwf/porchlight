"""The list fits: nothing cut off or pushed aside on a phone's width, columns in a very wide window, the app's own icon, the menu for the
order, and a tap opens the app's page. With sample data. Needs xvfb-run, GTK 4 and libadwaita. Pictures go to $PICTURES, if set."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
USE = """
import os, subprocess, sys
root, width, scheme, name = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
sys.path.insert(0, root)
from porchlightlib import applist
from porchlightlib.window import Window
from gi.repository import Adw, GLib, Graphene, Gtk
two = width >= 800                                        # the app's page beside the list, half the window each
pane = width // 2 if two else width
wide, wrong = pane >= applist.WIDE, []

def check(ok, what):
    ok or wrong.append(what)

def under(widget, kind):
    found, child = [widget] if isinstance(widget, kind) and widget.get_mapped() else [], widget.get_first_child()
    while child:
        found, child = found + under(child, kind), child.get_next_sibling()
    return found

def names(win):
    return [win.list.view.get_model().get_item(i).data["name"] for i in range(win.list.view.get_model().get_n_items())]

def look(win):
    li = win.list
    check(win.get_width() == width, "%d wide" % win.get_width())
    check(li.shapes.get_visible_child_name() == ("columns" if wide else "rows"), "shape")
    check(win.split.get_collapsed() is not two, "one page or two")
    check(abs(li.get_width() - pane) <= 1, "list %d wide" % li.get_width())
    for scroller in under(li, Gtk.ScrolledWindow):
        across = scroller.get_hadjustment()
        check(scroller.get_vadjustment().get_value() == 0, "not at the top")
        check(across.get_upper() <= across.get_page_size() + 1, "sideways: %s of %s" % (across.get_upper(), across.get_page_size()))
    if not wide:
        lines = under(li.shapes, Gtk.ListView)[0]
        for label in under(lines, Gtk.Label):
            ok, box = label.compute_bounds(win)
            check(not label.get_layout().is_ellipsized() and box.get_x() + box.get_width() <= pane, "cut: " + label.get_label())
        row = lines.get_first_child()
        check(row.get_height() >= 60, "row only %d high" % row.get_height())
    check(names(win)[0] == "ping", "newest first: %s" % names(win))
    icon = applist.picture("sample-app")
    check(icon.get_names()[0] == "sample-app", "icon %s" % icon.get_names())
    check(applist.picture("not-there").get_names()[0] == applist.PLAIN, "plain icon")
    if os.environ.get("PICTURES"):
        subprocess.run(["import", "-window", "root", "%s/%s.png" % (os.environ["PICTURES"], name)])
    li.orders.set_selected(3)
    check(names(win)[0] == "Blocked App", "blocked first: %s" % names(win))
    li.orders.set_selected(2)
    check(names(win) == sorted(names(win), key=str.casefold), "by name")
    view = li.view if wide else under(li.shapes, Gtk.ListView)[0]
    view.emit("activate", 0)
    GLib.timeout_add(600, done, win)

def done(win):
    check(win.split.get_content().get_title() == names(win)[0] and win.split.get_show_content(), "its page")
    print("all good" if not wrong else wrong, flush=True)
    os._exit(0)

def start(app):
    Adw.StyleManager.get_default().set_color_scheme(getattr(Adw.ColorScheme, scheme))
    win = Window(app)
    win.set_default_size(width + 10, 719)                 # X11 without a compositor: a frame of 5 around it
    win.present()
    GLib.timeout_add(3500, look, win)
app = Adw.Application(application_id="org.altbryson.PorchlightTest")
app.connect("activate", start)
app.run([])
"""
WORD = "a-program-with-a-very-long-name-and-no-spaces-in-it-at-all-really"
LONG = "Events and Tasks Reminders of the Extraordinarily Long Winded Calendar Company, Incorporated"


def sample(home):
    def put(path, text):
        os.makedirs(os.path.dirname(os.path.join(home, path)), exist_ok=True)
        with open(os.path.join(home, path), "w", encoding="utf-8") as f:
            f.write(text)
    apps = [("app:Sample", "/opt/sample/sample"), ("app:" + LONG, "/usr/libexec/reminders"), ("app:Blocked App", "/opt/b/b"),
            ("unknown:" + WORD, "/usr/lib/x/" + WORD),
            ("system", "/usr/bin/apt"), ("unknown:lpstat", "/usr/bin/lpstat"), ("unknown:frob", "/usr/bin/frob"), ("unknown:ping", "/usr/bin/ping")]
    stamps = [time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - 86400 * 2 * (len(apps) - i) + 3600)) for i in range(len(apps))]
    log = [{"group": g, "title": "The system wants to connect" if g == "system" else g, "path": p, "host": "updates.%d.example.com" % i,
            "port": 443, "time": stamps[i], "direction": "out"} for i, (g, p) in enumerate(apps)]
    log.append(dict(log[1], direction="in"))
    put(".local/share/porchlight/connections.jsonl", "".join(json.dumps(e) + "\n" for e in log))
    put(".local/share/porchlight/decisions.json", json.dumps({"app:Blocked App": {"action": "deny"}}))
    put(".local/share/applications/sample.desktop", "[Desktop Entry]\nName=Sample\nIcon=sample-app\nExec=sample\n")
    put(".local/share/icons/hicolor/scalable/apps/sample-app.svg",
        '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48"><rect width="48" height="48" rx="12" fill="#e66100"/></svg>')


@unittest.skipUnless(shutil.which("xvfb-run"), "needs xvfb-run")
class ListTest(unittest.TestCase):
    def test_it_fits(self):
        for width, scheme in ((507, "FORCE_DARK"), (507, "FORCE_LIGHT"), (538, "FORCE_DARK"), (538, "FORCE_LIGHT"), (1016, "FORCE_DARK"),
                              (1016, "FORCE_LIGHT"), (2400, "FORCE_LIGHT"), (2400, "FORCE_DARK")):
            with self.subTest(width=width, scheme=scheme):
                home = tempfile.mkdtemp()
                sample(home)
                env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_DATA_HOME")}
                env |= {"HOME": home, "XDG_RUNTIME_DIR": tempfile.mkdtemp(), "ADW_DISABLE_PORTAL": "1", "GDK_DEBUG": "no-portals"}
                done = subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 %dx719x24" % (width + 10), "dbus-run-session", "--", sys.executable, "-B", "-c", USE,
                                       os.path.join(HERE, ".."), str(width), scheme, "%d-%s" % (width, scheme)],
                                      env=env, capture_output=True, text=True, timeout=60)
                self.assertIn("all good", done.stdout, done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
