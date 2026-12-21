# Окно просмотра объектов и данных SQLite

from enum import IntEnum
from functools import partial
from pathlib import Path

from PyQt5.QtCore import QSignalBlocker
from PyQt5.QtGui import QCloseEvent, QKeySequence
from PyQt5.QtSql import QSqlDatabase, QSqlQuery, QSqlQueryModel
from PyQt5.QtWidgets import (
    QAction,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from sql_console import SqlConsole
from sqlite_resources import detach_query, row_count_text, sql_identifier, sql_text_literal


class ResultPage(IntEnum):
    CATALOG = 0
    OBJECT_NAMES = 1
    ROWS = 2
    COLUMNS = 3
    COUNTS = 4


class CatalogWindow(QMainWindow):
    def __init__(self, *, demo_file: Path):
        super().__init__()
        self._demo_file = demo_file
        self._connection_id = f"sqlite_browser_{id(self)}"
        self._connection = None
        self._reported_page = None
        self._result_models = {page: QSqlQueryModel(self) for page in ResultPage}
        self._result_views = {}

        self.setWindowTitle("Обозреватель SQLite")
        self.resize(900, 600)
        self._build_menus()
        self._build_workspace()
        self._set_connection_controls(False)
        self.statusBar().showMessage("Нет соединения с БД")

    def _build_menus(self) -> None:
        connection_menu = self.menuBar().addMenu("Соединение")

        open_action = QAction("Set connection", self)
        open_action.setShortcut(QKeySequence.Open)
        open_action.triggered.connect(self._choose_database_file)
        connection_menu.addAction(open_action)

        disconnect_action = QAction("Close connection", self)
        disconnect_action.setShortcut(QKeySequence("Ctrl+W"))
        disconnect_action.triggered.connect(self._close_from_menu)
        connection_menu.addAction(disconnect_action)

        self._sql_action = QAction("SQL-запрос...", self)
        self._sql_action.setShortcut(QKeySequence("Ctrl+E"))
        self._sql_action.triggered.connect(self._open_sql_console)

        self._refresh_action = QAction("Обновить схему", self)
        self._refresh_action.setShortcut(QKeySequence.Refresh)
        self._refresh_action.triggered.connect(self._refresh_schema)

        query_menu = self.menuBar().addMenu("Запрос")
        query_menu.addAction(self._sql_action)
        query_menu.addAction(self._refresh_action)

    def _build_workspace(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)

        self._relation_picker = QComboBox()
        self._relation_picker.setMinimumWidth(150)
        self._relation_picker.currentTextChanged.connect(self._display_records)

        self._names_button = QPushButton("bt1 (Имена объектов)")
        self._names_button.clicked.connect(self._display_object_names)
        self._columns_button = QPushButton("bt2 (Структура таблицы)")
        self._columns_button.clicked.connect(self._display_columns)
        self._counts_button = QPushButton("bt3 (Количество строк)")
        self._counts_button.clicked.connect(self._display_counts)

        controls = QHBoxLayout()
        controls.addWidget(self._names_button)
        controls.addWidget(QLabel("Таблица:"))
        controls.addWidget(self._relation_picker)
        controls.addWidget(self._columns_button)
        controls.addWidget(self._counts_button)
        controls.addStretch()
        layout.addLayout(controls)

        self._pages = QTabWidget()
        for page, model in self._result_models.items():
            table = QTableView()
            table.setModel(model)
            table.setAlternatingRowColors(True)
            table.horizontalHeader().setResizeContentsPrecision(100)
            self._pages.addTab(table, f"Tab{page + 1}")
            self._result_views[page] = table
            model.rowsInserted.connect(partial(self._refresh_status, page))
        layout.addWidget(self._pages, 1)

    def _set_connection_controls(self, online: bool) -> None:
        has_relations = online and self._relation_picker.count() > 0
        self._names_button.setEnabled(online)
        self._sql_action.setEnabled(online)
        self._refresh_action.setEnabled(online)
        for control in (self._relation_picker, self._columns_button, self._counts_button):
            control.setEnabled(has_relations)

    def _choose_database_file(self) -> None:
        selected_file, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите файл базы данных SQLite",
            str(self._demo_file),
            "Базы SQLite (*.db *.sqlite *.sqlite3);;Все файлы (*)",
        )
        if selected_file and self._open_database(Path(selected_file)):
            QMessageBox.information(
                self, "Соединение", f"Соединение с БД успешно установлено.\n{selected_file}"
            )

    def _open_database(self, source: Path) -> bool:
        self._release_database()
        self._connection = QSqlDatabase.addDatabase("QSQLITE", self._connection_id)
        self._connection.setDatabaseName(str(source))
        if not self._connection.open():
            details = self._connection.lastError().text()
            self._release_database()
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось открыть базу данных.\n{details}")
            return False

        if not self._refresh_schema():
            self._release_database()
            return False

        return True

    def _refresh_schema(self) -> bool:
        if self._connection is None:
            return False

        relation_names = self._read_relation_names()
        if relation_names is None:
            return False
        if not self._display_result(ResultPage.CATALOG, statement="SELECT * FROM sqlite_master"):
            return False

        previous_selection = self._relation_picker.currentText()
        with QSignalBlocker(self._relation_picker):
            self._relation_picker.clear()
            self._relation_picker.addItems(relation_names)
            if previous_selection in relation_names:
                self._relation_picker.setCurrentText(previous_selection)

        # Обработка ссылок на изменённые или удалённые объекты
        for page, model in self._result_models.items():
            if page != ResultPage.CATALOG and model.columnCount():
                detach_query(model)

        self._display_records(self._relation_picker.currentText(), activate=False)
        self._set_connection_controls(True)
        return True

    def _read_relation_names(self) -> list[str] | None:
        catalog_query = QSqlQuery(self._connection)
        if catalog_query.exec_(
            "SELECT name FROM sqlite_master "
            "WHERE type IN ('table', 'view') AND name NOT GLOB 'sqlite_*' "
            "ORDER BY type, name"
        ):
            names = []
            while catalog_query.next():
                names.append(catalog_query.value(0))
            if not catalog_query.lastError().isValid():
                return names

        QMessageBox.warning(self, "Ошибка БД", catalog_query.lastError().text())
        return None

    def _display_object_names(self) -> None:
        self._display_result(ResultPage.OBJECT_NAMES, statement="SELECT name FROM sqlite_master ORDER BY name")

    def _display_records(self, relation: str, *, activate: bool = True) -> None:
        if relation:
            self._display_result(
                ResultPage.ROWS, statement=f"SELECT * FROM main.{sql_identifier(relation)}", activate=activate
            )

    def _display_columns(self) -> None:
        relation = self._relation_picker.currentText()
        if relation:
            self._display_result(
                ResultPage.COLUMNS, statement=f"PRAGMA main.table_info({sql_identifier(relation)})"
            )

    def _display_counts(self) -> None:
        relations = [self._relation_picker.itemText(index) for index in range(self._relation_picker.count())]
        if not relations:
            return

        statement = " UNION ALL ".join(
            f"SELECT {sql_text_literal(relation)} AS table_name, COUNT(*) AS rows_count "
            f"FROM main.{sql_identifier(relation)}"
            for relation in relations
        )
        self._display_result(ResultPage.COUNTS, statement=statement)

    def _display_result(self, page: ResultPage, *, statement: str, activate: bool = True) -> bool:
        if self._connection is None:
            return False

        model = self._result_models[page]
        model.setQuery(statement, self._connection)
        error = model.lastError()
        if error.isValid():
            detach_query(model)
            QMessageBox.warning(self, "Ошибка БД", f"Ошибка выполнения запроса.\n{error.text()}")
            return False

        self._result_views[page].resizeColumnsToContents()
        if activate:
            self._pages.setCurrentIndex(page)
            self._reported_page = page
            self._refresh_status(page)
        return True

    def _refresh_status(self, page: ResultPage, *_row_range: object) -> None:
        if page == self._reported_page and self._connection is not None:
            database_path = self._connection.databaseName()
            count_text = row_count_text(self._result_models[page])
            self.statusBar().showMessage(f"{database_path} | Tab{page + 1}: {count_text}")

    def _open_sql_console(self) -> None:
        if self._connection is not None:
            console = SqlConsole(self, connection=self._connection)
            console.execution_requested.connect(self._detach_pending_results)
            console.exec_()
            console.deleteLater()

    def _detach_pending_results(self) -> None:

        # Незавершённый SELECT на этом соединении может блокировать DROP
        for page, model in self._result_models.items():
            if model.canFetchMore():
                detach_query(model)
                if page == self._reported_page:
                    self._reported_page = None
                    self.statusBar().showMessage("Выборка очищена. Чтобы перечитать данные, обновите схему")

    def _close_from_menu(self) -> None:
        if self._connection is None:
            QMessageBox.information(self, "Соединение", "Соединение с БД не установлено")
            return

        self._release_database()
        QMessageBox.information(self, "Соединение", "Соединение с БД закрыто, интерфейс очищен")

    def _release_database(self) -> None:
        self._reported_page = None
        if self._connection is not None:
            for model in self._result_models.values():
                detach_query(model)
            self._connection.close()
            self._connection = None
            QSqlDatabase.removeDatabase(self._connection_id)

        with QSignalBlocker(self._relation_picker):
            self._relation_picker.clear()
        self._set_connection_controls(False)
        self.statusBar().showMessage("Нет соединения с БД")

    def closeEvent(self, event: QCloseEvent) -> None:
        self._release_database()
        super().closeEvent(event)
