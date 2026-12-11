"""
ui/features_window.py
Detailed, theme-aware Features & How-To Guide dialog for Scenoxis Run.
"""
from __future__ import annotations

import html
import sys
from typing import Dict, List

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)


CATEGORIES = [
    "All",
    "AI & Vision",
    "Media & Images",
    "Productivity",
    "System & Setup",
]


FEATURES_DATA: List[Dict] = [
    {
        "title": "Global Hotkeys & Overlay Navigation",
        "category": "System & Setup",
        "summary": "Summon, navigate, ask follow-ups, and manage Scenoxis Run from anywhere on your desktop.",
        "steps": [
            "Open or toggle the overlay anytime: <code>Alt + Space</code> on Windows, or <code>Option + Shift + Space</code> on macOS (fallback: <code>Control + Option + Space</code>).",
            "Start typing immediately — instant tools (calculator, app search, unit conversions) update live as you type.",
            "Press <code>Enter</code> to run AI chat, open the highlighted app/file/bookmark, or trigger an action dialog.",
            "After any AI response, press <code>Tab</code> to focus the follow-up input without losing conversation context.",
            "Press <code>Esc</code> or click outside the overlay to hide it. Right-click the Windows tray icon (or click the macOS menu bar icon) for <b>Settings</b>, <b>Features</b>, and <b>Quit</b>.",
        ],
        "examples": [
            "<code>Alt + Space</code> — Summon on Windows",
            "<code>Option + Shift + Space</code> — Summon on macOS",
            "<code>Tab</code> — Open follow-up chat input after an answer",
            "<code>Delete</code> — Remove a selected Note or Bookmark",
        ],
        "tip": "You can also ask Scenoxis directly in chat: e.g. \"How do I convert images?\" or \"What shortcuts does Scenoxis have?\"",
    },
    {
        "title": "AI Chat, Live Web Search & Personal Memory",
        "category": "AI & Vision",
        "summary": "Natural-language assistant powered by Groq LLMs, long-term personal memory, and live Tavily web search.",
        "steps": [
            "Open the overlay and type any question or request naturally, then press <code>Enter</code>.",
            "For current events, facts, or live information, Scenoxis automatically queries Tavily web search (when a Tavily API key is configured).",
            "Scenoxis remembers helpful personal context across sessions and uses it only when relevant to your question.",
            "Mathematical formulas (<code>$...$</code> and <code>$$...$$</code>) render as crisp typeset equations, and code blocks include syntax highlighting plus a one-click <b>Copy</b> button.",
        ],
        "examples": [
            "<code>explain transformer attention with math formulas</code>",
            "<code>write a Python binary search function</code>",
            "<code>what are the latest AI announcements today?</code>",
            "<code>how do I use the YouTube downloader in Scenoxis?</code>",
        ],
        "tip": "Long answers auto-continue if they hit a token boundary so responses aren't cut off mid-sentence.",
    },
    {
        "title": "Screen & Active Browser Page Analysis (Vision AI)",
        "category": "AI & Vision",
        "summary": "Captures your screen or current browser view and analyzes text, errors, UI, or diagrams with Vision AI.",
        "steps": [
            "Make sure the window, webpage, error dialog, or diagram you want explained is visible on screen.",
            "Type a screen/page analysis request referencing the screen, window, page, or tab, then press <code>Enter</code>.",
            "Scenoxis captures and compresses the display image automatically and sends it to the configured Vision Model (default: <code>qwen/qwen3.8-27b</code>).",
            "Ask follow-up questions with <code>Tab</code> right after the analysis.",
        ],
        "examples": [
            "<code>analyze the screen</code>",
            "<code>explain this page</code>",
            "<code>what's on my screen</code>",
            "<code>summarize the current tab</code>",
            "<code>capture screen and debug this error</code>",
        ],
        "tip": "General questions containing \"explain\" (like \"explain recursion\") stay in normal AI Chat unless you mention screen/page/tab/window.",
    },
    {
        "title": "YouTube & Instagram Video / Audio Downloader",
        "category": "Media & Images",
        "summary": "Download videos, reels, or audio tracks directly from a pasted URL or your active browser tab.",
        "steps": [
            "Either paste a YouTube or Instagram URL directly into the bar, OR open the video in your browser and type <code>download this video</code>.",
            "Press <code>Enter</code> to fetch available streams grouped by quality: <b>Video + Audio (HQ Muxed)</b>, <b>Video + Audio</b>, <b>Video Only</b>, <b>Audio Only</b>, and <b>Images</b>.",
            "Use the arrow keys and press <code>Enter</code> on the format you want.",
            "Files are saved to your <code>Downloads/Scenoxis</code> folder.",
        ],
        "examples": [
            "<code>download this video</code>",
            "<code>download this</code>",
            "<code>get audio</code>",
            "<code>https://youtu.be/dQw4w9WgXcQ</code>",
        ],
        "tip": "If system <code>ffmpeg</code> is not installed, Scenoxis automatically falls back to its bundled <code>imageio-ffmpeg</code> binary when available.",
    },
    {
        "title": "Image Format Converter",
        "category": "Media & Images",
        "summary": "Convert images cleanly between PNG, JPG/JPEG, WEBP, BMP, GIF, and TIFF without leaving your keyboard.",
        "steps": [
            "Type <code>convert &lt;source&gt; to &lt;target&gt;</code> (for example, <code>convert png to jpg</code>).",
            "Press <code>Enter</code> to open the native file picker and choose your source image.",
            "Choose the destination filename and save location — Scenoxis handles RGB conversion automatically for JPEG/BMP.",
        ],
        "examples": [
            "<code>convert png to jpg</code>",
            "<code>convert webp to png</code>",
            "<code>convert jpg into webp</code>",
        ],
        "tip": "You can also ask Scenoxis in chat (e.g. \"help me convert a png image to jpg\") and it will open the converter prompt.",
    },
    {
        "title": "Image Resizer",
        "category": "Media & Images",
        "summary": "Resize any image to exact pixel dimensions using high-quality Lanczos resampling.",
        "steps": [
            "Type <code>resize &lt;width&gt;x&lt;height&gt;</code> (supports <code>x</code>, <code>*</code>, or <code>by</code>).",
            "Press <code>Enter</code>, select your source image (PNG, JPG, JPEG, WEBP, BMP), and choose where to save the resized copy.",
        ],
        "examples": [
            "<code>resize 1920x1080</code>",
            "<code>resize image to 800x600</code>",
            "<code>resize 512 by 512</code>",
        ],
        "tip": "Output defaults to <code>&lt;filename&gt;_&lt;width&gt;x&lt;height&gt;.&lt;ext&gt;</code> alongside your original file.",
    },
    {
        "title": "Instant App Launcher",
        "category": "Productivity",
        "summary": "Fuzzy-match and launch installed applications in milliseconds.",
        "steps": [
            "Type 2 or more characters (up to 3 words) matching any installed application name.",
            "Live matches appear immediately with a <b>LAUNCH</b> badge.",
            "Use arrow keys if needed and press <code>Enter</code> (or click) to launch the app.",
        ],
        "examples": [
            "<code>code</code> — Launch Visual Studio Code",
            "<code>spotify</code> — Launch Spotify",
            "<code>chrome</code> / <code>safari</code> / <code>terminal</code>",
        ],
        "tip": "Natural questions starting with words like \"who\", \"what\", \"how\", or \"explain\" never hijack into app launch.",
    },
    {
        "title": "Calculator & Scientific Math",
        "category": "Productivity",
        "summary": "Live-as-you-type arithmetic, parentheses, constants, and math functions via asteval.",
        "steps": [
            "Type any valid math expression — results calculate live on every keystroke with a <b>CALC</b> badge.",
            "Press <code>Enter</code> on the result card to copy or dismiss.",
        ],
        "examples": [
            "<code>24 * (100 - 45.3) / pi</code>",
            "<code>sqrt(144) + 2**8</code>",
            "<code>sin(pi / 4) * 100</code>",
        ],
        "tip": "Supports standard operators (<code>+ - * / ** %</code>), <code>pi</code>, <code>e</code>, <code>sqrt</code>, <code>sin</code>, <code>cos</code>, <code>log</code>, and more.",
    },
    {
        "title": "Currency, Temperature & Unit Converter",
        "category": "Productivity",
        "summary": "Real-time currency exchange rates plus instant length, weight, and temperature conversions.",
        "steps": [
            "Type <code>convert &lt;amount&gt; &lt;from&gt; to &lt;to&gt;</code> or simply <code>&lt;amount&gt; &lt;from&gt; to &lt;to&gt;</code>.",
            "Conversions preview live as you type with a <b>CONVERT</b> badge.",
        ],
        "examples": [
            "<code>100 usd to inr</code> or <code>convert 250 eur to usd</code>",
            "<code>25 c to f</code> or <code>300 kelvin to celsius</code>",
            "<code>10 km to miles</code> or <code>72 in to cm</code>",
            "<code>5 kg to lbs</code> or <code>16 oz to g</code>",
        ],
        "tip": "Currency rates are cached locally and refreshed automatically in the background every 24 hours.",
    },
    {
        "title": "Quick Notes",
        "category": "Productivity",
        "summary": "Capture timestamped notes in one line and browse or delete them anytime.",
        "steps": [
            "Save a note by typing <code>note: &lt;your text&gt;</code> and pressing <code>Enter</code>.",
            "Browse saved notes by typing <code>notes</code>, <code>view notes</code>, or <code>my notes</code>.",
            "To remove a note, highlight it in the list and press <code>Delete</code>.",
        ],
        "examples": [
            "<code>note: finish project slides before 5 PM</code>",
            "<code>view notes</code>",
        ],
        "tip": "Notes are stored locally in JSON inside your Scenoxis Run data directory.",
    },
    {
        "title": "Timed Reminders",
        "category": "Productivity",
        "summary": "Schedule quick countdown notifications that fire natively via Windows Toast or macOS Notification Center.",
        "steps": [
            "Type <code>remind me in &lt;duration&gt; &lt;message&gt;</code> (or <code>remind in &lt;duration&gt; &lt;message&gt;</code>) and press <code>Enter</code>.",
            "Supported time units: seconds (<code>s</code>/<code>sec</code>), minutes (<code>m</code>/<code>min</code>), hours (<code>h</code>/<code>hr</code>), and days (<code>d</code>/<code>day</code>).",
        ],
        "examples": [
            "<code>remind me in 10m take a break</code>",
            "<code>remind in 30s check the oven</code>",
            "<code>remind me in 2h call Alex</code>",
        ],
        "tip": "Reminders stay active as long as Scenoxis Run remains running in the system tray / menu bar.",
    },
    {
        "title": "Bookmarks / Watch Later",
        "category": "Productivity",
        "summary": "Save links or your active browser tab for later and reopen them straight from the overlay.",
        "steps": [
            "Type <code>save</code>, <code>bookmark</code>, or <code>watch later</code> to save your current browser tab (or type <code>save &lt;url&gt;</code> manually) and press <code>Enter</code>.",
            "Type <code>bookmarks</code> or <code>saved</code> to view all saved links.",
            "Press <code>Enter</code> on any bookmark to open it in your browser, or <code>Delete</code> to remove it.",
        ],
        "examples": [
            "<code>save</code>",
            "<code>save https://docs.python.org/3/</code>",
            "<code>bookmarks</code>",
        ],
        "tip": "Works seamlessly alongside browser tab detection on Windows and Safari/Chrome/Arc/Brave/Edge on macOS.",
    },
    {
        "title": "Local File Search",
        "category": "Productivity",
        "summary": "Search files across your machine and open them directly from Scenoxis Run.",
        "steps": [
            "Type <code>find &lt;filename&gt;</code> or <code>search &lt;filename&gt;</code> (at least 2 characters).",
            "Matching paths appear live — press <code>Enter</code> or click a file to open it.",
        ],
        "examples": [
            "<code>find quarterly report</code>",
            "<code>search resume.pdf</code>",
        ],
        "tip": "Uses Spotlight (<code>mdfind</code>) built into macOS, and Everything CLI (<code>es.exe</code>) on Windows (requires <code>es.exe</code> in PATH or a <code>bin/</code> folder).",
    },
    {
        "title": "System & Media Controls",
        "category": "System & Setup",
        "summary": "Control playback, system volume, and power state with single-word commands.",
        "steps": [
            "Type any supported media or power command — a <b>MEDIA</b> or <b>SYSTEM</b> action card appears.",
            "Press <code>Enter</code> to execute immediately.",
        ],
        "examples": [
            "Media: <code>play</code>, <code>pause</code>, <code>play/pause</code>, <code>next</code>, <code>skip</code>, <code>previous</code>, <code>prev</code>",
            "Volume: <code>mute</code>, <code>volume 50</code> (0-100)",
            "Power: <code>lock</code>, <code>sleep</code>, <code>shutdown</code>",
        ],
        "tip": "Supports Windows virtual media/system keys as well as macOS Quartz HID / AppleScript / pmset actions.",
    },
    {
        "title": "Settings, Themes, Appearance & Custom AI Models",
        "category": "System & Setup",
        "summary": "Interactive Settings dialog with live overlay preview, API key toggles, layout sliders, and editable AI models.",
        "steps": [
            "Right-click the Scenoxis Run tray icon (Windows) or click the menu bar icon (macOS) and select <b>Settings</b>.",
            "In <b>Appearance</b>, adjust <b>Theme</b> (System / Dark / Light), <b>Window Width</b> (480-960 px), <b>UI Scale</b> (0.80x-1.60x), <b>Max Response Height</b> (320-760 px), <b>Blur Amount</b> (0-100%), <b>Intent Badge</b> visibility, and (Windows) <b>Logo Glow Intensity</b> & <b>Startup Splash Screen</b> while watching the live preview.",
            "In <b>AI &amp; Models</b>, choose or type custom IDs into the editable <b>Chat Model</b> and <b>Vision Model</b> fields.",
            "In <b>API Keys</b>, enter your <b>Groq API Key</b> and <b>Tavily API Key</b> (with Show/Hide toggles and status indicators) or click <b>Reset Defaults</b> anytime.",
        ],
        "examples": [
            "Default Vision Model: <code>qwen/qwen3.8-27b</code> (editable)",
            "Default Chat Model: <code>openai/gpt-oss-120b</code> (or <code>llama-3.3-70b-versatile</code>, <code>qwen/qwen3-32b</code>, etc.)",
        ],
        "tip": "Click Save to apply theme, width, scale, max height, blur, glow, and model updates immediately.",
    },
]


class FeaturesWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Scenoxis Run — Features & How-To Guide")
        self.setMinimumSize(720, 620)
        self.resize(780, 680)
        self._active_category = "All"
        self._dark = self._detect_dark_mode()
        self._setup_icon()
        self._setup_ui()
        self._apply_theme()
        self._render_features()

    @staticmethod
    def _detect_dark_mode() -> bool:
        try:
            from core.config import is_dark_mode
            return is_dark_mode()
        except Exception:
            return True

    def _setup_icon(self) -> None:
        try:
            from core.config import get_resource_path
            icon = QIcon(get_resource_path("assets", "icon.png"))
            if not icon.isNull():
                self.setWindowIcon(icon)
        except Exception:
            pass

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(12)

        # ── Header bar ────────────────────────────────────────────────────
        header = QWidget()
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(0, 0, 0, 0)
        h_layout.setSpacing(12)

        logo_lbl = QLabel()
        logo_lbl.setFixedSize(40, 40)
        try:
            from core.config import get_resource_path
            pix = QPixmap(get_resource_path("assets", "icon.png"))
            if not pix.isNull():
                logo_lbl.setPixmap(
                    pix.scaled(
                        QSize(38, 38),
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
        except Exception:
            pass
        h_layout.addWidget(logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self._title_lbl = QLabel("Scenoxis Run — Features & How-To Guide")
        self._title_lbl.setObjectName("GuideTitle")
        hotkey_hint = (
            "Option+Shift+Space on macOS"
            if sys.platform == "darwin"
            else "Alt+Space on Windows"
        )
        self._sub_lbl = QLabel(
            f"Summon anytime with {hotkey_hint}  •  Press Tab after answers for follow-ups  •  Esc to close"
        )
        self._sub_lbl.setObjectName("GuideSubtitle")
        title_col.addWidget(self._title_lbl)
        title_col.addWidget(self._sub_lbl)
        h_layout.addLayout(title_col, 1)

        root.addWidget(header)

        # ── Filter & category row ─────────────────────────────────────────
        controls_row = QHBoxLayout()
        controls_row.setSpacing(6)

        self._cat_group = QButtonGroup(self)
        self._cat_group.setExclusive(True)
        self._cat_buttons: list[QPushButton] = []
        for cat in CATEGORIES:
            btn = QPushButton(cat.replace("&", "&&"))
            btn.setCheckable(True)
            btn.setObjectName("CatPill")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if cat == "All":
                btn.setChecked(True)
            btn.clicked.connect(lambda checked=False, c=cat: self._set_category(c))
            self._cat_group.addButton(btn)
            self._cat_buttons.append(btn)
            controls_row.addWidget(btn)

        controls_row.addStretch()

        self._filter_input = QLineEdit()
        self._filter_input.setObjectName("GuideFilter")
        self._filter_input.setPlaceholderText("Filter features or commands...")
        self._filter_input.setClearButtonEnabled(True)
        self._filter_input.setMinimumWidth(195)
        self._filter_input.textChanged.connect(lambda _: self._render_features())
        controls_row.addWidget(self._filter_input)

        root.addLayout(controls_row)

        # ── Rich formatted guide browser ──────────────────────────────────
        self.browser = QTextBrowser()
        self.browser.setObjectName("GuideBrowser")
        self.browser.setOpenExternalLinks(True)
        root.addWidget(self.browser, 1)

        # ── Footer ────────────────────────────────────────────────────────
        footer = QHBoxLayout()
        self._footer_tip = QLabel(
            "Tip: Ask Scenoxis directly in chat (e.g. \"How do I download YouTube videos?\") for instant help."
        )
        self._footer_tip.setObjectName("FooterTip")
        footer.addWidget(self._footer_tip, 1)

        self.close_btn = QPushButton("Close")
        self.close_btn.setObjectName("CloseBtn")
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.clicked.connect(self.accept)
        footer.addWidget(self.close_btn)
        root.addLayout(footer)

    def _apply_theme(self) -> None:
        if self._dark:
            bg = "#12151E"
            surface = "#1A1F2B"
            border = "#2A3244"
            text = "#E2E8F0"
            sub = "#94A3B8"
            accent = "#38BDF8"
            pill_bg = "#1E2534"
            pill_hover = "#273145"
        else:
            bg = "#F5F7FB"
            surface = "#FFFFFF"
            border = "#D8E0EC"
            text = "#0F172A"
            sub = "#475569"
            accent = "#0284C7"
            pill_bg = "#E8EEF7"
            pill_hover = "#DBE5F4"

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {bg};
                color: {text};
            }}
            QLabel#GuideTitle {{
                font-size: 18px;
                font-weight: 700;
                color: {text};
            }}
            QLabel#GuideSubtitle {{
                font-size: 12px;
                color: {sub};
            }}
            QLabel#FooterTip {{
                font-size: 11px;
                color: {sub};
            }}
            QPushButton#CatPill {{
                background-color: {pill_bg};
                color: {sub};
                border: 1px solid {border};
                border-radius: 12px;
                padding: 5px 11px;
                font-size: 11px;
                font-weight: 600;
            }}
            QPushButton#CatPill:hover {{
                background-color: {pill_hover};
                color: {text};
            }}
            QPushButton#CatPill:checked {{
                background-color: {accent};
                color: #FFFFFF;
                border-color: {accent};
            }}
            QLineEdit#GuideFilter {{
                background-color: {surface};
                color: {text};
                border: 1px solid {border};
                border-radius: 8px;
                padding: 5px 10px;
                font-size: 12px;
            }}
            QLineEdit#GuideFilter:focus {{
                border-color: {accent};
            }}
            QTextBrowser#GuideBrowser {{
                background-color: {surface};
                color: {text};
                border: 1px solid {border};
                border-radius: 10px;
                padding: 10px;
                font-size: 13px;
            }}
            QPushButton#CloseBtn {{
                background-color: {pill_bg};
                color: {text};
                border: 1px solid {border};
                border-radius: 7px;
                padding: 6px 18px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton#CloseBtn:hover {{
                background-color: {pill_hover};
            }}
        """)

    def _set_category(self, cat: str) -> None:
        self._active_category = cat
        self._render_features()

    def _render_features(self) -> None:
        query = self._filter_input.text().strip().lower()
        selected: List[Dict] = []
        for feat in FEATURES_DATA:
            if self._active_category != "All" and feat["category"] != self._active_category:
                continue
            if query:
                haystack = " ".join([
                    feat["title"],
                    feat["category"],
                    feat["summary"],
                    " ".join(feat["steps"]),
                    " ".join(feat["examples"]),
                    feat.get("tip", ""),
                ]).lower()
                if query not in haystack:
                    continue
            selected.append(feat)

        self.browser.setHtml(self._build_html(selected, query))

    def _build_html(self, features: List[Dict], query: str) -> str:
        if self._dark:
            card_bg = "#202736"
            card_border = "#2E384D"
            heading_col = "#F8FAFC"
            body_col = "#CBD5E1"
            muted_col = "#94A3B8"
            badge_bg = "#27344A"
            badge_col = "#7DD3FC"
            code_bg = "#131823"
            code_col = "#7DD3FC"
            ex_bg = "#19202D"
            tip_bg = "#1B2538"
            tip_col = "#A5F3FC"
            divider_col = "#2C3548"
        else:
            card_bg = "#F8FAFC"
            card_border = "#DCE3EE"
            heading_col = "#0F172A"
            body_col = "#334155"
            muted_col = "#64748B"
            badge_bg = "#E0F2FE"
            badge_col = "#0369A1"
            code_bg = "#E8EEF7"
            code_col = "#0369A1"
            ex_bg = "#F1F5F9"
            tip_bg = "#EFF6FF"
            tip_col = "#1E40AF"
            divider_col = "#E2E8F0"

        css = f"""
        <style>
            body {{
                font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
                color: {body_col};
                line-height: 1.5;
                margin: 4px 8px;
            }}
            code {{
                font-family: 'Cascadia Code', 'Consolas', 'Menlo', monospace;
                background-color: {code_bg};
                color: {code_col};
                padding: 2px 5px;
                font-size: 12px;
            }}
            h2 {{
                color: {heading_col};
                font-size: 15px;
                margin: 0;
                padding: 0;
            }}
            h3 {{
                color: {heading_col};
                font-size: 12px;
                text-transform: uppercase;
                letter-spacing: 0.6px;
                margin: 10px 0 4px 0;
            }}
            p {{
                margin: 4px 0 8px 0;
                font-size: 13px;
            }}
            ol, ul {{
                margin: 4px 0 8px 0;
                padding-left: 20px;
            }}
            li {{
                margin-bottom: 4px;
                font-size: 13px;
            }}
            .count-line {{
                color: {muted_col};
                font-size: 12px;
                margin-bottom: 10px;
            }}
        </style>
        """

        if not features:
            return (
                f"<html><head>{css}</head><body>"
                f"<p style='color:{muted_col}; padding: 24px; text-align:center;'>"
                f"No features matched <b>\"{html.escape(query)}\"</b>. Try clearing the filter or switching to <b>All</b>."
                f"</p></body></html>"
            )

        blocks = [
            f"<div class='count-line'>Showing <b>{len(features)}</b> of <b>{len(FEATURES_DATA)}</b> features"
            + (f" matching <i>\"{html.escape(query)}\"</i>" if query else "")
            + "</div>"
        ]

        for feat in features:
            steps_html = "".join(f"<li>{step}</li>" for step in feat["steps"])
            ex_html = "".join(f"<li>{ex}</li>" for ex in feat["examples"])
            tip_html = ""
            if feat.get("tip"):
                tip_html = (
                    f"<table width='100%' cellspacing='0' cellpadding='8' "
                    f"style='background-color:{tip_bg}; margin-top:8px;'>"
                    f"<tr><td style='color:{tip_col}; font-size:12px;'>"
                    f"<b>Tip:</b> {feat['tip']}"
                    f"</td></tr></table>"
                )

            card = f"""
            <table width='100%' cellspacing='0' cellpadding='14'
                   style='background-color:{card_bg}; border:1px solid {card_border}; margin-bottom:14px;'>
              <tr>
                <td>
                  <table width='100%' cellspacing='0' cellpadding='0'>
                    <tr>
                      <td align='left'><h2>{html.escape(feat['title'])}</h2></td>
                      <td align='right'>
                        <span style='background-color:{badge_bg}; color:{badge_col}; font-size:11px; font-weight:600; padding:3px 8px;'>
                          {html.escape(feat['category'])}
                        </span>
                      </td>
                    </tr>
                  </table>
                  <p style='color:{muted_col}; margin-top:6px;'>{html.escape(feat['summary'])}</p>
                  <table width='100%' cellspacing='0' cellpadding='0' style='margin:6px 0;'><tr><td height='1' style='background-color:{divider_col}; font-size:1px; line-height:1px;'>&nbsp;</td></tr></table>
                  <h3>How to Use</h3>
                  <ol>{steps_html}</ol>
                  <table width='100%' cellspacing='0' cellpadding='8' style='background-color:{ex_bg}; margin-top:6px;'>
                    <tr>
                      <td>
                        <div style='color:{heading_col}; font-size:12px; font-weight:700; margin-bottom:4px;'>Try These Commands</div>
                        <ul style='margin:0; padding-left:18px;'>{ex_html}</ul>
                      </td>
                    </tr>
                  </table>
                  {tip_html}
                </td>
              </tr>
            </table>
            """
            blocks.append(card)

        return f"<html><head>{css}</head><body>{''.join(blocks)}</body></html>"
