"""python3 -m unittest discover tests"""
import os, sys, tempfile, time, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from porchlightlib import apps, who


def entry(gid, when, host="a.example", direction="out", path="/usr/bin/x"):
    return {"group": gid, "title": gid + " wants to connect", "path": path, "host": host, "port": 443, "time": when,
            "direction": direction}


class Rows(unittest.TestCase):
    def test_dates_counts_hosts(self):
        r = apps.rows([entry("app:A", "2026-12-01 10:00:00"), entry("app:A", "2026-12-02 10:00:00", "b.example"),
                       entry("app:A", "2026-12-03 10:00:00", direction="in"), entry("app:B", "2026-12-01 09:00:00")],
                      {"app:A": {"last": "2026-12-09 08:00:00", "count": 40}}, {"app:B": {"action": "deny"}})
        self.assertEqual((r["app:A"]["first"], r["app:A"]["last"], r["app:A"]["count"]),
                         ("2026-12-01 10:00:00", "2026-12-09 08:00:00", 40))
        self.assertEqual(r["app:A"]["hosts"], ["b.example:443", "a.example:443"])
        self.assertTrue(r["app:A"]["allowed"])
        self.assertFalse(r["app:B"]["allowed"])

    def test_names(self):
        self.assertEqual(apps.name_of("app:Firefox ESR", "", "/usr/lib/firefox-esr/firefox-esr"), "Firefox ESR")
        self.assertEqual(apps.name_of("carrier", "Your carrier (AT&T) wants to connect", "/x"), "Your carrier (AT&T)")
        self.assertEqual(apps.name_of("unknown:tailscaled", "", "/usr/sbin/tailscaled"), "Tailscale")
        self.assertEqual(apps.name_of("unknown:python3.13", "", "/usr/bin/python3.13"), "Script (Python)")
        self.assertEqual(apps.name_of("unknown:helper", "", "/usr/libexec/helper", "Maps"), "Maps")
        self.assertEqual(apps.name_of("unknown:frob", "", "/usr/bin/frob"), "frob")

    def test_origin(self):
        o = apps.origin_of
        self.assertEqual(o("system", "/usr/bin/apt"), "Phone")
        self.assertEqual(o("app:X", "/opt/x/x"), "Installed later")
        self.assertEqual(o("app:X", "/usr/bin/x", ("optional", False, None, False)), "Installed later")
        self.assertEqual(o("app:X", "/usr/bin/x", ("optional", False, None, True)), "Phone")
        self.assertEqual(o("app:X", "/usr/bin/x", ("optional", True, None, None)), "Phone")
        self.assertEqual(o("app:X", "/usr/bin/x", ("optional", True, None, False)), "Installed later")
        self.assertEqual(o("app:X", "/usr/bin/x", ("standard", False, None, None)), "Phone")
        self.assertEqual(o("unknown:python3.13", "/usr/bin/python3.13", ("optional", True, None, False)), "Unknown")
        self.assertEqual(o("unknown:x", "/tmp/x"), "Unknown")

    def test_installs(self):
        log = ("2026-11-18 21:25:31 install clocks:arm64 <none> 48\n2026-12-01 10:00:00 upgrade clocks:arm64 48 49\n"
               "2026-11-18 21:26:00 install game:all <none> 1\n2026-12-05 09:00:00 install game:all <none> 1\n")
        self.assertEqual(apps.installs(log), {"clocks": "2026-11-18 21:25:31", "game": "2026-11-18 21:26:00"})
        until = apps.built_until(time.mktime((2026, 11, 19, 8, 0, 0, 0, 0, -1)))
        self.assertEqual(until, "2026-11-19 22:00:00")
        self.assertEqual(apps.built_until(0), "")

    def test_ways(self):
        log = [entry("app:A", "2026-12-01 10:00:00", path="/usr/bin/a"), entry("system", "2026-12-01 10:00:00", path="/usr/bin/apt")]
        found = [("tcp", "::", 8080, "/usr/bin/a"), ("tcp", "0.0.0.0", 8080, "/usr/bin/a"), ("udp", "::", 5353, "/usr/sbin/avahi-daemon"),
                 ("tcp", "::", 22, ""), ("tcp", "::", 9, "/usr/bin/new")]
        r = apps.rows(log, {}, {}, found, {"system": {"processes": ["apt", "avahi-daemon"]}})
        self.assertEqual((r["app:A"]["out"], r["app:A"]["in"], r["app:A"]["ports"]), (True, True, ["8080 (tcp)"]))
        self.assertEqual(r["system"]["ports"], ["5353 (udp)"])
        self.assertEqual((r["listen:22"]["out"], r["listen:22"]["rule"], r["listen:22"]["title"][:7]), (False, False, "Port 22"))
        self.assertEqual(apps.name_of("listen:/usr/bin/new", "", "/usr/bin/new"), "new")
        self.assertEqual(len(r), 4)

    def test_remembered(self):
        log = [entry("app:A", "1", path="/old/a"), entry("app:A", "2", path="/usr/bin/a"), entry("system", "3", path="/usr/bin/apt")]
        groups = {"system": {"processes": ["apt", "http"]}}
        self.assertEqual(who.remembered("app:A", groups, log), (None, "/usr/bin/a"))
        self.assertEqual(who.remembered("system", groups, log)[0], ("process.path", "^(.*/)?(apt|http)$"))
        self.assertEqual(who.remembered("app:B", groups, log), (None, None))

    def test_icons(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            for d, f, text in ((a, "x.desktop", "Name=X\nIcon=x-old"), (b, "x.desktop", "Name=X\nIcon=x-new\n[Desktop Action n]\nIcon=other"),
                               (a, "none.desktop", "Name=None"), (b, "w.desktop", "Name=X\nExec=waydroid app launch x\nIcon=android")):
                with open(os.path.join(d, f), "w") as out:
                    out.write("[Desktop Entry]\n" + text + "\n")
            known = apps.icons((a, b))
        self.assertEqual(known, {"X": "x-new"})
        self.assertEqual(apps.icon_of("app:X", "X", known), "x-new")
        self.assertEqual(apps.icon_of("system", "The system", known), "computer")
        self.assertIsNone(apps.icon_of("unknown:y", "y", known))
        self.assertIsNone(apps.icon_of("app:Z", "Z", {"Z": "/not/there.png"}))

    def test_auto(self):
        self.assertEqual(apps.auto_installed("Package: a\nAuto-Installed: 1\n\nPackage: b\nAuto-Installed: 0\n"), {"a"})

    def test_when(self):
        now = time.strptime("2026-01-01 00:10:00", "%Y-%m-%d %H:%M:%S")
        self.assertEqual(apps.when("2026-01-01 00:05:00", now, False), "Today 00:05")
        self.assertEqual(apps.when("2025-12-31 23:59:00", now), "Dec 31 2025")
        self.assertEqual(apps.when("2025-12-21 14:05:00", now), "Dec 21 2025")
        self.assertEqual(apps.when("2026-01-01 09:05:00", time.strptime("2026-03-01", "%Y-%m-%d"), False), "Jan 1 09:05")

    def test_ago(self):
        t = time.mktime(time.strptime("2026-12-21 14:05:00", "%Y-%m-%d %H:%M:%S"))
        for secs, text in ((-5, "just now"), (59, "just now"), (23 * 60, "23 min ago"), (3600, "1 hour ago"), (5 * 3600, "5 hours ago"),
                           (86400, "1 day ago"), (60 * 86400, "2 months ago"), (400 * 86400, "1 year ago")):
            self.assertEqual(apps.ago("2026-12-21 14:05:00", t + secs), text)


if __name__ == "__main__":
    unittest.main()
