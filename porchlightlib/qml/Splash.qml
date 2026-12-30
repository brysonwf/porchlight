// SPDX-License-Identifier: GPL-3.0-or-later
// The launch splash shared by altbryson.com's Linux phone apps: the app's name and "altbryson.com" over the window for about 1.2 s, then it
// fades out; a tap dismisses it at once. Only at launch, never a permanent footer. Same file in each app.
import QtQuick

Rectangle {
    id: root
    required property string name
    color: palette.window
    Column {
        anchors.centerIn: parent
        spacing: 4
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: root.name
            color: root.palette.windowText
            font.pointSize: Application.font.pointSize * 1.35
        }
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: "altbryson.com"; color: root.palette.placeholderText }
    }
    MouseArea { anchors.fill: parent; onPressed: root.visible = false }
    SequentialAnimation {
        running: true
        PauseAnimation { duration: 1200 }
        OpacityAnimator { target: root; from: 1; to: 0; duration: 300 }
        ScriptAction { script: root.visible = false }
    }
}
