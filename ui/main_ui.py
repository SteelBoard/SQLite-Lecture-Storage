from PySide6.QtWidgets import QWidget, QHBoxLayout, QListWidget
from PySide6.QtCore import Qt
from ui.database_ui import DatabaseLayout


class MainLayout(QWidget):
    def __init__(self, db_session):
        super().__init__()
        self.db_session = db_session
        self.init_ui()
        self.load_lectures()

    def init_ui(self):
        layout = QHBoxLayout(self)

        self.lectures_list = QListWidget()
        self.lectures_list.currentRowChanged.connect(self.on_lecture_selected)
        layout.addWidget(self.lectures_list, 1)

        self.database_layout = DatabaseLayout(self.db_session)
        self.database_layout.parent_layout = self  # устанавливаем связь
        layout.addWidget(self.database_layout, 2)

    def load_lectures(self):
        self.lectures_list.clear()
        from database.models import Lecture
        lectures = self.db_session.query(Lecture).all()

        for lecture in lectures:
            item_text = f"{lecture.title}"
            if lecture.subject:
                item_text += f" ({lecture.subject})"
            if lecture.is_favourite:
                item_text = "⭐ " + item_text

            self.lectures_list.addItem(item_text)
            self.lectures_list.item(self.lectures_list.count() - 1).setData(Qt.UserRole, lecture.id)

    def on_lecture_selected(self, row):
        if row == -1:
            return

        lecture_id = self.lectures_list.item(row).data(Qt.UserRole)
        from database.models import Lecture
        lecture = self.db_session.query(Lecture).get(lecture_id)
        self.database_layout.load_lecture(lecture)

    def on_lecture_updated(self):
        """Обновляет список после сохранения лекции"""
        self.load_lectures()

    def on_lecture_selected(self, row):
        if row == -1:
            self.database_layout.new_lecture()  # очищаем форму при снятии выделения
            return

        lecture_id = self.lectures_list.item(row).data(Qt.UserRole)
        from database.models import Lecture
        lecture = self.db_session.query(Lecture).get(lecture_id)
        self.database_layout.load_lecture(lecture)