"""Entry point: creates the history table and launches the graphical interface."""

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