"""What the window's QML files ask and tell: the list of apps, the app whose page is open, its switch."""
from PySide6.QtCore import QObject, Property, QTimer, Signal, Slot
from . import catalog, known
from .rowmodel import RowModel, picture

NOBODY = {"gid": "", "name": "", "icon": "", "allowed": True, "rule": False}


class Backend(QObject):
    changed = Signal()                                     # something about the app whose page is open
    counted = Signal()
    ordered = Signal()
    found = Signal()                                       # from the thread that asks dpkg

    def __init__(self, parent=None):
        super().__init__(parent)
        self.model, self.app, self.told, self.finger, self.waiting = RowModel(self), NOBODY, ["" for _ in known.FACTS], False, False
        self.known = known.Known(self.found.emit)
        self.found.connect(self.refresh)
        self.clock = QTimer(self, interval=5000)
        self.clock.timeout.connect(self.refresh)

    @Slot()
    def refresh(self):
        if self.finger:                                    # nothing moves under a finger: its tap would get lost
            self.waiting = True
            return
        rows = self.known.look()
        if rows is None:
            return
        self.model.take(rows)
        self.counted.emit()
        self._tell(rows.get(self.app["gid"], self.app))

    def _tell(self, row):
        told = [str(text(row)) for _name, text in known.FACTS] if row["gid"] else self.told
        if row != self.app or told != self.told:
            self.app, self.told = row, told
            self.changed.emit()

    @Slot(bool)
    def touched(self, on):
        self.finger = on
        if not on and self.waiting:
            self.waiting = False
            QTimer.singleShot(50, self.refresh)            # the tap itself comes first

    @Slot(str)
    def choose(self, gid):
        if gid in self.model.rows:
            self._tell(self.model.rows[gid])

    @Slot(result=str)
    def first(self):
        """The app on top of the list."""
        return self.model.lines[0]["gid"] if self.model.lines else ""

    @Slot(bool)
    def allow(self, on):
        catalog.decide(self.app["gid"], "allow" if on else "deny")
        QTimer.singleShot(0, self.refresh)                 # the list shows it at once

    @Slot(int)
    def sort(self, order):
        """The menu's choice."""
        self.model.sort_by(*known.ORDERS[order][1:])
        self.ordered.emit()

    @Slot(int)
    def sortBy(self, column):                              # noqa: N802
        """A heading was tapped, maybe again."""
        self.model.sort_by(column, column == self.model.column and not self.model.down)
        self.ordered.emit()

    @Slot(int, result=str)
    def gidAt(self, row):                                  # noqa: N802
        return self.model.lines[row]["gid"]

    @Slot(str, result=int)
    def rowOf(self, gid):                                  # noqa: N802
        return self.model.at(gid)

    def _order(self):
        """Which of the menu's it is, or -1."""
        now = self.model.column, self.model.down
        return next((i for i, o in enumerate(known.ORDERS) if o[1:] == now), -1)

    apps = Property(QObject, lambda self: self.model, constant=True)
    count = Property(int, lambda self: len(self.model.lines), notify=counted)
    orders = Property("QVariantList", lambda self: [o[0] for o in known.ORDERS], constant=True)
    order = Property(int, _order, notify=ordered)
    column = Property(int, lambda self: self.model.column, notify=ordered)
    downwards = Property(bool, lambda self: self.model.down, notify=ordered)
    gid = Property(str, lambda self: self.app["gid"], notify=changed)
    name = Property(str, lambda self: self.app["name"], notify=changed)
    icon = Property(str, lambda self: picture(self.app["icon"]), notify=changed)
    allowed = Property(bool, lambda self: self.app["allowed"], notify=changed)
    hasSwitch = Property(bool, lambda self: self.app["rule"], notify=changed)       # an app that only listens has none
    facts = Property("QVariantList", lambda self: [f[0] for f in known.FACTS], constant=True)
    texts = Property("QVariantList", lambda self: self.told, notify=changed)
