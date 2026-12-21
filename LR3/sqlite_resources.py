# Подготовка демонстрационной БД и общие функции для моделей Qt SQL

import sqlite3
from contextlib import closing
from pathlib import Path

from PyQt5.QtSql import QSqlQuery, QSqlQueryModel


DEMO_DATABASE = Path(__file__).resolve().with_name("shop_demo.sqlite3")

SHOP_TABLES = """
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    role TEXT DEFAULT 'user'
);

CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    price REAL NOT NULL,
    stock INTEGER DEFAULT 0
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    product_id INTEGER,
    quantity INTEGER NOT NULL,
    order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id),
    FOREIGN KEY (product_id) REFERENCES products (id)
);
"""

SHOP_OBJECTS = """
CREATE INDEX idx_orders_user ON orders (user_id);

CREATE VIEW order_details AS
SELECT o.id, u.name AS customer, p.title AS product,
       o.quantity, o.quantity * p.price AS total
FROM orders o
JOIN users u ON u.id = o.user_id
JOIN products p ON p.id = o.product_id;

CREATE TRIGGER decrease_stock AFTER INSERT ON orders
BEGIN
    UPDATE products SET stock = stock - NEW.quantity WHERE id = NEW.product_id;
END;
"""


def rebuild_demo_database(target: Path) -> None:
    """Готовит данные в памяти и записывает их в демонстрационный файл через SQLite."""
    with closing(sqlite3.connect(":memory:")) as seed:
        seed.executescript(SHOP_TABLES)
        seed.executemany(
            "INSERT INTO users (name, email, role) VALUES (?, ?, ?)",
            [
                ("Иван Иванов", "ivan@example.com", "admin"),
                ("Анна Смирнова", "anna@example.com", "user"),
                ("Петр Петров", "petr@example.com", "user"),
                ("Елена Сидорова", "elena@example.com", "manager"),
            ],
        )
        seed.executemany(
            "INSERT INTO products (title, price, stock) VALUES (?, ?, ?)",
            [
                ("Ноутбук", 75000.00, 10),
                ("Смартфон", 45000.50, 25),
                ("Беспроводные наушники", 8900.00, 50),
                ("Клавиатура", 3500.00, 15),
            ],
        )
        seed.executemany(
            "INSERT INTO orders (user_id, product_id, quantity) VALUES (?, ?, ?)",
            [(1, 1, 1), (2, 2, 2), (3, 3, 1), (2, 4, 1)],
        )
        # Триггер применяется к заказам, добавленным после заполнения базы
        seed.executescript(SHOP_OBJECTS)

        with closing(sqlite3.connect(target)) as destination:
            seed.backup(destination, progress=_check_backup_progress)


def _check_backup_progress(status: int, _remaining: int, _total: int) -> None:
    if status in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
        raise sqlite3.OperationalError("Демонстрационная БД занята другим соединением.")


def sql_identifier(identifier: str) -> str:
    """Заключает имя объекта SQLite в двойные кавычки."""
    escaped = identifier.replace('"', '""')
    return f'"{escaped}"'


def sql_text_literal(value: str) -> str:
    """Формирует строковый литерал SQLite для подписи результата."""
    escaped = value.replace("'", "''")
    return f"'{escaped}'"


def detach_query(model: QSqlQueryModel) -> None:
    """Освобождает запрос модели до удаления соединения Qt SQL."""
    model.clear()
    model.setQuery(QSqlQuery())


def row_count_text(model: QSqlQueryModel) -> str:
    count = model.rowCount()
    if model.columnCount() and model.canFetchMore():
        return f"загружено строк — {count}"
    return f"строк — {count}"
