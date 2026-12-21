# Модальное окно для выполнения одного SQL-запроса

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtSql import QSqlDatabase, QSqlQueryModel
from PyQt5.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from sqlite_resources import detach_query, row_count_text


class SqlConsole(QDialog):
    execution_requested = pyqtSignal()

    def __init__(self, owner: QWidget, *, connection: QSqlDatabase):
        super().__init__(owner)
        self._connection = connection
        self._result_model = QSqlQueryModel(self)

        self.setWindowTitle("SQL-запрос")
        self.setModal(True)
        self.resize(700, 450)
        self._build_layout()
        self._result_model.rowsInserted.connect(self._display_row_count)

    def _build_layout(self) -> None:
        self._statement_editor = QPlainTextEdit("SELECT * FROM sqlite_master")
        self._statement_editor.setFixedHeight(90)

        self._feedback = QLabel()
        self._feedback.setTextFormat(Qt.PlainText)
        self._feedback.setWordWrap(True)
        execute_button = QPushButton("Выполнить")
        execute_button.setDefault(True)
        execute_button.clicked.connect(self._execute_statement)

        controls = QHBoxLayout()
        controls.addWidget(self._feedback, 1)
        controls.addWidget(execute_button)

        self._result_view = QTableView()
        self._result_view.setModel(self._result_model)
        self._result_view.horizontalHeader().setResizeContentsPrecision(100)
        close_buttons = QDialogButtonBox(QDialogButtonBox.Close)
        close_buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Введите SQL-запрос:"))
        layout.addWidget(self._statement_editor)
        layout.addLayout(controls)
        layout.addWidget(self._result_view, 1)
        layout.addWidget(close_buttons)

    def _execute_statement(self) -> None:
        statement = self._statement_editor.toPlainText().strip()
        if not statement or self._connection is None:
            return

        self.execution_requested.emit()
        if self._result_model.canFetchMore():
            detach_query(self._result_model)
        self._result_model.setQuery(statement, self._connection)
        error = self._result_model.lastError()
        if error.isValid():
            self._feedback.setText(f"Ошибка SQL: {error.text()}")
            return

        self._result_view.resizeColumnsToContents()
        self._display_row_count()

    def _display_row_count(self) -> None:
        self._feedback.setText(f"Результат: {row_count_text(self._result_model)}")

    def done(self, result_code: int) -> None:
        detach_query(self._result_model)
        self._connection = None
        super().done(result_code)
