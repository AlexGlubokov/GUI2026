import QtQuick 2.0

Rectangle {
    id: widthBadge

    property int brushSize: 1
    property bool selected: false
    signal chosen()

    width: 25
    height: width
    radius: width / 2
    focus: true
    color: selected ? "black" : "white"
    border.color: selected ? "white" : "black"
    border.width: selected ? 1 : 1.2

    Behavior on color {
        ColorAnimation { duration: 150 }
    }

    Text {
        anchors.centerIn: parent
        color: widthBadge.selected ? "white" : "black"
        text: widthBadge.brushSize
    }

    MouseArea {
        anchors.fill: parent
        onClicked: widthBadge.chosen()
    }
}
