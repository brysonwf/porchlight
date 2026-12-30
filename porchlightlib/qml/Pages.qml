// SPDX-License-Identifier: GPL-3.0-or-later
// The pages. One at a time on a phone's screen, the app's page beside the list where there is room for both: Kirigami's page row does it.
import QtQuick
import org.kde.kirigami as Kirigami

Kirigami.ApplicationItem {
    id: root

    required property var backend
    readonly property bool both: width >= 800
    readonly property bool pageOpen: pageStack.currentIndex > 0
    property bool wasOpen: false                           // the app's page was the chosen one while there was room for both

    function show() {
        if (pageStack.depth < 2)
            pageStack.push(page)
        else
            pageStack.currentIndex = 1
        wasOpen = true
    }

    function open(gid) {
        if (!both && pageOpen)                             // not twice for a double tap
            return
        backend.choose(gid)
        page.fromTheTop()
        show()
    }

    function toList() {
        wasOpen = false
        pageStack.currentIndex = 0
        list.fromTheTop()
    }

    function arrange() {                                   // the page beside the list is never empty
        if (both && pageStack.depth < 2 && backend.count > 0) {
            if (!backend.gid)
                backend.choose(backend.first())
            pageStack.push(page)
            pageStack.currentIndex = 0
        }
    }
    onBothChanged: {
        arrange()
        if (!both && wasOpen)                              // made narrow by hand: the page you were on stays, the row goes back to the first
            Qt.callLater(() => { if (!pageOpen) show() })
    }
    onPageOpenChanged: if (!both && !pageOpen) wasOpen = false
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
        id: list
        backend: root.backend
        marks: root.both
        onChosen: gid => root.open(gid)
    }

    // On a panel the tool bar is as high as a finger needs (7 mm on a Surface Duo); on a monitor it keeps KDE's own height
    Binding {
        when: !root.both
        root.pageStack.globalToolBar.preferredHeight: Kirigami.Units.gridUnit * 2.5
        root.pageStack.globalToolBar.toolbarActionHeightMode: Kirigami.ToolBarLayout.AlwaysFill
    }
    // and close beside the arrow back, which is drawn smaller than that, the bar goes back too
    MouseArea {
        objectName: "Navigate Back"
        parent: root.pageStack
        z: 100
        visible: !root.both && root.pageOpen
        width: height
        height: root.pageStack.globalToolBar.preferredHeight
        onPressed: mouse => {                              // the arrow itself is Kirigami's button
            const arrow = Kirigami.Units.iconSizes.medium / 2
            mouse.accepted = Math.max(Math.abs(mouse.x - width / 2), Math.abs(mouse.y - height / 2)) > arrow
        }
        onClicked: root.pageStack.goBack()
    }

    AppPage {
        id: page
        visible: false
        backend: root.backend
        still: !root.pageStack.columnView.moving
    }
}
