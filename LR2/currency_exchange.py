# Лабораторная работа №2

import sys
from PyQt5.QtWidgets import QApplication, QFormLayout, QLabel, QLineEdit, QWidget

# Курс валют
RUBLES_PER_UNIT = {"RUB": 1.0, "USD": 83.23, "EUR": 89.15}


class ExchangeWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._refreshing_fields = False
        self._amount_fields = {}
        self._build_form()

    def _build_form(self) -> None:
        self.setWindowTitle("Связанные данные (Валюты)")
        self.resize(350, 200)
        form = QFormLayout(self)

        rows = (
            ("RUB", "Рубли", "100,0"),
            ("USD", "Доллары", "1,2"),
            ("EUR", "Евро", "1,12"),
        )
        for code, label, initial_text in rows:
            field = QLineEdit(initial_text)
            self._amount_fields[code] = field
            form.addRow(QLabel(f"<b>{label} ({code}):</b>"), field)
            field.textChanged.connect(
                lambda text, currency=code: self._refresh_amounts(text, origin=currency)
            )

    def _refresh_amounts(self, entered_text: str, *, origin: str) -> None:
        if self._refreshing_fields:
            return

        normalized_text = entered_text.replace(",", ".")
        try:
            ruble_amount = (
                float(normalized_text) * RUBLES_PER_UNIT[origin]
                if normalized_text
                else None
            )
        except ValueError:
            return

        # Программное обновление полей тоже вызывает textChanged
        self._refreshing_fields = True
        try:
            for code, field in self._amount_fields.items():
                if code == origin:
                    continue
                if ruble_amount is None:
                    field.clear()
                else:
                    amount = ruble_amount / RUBLES_PER_UNIT[code]
                    field.setText(f"{amount:.2f}".replace(".", ","))
        finally:
            self._refreshing_fields = False


def run_converter() -> int:
    application = QApplication(sys.argv)
    window = ExchangeWindow()
    window.show()
    return application.exec_()


if __name__ == "__main__":
    sys.exit(run_converter())
