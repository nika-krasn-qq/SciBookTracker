# Точка входа. Запуск: python main.py

import asyncio
import sys

from PySide6.QtWidgets import QApplication
from qasync import QEventLoop

from async_functions import run_db
from database import Database
from gui import CATALOG_FILE, DB_FILE, MainWindow


def main():
    app = QApplication(sys.argv)
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    db = Database(str(DB_FILE))
    window = MainWindow(db)
    with loop:
        loop.run_until_complete(run_db(db.import_catalog, str(CATALOG_FILE)))
        loop.run_until_complete(window.refresh_all())
        window.show()
        loop.run_forever()


if __name__ == "__main__":
    main()
