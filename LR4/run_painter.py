# Основная точка входа в программу
import sys
from pathlib import Path

from PyQt5.QtCore import QUrl
from PyQt5.QtQml import QQmlApplicationEngine
from PyQt5.QtWidgets import QApplication

from canvas_autosave import CanvasAutosave


def launch_painter(arguments=None) -> int:
    app = QApplication(sys.argv if arguments is None else arguments)
    engine = QQmlApplicationEngine()
    autosave = CanvasAutosave()
    engine.rootContext().setContextProperty("painterSession", autosave)

    qml_path = Path(__file__).resolve().with_name("mainWindow.qml")
    engine.load(QUrl.fromLocalFile(str(qml_path)))
    windows = engine.rootObjects()
    if not windows:
        print(f"Не удалось загрузить интерфейс из файла {qml_path}", file=sys.stderr)
        return 1
    if not autosave.watch_window(windows[0]):
        print("Не удалось найти область рисования в QML.", file=sys.stderr)
        return 1

    app.aboutToQuit.connect(autosave.finish_session)
    return app.exec()


if __name__ == "__main__":
    sys.exit(launch_painter())
