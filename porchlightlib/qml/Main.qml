// SPDX-License-Identifier: GPL-3.0-or-later
// The window. It starts with nothing but the splash, which needs no more than Qt's basics, so that something is in sight at once.
// KDE's parts take the longest to load: window.py asks for them, prepare(), when the first picture is out, and they come up behind the splash.
import QtQuick

Window {
    id: root

    required property var backend
    readonly property bool both: width >= 800
    readonly property bool pageOpen: pages !== null && pages.pageOpen
    property Item pages: null

    title: "Porchlight"
    visible: false                                         // window.py shows it, once it has its size
    minimumWidth: 340
    minimumHeight: 400
    color: palette.window

    function prepare() {
        if (pages)
            return
        const parts = Qt.createComponent("Pages.qml")
        pages = parts.createObject(contentItem, { backend: backend, width: width, height: height })     // its size first: one page or two
        if (pages)
            pages.anchors.fill = contentItem
        else
            console.error("the pages could not be loaded: " + parts.errorString())
    }

    function open(gid) {
        prepare()
        pages.open(gid)
    }

    function toList() {
        prepare()
        pages.toList()
    }

    Shortcut { sequences: [StandardKey.Close]; onActivated: root.close() }
    Shortcut { sequences: [StandardKey.Quit]; onActivated: Qt.quit() }

    Splash { anchors.fill: parent; name: root.title; z: 1000 }
}
