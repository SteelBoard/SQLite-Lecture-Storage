import base64
import re
from datetime import datetime
from io import BytesIO

from PySide6.QtGui import QTextDocument, QPageSize
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtWidgets import QWidget, QVBoxLayout, QFormLayout, QLineEdit, QCheckBox, QLabel, QTextEdit, QHBoxLayout, \
    QPushButton, QMessageBox
import markdown
from matplotlib import pyplot as plt


class DatabaseLayout(QWidget):
    def __init__(self, db_session):
        super().__init__()
        self.db_session = db_session
        self.current_lecture = None
        self.parent_layout = None  # для связи с MainLayout
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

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
        # Добавить кнопку экспорта
        self.export_btn = QPushButton("Экспорт в PDF")
        self.export_btn.clicked.connect(self.export_to_pdf)
        button_layout.addWidget(self.export_btn)  # добавить в layout с кнопками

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

    def export_to_pdf(self):
        if not self.current_lecture and not self.title_input.text():
            QMessageBox.warning(self, "Ошибка", "Нет данных для экспорта")
            return

        from PySide6.QtWidgets import QFileDialog
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить как PDF",
            f"{self.title_input.text() or 'lecture'}.pdf",
            "PDF Files (*.pdf)"
        )

        if file_path:
            try:
                printer = QPrinter()
                printer.setOutputFormat(QPrinter.PdfFormat)
                printer.setOutputFileName(file_path)

                document = QTextDocument()

                md_content = self.content_edit.toPlainText()

                # Функция для рендеринга формулы в base64
                def render_formula(formula, is_inline=True):
                    try:
                        # Меньший размер для inline формул
                        if is_inline:
                            fig = plt.figure(figsize=(2, 0.4))  # уменьшил размер
                            plt.axis('off')
                            plt.text(0.5, 0.5, f'${formula}$', fontsize=10, ha='center', va='center')  # уменьшил шрифт
                        else:
                            # Блочные формулы - больше, но не гигантские
                            fig = plt.figure(figsize=(6, 1.0))
                            plt.axis('off')
                            plt.text(0.5, 0.5, f'${formula}$', fontsize=12, ha='center', va='center')

                        buf = BytesIO()
                        plt.savefig(buf, format='png', dpi=150, bbox_inches='tight', pad_inches=0.1)
                        plt.close(fig)

                        buf.seek(0)
                        image_base64 = base64.b64encode(buf.read()).decode('utf-8')

                        # Разные стили для inline и блочных формул
                        if is_inline:
                            return f'<img src="data:image/png;base64,{image_base64}" style="vertical-align: -0.2em; height: 0.8em; display: inline; margin: 0 2px;">'
                        else:
                            return f'<div style="text-align: left; margin: 10px 0;"><img src="data:image/png;base64,{image_base64}" style="height: 1.2em;"></div>'
                    except Exception as e:
                        # Fallback - текстовая замена с правильным выравниванием
                        if is_inline:
                            return f'<span style="font-family: monospace; background: #f5f5f5; padding: 1px 4px; font-size: 0.9em; vertical-align: -0.1em;">{formula}</span>'
                        else:
                            return f'<div style="text-align: left; margin: 10px 0;"><code style="background: #f5f5f5; padding: 5px 10px; font-size: 1em;">{formula}</code></div>'
                # Заменяем формулы на изображения
                def replace_formulas(match):
                    formula = match.group(1).strip()
                    is_inline = match.group(0).startswith('$') and not match.group(0).startswith('$$')
                    return render_formula(formula, is_inline)

                # Обрабатываем формулы
                md_content = re.sub(r'\$\$(.*?)\$\$', replace_formulas, md_content, flags=re.DOTALL)
                md_content = re.sub(r'\$(.*?)\$', replace_formulas, md_content)

                html_content = markdown.markdown(md_content, extensions=['extra', 'tables'])

                full_html = f"""
                <html>
                <head>
                    <style>
                        body {{ 
                            font-family: Arial, sans-serif; 
                            margin: 40px;
                            font-size: 14pt;
                            line-height: 1.6;
                        }}
                        h1 {{ 
                            font-size: 28pt; 
                            font-weight: bold; 
                            margin-bottom: 20px;
                            text-align: center;
                            border-bottom: 2px solid #333;
                            padding-bottom: 10px;
                        }}
                        h2 {{ 
                            font-size: 24pt; 
                            margin-top: 30px;
                            margin-bottom: 15px;
                            color: #444;
                        }}
                        h3 {{ 
                            font-size: 20pt; 
                            margin-top: 25px;
                            margin-bottom: 10px;
                            color: #555;
                        }}
                        p {{ 
                            font-size: 14pt; 
                            line-height: 1.8;
                            margin-bottom: 15px;
                        }}
                        ul, ol {{
                            font-size: 14pt;
                            line-height: 1.8;
                            margin-left: 30px;
                            margin-bottom: 20px;
                        }}
                        li {{
                            margin-bottom: 8px;
                        }}
                        strong, b {{
                            font-weight: bold;
                        }}
                        em, i {{
                            font-style: italic;
                        }}
                        code {{
                            background-color: #f5f5f5;
                            padding: 2px 6px;
                            border-radius: 3px;
                            font-family: 'Courier New', monospace;
                            font-size: 12pt;
                        }}
                        pre {{
                            background-color: #f5f5f5;
                            padding: 15px;
                            border-radius: 5px;
                            overflow-x: auto;
                            font-family: 'Courier New', monospace;
                            font-size: 12pt;
                            line-height: 1.4;
                        }}
                        blockquote {{
                            border-left: 4px solid #ccc;
                            margin: 20px 0;
                            padding-left: 20px;
                            font-style: italic;
                            color: #666;
                        }}
                        table {{
                            border-collapse: collapse;
                            width: 100%;
                            margin: 20px 0;
                        }}
                        th, td {{
                            border: 1px solid #ddd;
                            padding: 12px;
                            text-align: left;
                        }}
                        th {{
                            background-color: #f5f5f5;
                            font-weight: bold;
                        }}
                        .math {{
                            font-family: 'Times New Roman', serif;
                            font-style: italic;
                        }}
                        .metadata {{ 
                            font-size: 12pt; 
                            color: #999; 
                            margin-top: 50px;
                            border-top: 1px solid #ccc;
                            padding-top: 10px;
                        }}
                    </style>
                </head>
                <body>
                    <h1>{self.title_input.text() or 'Без названия'}</h1>
                    <p><strong>Предмет:</strong> {self.subject_input.text() or 'Не указан'}</p>
                    <p><strong>Описание:</strong> {self.desc_input.text() or ''}</p>
                    {html_content}
                    <div class="metadata">Экспортировано: {datetime.now().strftime('%d.%m.%Y %H:%M')}</div>
                </body>
                </html>
                """

                document.setHtml(full_html)
                document.print_(printer)

                QMessageBox.information(self, "Успех", f"PDF сохранен в:\n{file_path}")

            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка экспорта: {str(e)}")