import sys
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QComboBox, QMessageBox, QGroupBox, QFormLayout,
    QSpinBox, QDoubleSpinBox, QSlider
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

        if sys.platform == "darwin":
            self.width_spin = QSpinBox()
            self.width_spin.setRange(480, 960)
            self.width_spin.setSingleStep(20)
            self.width_spin.setSuffix(" px")
            app_layout.addRow("Window Width:", self.width_spin)

            self.scale_spin = QDoubleSpinBox()
            self.scale_spin.setRange(0.80, 1.60)
            self.scale_spin.setSingleStep(0.05)
            self.scale_spin.setDecimals(2)
            self.scale_spin.setSuffix("x")
            app_layout.addRow("UI Scale:", self.scale_spin)

            blur_row = QHBoxLayout()
            self.blur_slider = QSlider(Qt.Orientation.Horizontal)
            self.blur_slider.setRange(0, 100)
            self.blur_val_label = QLabel("48")
            self.blur_val_label.setMinimumWidth(28)
            self.blur_slider.valueChanged.connect(lambda v: self.blur_val_label.setText(str(v)))
            blur_row.addWidget(self.blur_slider)
            blur_row.addWidget(self.blur_val_label)
            app_layout.addRow("Blur Amount:", blur_row)

        layout.addWidget(appearance_group)

        if sys.platform == "darwin":
            models_group = QGroupBox("AI Models")
            models_layout = QFormLayout(models_group)

            self.llm_model_combo = QComboBox()
            self.llm_model_combo.setEditable(True)
            self.llm_model_combo.addItems([
                "openai/gpt-oss-120b",
                "llama-3.3-70b-versatile",
                "llama-3.1-8b-instant",
                "qwen/qwen3-32b",
            ])
            models_layout.addRow("Chat Model:", self.llm_model_combo)

            self.vision_model_combo = QComboBox()
            self.vision_model_combo.setEditable(True)
            self.vision_model_combo.addItems([
                "meta-llama/llama-4-scout-17b-16e-instruct",
                "meta-llama/llama-4-maverick-17b-128e-instruct",
            ])
            models_layout.addRow("Vision Model:", self.vision_model_combo)

            layout.addWidget(models_group)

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

        if sys.platform == "darwin":
            self.width_spin.setValue(config.get_window_width())
            self.scale_spin.setValue(config.get_ui_scale())
            blur_val = config.get_blur_amount()
            self.blur_slider.setValue(blur_val)
            self.blur_val_label.setText(str(blur_val))
            self.llm_model_combo.setCurrentText(config.get_llm_model())
            self.vision_model_combo.setCurrentText(config.get_vision_model())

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

        if sys.platform == "darwin":
            config.set("window_width", int(self.width_spin.value()))
            config.set("ui_scale", round(float(self.scale_spin.value()), 2))
            config.set("blur_amount", int(self.blur_slider.value()))
            llm_model = self.llm_model_combo.currentText().strip()
            vision_model = self.vision_model_combo.currentText().strip()
            if llm_model:
                config.set("LLM_MODEL", llm_model)
            if vision_model:
                config.set("VISION_MODEL", vision_model)

        try:
            from agent.graph import reset_llm_cache
            reset_llm_cache()
        except Exception:
            pass

        if not self._first_run:
            QMessageBox.information(self, "Settings Saved", "Your settings have been saved successfully.")
        self.accept()
