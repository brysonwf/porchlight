// SPDX-License-Identifier: GPL-3.0-or-later
// One page at a time on a phone's screen, the app's page beside the list where there is room for both: Kirigami's page row does it.
import QtQuick
import org.kde.kirigami as Kirigami

Kirigami.ApplicationWindow {
    id: root

    required property var backend
    readonly property bool both: width >= 800
    signal painted

    title: "Porchlight"
    minimumWidth: 340
    minimumHeight: 400
    onAfterRendering: painted()

    function open(gid) {
        const alone = !both && pageStack.currentIndex > 0
        if (alone)                                         // not twice for a double tap
            return
        backend.choose(gid)
        page.fromTheTop()
        if (pageStack.depth < 2)
            pageStack.push(page)
        else
            pageStack.currentIndex = 1
    }

    function arrange() {                                   // the page beside the list is never empty
        if (both && pageStack.depth < 2 && backend.count > 0) {
            if (!backend.gid)
                backend.choose(backend.first())
            pageStack.push(page)
            pageStack.currentIndex = 0
        }
    }
    onBothChanged: arrange()
    Component.onCompleted: arrange()
    Connections {
        target: root.backend
        function onCounted() { root.arrange() }
    }

    pageStack.defaultColumnWidth: both ? Math.floor(width / 2) : width
    pageStack.popHiddenPages: !both
    pageStack.globalToolBar.style: Kirigami.ApplicationHeaderStyle.ToolBar
    pageStack.globalToolBar.showNavigationButtons: both ? Kirigami.ApplicationHeaderStyle.NoNavigationButtons : Kirigami.ApplicationHeaderStyle.ShowBackButton
    pageStack.initialPage: ListPage {
        backend: root.backend
        marks: root.both
        onChosen: gid => root.open(gid)
    }

    AppPage {
        id: page
        visible: false
        backend: root.backend
        still: !root.pageStack.columnView.moving
    }

    Shortcut { sequences: [StandardKey.Close]; onActivated: root.close() }
    Shortcut { sequences: [StandardKey.Quit]; onActivated: Qt.quit() }

    Splash { anchors.fill: parent; name: root.title }
}
