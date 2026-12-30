// SPDX-License-Identifier: GPL-3.0-or-later
// The list of apps. Tap one for its own page, where its switch is: nothing in the list itself changes anything.
import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kirigami.delegates as Delegates

Kirigami.ScrollablePage {
    id: root

    required property var backend
    property bool marks: false                             // the app's page is beside the list: mark whose it is
    signal chosen(string gid)

    title: "Porchlight"
    actions: Kirigami.Action {
        id: order
        icon.name: "view-sort"
        text: root.backend.orders[root.backend.order]
        tooltip: "Order of the list"
    }
    Instantiator {
        model: root.backend.orders
        delegate: Kirigami.Action {
            required property int index
            required property string modelData
            text: modelData
            checkable: true
            checked: root.backend.order === index
            onTriggered: root.backend.sort(index)
        }
        onObjectAdded: (_index, action) => order.children.push(action)
    }

    ListView {
        id: list
        model: root.backend.apps
        currentIndex: -1
        PointHandler { onActiveChanged: root.backend.touched(active) }

        header: Controls.Label {
            width: ListView.view.width
            padding: Kirigami.Units.largeSpacing
            wrapMode: Text.Wrap
            color: Kirigami.Theme.disabledTextColor
            text: "New apps are allowed and you get a notification. Tap an app to block it.\n\u2191 connects out   \u2193 listens for others"
        }

        delegate: Controls.ItemDelegate {
            id: line
            required property var model
            width: ListView.view.width
            text: model.name
            icon.name: model.icon
            highlighted: root.marks && root.backend.gid === model.gid
            Accessible.description: model.way + ", " + model.below
            onClicked: root.chosen(model.gid)
            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing
                Delegates.IconTitleSubtitle {
                    Layout.fillWidth: true
                    title: line.model.name
                    subtitle: line.model.below
                    icon.name: line.model.icon
                    selected: line.highlighted || line.down
                    subtitleColor: line.model.blocked && !selected ? Kirigami.Theme.negativeTextColor
                        : selected ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.disabledTextColor
                    wrapMode: Text.Wrap
                    elide: Text.ElideNone
                }
                Controls.Label {
                    text: line.model.arrows
                    color: line.highlighted || line.down ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.disabledTextColor
                }
            }
        }

        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 4
            visible: list.count === 0
            icon.name: "org.altbryson.Porchlight"
            text: "No app has connected yet"
        }
    }
}
