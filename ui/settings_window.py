from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QComboBox, QMessageBox, QGroupBox, QFormLayout
)
from PySide6.QtCore import Qt
import core.config as config

class SettingsWindow(QDialog):
    def __init__(self, parent=None, first_run: bool = False):
        super().__init__(parent)
        self._first_run = first_run
        self.setWindowTitle("Scenoxis Run - Welcome Setup" if first_run else "Scenoxis Run - Settings")
        self.setMinimumWidth(420)
        self._setup_ui()
        self._load_config()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        if self._first_run:
            intro = QLabel(
                "Welcome to Scenoxis Run!\n"
                "Add your API keys below to enable AI chat and live web search "
                "(you can update them anytime from the tray/menu bar Settings)."
            )
            intro.setWordWrap(True)
            intro.setStyleSheet("padding-bottom: 6px;")
            layout.addWidget(intro)

        # API Keys Group
        api_group = QGroupBox("API Keys")
        api_layout = QFormLayout(api_group)

        self.groq_key_input = QLineEdit()
        self.groq_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.groq_key_input.setPlaceholderText("gsk_...")
        api_layout.addRow("Groq API Key:", self.groq_key_input)

        self.tavily_key_input = QLineEdit()
        self.tavily_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.tavily_key_input.setPlaceholderText("tvly-...")
        api_layout.addRow("Tavily API Key:", self.tavily_key_input)

        layout.addWidget(api_group)

        # Appearance Group
        appearance_group = QGroupBox("Appearance")
        app_layout = QFormLayout(appearance_group)

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["System", "Dark", "Light"])
        app_layout.addRow("Theme:", self.theme_combo)

        layout.addWidget(appearance_group)

        # Buttons
        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("Save & Continue" if self._first_run else "Save")
        self.save_btn.clicked.connect(self._save_config)
        self.cancel_btn = QPushButton("Skip for Now" if self._first_run else "Cancel")
        self.cancel_btn.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(self.save_btn)
        btn_layout.addWidget(self.cancel_btn)

        layout.addLayout(btn_layout)

    def _load_config(self):
        # Load API keys (prefer saved config, fall back to env)
        self.groq_key_input.setText(config.get_api_key("GROQ"))
        self.tavily_key_input.setText(config.get_api_key("TAVILY"))

        # Load theme
        theme = config.get("theme", "system").lower()
        if theme == "dark":
            self.theme_combo.setCurrentIndex(1)
        elif theme == "light":
            self.theme_combo.setCurrentIndex(2)
        else:
            self.theme_combo.setCurrentIndex(0)

    def _save_config(self):
        config.set("GROQ_API_KEY", self.groq_key_input.text().strip())
        config.set("TAVILY_API_KEY", self.tavily_key_input.text().strip())
        
        idx = self.theme_combo.currentIndex()
        if idx == 1:
            config.set("theme", "dark")
        elif idx == 2:
            config.set("theme", "light")
        else:
            config.set("theme", "system")

        try:
            from agent.graph import reset_llm_cache
            reset_llm_cache()
        except Exception:
            pass

        if not self._first_run:
            QMessageBox.information(self, "Settings Saved", "Your settings have been saved successfully.")
        self.accept()
