from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QListWidget,
                               QLineEdit, QPushButton, QLabel, QComboBox)
from PySide6.QtCore import Qt
from ui.database_layout import DatabaseLayout


class MainLayout(QWidget):
    def __init__(self, db_session):
        super().__init__()
        self.db_session = db_session
        self.init_ui()
        self.load_lectures()

    def init_ui(self):
        main_layout = QVBoxLayout(self)

        # Панель поиска
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по названию, предмету или содержанию...")
        self.search_input.textChanged.connect(self.search_lectures)

        self.sort_combo = QComboBox()
        self.sort_combo.addItems([
            "По дате (новые сначала)",
            "По дате (старые сначала)",
            "По названию (А-Я)",
            "По названию (Я-А)",
            "По предмету (А-Я)",
            "По предмету (Я-А)"
        ])
        self.sort_combo.currentIndexChanged.connect(self.load_lectures)

        clear_btn = QPushButton("Очистить")
        clear_btn.clicked.connect(self.clear_search)

        search_layout.addWidget(QLabel("Сортировка:"))
        search_layout.addWidget(self.sort_combo)

        search_layout.addWidget(QLabel("Поиск:"))
        search_layout.addWidget(self.search_input, 1)
        search_layout.addWidget(clear_btn)

        # Основная область
        content_layout = QHBoxLayout()

        # Левая панель - список
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.addWidget(QLabel("Лекции:"))

        self.lectures_list = QListWidget()
        self.lectures_list.currentRowChanged.connect(self.on_lecture_selected)
        left_layout.addWidget(self.lectures_list, 1)

        # Правая панель - редактор
        self.database_layout = DatabaseLayout(self.db_session)
        self.database_layout.parent_layout = self

        content_layout.addWidget(left_panel, 1)
        content_layout.addWidget(self.database_layout, 2)

        main_layout.addLayout(search_layout)
        main_layout.addLayout(content_layout, 1)

    def clear_search(self):
        self.search_input.clear()
        self.load_lectures()

    def search_lectures(self):
        query = self.search_input.text().strip()

        from database.models import Lecture
        from sqlalchemy import asc, desc

        if query:
            lectures = self.db_session.query(Lecture).filter(
                Lecture.title.ilike(f"%{query}%") |
                Lecture.subject.ilike(f"%{query}%") |
                Lecture.content.ilike(f"%{query}%")
            ).all()
        else:
            lectures = self.db_session.query(Lecture).all()

        # Применяем сортировку и избранные вверху
        sort_option = self.sort_combo.currentIndex()

        if sort_option == 0:  # новые сначала
            lectures.sort(key=lambda x: x.id, reverse=True)
        elif sort_option == 1:  # старые сначала
            lectures.sort(key=lambda x: x.id)
        elif sort_option == 2:  # название А-Я
            lectures.sort(key=lambda x: x.title or "")
        elif sort_option == 3:  # название Я-А
            lectures.sort(key=lambda x: x.title or "", reverse=True)
        elif sort_option == 4:  # предмет А-Я
            lectures.sort(key=lambda x: x.subject or "")
        elif sort_option == 5:  # предмет Я-А
            lectures.sort(key=lambda x: x.subject or "", reverse=True)

        # Избранные вверху
        favorite_lectures = [l for l in lectures if l.is_favourite]
        other_lectures = [l for l in lectures if not l.is_favourite]

        sorted_lectures = favorite_lectures + other_lectures
        self.update_lectures_list(sorted_lectures)

    def load_lectures(self):
        from database.models import Lecture
        from sqlalchemy import asc, desc

        # Определяем порядок сортировки
        sort_option = self.sort_combo.currentIndex()

        query = self.db_session.query(Lecture)

        if sort_option == 0:  # новые сначала
            lectures = query.order_by(desc(Lecture.id)).all()
        elif sort_option == 1:  # старые сначала
            lectures = query.order_by(asc(Lecture.id)).all()
        elif sort_option == 2:  # название А-Я
            lectures = query.order_by(asc(Lecture.title)).all()
        elif sort_option == 3:  # название Я-А
            lectures = query.order_by(desc(Lecture.title)).all()
        elif sort_option == 4:  # предмет А-Я
            lectures = query.order_by(asc(Lecture.subject)).all()
        elif sort_option == 5:  # предмет Я-А
            lectures = query.order_by(desc(Lecture.subject)).all()

        # Избранные вверху независимо от сортировки
        favorite_lectures = [l for l in lectures if l.is_favourite]
        other_lectures = [l for l in lectures if not l.is_favourite]

        sorted_lectures = favorite_lectures + other_lectures
        self.update_lectures_list(sorted_lectures)

    def update_lectures_list(self, lectures):
        self.lectures_list.clear()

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
            self.database_layout.new_lecture()
            return

        lecture_id = self.lectures_list.item(row).data(Qt.UserRole)
        from database.models import Lecture
        lecture = self.db_session.query(Lecture).get(lecture_id)
        self.database_layout.load_lecture(lecture)

    def on_lecture_updated(self):
        self.load_lectures()