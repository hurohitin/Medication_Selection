import os

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

import sys
import random
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QStackedWidget, QFrame
)
from PyQt6.QtCore import Qt, QTimer, QPointF
from PyQt6.QtGui import QColor, QBrush, QFont, QLinearGradient, QPalette, QPainter, QPen

from database import get_contraindications
from model import SymptomMatcher

STYLE_SHEET = """
QMainWindow { background-color: transparent; }
QWidget { 
    color: #CDD6F4; 
    font-family: "Segoe UI", Arial, sans-serif; 
    font-size: 23px; 
}
QPushButton {
    background-color: #89B4FA; color: #11111B; border: none;
    border-radius: 8px; padding: 14px; font-weight: bold; font-size: 23px;
}
QPushButton:hover { background-color: #B4BEFE; }
QPushButton:pressed { background-color: #74A8FA; }
QPushButton#btn_yes {
    background-color: #A6E3A1;
    color: #11111B;
    border: 3px solid #4FAF78;
    border-radius: 12px;
    font-weight: bold;
}
QPushButton#btn_yes:hover {
    background-color: #94E2D5;
    border: 3px solid #278B59;
}
QPushButton#btn_yes:pressed {
    background-color: #7BCB9A;
    border: 3px solid #1F7549;
}
QPushButton#btn_no {
    background-color: #F38BA8;
    color: #11111B;
    border: 3px solid #D94F78;
    border-radius: 12px;
    font-weight: bold;
}
QPushButton#btn_no:hover {
    background-color: #EBA0B5;
    border: 3px solid #C93662;
}
QPushButton#btn_no:pressed {
    background-color: #DF7898;
    border: 3px solid #A92B50;
}

/* ЗЕЛЕНАЯ КНОПКА (фон зеленый, текст белый) */
QPushButton#btn_restart { 
    background-color: #2ECC71; 
    color: #FFFFFF; 
    border: none; 
    font-weight: bold;
    border-radius: 8px;
    padding: 14px;
}
QPushButton#btn_restart:hover { 
    background-color: #27AE60; 
}

/* КРАСНАЯ КНОПКА (фон красный, текст белый) */
QPushButton#btn_exit { 
    background-color: #E74C3C; 
    color: #FFFFFF; 
    border: none; 
    font-weight: bold;
    border-radius: 8px;
    padding: 14px;
}
QPushButton#btn_exit:hover { 
    background-color: #C0392B; 
}

QTableWidget {
    background-color: rgba(24, 24, 37, 220);
    border: 1px solid #45475A;
    border-radius: 12px;
    gridline-color: transparent;
    selection-background-color: transparent;
    outline: 0;
    font-size: 23px;
}
QTableWidget::item { 
    padding: 15px; 
    border-bottom: 1px solid #313244;
}
QTableWidget::item:hover { background-color: #313244; }
QHeaderView::section {
    background-color: rgba(49, 50, 68, 230);
    color: #89B4FA;
    padding: 15px;
    border: none;
    border-top-left-radius: 12px;
    border-top-right-radius: 12px;
    font-weight: bold;
    font-size: 23px;
}
QLabel#warning {
    color: #F38BA8; font-weight: bold; background-color: rgba(42, 31, 34, 230);
    padding: 12px; border-radius: 8px;
    font-size: 23px;
}
QLabel#question { 
    font-size: 23px; 
    font-weight: bold; 
    color: #CDD6F4; 
}
QLineEdit {
    background-color: #313244; border: 1px solid #45475A;
    border-radius: 8px; padding: 12px; color: #CDD6F4;
    font-size: 23px;
}
QLineEdit:focus { border: 2px solid #89B4FA; }
QLabel#explain {
    color: #A6ADC8; font-style: italic; padding: 10px;
    background-color: rgba(49, 50, 68, 230); border-radius: 8px;
    font-size: 23px;
}
"""


class AnimatedBackgroundWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_pills)
        self.timer.start(30)

        self.pills = []
        self._init_pills()

    def _init_pills(self):
        for _ in range(15):
            x = random.randint(0, 900)
            y = random.randint(0, 800)
            radius = random.randint(15, 60)
            dx = random.uniform(-0.5, 0.5)
            dy = random.uniform(-0.5, 0.5)
            color = QColor(137, 180, 250, random.randint(30, 80))
            self.pills.append({"x": x, "y": y, "r": radius, "dx": dx, "dy": dy, "color": color})

    def update_pills(self):
        for pill in self.pills:
            pill["x"] += pill["dx"]
            pill["y"] += pill["dy"]

            if pill["x"] < 0 or pill["x"] > self.width():
                pill["dx"] *= -1
            if pill["y"] < 0 or pill["y"] > self.height():
                pill["dy"] *= -1
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0.0, QColor("#1E1E2E"))
        gradient.setColorAt(0.5, QColor("#2B2D42"))
        gradient.setColorAt(1.0, QColor("#181825"))
        painter.fillRect(self.rect(), gradient)

        for pill in self.pills:
            painter.setBrush(QBrush(pill["color"]))
            painter.setPen(QPen(Qt.PenStyle.NoPen))
            painter.drawEllipse(QPointF(pill["x"], pill["y"]), pill["r"], pill["r"])


class WelcomeScreen(QWidget):
    def __init__(self, on_continue):
        super().__init__()
        self.on_continue = on_continue
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(20)

        icon = QLabel("<h1>+</h1>")
        icon.setFont(QFont("Segoe UI", 180, QFont.Weight.Bold))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("color: #89B4FA; margin-bottom: -40px;")
        layout.addWidget(icon)

        title = QLabel("MedFinder")
        title.setFont(QFont("Segoe UI", 96, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #89B4FA;")
        layout.addWidget(title)

        desc = QLabel(
            "Умный подбор лекарств по вашим симптомам.\n"
            "Ответьте на несколько вопросов, и мы подберём\n"
            "безопасные препараты с учётом ваших особенностей."
        )
        desc.setFont(QFont("Segoe UI", 23))
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setStyleSheet("color: #A6ADC8; line-height: 1.6;")
        layout.addWidget(desc)

        btn_start = QPushButton("Начать")
        btn_start.setFixedWidth(300)
        btn_start.setMinimumHeight(60)
        btn_start.setStyleSheet("""
            QPushButton {
                background-color: #89B4FA;
                border-radius: 30px;
                font-size: 23px;
            }
            QPushButton:hover {
                background-color: #B4BEFE;
            }
        """)
        btn_start.clicked.connect(self.on_continue)
        layout.addWidget(btn_start, alignment=Qt.AlignmentFlag.AlignCenter)

        warning = QLabel("ВНИМАНИЕ: Приложение не является медицинским изделием.\nПроконсультируйтесь с врачом.")
        warning.setFont(QFont("Segoe UI", 23))
        warning.setAlignment(Qt.AlignmentFlag.AlignCenter)
        warning.setStyleSheet("""
            QLabel {
                color: #F5A6B8;
                background-color: rgba(243, 139, 168, 28);
                border: 1px solid rgba(243, 139, 168, 150);
                border-left: 5px solid #F38BA8;
                border-radius: 12px;
                padding: 14px 22px;
                margin-top: 20px;
                font-size: 18px;
            }
        """)
        layout.addWidget(warning)


class QuestionnaireScreen(QWidget):
    def __init__(self, on_finish):
        super().__init__()
        self.on_finish = on_finish
        self.current_q = 0
        self.answers = {}

        self.questions = [
            ("Беспокоит ли вас головная боль?", "головная боль"),
            ("Есть ли у вас повышенная температура?", "температура"),
            ("Беспокоит ли боль в горле?", "боль в горле"),
            ("Есть ли у вас кашель?", "кашель"),
            ("Заложен ли у вас нос (насморк)?", "насморк"),
            ("Беспокоит ли вас тошнота?", "тошнота"),
            ("Есть ли у вас боль в животе?", "боль в животе"),
            ("Беспокоит ли вас бессонница?", "бессонница"),
            ("Чувствуете ли вы тревогу?", "тревога"),
            ("Есть ли у вас боль в мышцах или суставах?", "мышечная боль"),
        ]
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setStyleSheet("background-color: rgba(49, 50, 68, 230); border-radius: 15px;")
        card.setFixedWidth(800)
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(30)
        card_layout.setContentsMargins(40, 40, 40, 40)

        self.progress_label = QLabel("")
        self.progress_label.setStyleSheet("color: #A6ADC8; font-size: 23px;")
        card_layout.addWidget(self.progress_label, alignment=Qt.AlignmentFlag.AlignRight)

        self.question_label = QLabel("")
        self.question_label.setObjectName("question")
        self.question_label.setWordWrap(True)
        self.question_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.question_label)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(20)

        self.btn_yes = QPushButton("Да")
        self.btn_yes.setObjectName("btn_yes")
        self.btn_yes.setMinimumHeight(70)
        self.btn_yes.clicked.connect(lambda: self._answer(True))

        self.btn_no = QPushButton("Нет")
        self.btn_no.setObjectName("btn_no")
        self.btn_no.setMinimumHeight(70)
        self.btn_no.clicked.connect(lambda: self._answer(False))

        btn_layout.addWidget(self.btn_yes)
        btn_layout.addWidget(self.btn_no)
        card_layout.addLayout(btn_layout)

        layout.addWidget(card)
        self._update_question()

    def _update_question(self):
        if self.current_q < len(self.questions):
            q_text, _ = self.questions[self.current_q]
            self.question_label.setText(q_text)
            self.progress_label.setText(f"Вопрос {self.current_q + 1} из {len(self.questions)}")
        else:
            self._finish()

    def _answer(self, is_yes):
        _, symptom_str = self.questions[self.current_q]
        self.answers[symptom_str] = is_yes
        self.current_q += 1
        self._update_question()

    def _finish(self):
        selected = [s for s, a in self.answers.items() if a]
        self.on_finish(", ".join(selected))


class ExtraContraScreen(QWidget):
    def __init__(self, on_finish):
        super().__init__()
        self.on_finish = on_finish
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setStyleSheet("background-color: rgba(49, 50, 68, 230); border-radius: 15px;")
        card.setFixedWidth(700)
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(20)
        card_layout.setContentsMargins(40, 40, 40, 40)

        title = QLabel("Дополнительная информация")
        title.setFont(QFont("Segoe UI", 23, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #89B4FA;")
        card_layout.addWidget(title)

        lbl_sym = QLabel("Симптомы, которых не было в анкете:")
        lbl_sym.setStyleSheet("color: #A6ADC8; margin-top: 10px; font-size: 23px;")
        card_layout.addWidget(lbl_sym)

        self.symptoms_input = QLineEdit()
        self.symptoms_input.setPlaceholderText("Например: головокружение, зуд кожи")
        self.symptoms_input.setMinimumHeight(50)
        card_layout.addWidget(self.symptoms_input)

        lbl_contra = QLabel("Аллергии или хронические заболевания:")
        lbl_contra.setStyleSheet("color: #A6ADC8; margin-top: 10px; font-size: 23px;")
        card_layout.addWidget(lbl_contra)

        self.contra_input = QLineEdit()
        self.contra_input.setPlaceholderText("Например: аллергия на пенициллин")
        self.contra_input.setMinimumHeight(50)
        card_layout.addWidget(self.contra_input)

        btn = QPushButton("Продолжить")
        btn.setMinimumHeight(60)
        btn.setStyleSheet("""
            QPushButton {
                background-color: #89B4FA;
                color: #11111B;
                border: 3px solid #4C82C8;
                border-radius: 12px;
                padding: 12px 20px;
                font-weight: bold;
                font-size: 23px;
            }
            QPushButton:hover {
                background-color: #B4BEFE;
                border: 3px solid #356DB8;
            }
            QPushButton:pressed {
                background-color: #74A8FA;
                border: 3px solid #285A9E;
            }
        """)
        btn.clicked.connect(self._finish)
        card_layout.addWidget(btn)

        layout.addWidget(card)

    def _finish(self):
        extra_symptoms = self.symptoms_input.text().strip()
        extra_contra = self.contra_input.text().strip()
        self.on_finish(extra_symptoms, extra_contra)


class MainScreen(QWidget):
    def __init__(self, matcher, on_restart, on_exit):
        super().__init__()
        self.matcher = matcher
        self.on_restart = on_restart
        self.on_exit = on_exit
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(30, 30, 30, 30)

        header = QLabel("Рекомендованные препараты")
        header.setFont(QFont("Segoe UI", 56, QFont.Weight.Bold))
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setStyleSheet("color: #89B4FA; margin-bottom: 5px;")
        layout.addWidget(header)

        self.summary_symptoms = QLabel("")
        self.summary_symptoms.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.summary_symptoms.setStyleSheet("color: #A6ADC8; font-size: 23px;")
        layout.addWidget(self.summary_symptoms)

        self.summary_contra = QLabel("")
        self.summary_contra.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.summary_contra.setStyleSheet("color: #A6ADC8; font-size: 23px; margin-bottom: 10px;")
        layout.addWidget(self.summary_contra)

        self.result_table = QTableWidget()
        self.result_table.setColumnCount(1)
        self.result_table.setHorizontalHeaderLabels(["Название препарата"])

        self.result_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.result_table.verticalHeader().setVisible(False)
        self.result_table.setShowGrid(False)
        self.result_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.result_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        layout.addWidget(self.result_table)

        self.explain_label = QLabel("")
        self.explain_label.setObjectName("explain")
        self.explain_label.setWordWrap(True)
        self.explain_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.explain_label)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(20)

        self.btn_restart = QPushButton("Ввести данные заново")
        self.btn_restart.setObjectName("btn_restart")
        self.btn_restart.setMinimumHeight(60)
        self.btn_restart.setStyleSheet("""
            QPushButton {
                background-color: #2ECC71;
                color: #FFFFFF;
                border: 2px solid #27AE60;
                border-radius: 12px;
                padding: 14px 22px;
                font-weight: bold;
                font-size: 23px;
            }
            QPushButton:hover {
                background-color: #27AE60;
            }
            QPushButton:pressed {
                background-color: #219653;
            }
        """)
        self.btn_restart.clicked.connect(self.on_restart)

        self.btn_exit = QPushButton("Выйти")
        self.btn_exit.setObjectName("btn_exit")
        self.btn_exit.setMinimumHeight(60)
        self.btn_exit.setStyleSheet("""
            QPushButton {
                background-color: #E74C3C;
                color: #FFFFFF;
                border: 2px solid #C0392B;
                border-radius: 12px;
                padding: 14px 22px;
                font-weight: bold;
                font-size: 23px;
            }
            QPushButton:hover {
                background-color: #C0392B;
            }
            QPushButton:pressed {
                background-color: #A93226;
            }
        """)
        self.btn_exit.clicked.connect(self.on_exit)

        btn_layout.addWidget(self.btn_restart)
        btn_layout.addWidget(self.btn_exit)
        layout.addLayout(btn_layout)

        warning = QLabel("ВНИМАНИЕ: Это учебный прототип. Не является медицинской рекомендацией.")
        warning.setObjectName("warning")
        warning.setWordWrap(True)
        warning.setAlignment(Qt.AlignmentFlag.AlignCenter)
        warning.setStyleSheet("""
            QLabel {
                color: #F5A6B8;
                background-color: rgba(243, 139, 168, 28);
                border: 1px solid rgba(243, 139, 168, 150);
                border-left: 5px solid #F38BA8;
                border-radius: 12px;
                padding: 14px 22px;
                font-size: 18px;
                font-weight: 600;
            }
        """)
        layout.addWidget(warning)

    def load_results(self, symptoms_text, contra_text):
        all_symptoms = symptoms_text.strip()
        all_contra = contra_text.strip().lower()

        display_symptoms = all_symptoms if all_symptoms else "не указаны"
        self.summary_symptoms.setText(f"Симптомы: {display_symptoms}")

        display_contra = contra_text.strip() if contra_text.strip() else "не указаны"
        self.summary_contra.setText(f"Особенности: {display_contra}")

        if not all_symptoms:
            self.result_table.setRowCount(0)
            self.explain_label.setText("")
            QMessageBox.information(self, "Внимание", "Вы не выбрали и не ввели ни одного симптома.")
            return

        try:
            recommendations = self.matcher.find_drugs(all_symptoms, top_texts=30, top_drugs=15)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось получить рекомендации:\n{e}")
            return

        safe_drugs = []
        for rec in recommendations:
            drug = rec["drug_name"]
            drug_ru = rec["drug_name_ru"]

            is_safe = True
            if all_contra:
                drug_contras = get_contraindications(drug)
                for dc in drug_contras:
                    if dc.lower() in all_contra or all_contra in dc.lower():
                        is_safe = False
                        break

            if is_safe:
                safe_drugs.append(drug_ru)

        safe_drugs = safe_drugs[:5]

        if not safe_drugs:
            self.result_table.setRowCount(1)
            item = QTableWidgetItem("К сожалению, безопасных препаратов не найдено.")
            item.setForeground(QBrush(QColor("#F38BA8")))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.result_table.setItem(0, 0, item)
            self.explain_label.setText("")
            return

        self.result_table.setRowCount(len(safe_drugs))

        for row, drug_ru in enumerate(safe_drugs):
            item = QTableWidgetItem(drug_ru)
            item.setFont(QFont("Segoe UI", 23, QFont.Weight.Bold))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QBrush(QColor("#CDD6F4")))
            self.result_table.setItem(row, 0, item)

        self.result_table.resizeRowsToContents()

        explanation = (
            f"Пояснение: препараты подобраны на основе анализа ваших симптомов "
            f"({display_symptoms}). Из списка исключены лекарства, "
            f"которые могут быть опасны с учётом ваших особенностей."
        )
        self.explain_label.setText(explanation)


class DrugRecommenderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MedFinder — Подбор лекарств")
        self.setGeometry(100, 100, 1100, 900)

        self.background = AnimatedBackgroundWidget(self)
        self.setCentralWidget(self.background)

        bg_layout = QVBoxLayout(self.background)
        bg_layout.setContentsMargins(0, 0, 0, 0)

        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background: transparent;")
        bg_layout.addWidget(self.stack)

        self.welcome_screen = WelcomeScreen(self.start_questionnaire)
        self.stack.addWidget(self.welcome_screen)

        self.questionnaire_screen = QuestionnaireScreen(self.finish_questionnaire)
        self.stack.addWidget(self.questionnaire_screen)

        self.extra_screen = ExtraContraScreen(self.finish_extra)
        self.stack.addWidget(self.extra_screen)

        self.main_screen = None
        self.selected_symptoms = ""

        self.stack.setCurrentWidget(self.welcome_screen)

    def start_questionnaire(self):
        self.questionnaire_screen.current_q = 0
        self.questionnaire_screen.answers = {}
        self.questionnaire_screen._update_question()
        self.stack.setCurrentWidget(self.questionnaire_screen)

    def finish_questionnaire(self, symptoms):
        self.selected_symptoms = symptoms
        self.stack.setCurrentWidget(self.extra_screen)

    def finish_extra(self, extra_symptoms, extra_contra):
        combined_symptoms = self.selected_symptoms
        if extra_symptoms:
            if combined_symptoms:
                combined_symptoms += ", " + extra_symptoms
            else:
                combined_symptoms = extra_symptoms

        if self.main_screen is None:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            self.main_screen = MainScreen(SymptomMatcher(), self.restart_app, self.close)
            self.stack.addWidget(self.main_screen)
            QApplication.restoreOverrideCursor()

        self.main_screen.load_results(combined_symptoms, extra_contra)
        self.stack.setCurrentWidget(self.main_screen)

    def restart_app(self):
        self.stack.setCurrentWidget(self.welcome_screen)


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE_SHEET)
    window = DrugRecommenderApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()