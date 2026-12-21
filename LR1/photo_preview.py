# Лабораторная работа №1
import sys
from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImageReader, QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


PHOTO_FILENAME = "kotor.jpeg"
PREVIEW_LIMIT = 300


class PhotoPreviewWindow(QWidget):
    def __init__(self, default_photo: Path) -> None:
        super().__init__()
        self._default_photo = default_photo
        self._browse_directory = default_photo.parent
        self._configure_window()

    def _configure_window(self) -> None:
        self.setWindowTitle("Замена текста на картинку в PyQt5")
        self.resize(400, 400)

        column = QVBoxLayout(self)

        self._display = QLabel("Нажмите кнопку, чтобы показать картинку", self)
        self._display.setAlignment(Qt.AlignCenter)
        column.addWidget(self._display)

        buttons = QHBoxLayout()
        column.addLayout(buttons)

        self._show_button = QPushButton("Показать картинку", self)
        self._show_button.clicked.connect(self._show_default_photo)
        buttons.addWidget(self._show_button)

        choose_button = QPushButton("Выбрать изображение…", self)
        choose_button.clicked.connect(self._choose_photo)
        buttons.addWidget(choose_button)

    def _show_default_photo(self) -> None:
        if self._display_photo(self._default_photo):
            self._show_button.setEnabled(False)

    def _choose_photo(self) -> None:
        patterns = " ".join(
            f"*.{bytes(image_format).decode('ascii')}"
            for image_format in QImageReader.supportedImageFormats()
        )
        selected_file, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите изображение",
            str(self._browse_directory),
            f"Изображения ({patterns});;Все файлы (*)",
        )
        if not selected_file:
            return

        photo_file = Path(selected_file)
        if self._display_photo(photo_file):
            self._browse_directory = photo_file.parent

    def _display_photo(self, photo_file: Path) -> bool:
        photo = QPixmap(str(photo_file))
        if photo.isNull():
            QMessageBox.warning(
                self,
                "Ошибка загрузки",
                f"Не удалось открыть «{photo_file.name}» как изображение.",
            )
            return False

        preview = photo.scaled(
            PREVIEW_LIMIT,
            PREVIEW_LIMIT,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self._display.setPixmap(preview)
        return True


def run_preview(arguments: list[str]) -> int:
    app = QApplication(arguments)
    photo_file = Path(__file__).resolve().with_name(PHOTO_FILENAME)
    window = PhotoPreviewWindow(photo_file)
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(run_preview(sys.argv))
