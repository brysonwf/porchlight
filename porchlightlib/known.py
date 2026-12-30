"""What the window knows about the apps: the catalog's rows with a readable name, an icon and where they came from. No toolkit in here."""
import os, threading, time
from . import apps, catalog, clock, listening, who

CAME = {apps.PHONE: "from the phone", apps.LATER: "installed later"}


def way(r):
    """the arrows in words"""
    return "Out and in" if r["out"] and r["in"] else "In" if r["in"] else "Out"


def arrows(r):
    return "\u2191" * r["out"] + "\u2193" * r["in"]


def status(r):
    return ("Allowed" if r["allowed"] else "Blocked") if r["rule"] else "Listening"


def below(r):
    """The second line of an app in the list."""
    parts = [CAME.get(r["origin"]), "last used " + apps.ago(r["last"]) if r["last"] else "port " + ", ".join(r["ports"]) if r["ports"] else None]
    return " · ".join([status(r)] + [p for p in parts if p])


def listens(r):
    came = "\nCame in from " + ", ".join(r["visitors"][:10]) if r["visitors"] else ""
    if not r["ports"]:
        return came.strip()
    return "Listens on port " + ", ".join(r["ports"]) + ". Porchlight cannot block the way in." + came


# of the app's page; a fact without a text is left out
FACTS = (("Direction", way), ("Listening", listens), ("Came from", lambda r: r["origin"]), ("First connected", lambda r: apps.when(r["first"])),
         ("Last connected", lambda r: apps.ago(r["last"])), ("Times", lambda r: str(r["count"] or "")),
         ("Program", lambda r: r["path"] or "Unknown"), ("Where to", lambda r: "\n".join(r["hosts"][:30])))
# the columns of a wide window: what to sort by, and the text (the first one is the app itself)
COLUMNS = ((lambda r: r["name"].casefold(), lambda r: r["name"]), (lambda r: (r["in"], not r["out"]), arrows),
           (lambda r: r["first"], lambda r: apps.when(r["first"])), (lambda r: ("Blocked", "Allowed", "Listening").index(status(r)), status),
           (lambda r: r["origin"], lambda r: r["origin"]), (lambda r: r["last"], lambda r: apps.ago(r["last"])),
           (lambda r: r["count"], lambda r: str(r["count"] or "")),
           (lambda r: "".join(r["hosts"][:1]).casefold(), lambda r: ", ".join(r["hosts"][:3])), (lambda r: r["path"].casefold(), lambda r: r["path"]))
# the menu: what it says, the column, the largest first?
ORDERS = (("Newest first", 2, True), ("Last used", 5, True), ("Name", 0, False), ("Blocked first", 3, False))


class Known:
    def __init__(self, more):
        """more(): called from another thread when the names and icons of new apps are found."""
        self.more = more
        self.packages, self.asked, self.stamp, self.icons = {}, set(), None, {}
        self.groups = who.load_groups()

    def look(self):
        """group -> row, or None when nothing changed since the last look."""
        stamp = [os.stat(f).st_mtime_ns if os.path.exists(f) else 0 for f in (catalog.LOG, catalog.DECISIONS, catalog.SEEN)]
        listeners = listening.listening()
        stamp += [listeners, time.strftime("%F %H:%M"), clock.twelve(), len(self.packages)]          # the time: "23 min ago" moves on
        if stamp == self.stamp:
            return None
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
        return rows

    def _ask(self, paths):
        found, self.icons = apps.packages(paths), apps.icons()
        self.packages = {**self.packages, **{p: found.get(p) for p in paths}}
        self.more()
