from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMainWindow

from ui.main_layout import MainLayout


class MainWindow(QMainWindow):
    def __init__(self, db_session):
        super().__init__()
        self.db_session = db_session
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Конспектер")
        self.setGeometry(100, 100, 1600, 900)

        self.main_layout = MainLayout(self.db_session)
        self.setCentralWidget(self.main_layout)

        self.create_menu()

    def create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("Файл")

        new_action = QAction("Новая лекция", self)
        new_action.triggered.connect(self.main_layout.database_layout.new_lecture)
        file_menu.addAction(new_action)

        refresh_action = QAction("Обновить список", self)
        refresh_action.triggered.connect(self.main_layout.load_lectures)
        file_menu.addAction(refresh_action)