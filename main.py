import sys
from PySide6.QtWidgets import QApplication
from database.database import Database
from ui.main_ui import MainLayout


def main():
    app = QApplication(sys.argv)

    db = Database()
    db.init_database()
    session = db.get_session()

    window = MainLayout(session)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()