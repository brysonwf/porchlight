// SPDX-License-Identifier: GPL-3.0-or-later
// One app's own page: may it connect out, what it listens on, and what is known about it. There is no switch for the way in: the firewall
// is only asked about connections that go out. The switch stands above the part that scrolls, so a finger that scrolls cannot touch it.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.formcard as FormCard

FormCard.FormCardPage {
    id: root

    required property var backend
    property bool still: true                              // while the page slides in, the second tap of a double tap does nothing

    function fromTheTop() { flickable.contentY = 0 }

    title: backend.name

    header: Item {
        implicitHeight: card.implicitHeight + Kirigami.Units.largeSpacing * 2
        FormCard.FormCard {
            id: card
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter }
            FormCard.FormSwitchDelegate {
                id: allow
                visible: root.backend.hasSwitch
                leading: Kirigami.Icon {
                    source: root.backend.icon
                    implicitWidth: Kirigami.Units.iconSizes.large
                    implicitHeight: implicitWidth
                }
                leadingPadding: Kirigami.Units.largeSpacing
                text: checked ? "May connect out" : "Blocked from connecting out"
                description: root.backend.name
                checked: root.backend.allowed
                down: tap.pressed
                onToggled: root.backend.allow(checked)
                Connections {                              // a tap breaks the binding above
                    target: root.backend
                    function onChanged() { allow.checked = root.backend.allowed }
                }
            }
            FormCard.FormTextDelegate {
                visible: !root.backend.hasSwitch
                icon.name: root.backend.icon
                text: "Only listens"
                description: root.backend.name
            }
        }
        // Qt's switch line turns over even when the finger swipes away from it (seen with Qt 6.8.2). Here only a tap counts
        MouseArea {
            id: tap
            property point from
            anchors.fill: parent
            onPressed: mouse => from = Qt.point(mouse.x, mouse.y)
            onClicked: mouse => {
                const way = Math.hypot(mouse.x - from.x, mouse.y - from.y)
                if (root.still && allow.visible && way < Application.styleHints.startDragDistance) {
                    allow.toggle()
                    allow.toggled()
                }
            }
        }
    }

    FormCard.FormCard {
        Layout.topMargin: Kirigami.Units.largeSpacing
        Layout.bottomMargin: Kirigami.Units.largeSpacing
        Repeater {
            model: root.backend.facts
            delegate: FormCard.FormTextDelegate {
                required property int index
                required property string modelData
                text: modelData
                description: root.backend.texts[index]
                visible: description !== ""
            }
        }
    }
}
