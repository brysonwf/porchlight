// SPDX-License-Identifier: GPL-3.0-or-later
// The list where everything about an app fits side by side: KDE's own table. Tap a heading to sort by it, again to turn the order around.
import QtQuick
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.tableview as Tables

Rectangle {
    id: root

    required property var backend
    property bool marks: false
    signal chosen(string gid)

    Kirigami.Theme.inherit: false
    Kirigami.Theme.colorSet: Kirigami.Theme.View
    color: Kirigami.Theme.backgroundColor

    component Column: Tables.HeaderComponent {
        draggable: false
        itemDelegate: Controls.Label {
            text: modelData ?? ""
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter
            leftPadding: Kirigami.Units.largeSpacing
            rightPadding: Kirigami.Units.largeSpacing
            color: modelData === "Blocked" ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.textColor
        }
    }

    Controls.ScrollView {
        anchors.fill: parent
        contentWidth: table.width
        contentHeight: table.height

        Tables.ListTableView {
            id: table
            width: root.width
            height: root.backend.count * Kirigami.Units.gridUnit * 2 + Kirigami.Units.gridUnit * 2      // KDE's rows, and the headings
            model: root.backend.apps
            sortRole: root.backend.column
            sortOrder: root.backend.downwards ? Qt.DescendingOrder : Qt.AscendingOrder
            selectionMode: TableView.SingleSelection
            onColumnClicked: (_at, heading) => root.backend.sortBy(heading.role)
            onRowClicked: row => root.chosen(root.backend.gidAt(row))

            function mark() {
                const row = root.marks ? root.backend.rowOf(root.backend.gid) : -1
                if (row < 0)
                    selectionModel.clearSelection()
                else
                    selectionModel.setCurrentIndex(model.index(row, 0), ItemSelectionModel.ClearAndSelect)
            }
            Component.onCompleted: mark()
            Connections {
                target: root.backend
                function onChanged() { table.mark() }
            }

            headerComponents: [
                Column {
                    role: 0; title: "App"; textRole: "name"
                    width: Math.max(180, root.width - 1010)
                    itemDelegate: Controls.ItemDelegate {
                        hoverEnabled: false
                        background: null
                        icon.name: model.icon
                        text: modelData
                        onClicked: root.chosen(model.gid)
                    }
                },
                Column { role: 1; title: "Way"; textRole: "arrows"; width: 60 },
                Column { role: 2; title: "First"; textRole: "first"; width: 120 },
                Column { role: 3; title: "Status"; textRole: "status"; width: 90 },
                Column { role: 4; title: "Came from"; textRole: "origin"; width: 130 },
                Column { role: 5; title: "Last"; textRole: "last"; width: 120 },
                Column { role: 6; title: "Times"; textRole: "times"; width: 80 },
                Column { role: 7; title: "Where to"; textRole: "hosts"; width: 210 },
                Column { role: 8; title: "Program"; textRole: "path"; width: 200 }
            ]
        }
    }
}
