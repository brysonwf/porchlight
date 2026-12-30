"""Times follow the setting of KDE's own clock."""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from porchlightlib import apps, clock  # noqa: E402


class ClockTest(unittest.TestCase):
    def setting(self, own, system=None):
        first, second = tempfile.mkdtemp(), tempfile.mkdtemp()
        for folder, words in ((first, own), (second, system)):
            if words is not None:
                with open(folder + "/kdeglobals", "w", encoding="utf-8") as f:
                    f.write(words)
        return mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": first, "XDG_CONFIG_DIRS": second})

    def test_the_setting(self):
        half, whole = "[Locale]\nTimeFormat=h:mm:ss ap\n", "[A]\nx=1\n\n[Locale]\nTimeFormat=HH:mm:ss\n[B]\ny=2\n"
        for own, system, twelve in ((half, None, True), (whole, None, False), (None, None, False), (None, half, True), (whole, half, False),
                                    ("[Other]\nTimeFormat=h:mm:ss ap\n", None, False), ("[Locale]\n[B]\nTimeFormat=h ap\n", None, False)):
            with self.subTest(own=own, system=system), self.setting(own, system):
                self.assertEqual(clock.twelve(), twelve)
                day = time.strptime("2026-01-02", "%Y-%m-%d")
                self.assertEqual(apps.when("2026-01-01 14:05:00", day), "Jan 1 2:05 PM" if twelve else "Jan 1 14:05")

    def test_midnight_and_noon(self):
        for hour, words in ((0, "12:05 AM"), (9, "9:05 AM"), (12, "12:05 PM"), (23, "11:05 PM")):
            self.assertEqual(clock.text(time.struct_time((2026, 1, 1, hour, 5, 0, 0, 1, -1)), True), words)


if __name__ == "__main__":
    unittest.main()
