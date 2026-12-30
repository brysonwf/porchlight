"""The apps as Qt's list shows them. A line stays the same line when something about it changes, comes or goes: a list whose lines are
replaced loses its place and the finger on it."""
from PySide6.QtCore import QAbstractListModel, QByteArray, QModelIndex, Qt
from PySide6.QtGui import QIcon
from . import known

PLAIN = "application-x-executable"                 # for a program without an icon of its own
CELLS = ("name", "arrows", "first", "status", "origin", "last", "times", "hosts", "path")      # known.COLUMNS
NAMES = ("gid", "icon", "below", "way", "blocked", *CELLS)
ROLES = {Qt.ItemDataRole.UserRole + 1 + i: name for i, name in enumerate(NAMES)}


def picture(icon):
    """A name the icon theme has, or a file."""
    if icon and icon.startswith("/"):
        return "file://" + icon
    return next((i for i in (icon, f"{icon}-symbolic") if icon and QIcon.hasThemeIcon(i)), PLAIN)


def shown(r):
    return {"gid": r["gid"], "icon": picture(r["icon"]), "below": known.below(r), "way": known.way(r), "blocked": known.status(r) == "Blocked",
            **{cell: text(r) for cell, (_key, text) in zip(CELLS, known.COLUMNS)}}


class RowModel(QAbstractListModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.lines, self.rows, self.column, self.down = [], {}, *known.ORDERS[0][1:]

    def roleNames(self):
        return {role: QByteArray(name.encode()) for role, name in ROLES.items()}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.lines)

    def data(self, index, role):
        return self.lines[index.row()].get(ROLES.get(role)) if index.isValid() and index.row() < len(self.lines) else None

    def at(self, gid):
        return next((i for i, line in enumerate(self.lines) if line["gid"] == gid), -1)

    def sort_by(self, column, down):
        self.column, self.down = column, down
        self._arrange()

    def take(self, rows):
        """rows: all of them, as known.look() gives them."""
        self.rows = rows
        for i in reversed(range(len(self.lines))):
            new = rows.get(self.lines[i]["gid"])
            if new is None:
                self.beginRemoveRows(QModelIndex(), i, i)
                del self.lines[i]
                self.endRemoveRows()
            elif (new := shown(new)) != self.lines[i]:
                self.lines[i] = new
                self.dataChanged.emit(self.index(i), self.index(i))
        here = {line["gid"] for line in self.lines}
        if not here and rows:                                      # the first time: all at once
            self.beginInsertRows(QModelIndex(), 0, len(rows) - 1)
            self.lines = [shown(r) for r in self._sorted()]
            self.endInsertRows()
            return
        self._arrange()

    def _sorted(self):
        key = known.COLUMNS[self.column][0]
        return sorted(sorted(self.rows.values(), key=lambda r: r["name"].casefold()), key=key, reverse=self.down)

    def _arrange(self):
        """Every line to its place, new ones too, one move at a time."""
        for i, r in enumerate(self._sorted()):
            if i < len(self.lines) and self.lines[i]["gid"] == r["gid"]:
                continue
            now = self.at(r["gid"])
            if now < 0:
                self.beginInsertRows(QModelIndex(), i, i)
                self.lines.insert(i, shown(r))
                self.endInsertRows()
            else:
                self.beginMoveRows(QModelIndex(), now, now, QModelIndex(), i)
                self.lines.insert(i, self.lines.pop(now))
                self.endMoveRows()
