// SPDX-License-Identifier: GPL-3.0-or-later
// The launch splash shared by altbryson.com's Linux phone apps: the app's name and "altbryson.com" over the window for about 1.2 s, then it
// fades out; a tap dismisses it at once. Only at launch, never a permanent footer. Same file in each app.
import QtQuick
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami

Rectangle {
    id: root
    required property string name
    parent: Controls.Overlay.overlay
    z: 1000
    color: Kirigami.Theme.backgroundColor
    Column {
        anchors.centerIn: parent
        spacing: Kirigami.Units.smallSpacing
        Kirigami.Heading { anchors.horizontalCenter: parent.horizontalCenter; text: root.name; level: 1; type: Kirigami.Heading.Primary }
        Controls.Label { anchors.horizontalCenter: parent.horizontalCenter; text: "altbryson.com"; color: Kirigami.Theme.disabledTextColor }
    }
    MouseArea { anchors.fill: parent; onPressed: root.visible = false }
    SequentialAnimation {
        running: true
        PauseAnimation { duration: 1200 }
        OpacityAnimator { target: root; from: 1; to: 0; duration: 300 }
        ScriptAction { script: root.visible = false }
    }
}
