#Точка входа приложения

import sqlite3
import sys
from pathlib import Path

import PyQt5
from PyQt5.QtCore import QCoreApplication
from PyQt5.QtWidgets import QApplication, QMessageBox

from catalog_window import CatalogWindow
from sqlite_resources import DEMO_DATABASE, rebuild_demo_database


def configure_qt_plugins() -> None:
    package_folder = Path(PyQt5.__file__).resolve().parent
    for qt_folder in ("Qt5", "Qt"):
        plugins = package_folder / qt_folder / "plugins"
        if plugins.is_dir():
            QCoreApplication.addLibraryPath(str(plugins))
            break


def launch(arguments: list[str]) -> int:
    configure_qt_plugins()
    application = QApplication(arguments)
    try:
        rebuild_demo_database(DEMO_DATABASE)
    except (OSError, sqlite3.Error) as error:
        QMessageBox.critical(None, "Ошибка запуска", f"Не удалось подготовить демонстрационную БД.\n{error}")
        return 1

    workspace = CatalogWindow(demo_file=DEMO_DATABASE)
    workspace.show()
    return application.exec_()


if __name__ == "__main__":
    sys.exit(launch(sys.argv))
