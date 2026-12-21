# Реализация автосохранения

import sys
from datetime import datetime
from pathlib import Path

from PyQt5.QtCore import (
    Q_ARG,
    Q_RETURN_ARG,
    QMetaObject,
    QObject,
    QTimer,
    QVariant,
    pyqtProperty,
    pyqtSignal,
    pyqtSlot,
)


DEFAULT_IMAGE = Path(__file__).resolve().with_name("saved_canvas.png")


class CanvasAutosave(QObject):
    snapshotWritten = pyqtSignal(str, str, arguments=["destination", "clockText"])
    pendingChangesChanged = pyqtSignal()

    def __init__(self, *, output_file=DEFAULT_IMAGE, period_ms: int = 5000):
        super().__init__()
        self._output_file = str(output_file)
        self._surface = None
        self._has_changes = False

        self._save_timer = QTimer(self)
        self._save_timer.setInterval(period_ms)
        self._save_timer.timeout.connect(self.write_pending)

    def watch_window(self, window: QObject) -> bool:
        self._surface = window.findChild(QObject, "drawingSurface")
        if self._surface is None:
            return False
        self._save_timer.start()
        return True

    @pyqtProperty(bool, notify=pendingChangesChanged)
    def hasPendingChanges(self) -> bool:
        return self._has_changes

    @pyqtSlot(name="recordStroke")
    def record_change(self) -> None:
        if not self._has_changes:
            self._has_changes = True
            self.pendingChangesChanged.emit()

    @pyqtSlot(name="writePending", result=bool)
    def write_pending(self) -> bool:
        if not self._has_changes or self._surface is None:
            return False

        try:
            written = QMetaObject.invokeMethod(
                self._surface,
                "exportSnapshot",
                Q_RETURN_ARG(QVariant),
                Q_ARG(QVariant, self._output_file),
            )
        except RuntimeError as error:
            print(f"[Сохранение] Ошибка вызова QML: {error}", file=sys.stderr)
            return False

        if not written:
            print(f"[Сохранение] Не удалось записать {self._output_file}", file=sys.stderr)
            return False

        self._has_changes = False
        self.pendingChangesChanged.emit()
        clock_text = datetime.now().strftime("%H:%M:%S")
        self.snapshotWritten.emit(self._output_file, clock_text)
        print(f"[Сохранение] {clock_text} — {self._output_file}")
        return True

    @pyqtSlot()
    def finish_session(self) -> None:
        self._save_timer.stop()
        self.write_pending()
