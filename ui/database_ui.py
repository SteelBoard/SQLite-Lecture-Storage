from PySide6.QtWidgets import QWidget, QVBoxLayout, QFormLayout, QLineEdit, QCheckBox, QLabel, QTextEdit, QHBoxLayout, \
    QPushButton, QMessageBox


class DatabaseLayout(QWidget):
    def __init__(self, db_session):
        super().__init__()
        self.db_session = db_session
        self.current_lecture = None
        self.parent_layout = None  # для связи с MainLayout
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Основные поля
        form_layout = QFormLayout()

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Введите название лекции")
        form_layout.addRow("Название:", self.title_input)

        self.subject_input = QLineEdit()
        self.subject_input.setPlaceholderText("Название предмета")
        form_layout.addRow("Предмет:", self.subject_input)

        self.desc_input = QLineEdit()
        self.desc_input.setPlaceholderText("Краткое описание")
        form_layout.addRow("Описание:", self.desc_input)

        layout.addLayout(form_layout)

        # Чекбокс избранного
        self.favorite_check = QCheckBox("Избранная лекция")
        layout.addWidget(self.favorite_check)

        # Контент
        layout.addWidget(QLabel("Содержание:"))
        self.content_edit = QTextEdit()
        self.content_edit.setPlaceholderText("Текст лекции...")
        self.content_edit.textChanged.connect(self.update_word_count)
        layout.addWidget(self.content_edit, 1)

        # Статистика
        stats_layout = QHBoxLayout()
        self.word_count_label = QLabel("Слов: 0")
        stats_layout.addWidget(self.word_count_label)
        stats_layout.addStretch()
        layout.addLayout(stats_layout)

        # Кнопки
        button_layout = QHBoxLayout()
        self.save_btn = QPushButton("Сохранить")
        self.save_btn.clicked.connect(self.save_lecture)
        self.new_btn = QPushButton("Новая")
        self.new_btn.clicked.connect(self.new_lecture)
        self.delete_btn = QPushButton("Удалить")
        self.delete_btn.clicked.connect(self.delete_lecture)

        button_layout.addWidget(self.save_btn)
        button_layout.addWidget(self.new_btn)
        button_layout.addWidget(self.delete_btn)
        button_layout.addStretch()
        layout.addLayout(button_layout)

    def load_lecture(self, lecture):
        self.current_lecture = lecture
        self.title_input.setText(lecture.title or "")
        self.subject_input.setText(lecture.subject or "")
        self.desc_input.setText(lecture.short_description or "")
        self.content_edit.setPlainText(lecture.content or "")
        self.favorite_check.setChecked(lecture.is_favourite or False)
        self.update_word_count()

    def new_lecture(self):
        self.current_lecture = None
        self.title_input.clear()
        self.subject_input.clear()
        self.desc_input.clear()
        self.content_edit.clear()
        self.favorite_check.setChecked(False)
        self.update_word_count()

    def update_word_count(self):
        text = self.content_edit.toPlainText()
        words = len(text.split())
        self.word_count_label.setText(f"Слов: {words}")

    def save_lecture(self):
        if not self.validate():
            return

        lecture_data = {
            'title': self.title_input.text().strip(),
            'subject': self.subject_input.text().strip() or None,
            'short_description': self.desc_input.text().strip() or None,
            'content': self.content_edit.toPlainText().strip(),
            'word_count': len(self.content_edit.toPlainText().split()),
            'is_favourite': self.favorite_check.isChecked()
        }

        try:
            if self.current_lecture:
                for key, value in lecture_data.items():
                    setattr(self.current_lecture, key, value)
            else:
                from database.models import Lecture
                new_lecture = Lecture(**lecture_data)
                self.db_session.add(new_lecture)
                self.current_lecture = new_lecture

            self.db_session.commit()
            QMessageBox.information(self, "Успех", "Лекция сохранена!")
            if self.parent_layout:
                self.parent_layout.on_lecture_updated()

        except Exception as e:
            self.db_session.rollback()
            QMessageBox.critical(self, "Ошибка", f"Ошибка: {str(e)}")

    def delete_lecture(self):
        if not self.current_lecture:
            return

        reply = QMessageBox.question(
            self, "Подтверждение",
            "Удалить эту лекцию?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            try:
                self.db_session.delete(self.current_lecture)
                self.db_session.commit()
                self.new_lecture()
                QMessageBox.information(self, "Успех", "Лекция удалена!")
                if self.parent_layout:
                    self.parent_layout.on_lecture_updated()
            except Exception as e:
                self.db_session.rollback()
                QMessageBox.critical(self, "Ошибка", f"Ошибка: {str(e)}")

    def validate(self):
        if not self.title_input.text().strip():
            QMessageBox.warning(self, "Ошибка", "Введите название")
            return False
        if not self.content_edit.toPlainText().strip():
            QMessageBox.warning(self, "Ошибка", "Введите содержание")
            return False
        return True

