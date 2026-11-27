"""Точка входу: створення таблиці історії і запуск графічного інтерфейсу."""

from database.operations import init_db
from gui.app import App


def main() -> None:
    try:
        init_db()
    except Exception:
        pass
    App().mainloop()

if __name__ == "__main__":
    main()