"""12 or 24 hours, as the clock in KDE's bar shows it: the same setting (Settings, Date & Time), and 24 hours where nothing is set."""
import os, re, time


def _files():
    first = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return [os.path.join(d, "kdeglobals") for d in [first] + (os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(":")]


def twelve():
    for path in _files():
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                part = re.search(r"^\[Locale\]\s*$(.*?)(?=^\[|\Z)", f.read(), re.M | re.S)
        except OSError:
            continue
        found = part and re.search(r"^TimeFormat(?:\[\$\w+\])?[ \t]*=[ \t]*(.*)$", part[1], re.M)
        if found:
            return "ap" in found[1].lower()
    return False


def text(t, half=None):
    """struct_time -> "14:05" or "2:05 PM"."""
    if twelve() if half is None else half:
        return "%d:%02d %s" % (t.tm_hour % 12 or 12, t.tm_min, "AM" if t.tm_hour < 12 else "PM")
    return time.strftime("%H:%M", t)
