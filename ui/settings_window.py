"""
ui/settings_window.py
Modern, interactive Settings & First-Run Setup dialog for Scenoxis Run.
"""
from __future__ import annotations

import math
import sys
from typing import Optional

from PySide6.QtCore import Qt, QPointF, QRectF, QSize, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

import core.config as config


class _MiniOverlayPreview(QWidget):
    """Live interactive preview of the Scenoxis Run overlay bar in Appearance settings."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(96)
        self._dark = True
        self._width_px = 600
        self._scale = 1.0
        self._blur = 48
        self._glow = 115
        self._show_badge = True
        self._phase = 0.0

        self._logo_white: Optional[QPixmap] = None
        self._logo_dark: Optional[QPixmap] = None
        self._load_logos()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(36)

    def _load_logos(self) -> None:
        try:
            from PySide6.QtGui import QImage
            path = config.get_resource_path("assets", "logo_white.png")
            img = QImage(path)
            if not img.isNull():
                self._logo_white = QPixmap.fromImage(img)
                inv = img.copy()
                for y in range(inv.height()):
                    for x in range(inv.width()):
                        c = inv.pixelColor(x, y)
                        if c.alpha() > 0:
                            inv.setPixelColor(x, y, QColor(20, 22, 28, c.alpha()))
                self._logo_dark = QPixmap.fromImage(inv)
        except Exception:
            pass

    def _tick(self) -> None:
        self._phase = (self._phase + 0.09) % (math.pi * 2.0)
        self.update()

    def closeEvent(self, event):
        self._timer.stop()
        super().closeEvent(event)

    def set_state(
        self,
        *,
        dark: bool,
        width_px: int,
        scale: float,
        blur: int,
        glow: int,
        show_badge: bool,
    ) -> None:
        self._dark = dark
        self._width_px = width_px
        self._scale = scale
        self._blur = blur
        self._glow = glow
        self._show_badge = show_badge
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        w, h = float(self.width()), float(self.height())
        outer = QRectF(1.0, 1.0, w - 2.0, h - 2.0)
        clip = QPainterPath()
        clip.addRoundedRect(outer, 10.0, 10.0)
        p.setClipPath(clip)

        # Ambient wallpaper gradient behind preview card
        bg = QLinearGradient(0, 0, w, h)
        if self._dark:
            bg.setColorAt(0.0, QColor(18, 24, 38))
            bg.setColorAt(0.55, QColor(36, 24, 52))
            bg.setColorAt(1.0, QColor(16, 36, 48))
        else:
            bg.setColorAt(0.0, QColor(214, 228, 248))
            bg.setColorAt(0.55, QColor(235, 222, 245))
            bg.setColorAt(1.0, QColor(208, 236, 244))
        p.fillRect(outer, QBrush(bg))

        # Subtle color orbs to illustrate backdrop translucency
        for ox, oy, r, col in (
            (w * 0.22, h * 0.30, 62.0, QColor(255, 152, 24, 65)),
            (w * 0.55, h * 0.65, 70.0, QColor(240, 30, 122, 55)),
            (w * 0.82, h * 0.35, 65.0, QColor(40, 200, 255, 65)),
        ):
            rg = QRadialGradient(QPointF(ox, oy), r)
            rg.setColorAt(0.0, col)
            rg.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(rg))
            p.drawEllipse(QPointF(ox, oy), r, r)

        # Scaled mini glass card representing overlay width & blur
        width_ratio = max(0.52, min(0.92, self._width_px / 960.0))
        card_w = (w - 28.0) * width_ratio
        card_h = max(38.0, min(54.0, 42.0 * self._scale))
        card_x = (w - card_w) * 0.5
        card_y = (h - card_h) * 0.5 - 5.0
        card_rect = QRectF(card_x, card_y, card_w, card_h)

        # Higher blur setting -> slightly frostier glass fill
        glass_alpha = int(125 + (self._blur / 100.0) * 85)
        card_col = QColor(18, 20, 28, glass_alpha) if self._dark else QColor(248, 250, 255, glass_alpha)
        border_col = QColor(255, 255, 255, 60) if self._dark else QColor(15, 23, 42, 42)
        p.setPen(QPen(border_col, 1.0))
        p.setBrush(card_col)
        p.drawRoundedRect(card_rect, 8.0, 8.0)

        # Mini animated glowing Scenoxis logo
        pulse = 0.5 + 0.5 * math.sin(self._phase)
        glow_mul = self._glow / 100.0 if sys.platform == "win32" else 0.35
        icon_cx = card_x + 22.0
        icon_cy = card_y + card_h * 0.5
        if glow_mul > 0.01:
            ga = max(0, min(255, int((90 + 70 * pulse) * glow_mul)))
            g_col = QColor(255, 255, 255, ga) if self._dark else QColor(40, 80, 160, ga)
            rg2 = QRadialGradient(QPointF(icon_cx, icon_cy), 16.0)
            rg2.setColorAt(0.0, g_col)
            rg2.setColorAt(0.55, QColor(g_col.red(), g_col.green(), g_col.blue(), int(ga * 0.3)))
            rg2.setColorAt(1.0, QColor(g_col.red(), g_col.green(), g_col.blue(), 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(rg2))
            p.drawEllipse(QPointF(icon_cx, icon_cy), 16.0, 16.0)

        pix = self._logo_white if self._dark else self._logo_dark
        if pix is not None:
            p.drawPixmap(QRectF(icon_cx - 8.0, icon_cy - 8.0, 16.0, 16.0).toRect(), pix)

        # Placeholder search text scaled live
        text_col = QColor(232, 238, 248, 210) if self._dark else QColor(20, 28, 42, 210)
        p.setPen(text_col)
        font_sz = max(9, min(16, int(round(12 * self._scale))))
        p.setFont(QFont("Segoe UI", font_sz))
        badge_reserve = 66.0 if self._show_badge else 12.0
        p.drawText(
            QRectF(card_x + 40.0, card_y, max(40.0, card_w - 40.0 - badge_reserve), card_h),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            "Search or ask anything...",
        )

        if self._show_badge:
            b_rect = QRectF(card_x + card_w - 58.0, icon_cy - 8.0, 48.0, 16.0)
            b_bg = QColor(255, 255, 255, 20) if self._dark else QColor(0, 0, 0, 18)
            b_fg = QColor(255, 255, 255, 150) if self._dark else QColor(0, 0, 0, 150)
            p.setPen(QPen(QColor(b_fg.red(), b_fg.green(), b_fg.blue(), 45), 0.8))
            p.setBrush(b_bg)
            p.drawRoundedRect(b_rect, 6.0, 6.0)
            p.setPen(b_fg)
            p.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
            p.drawText(b_rect, Qt.AlignmentFlag.AlignCenter, "VISION")

        # Live spec pill at bottom of preview
        spec_col = QColor(226, 232, 240, 200) if self._dark else QColor(30, 41, 59, 200)
        p.setPen(spec_col)
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(
            QRectF(8.0, h - 18.0, w - 16.0, 14.0),
            Qt.AlignmentFlag.AlignCenter,
            f"Live Preview  •  {self._width_px} px  •  {self._scale:.2f}x  •  Blur {self._blur}%",
        )
        p.end()


class SettingsWindow(QDialog):
    def __init__(self, parent=None, first_run: bool = False):
        super().__init__(parent)
        self._first_run = first_run
        self.setWindowTitle("Scenoxis Run - Welcome Setup" if first_run else "Scenoxis Run - Settings")
        self.setMinimumSize(540, 560)
        self.resize(580, 610)
        self._selected_theme = "system"
        self._setup_icon()
        self._setup_ui()
        self._load_config()
        self._apply_theme_styles()
        self._refresh_preview()

    def _setup_icon(self) -> None:
        try:
            icon = QIcon(config.get_resource_path("assets", "icon.png"))
            if not icon.isNull():
                self.setWindowIcon(icon)
        except Exception:
            pass

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(12)

        # ── Header ────────────────────────────────────────────────────────
        header = QHBoxLayout()
        header.setSpacing(12)

        logo_lbl = QLabel()
        logo_lbl.setFixedSize(36, 36)
        pix = QPixmap(config.get_resource_path("assets", "icon.png"))
        if not pix.isNull():
            logo_lbl.setPixmap(
                pix.scaled(QSize(34, 34), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            )
        header.addWidget(logo_lbl)

        h_col = QVBoxLayout()
        h_col.setSpacing(2)
        title_txt = "Welcome to Scenoxis Run" if self._first_run else "Scenoxis Run — Settings"
        self._title_lbl = QLabel(title_txt)
        self._title_lbl.setObjectName("SettingsTitle")
        sub_txt = (
            "Add your API keys below to unlock AI chat & live search, then customize your overlay."
            if self._first_run
            else f"Customize appearance, AI models, and API keys  •  Hotkey: {'Option+Shift+Space' if sys.platform == 'darwin' else 'Alt+Space'}"
        )
        self._sub_lbl = QLabel(sub_txt)
        self._sub_lbl.setObjectName("SettingsSubtitle")
        self._sub_lbl.setWordWrap(True)
        h_col.addWidget(self._title_lbl)
        h_col.addWidget(self._sub_lbl)
        header.addLayout(h_col, 1)
        root.addLayout(header)

        # ── Interactive Tab Pill Switcher ─────────────────────────────────
        tab_bar = QHBoxLayout()
        tab_bar.setSpacing(8)
        self._tab_group = QButtonGroup(self)
        self._tab_group.setExclusive(True)
        self._tab_buttons: list[QPushButton] = []

        tab_names = ["Appearance", "AI && Models", "API Keys"]
        for idx, label in enumerate(tab_names):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setObjectName("TabPill")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, i=idx: self._switch_tab(i))
            self._tab_group.addButton(btn)
            self._tab_buttons.append(btn)
            tab_bar.addWidget(btn)
        tab_bar.addStretch()
        root.addLayout(tab_bar)

        # ── Stacked Section Pages ─────────────────────────────────────────
        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_appearance_page())
        self._stack.addWidget(self._build_models_page())
        self._stack.addWidget(self._build_keys_page())
        root.addWidget(self._stack, 1)

        # Start on API Keys during first-run setup; Appearance normally
        self._switch_tab(2 if self._first_run else 0)

        # ── Footer Buttons ────────────────────────────────────────────────
        footer = QHBoxLayout()
        footer.setSpacing(8)

        self._reset_btn = QPushButton("Reset Defaults")
        self._reset_btn.setObjectName("SecondaryBtn")
        self._reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._reset_btn.clicked.connect(self._reset_defaults)
        footer.addWidget(self._reset_btn)

        self._features_btn = QPushButton("Features Guide")
        self._features_btn.setObjectName("SecondaryBtn")
        self._features_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._features_btn.clicked.connect(self._open_features)
        footer.addWidget(self._features_btn)

        footer.addStretch()

        self.cancel_btn = QPushButton("Skip for Now" if self._first_run else "Cancel")
        self.cancel_btn.setObjectName("SecondaryBtn")
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.reject)
        footer.addWidget(self.cancel_btn)

        self.save_btn = QPushButton("Save & Continue" if self._first_run else "Save")
        self.save_btn.setObjectName("PrimaryBtn")
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.clicked.connect(self._save_config)
        footer.addWidget(self.save_btn)

        root.addLayout(footer)

    # ─────────────────────────────────────────────────────────────────────
    # Tab Builders
    # ─────────────────────────────────────────────────────────────────────

    def _build_appearance_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(10)

        # Live interactive preview card
        self._preview = _MiniOverlayPreview()
        layout.addWidget(self._preview)

        # Theme & Layout Card
        app_group = QGroupBox("Overlay Appearance && Behavior")
        form = QFormLayout(app_group)
        form.setSpacing(9)

        # Interactive segmented theme pills + synced combo fallback
        theme_row = QHBoxLayout()
        theme_row.setSpacing(6)
        self._theme_group = QButtonGroup(self)
        self._theme_group.setExclusive(True)
        self._theme_btns: dict[str, QPushButton] = {}
        for key, label in (("system", "System"), ("dark", "Dark"), ("light", "Light")):
            b = QPushButton(label)
            b.setCheckable(True)
            b.setObjectName("SegBtn")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda checked=False, k=key: self._set_theme_choice(k))
            self._theme_group.addButton(b)
            self._theme_btns[key] = b
            theme_row.addWidget(b)
        theme_row.addStretch()
        form.addRow("Theme:", theme_row)

        # Keep theme_combo attribute synced cleanly for compatibility
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["System", "Dark", "Light"])
        self.theme_combo.hide()

        # Window Width (slider + spin + presets)
        w_col = QVBoxLayout()
        w_col.setSpacing(4)
        w_row = QHBoxLayout()
        self.width_slider = QSlider(Qt.Orientation.Horizontal)
        self.width_slider.setRange(480, 960)
        self.width_slider.setSingleStep(10)
        self.width_spin = QSpinBox()
        self.width_spin.setRange(480, 960)
        self.width_spin.setSingleStep(20)
        self.width_spin.setSuffix(" px")
        self.width_spin.setMinimumWidth(88)
        self.width_slider.valueChanged.connect(self.width_spin.setValue)
        self.width_spin.valueChanged.connect(self.width_slider.setValue)
        self.width_spin.valueChanged.connect(lambda _: self._refresh_preview())
        w_row.addWidget(self.width_slider, 1)
        w_row.addWidget(self.width_spin)
        w_col.addLayout(w_row)

        w_presets = QHBoxLayout()
        w_presets.setSpacing(5)
        for lbl, val in (("Compact 540", 540), ("Default 600", 600), ("Wide 720", 720), ("XL 840", 840)):
            chip = self._make_chip(lbl, lambda v=val: self.width_spin.setValue(v))
            w_presets.addWidget(chip)
        w_presets.addStretch()
        w_col.addLayout(w_presets)
        form.addRow("Window Width:", w_col)

        # UI Scale (slider + double spin + presets)
        s_col = QVBoxLayout()
        s_col.setSpacing(4)
        s_row = QHBoxLayout()
        self.scale_slider = QSlider(Qt.Orientation.Horizontal)
        self.scale_slider.setRange(80, 160)
        self.scale_spin = QDoubleSpinBox()
        self.scale_spin.setRange(0.80, 1.60)
        self.scale_spin.setSingleStep(0.05)
        self.scale_spin.setDecimals(2)
        self.scale_spin.setSuffix("x")
        self.scale_spin.setMinimumWidth(88)
        self.scale_slider.valueChanged.connect(lambda v: self.scale_spin.setValue(round(v / 100.0, 2)))
        self.scale_spin.valueChanged.connect(lambda v: self.scale_slider.setValue(int(round(v * 100))))
        self.scale_spin.valueChanged.connect(lambda _: self._refresh_preview())
        s_row.addWidget(self.scale_slider, 1)
        s_row.addWidget(self.scale_spin)
        s_col.addLayout(s_row)

        s_presets = QHBoxLayout()
        s_presets.setSpacing(5)
        for lbl, val in (("0.90x", 0.90), ("1.00x", 1.00), ("1.15x", 1.15), ("1.30x", 1.30)):
            chip = self._make_chip(lbl, lambda v=val: self.scale_spin.setValue(v))
            s_presets.addWidget(chip)
        s_presets.addStretch()
        s_col.addLayout(s_presets)
        form.addRow("UI Scale:", s_col)

        # Max Response Height
        mh_row = QHBoxLayout()
        self.max_height_slider = QSlider(Qt.Orientation.Horizontal)
        self.max_height_slider.setRange(320, 760)
        self.max_height_spin = QSpinBox()
        self.max_height_spin.setRange(320, 760)
        self.max_height_spin.setSingleStep(20)
        self.max_height_spin.setSuffix(" px")
        self.max_height_spin.setMinimumWidth(88)
        self.max_height_slider.valueChanged.connect(self.max_height_spin.setValue)
        self.max_height_spin.valueChanged.connect(self.max_height_slider.setValue)
        mh_row.addWidget(self.max_height_slider, 1)
        mh_row.addWidget(self.max_height_spin)
        form.addRow("Max Response Height:", mh_row)

        # Blur Amount
        blur_row = QHBoxLayout()
        self.blur_slider = QSlider(Qt.Orientation.Horizontal)
        self.blur_slider.setRange(0, 100)
        self.blur_val_label = QLabel("48%")
        self.blur_val_label.setMinimumWidth(38)
        self.blur_slider.valueChanged.connect(lambda v: (self.blur_val_label.setText(f"{v}%"), self._refresh_preview()))
        blur_row.addWidget(self.blur_slider, 1)
        blur_row.addWidget(self.blur_val_label)
        form.addRow("Blur Amount:", blur_row)

        # Windows-only Logo Glow Intensity + Startup Splash toggle
        self.glow_slider = QSlider(Qt.Orientation.Horizontal)
        self.glow_slider.setRange(0, 180)
        self.glow_val_label = QLabel("115%")
        self.glow_val_label.setMinimumWidth(38)
        self.glow_slider.valueChanged.connect(lambda v: (self.glow_val_label.setText(f"{v}%"), self._refresh_preview()))

        self.splash_checkbox = QCheckBox("Show startup splash screen on launch")
        self.badge_checkbox = QCheckBox("Show intent badge pill (CALC, LAUNCH, VISION...)")
        self.badge_checkbox.stateChanged.connect(lambda _: self._refresh_preview())

        if sys.platform == "win32":
            glow_row = QHBoxLayout()
            glow_row.addWidget(self.glow_slider, 1)
            glow_row.addWidget(self.glow_val_label)
            form.addRow("Logo Glow Intensity:", glow_row)
            form.addRow("", self.splash_checkbox)

        form.addRow("", self.badge_checkbox)

        layout.addWidget(app_group)
        layout.addStretch()
        return page

    def _build_models_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(12)

        models_group = QGroupBox("AI Model Selection (Editable)")
        form = QFormLayout(models_group)
        form.setSpacing(10)

        self.llm_model_combo = QComboBox()
        self.llm_model_combo.setEditable(True)
        self.llm_model_combo.addItems([
            "openai/gpt-oss-120b",
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
            "qwen/qwen3-32b",
        ])
        form.addRow("Chat Model:", self.llm_model_combo)

        chat_hint = QLabel(
            "Used for AI Q&A, web-search synthesis, code blocks, and math formulas.\n"
            "Pick a preset above or type any valid Groq chat model ID."
        )
        chat_hint.setObjectName("HintLabel")
        chat_hint.setWordWrap(True)
        form.addRow("", chat_hint)

        self.vision_model_combo = QComboBox()
        self.vision_model_combo.setEditable(True)
        self.vision_model_combo.addItems([
            "qwen/qwen3.8-27b",
        ])
        form.addRow("Vision Model:", self.vision_model_combo)

        vision_hint = QLabel(
            "Used for Screen & Active Tab Analysis (e.g. \"analyze the screen\").\n"
            "Screenshots are automatically JPEG-compressed to prevent payload errors."
        )
        vision_hint.setObjectName("HintLabel")
        vision_hint.setWordWrap(True)
        form.addRow("", vision_hint)

        layout.addWidget(models_group)

        tips_group = QGroupBox("Built-in Capabilities")
        t_layout = QVBoxLayout(tips_group)
        caps = QLabel(
            "• Answers auto-continue at token limits (up to 4500 tokens per pass).\n"
            "• Mathematical equations render cleanly via native typography ($...$ / $$...$$).\n"
            "• Press Tab after any AI response to ask follow-up questions in context.\n"
            "• Scenoxis also knows all 15 built-in features — just ask it how to use any tool!"
        )
        caps.setObjectName("HintLabel")
        caps.setWordWrap(True)
        t_layout.addWidget(caps)
        layout.addWidget(tips_group)

        layout.addStretch()
        return page

    def _build_keys_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(12)

        api_group = QGroupBox("API Credentials")
        form = QFormLayout(api_group)
        form.setSpacing(10)

        # Groq key row + Show/Hide + status
        self.groq_key_input = QLineEdit()
        self.groq_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.groq_key_input.setPlaceholderText("gsk_...")
        self._groq_status = QLabel()
        self._groq_status.setObjectName("KeyStatus")
        groq_row = self._make_key_row(self.groq_key_input, self._groq_status)
        form.addRow("Groq API Key:", groq_row)

        groq_link = QLabel(
            "<a href='https://console.groq.com/keys' style='color:#38BDF8;'>Get a Groq API key →</a> "
            "(Required for AI Chat & Screen Vision)"
        )
        groq_link.setOpenExternalLinks(True)
        groq_link.setObjectName("HintLabel")
        form.addRow("", groq_link)

        # Tavily key row + Show/Hide + status
        self.tavily_key_input = QLineEdit()
        self.tavily_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.tavily_key_input.setPlaceholderText("tvly-...")
        self._tavily_status = QLabel()
        self._tavily_status.setObjectName("KeyStatus")
        tavily_row = self._make_key_row(self.tavily_key_input, self._tavily_status)
        form.addRow("Tavily API Key:", tavily_row)

        tavily_link = QLabel(
            "<a href='https://app.tavily.com/home' style='color:#38BDF8;'>Get a Tavily API key →</a> "
            "(Optional — enables live web search answers)"
        )
        tavily_link.setOpenExternalLinks(True)
        tavily_link.setObjectName("HintLabel")
        form.addRow("", tavily_link)

        layout.addWidget(api_group)

        sec_group = QGroupBox("Storage Info")
        s_lay = QVBoxLayout(sec_group)
        cfg_lbl = QLabel(f"Settings are saved locally in:\n{config.get_config_file()}")
        cfg_lbl.setObjectName("HintLabel")
        cfg_lbl.setWordWrap(True)
        s_lay.addWidget(cfg_lbl)
        layout.addWidget(sec_group)

        layout.addStretch()
        return page

    # ─────────────────────────────────────────────────────────────────────
    # UI Helpers
    # ─────────────────────────────────────────────────────────────────────

    def _make_chip(self, label: str, callback) -> QPushButton:
        btn = QPushButton(label)
        btn.setObjectName("PresetChip")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(callback)
        return btn

    def _make_key_row(self, line_edit: QLineEdit, status_lbl: QLabel) -> QWidget:
        wrap = QWidget()
        h = QHBoxLayout(wrap)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(6)
        h.addWidget(line_edit, 1)

        toggle = QToolButton()
        toggle.setText("Show")
        toggle.setCheckable(True)
        toggle.setObjectName("EyeBtn")
        toggle.setCursor(Qt.CursorShape.PointingHandCursor)

        def _on_toggle(checked: bool):
            line_edit.setEchoMode(
                QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
            )
            toggle.setText("Hide" if checked else "Show")

        toggle.toggled.connect(_on_toggle)
        h.addWidget(toggle)
        h.addWidget(status_lbl)

        line_edit.textChanged.connect(lambda _: self._update_key_badges())
        return wrap

    def _update_key_badges(self) -> None:
        for inp, lbl in (
            (self.groq_key_input, self._groq_status),
            (self.tavily_key_input, self._tavily_status),
        ):
            ok = bool(inp.text().strip())
            lbl.setText("Ready" if ok else "Empty")
            col = "#34D399" if ok else "#FBBF24"
            bg = "rgba(52,211,153,0.14)" if ok else "rgba(251,191,36,0.14)"
            lbl.setStyleSheet(
                f"color:{col}; background:{bg}; border-radius:8px; "
                f"padding:2px 8px; font-size:10px; font-weight:700;"
            )

    def _switch_tab(self, idx: int) -> None:
        self._stack.setCurrentIndex(idx)
        for i, b in enumerate(self._tab_buttons):
            b.setChecked(i == idx)

    def _set_theme_choice(self, key: str) -> None:
        self._selected_theme = key
        idx_map = {"system": 0, "dark": 1, "light": 2}
        self.theme_combo.setCurrentIndex(idx_map.get(key, 0))
        for k, btn in self._theme_btns.items():
            btn.setChecked(k == key)
        self._apply_theme_styles()
        self._refresh_preview()

    def _preview_is_dark(self) -> bool:
        if self._selected_theme == "dark":
            return True
        if self._selected_theme == "light":
            return False
        return config.is_dark_mode()

    def _refresh_preview(self) -> None:
        if hasattr(self, "_preview"):
            self._preview.set_state(
                dark=self._preview_is_dark(),
                width_px=int(self.width_spin.value()),
                scale=float(self.scale_spin.value()),
                blur=int(self.blur_slider.value()),
                glow=int(self.glow_slider.value()),
                show_badge=bool(self.badge_checkbox.isChecked()),
            )

    def _apply_theme_styles(self) -> None:
        dark = self._preview_is_dark()
        if dark:
            bg = "#12151E"
            surface = "#1A1F2B"
            border = "#2A3244"
            text = "#E2E8F0"
            sub = "#94A3B8"
            accent = "#38BDF8"
            accent_fg = "#082F49"
            pill_bg = "#1F2636"
            pill_hover = "#293347"
        else:
            bg = "#F5F7FB"
            surface = "#FFFFFF"
            border = "#D5DFED"
            text = "#0F172A"
            sub = "#475569"
            accent = "#0284C7"
            accent_fg = "#FFFFFF"
            pill_bg = "#E8EEF7"
            pill_hover = "#DBE5F4"

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {bg};
                color: {text};
            }}
            QLabel#SettingsTitle {{
                font-size: 17px;
                font-weight: 700;
                color: {text};
            }}
            QLabel#SettingsSubtitle, QLabel#HintLabel {{
                font-size: 11px;
                color: {sub};
            }}
            QGroupBox {{
                background-color: {surface};
                border: 1px solid {border};
                border-radius: 10px;
                margin-top: 10px;
                padding: 14px 12px 12px 12px;
                font-size: 12px;
                font-weight: 700;
                color: {text};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px;
                color: {sub};
            }}
            QLabel {{
                color: {text};
                font-size: 12px;
            }}
            QCheckBox {{
                color: {text};
                font-size: 12px;
                spacing: 8px;
            }}
            QCheckBox::indicator {{
                width: 15px;
                height: 15px;
                border-radius: 4px;
                border: 1px solid {border};
                background-color: {bg};
            }}
            QCheckBox::indicator:checked {{
                background-color: {accent};
                border-color: {accent};
            }}
            QLineEdit, QComboBox {{
                background-color: {bg};
                color: {text};
                border: 1px solid {border};
                border-radius: 7px;
                padding: 5px 8px;
                font-size: 12px;
            }}
            QSpinBox, QDoubleSpinBox {{
                background-color: {bg};
                color: {text};
                border: 1px solid {border};
                border-radius: 7px;
                padding: 2px 6px;
                min-height: 22px;
                font-size: 12px;
            }}
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
                border-color: {accent};
            }}
            QPushButton#TabPill, QPushButton#SegBtn {{
                background-color: {pill_bg};
                color: {sub};
                border: 1px solid {border};
                border-radius: 12px;
                padding: 6px 14px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton#TabPill:hover, QPushButton#SegBtn:hover {{
                background-color: {pill_hover};
                color: {text};
            }}
            QPushButton#TabPill:checked, QPushButton#SegBtn:checked {{
                background-color: {accent};
                color: {accent_fg};
                border-color: {accent};
            }}
            QPushButton#PresetChip, QToolButton#EyeBtn {{
                background-color: {pill_bg};
                color: {sub};
                border: 1px solid {border};
                border-radius: 6px;
                padding: 3px 8px;
                font-size: 11px;
                font-weight: 600;
            }}
            QPushButton#PresetChip:hover, QToolButton#EyeBtn:hover {{
                background-color: {pill_hover};
                color: {text};
            }}
            QPushButton#SecondaryBtn {{
                background-color: {pill_bg};
                color: {text};
                border: 1px solid {border};
                border-radius: 7px;
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton#SecondaryBtn:hover {{
                background-color: {pill_hover};
            }}
            QPushButton#PrimaryBtn {{
                background-color: {accent};
                color: {accent_fg};
                border: 1px solid {accent};
                border-radius: 7px;
                padding: 6px 18px;
                font-size: 12px;
                font-weight: 700;
            }}
            QSlider::groove:horizontal {{
                height: 5px;
                background: {pill_bg};
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: {accent};
                width: 14px;
                height: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }}
        """)

    def _open_features(self) -> None:
        from ui.features_window import FeaturesWindow
        dlg = FeaturesWindow(self)
        dlg.exec()

    def _reset_defaults(self) -> None:
        self._set_theme_choice("system")
        self.width_spin.setValue(600)
        self.scale_spin.setValue(1.00)
        self.max_height_spin.setValue(540)
        self.blur_slider.setValue(48)
        self.glow_slider.setValue(115)
        self.splash_checkbox.setChecked(True)
        self.badge_checkbox.setChecked(True)
        self.llm_model_combo.setCurrentText("openai/gpt-oss-120b")
        self.vision_model_combo.setCurrentText("qwen/qwen3.8-27b")
        self._refresh_preview()

    # ─────────────────────────────────────────────────────────────────────
    # Config Load / Save
    # ─────────────────────────────────────────────────────────────────────

    def _load_config(self) -> None:
        self.groq_key_input.setText(config.get_api_key("GROQ"))
        self.tavily_key_input.setText(config.get_api_key("TAVILY"))
        self._update_key_badges()

        theme = str(config.get("theme", "system")).lower()
        if theme not in ("dark", "light", "system"):
            theme = "system"
        self._set_theme_choice(theme)

        self.width_spin.setValue(config.get_window_width())
        self.scale_spin.setValue(config.get_ui_scale())
        self.max_height_spin.setValue(config.get_max_panel_height())

        blur_val = config.get_blur_amount()
        self.blur_slider.setValue(blur_val)
        self.blur_val_label.setText(f"{blur_val}%")

        glow_val = config.get_glow_intensity()
        self.glow_slider.setValue(glow_val)
        self.glow_val_label.setText(f"{glow_val}%")

        self.splash_checkbox.setChecked(config.get_show_splash())
        self.badge_checkbox.setChecked(config.get_show_intent_badge())

        self.llm_model_combo.setCurrentText(config.get_llm_model())
        self.vision_model_combo.setCurrentText(config.get_vision_model())

    def _save_config(self) -> None:
        config.set("GROQ_API_KEY", self.groq_key_input.text().strip())
        config.set("TAVILY_API_KEY", self.tavily_key_input.text().strip())

        idx = self.theme_combo.currentIndex()
        theme = "dark" if idx == 1 else ("light" if idx == 2 else "system")
        config.set("theme", theme)

        config.set("window_width", int(self.width_spin.value()))
        config.set("ui_scale", round(float(self.scale_spin.value()), 2))
        config.set("max_panel_height", int(self.max_height_spin.value()))
        config.set("blur_amount", int(self.blur_slider.value()))
        config.set("glow_intensity", int(self.glow_slider.value()))
        config.set("show_splash", bool(self.splash_checkbox.isChecked()))
        config.set("show_intent_badge", bool(self.badge_checkbox.isChecked()))

        llm_m = self.llm_model_combo.currentText().strip() or "openai/gpt-oss-120b"
        vision_m = self.vision_model_combo.currentText().strip() or "qwen/qwen3.8-27b"
        config.set("LLM_MODEL", llm_m)
        config.set("VISION_MODEL", vision_m)

        # Invalidate cached LLM so new API key / model takes effect immediately
        try:
            from agent.graph import reset_llm_cache
            reset_llm_cache()
        except Exception:
            pass

        if not self._first_run:
            QMessageBox.information(
                self,
                "Settings Saved",
                "Settings have been saved and applied.",
            )
        self.accept()
