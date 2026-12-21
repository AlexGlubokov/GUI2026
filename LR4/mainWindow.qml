import QtQuick 2.3
import QtQuick.Window 2.3

Window {
    width: 1000
    height: 1000
    visible: true
    title: "Paint!"

    onClosing: painterSession.writePending()

    Rectangle {
        id: brushPanel

        property color inkColor: "#33B5E5"
        property int brushWidth: 1
        readonly property int controlGap: 4

        width: parent.width
        height: 150
        color: "#545454"

        Column {
            anchors.centerIn: parent
            spacing: brushPanel.controlGap

            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: brushPanel.controlGap

                Repeater {
                    model: ["#33B5E5", "#99CC00", "#FFBB33", "#FF4444"]

                    Square {
                        id: colorOption
                        color: modelData
                        selected: brushPanel.inkColor === color
                        onChosen: brushPanel.inkColor = colorOption.color
                    }
                }
            }

            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: brushPanel.controlGap

                Repeater {
                    model: [1, 2, 3, 4, 5]

                    Circle {
                        id: sizeOption
                        brushSize: modelData
                        selected: brushPanel.brushWidth === brushSize
                        onChosen: brushPanel.brushWidth = sizeOption.brushSize
                    }
                }
            }
        }

        Rectangle {
            id: saveButton
            objectName: "saveNowButton"

            anchors.left: parent.left
            anchors.bottom: parent.bottom
            anchors.margins: 8
            width: saveCaption.implicitWidth + 18
            height: 24
            radius: 4
            enabled: painterSession.hasPendingChanges && sheet.available
            activeFocusOnTab: enabled
            color: !enabled ? "#717171" : savePointer.pressed ? "#d8e6ec" : "#f5f5f5"
            border.color: activeFocus ? "#33B5E5" : color

            Accessible.role: Accessible.Button
            Accessible.name: saveCaption.text
            Accessible.onPressAction: saveNow()

            function saveNow() {
                if (enabled && !painterSession.writePending())
                    saveStatus.text = "Не удалось сохранить рисунок"
            }

            Keys.onReturnPressed: saveNow()
            Keys.onEnterPressed: saveNow()
            Keys.onSpacePressed: saveNow()

            Text {
                id: saveCaption
                anchors.centerIn: parent
                color: saveButton.enabled ? "#222222" : "#eeeeee"
                text: "Сохранить сейчас"
            }

            MouseArea {
                id: savePointer
                anchors.fill: parent
                onClicked: saveButton.saveNow()
            }
        }

        Text {
            id: saveStatus
            objectName: "saveStatus"

            anchors.left: saveButton.right
            anchors.right: parent.right
            anchors.verticalCenter: saveButton.verticalCenter
            anchors.leftMargin: 8
            anchors.rightMargin: 8
            horizontalAlignment: Text.AlignRight
            elide: Text.ElideRight
            color: "white"
            text: "Автосохранение: изменений нет"

            Connections {
                target: painterSession
                function onSnapshotWritten(destination, clockText) {
                    saveStatus.text = "Сохранено в " + clockText
                }
            }
        }
    }

    Canvas {
        id: sheet
        objectName: "drawingSurface"

        anchors {
            left: parent.left
            right: parent.right
            top: brushPanel.bottom
            bottom: parent.bottom
            margins: 8
        }

        property point previousPoint
        property var strokeSegments: []
        property int paintedCount: 0
        property size paintedSize: Qt.size(0, 0)

        function appendSegment(x, y) {
            if (previousPoint.x === x && previousPoint.y === y)
                return

            var needsPaint = paintedCount === strokeSegments.length
            strokeSegments.push({
                startX: previousPoint.x,
                startY: previousPoint.y,
                endX: x,
                endY: y,
                ink: brushPanel.inkColor.toString(),
                size: brushPanel.brushWidth
            })
            previousPoint = Qt.point(x, y)

            if (needsPaint) {
                painterSession.recordStroke()
                requestPaint()
            }
        }

        function paintPending() {
            var sheetWidth = Math.floor(canvasSize.width)
            var sheetHeight = Math.floor(canvasSize.height)
            if (sheetWidth <= 0 || sheetHeight <= 0)
                return false

            var brush = getContext("2d")
            if (!brush)
                return false

            var nextSegment = paintedCount
            if (paintedSize.width !== sheetWidth || paintedSize.height !== sheetHeight) {
                // При изменении размера восстанавливаем рисунок в новом буфере Qt.
                brush.fillStyle = "white"
                brush.fillRect(0, 0, sheetWidth, sheetHeight)
                paintedSize = Qt.size(sheetWidth, sheetHeight)
                nextSegment = 0
            }

            brush.lineCap = "round"
            for (var index = nextSegment; index < strokeSegments.length; ++index) {
                var segment = strokeSegments[index]
                brush.strokeStyle = segment.ink
                brush.lineWidth = segment.size
                brush.beginPath()
                brush.moveTo(segment.startX, segment.startY)
                brush.lineTo(segment.endX, segment.endY)
                brush.stroke()
            }
            paintedCount = strokeSegments.length
            return true
        }

        function exportSnapshot(destination) {
            // Сохраняем также сегменты, для которых Qt ещё не вызвал onPaint.
            return available && paintPending() && sheet.save(destination)
        }

        onPaint: paintPending()
        onAvailableChanged: {
            if (available)
                requestPaint()
        }
        onCanvasSizeChanged: requestPaint()

        MouseArea {
            anchors.fill: parent

            onPressed: function(mouse) {
                sheet.previousPoint = Qt.point(mouse.x, mouse.y)
            }
            onPositionChanged: function(mouse) {
                if (pressed)
                    sheet.appendSegment(mouse.x, mouse.y)
            }
        }
    }
}
