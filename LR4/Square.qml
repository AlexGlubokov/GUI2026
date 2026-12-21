import QtQuick 2.0

Rectangle {
    id: colorTile

    property bool selected: false
    signal chosen()

    width: 100
    height: width
    focus: true
    scale: selected ? 0.85 : 1
    border.color: selected ? Qt.darker(color, 1.2) : Qt.lighter(color, 1.2)
    border.width: selected ? 7 : 4

    Behavior on scale {
        NumberAnimation { duration: 50 }
    }

    MouseArea {
        anchors.fill: parent
        onClicked: colorTile.chosen()
    }
}
