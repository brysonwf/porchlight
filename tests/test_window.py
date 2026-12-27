"""The window opens at the size of one screen of a Surface Duo, with a close button on a monitor. Needs xvfb-run, GTK 4 and libadwaita."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
USE = """
import os, sys
sys.path.insert(0, sys.argv[1])
from porchlightlib import phoneshape
from porchlightlib.window import Window
from gi.repository import Adw, GLib, Gtk

class Panel:
    get_connector = staticmethod(lambda: "DSI-1")

def controls(widget):
    # the window buttons to be seen in it
    found = [widget] if isinstance(widget, Gtk.WindowControls) and widget.get_mapped() and not widget.get_empty() else []
    child = widget.get_first_child()
    while child:
        found, child = found + controls(child), child.get_next_sibling()
    return found

def look(win):
    if not controls(win) or not phoneshape.own_screen(Panel):
        print("no close button on a monitor", flush=True)
        os._exit(1)
    size = win.get_surface().get_width(), win.get_surface().get_height()
    good = size == (538, 709) == (phoneshape.WIDE, phoneshape.TALL) and win.get_resizable()
    print("all good" if good else "size: %s x %s" % size, flush=True)
    os._exit(0)

def start(app):
    win = Window(app)
    win.present()
    GLib.timeout_add(1500, look, win)
app = Adw.Application(application_id="org.altbryson.PorchlightTest")
app.connect("activate", start)
app.run([])
"""


@unittest.skipUnless(shutil.which("xvfb-run"), "needs xvfb-run")
class WindowTest(unittest.TestCase):
    def test_opens_at_the_size_of_the_phone(self):
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
        env |= {"HOME": tempfile.mkdtemp(), "XDG_RUNTIME_DIR": tempfile.mkdtemp(), "ADW_DISABLE_PORTAL": "1", "GDK_DEBUG": "no-portals"}
        done = subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 1280x1024x24", "dbus-run-session", "--", sys.executable, "-B", "-c", USE,
                               os.path.join(HERE, "..")], env=env, capture_output=True, text=True, timeout=60)
        self.assertIn("all good", done.stdout, done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
