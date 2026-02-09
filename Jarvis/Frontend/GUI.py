from PyQt5.QtWidgets import (QApplication, QMainWindow, QTextEdit, QStackedWidget, 
                             QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QFrame, QLabel, QSizePolicy)
from PyQt5.QtGui import QIcon, QPainter, QMovie, QColor, QTextCharFormat, QFont, QPixmap, QTextBlockFormat
from PyQt5.QtCore import Qt, QSize, QTimer
from dotenv import dotenv_values
from pathlib import Path
import sys

env_vars = dotenv_values(".env")
Assistantname = env_vars.get("Assistantname", "Assistant")

CURRENT_DIR = Path.cwd()
TEMP_DIR = CURRENT_DIR / "Frontend" / "Files"
GRAPHICS_DIR = CURRENT_DIR / "Frontend" / "Graphics"

TEMP_DIR.mkdir(parents=True, exist_ok=True)
GRAPHICS_DIR.mkdir(parents=True, exist_ok=True)

MIC_STATUS_FILE = TEMP_DIR / "Mic.data"
STATUS_FILE = TEMP_DIR / "Status.data"
RESPONSES_FILE = TEMP_DIR / "Responses.data"

for file in [MIC_STATUS_FILE, STATUS_FILE, RESPONSES_FILE]:
    if not file.exists():
        file.write_text("", encoding="utf-8")

old_chat_message = ""


def set_microphone_status(command):
    try:
        MIC_STATUS_FILE.write_text(command, encoding='utf-8')
        return True
    except Exception:
        return False


def get_microphone_status():
    try:
        return MIC_STATUS_FILE.read_text(encoding='utf-8').strip()
    except:
        return "False"


def set_assistant_status(status):
    try:
        STATUS_FILE.write_text(status, encoding='utf-8')
        return True
    except Exception:
        return False


def get_assistant_status():
    try:
        return STATUS_FILE.read_text(encoding='utf-8').strip()
    except:
        return ""


def show_text_to_screen(text):
    try:
        RESPONSES_FILE.write_text(text, encoding='utf-8')
        return True
    except Exception:
        return False


def get_graphic_path(filename):
    return str(GRAPHICS_DIR / filename)


class ChatSection(QWidget):
    def __init__(self):
        super(ChatSection, self).__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 100)
        layout.setSpacing(10)

        self.chat_text_edit = QTextEdit()
        self.chat_text_edit.setReadOnly(True)
        self.chat_text_edit.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        self.chat_text_edit.setFrameStyle(QFrame.NoFrame)
        layout.addWidget(self.chat_text_edit)

        self.setStyleSheet("background-color: black;")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        text_color = QTextCharFormat()
        text_color.setForeground(QColor(Qt.blue))
        self.chat_text_edit.setCurrentCharFormat(text_color)

        gif_path = get_graphic_path("Jarvis.gif")
        if Path(gif_path).exists():
            self.gif_label = QLabel()
            self.gif_label.setStyleSheet("border: none;")
            movie = QMovie(gif_path)
            movie.setScaledSize(QSize(480, 270))
            self.gif_label.setAlignment(Qt.AlignRight | Qt.AlignBottom)
            self.gif_label.setMovie(movie)
            movie.start()
            layout.addWidget(self.gif_label)

        self.label = QLabel("")
        self.label.setStyleSheet("color: white; font-size: 16px; margin-right: 195px; border: none;")
        self.label.setAlignment(Qt.AlignRight)
        layout.addWidget(self.label)

        font = QFont()
        font.setPointSize(13)
        self.chat_text_edit.setFont(font)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_messages)
        self.timer.timeout.connect(self.update_status_label)
        self.timer.start(100)

        self.setStyleSheet("""
            QScrollBar:vertical {
                border: none;
                background: black;
                width: 10px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background: white;
                min-height: 20px;
                border-radius: 5px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                background: black;
                height: 10px;
            }
            QScrollBar::up-arrow:vertical, QScrollBar::down-arrow:vertical {
                border: none;
                background: none;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
            }
        """)

    def load_messages(self):
        global old_chat_message
        try:
            messages = RESPONSES_FILE.read_text(encoding='utf-8').strip()
            if messages and messages != old_chat_message:
                self.add_message(messages, 'White')
                old_chat_message = messages
        except:
            pass

    def update_status_label(self):
        try:
            status = get_assistant_status()
            self.label.setText(status)
        except:
            pass

    def add_message(self, message, color):
        cursor = self.chat_text_edit.textCursor()
        format = QTextCharFormat()
        formatm = QTextBlockFormat()
        formatm.setTopMargin(10)
        formatm.setLeftMargin(10)
        format.setForeground(QColor(color))
        cursor.setCharFormat(format)
        cursor.setBlockFormat(formatm)
        cursor.insertText(message + "\n")
        self.chat_text_edit.setTextCursor(cursor)
        self.chat_text_edit.verticalScrollBar().setValue(
            self.chat_text_edit.verticalScrollBar().maximum()
        )


class InitialScreen(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        desktop = QApplication.desktop()
        screen_width = desktop.screenGeometry().width()
        screen_height = desktop.screenGeometry().height()
        
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 150)

        gif_path = get_graphic_path('Jarvis.gif')
        if Path(gif_path).exists():
            gif_label = QLabel()
            movie = QMovie(gif_path)
            max_gif_size_H = int(screen_width / 16 * 9)
            movie.setScaledSize(QSize(screen_width, max_gif_size_H))
            gif_label.setAlignment(Qt.AlignCenter)
            gif_label.setMovie(movie)
            movie.start()
            gif_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            content_layout.addWidget(gif_label, alignment=Qt.AlignCenter)

        self.label = QLabel("")
        self.label.setStyleSheet("color: white; font-size: 16px; margin-bottom: 0;")
        content_layout.addWidget(self.label, alignment=Qt.AlignCenter)

        self.icon_label = QLabel()
        self.icon_label.setFixedSize(150, 150)
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.icon_label.setStyleSheet("cursor: pointer;")
        self.toggled = True
        self.load_icon(get_graphic_path('Mic_on.png'), 60, 60)
        self.icon_label.mousePressEvent = self.toggle_icon
        content_layout.addWidget(self.icon_label, alignment=Qt.AlignCenter)

        self.setLayout(content_layout)
        self.setFixedHeight(screen_height)
        self.setFixedWidth(screen_width)
        self.setStyleSheet("background-color: black;")
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_status_text)
        self.timer.start(100)

    def update_status_text(self):
        try:
            status = get_assistant_status()
            self.label.setText(status)
        except:
            pass

    def load_icon(self, path, width=60, height=60):
        if Path(path).exists():
            pixmap = QPixmap(path)
            new_pixmap = pixmap.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.icon_label.setPixmap(new_pixmap)

    def toggle_icon(self, event=None):
        if self.toggled:
            self.load_icon(get_graphic_path('Mic_on.png'), 60, 60)
            set_microphone_status("True")
        else:
            self.load_icon(get_graphic_path('Mic_off.png'), 60, 60)
            set_microphone_status("False")
        self.toggled = not self.toggled


class MessageScreen(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        desktop = QApplication.desktop()
        screen_width = desktop.screenGeometry().width()
        screen_height = desktop.screenGeometry().height()
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        chat_section = ChatSection()
        layout.addWidget(chat_section)
        
        self.setLayout(layout)
        self.setStyleSheet("background-color: black;")
        self.setFixedHeight(screen_height)
        self.setFixedWidth(screen_width)


class CustomTopBar(QWidget):
    def __init__(self, parent, stacked_widget):
        super().__init__(parent)
        self.stacked_widget = stacked_widget
        self.parent_window = parent
        self.initUI()

    def initUI(self):
        self.setFixedHeight(50)
        layout = QHBoxLayout(self)
        layout.setAlignment(Qt.AlignRight)
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(5)

        home_button = QPushButton()
        home_icon_path = get_graphic_path('Home.png')
        if Path(home_icon_path).exists():
            home_button.setIcon(QIcon(home_icon_path))
            home_button.setIconSize(QSize(24, 24))
        home_button.setText("   Home")
        home_button.setStyleSheet("""
            QPushButton {
                height: 40px; 
                background-color: white; 
                color: black;
                border: none;
                padding: 5px 15px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        home_button.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(0))

        message_button = QPushButton()
        message_icon_path = get_graphic_path('Message.png')
        if Path(message_icon_path).exists():
            message_button.setIcon(QIcon(message_icon_path))
            message_button.setIconSize(QSize(24, 24))
        message_button.setText("   Message")
        message_button.setStyleSheet("""
            QPushButton {
                height: 40px; 
                background-color: white; 
                color: black;
                border: none;
                padding: 5px 15px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        message_button.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(1))

        minimize_button = QPushButton()
        minimize_icon_path = get_graphic_path('Minimize.png')
        if Path(minimize_icon_path).exists():
            minimize_button.setIcon(QIcon(minimize_icon_path))
            minimize_button.setIconSize(QSize(24, 24))
        minimize_button.setFlat(True)
        minimize_button.setStyleSheet("""
            QPushButton {
                background-color: white;
                border: none;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        minimize_button.clicked.connect(lambda: self.parent_window.showMinimized())

        self.maximize_button = QPushButton()
        maximize_icon_path = get_graphic_path('Maximize.png')
        restore_icon_path = get_graphic_path('Restore.png')
        if Path(maximize_icon_path).exists():
            self.maximize_icon = QIcon(maximize_icon_path)
            self.maximize_button.setIcon(self.maximize_icon)
        if Path(restore_icon_path).exists():
            self.restore_icon = QIcon(restore_icon_path)
        self.maximize_button.setIconSize(QSize(24, 24))
        self.maximize_button.setFlat(True)
        self.maximize_button.setStyleSheet("""
            QPushButton {
                background-color: white;
                border: none;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        self.maximize_button.clicked.connect(self.maximize_window)

        close_button = QPushButton()
        close_icon_path = get_graphic_path('Close.png')
        if Path(close_icon_path).exists():
            close_button.setIcon(QIcon(close_icon_path))
            close_button.setIconSize(QSize(24, 24))
        close_button.setStyleSheet("""
            QPushButton {
                background-color: white;
                border: none;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #ff0000;
            }
        """)
        close_button.clicked.connect(lambda: self.parent_window.close())

        layout.addWidget(home_button)
        layout.addWidget(message_button)
        layout.addWidget(minimize_button)
        layout.addWidget(self.maximize_button)
        layout.addWidget(close_button)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.white)
        super().paintEvent(event)

    def maximize_window(self):
        if self.parent_window.isMaximized():
            self.parent_window.showNormal()
            if hasattr(self, 'maximize_icon'):
                self.maximize_button.setIcon(self.maximize_icon)
        else:
            self.parent_window.showMaximized()
            if hasattr(self, 'restore_icon'):
                self.maximize_button.setIcon(self.restore_icon)


class MainWindow(QMainWindow):
    def __init__(self):
        super(MainWindow, self).__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.initUI()

    def initUI(self):
        desktop = QApplication.desktop()
        screen_width = desktop.screenGeometry().width()
        screen_height = desktop.screenGeometry().height()
        
        stacked_widget = QStackedWidget(self)
        initial_screen = InitialScreen()
        message_screen = MessageScreen()
        stacked_widget.addWidget(initial_screen)
        stacked_widget.addWidget(message_screen)
        
        self.setGeometry(0, 0, screen_width, screen_height)
        self.setStyleSheet("background-color: black;")
        
        top_bar = CustomTopBar(self, stacked_widget)
        self.setMenuWidget(top_bar)
        self.setCentralWidget(stacked_widget)


def GraphicalUserInterface():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec_())