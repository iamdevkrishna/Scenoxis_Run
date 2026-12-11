"""
ui/splash_screen.py
Windows startup splash screen for Scenoxis Run.

Displays a DaVinci-style dark glass splash card with:
  - Full-color Scenoxis logo with animated multi-color aura glow
  - "SCENOXIS" title and tracked "RUN" subtitle below it
  - Helpful rotating tip and live loading status
  - Sweeping gradient progress bar
"""
from __future__ import annotations

import math
import random
from typing import Optional

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QGuiApplication,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget

from core.config import get_resource_path

_TIPS = [
    "Tip: Press Alt+Space anywhere to summon Scenoxis Run.",
    "Tip: Type 'analyse the screen' to inspect what is currently on your display.",
    "Tip: Type 'convert png to jpg' or '100 usd to inr' for instant conversions.",
    "Tip: Ask math or coding questions for visual formulas and highlighted code.",
    "Tip: Press Tab after any AI response to ask a follow-up question.",
    "Tip: Paste a YouTube link or type 'download this video' while watching.",
]


class ScenoxisSplash(QWidget):
    """Animated Windows startup splash screen with glowing multi-color logo."""

    finished = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.SplashScreen
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(460, 320)

        self._phase = 0.0
        self._bar_phase = 0.0
        self._status = "Starting Scenoxis Run..."
        self._tip = random.choice(_TIPS)
        self._closing = False

        self._logo_pix: Optional[QPixmap] = None
        self._glow_pix: Optional[QPixmap] = None
        self._load_logo()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)

        self._fade_anim: Optional[QPropertyAnimation] = None
        self._center_on_screen()

    def _load_logo(self) -> None:
        path = get_resource_path("assets", "icon.png")
        pix = QPixmap(path)
        if not pix.isNull():
            self._logo_pix = pix
            # Downsample + smooth upscale produces a deep, soft feathered bloom
            tiny = pix.scaled(
                14, 14,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._glow_pix = tiny.scaled(
                160, 160,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )

    def _center_on_screen(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            x = geo.x() + (geo.width() - self.width()) // 2
            y = geo.y() + (geo.height() - self.height()) // 2
            self.move(x, y)

    def set_status(self, text: str) -> None:
        self._status = text
        self.update()

    def fade_out_and_close(self) -> None:
        if self._closing:
            return
        self._closing = True
        self._status = "Ready  •  Press Alt+Space anytime"
        self.update()

        self._fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_anim.setDuration(280)
        self._fade_anim.setStartValue(1.0)
        self._fade_anim.setEndValue(0.0)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade_anim.finished.connect(self._on_faded)
        self._fade_anim.start()

    def _on_faded(self) -> None:
        self._timer.stop()
        self.hide()
        self.finished.emit()
        self.deleteLater()

    def _tick(self) -> None:
        self._phase = (self._phase + 0.045) % (math.pi * 2.0)
        self._bar_phase = (self._bar_phase + 0.016) % 1.0
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        w, h = float(self.width()), float(self.height())
        rect = QRectF(1.0, 1.0, w - 2.0, h - 2.0)
        clip = QPainterPath()
        clip.addRoundedRect(rect, 16.0, 16.0)
        p.setClipPath(clip)

        # ── Card dark glass gradient backdrop ────────────────────────────────
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0.0, QColor(14, 16, 22, 246))
        bg.setColorAt(0.55, QColor(18, 20, 28, 248))
        bg.setColorAt(1.0, QColor(12, 14, 20, 246))
        p.fillRect(rect, QBrush(bg))

        # ── Animated multi-color ambient glow behind the logo ────────────────
        pulse = 0.5 + 0.5 * math.sin(self._phase)
        cx = w * 0.5
        cy = 96.0
        orbit_x = math.cos(self._phase * 0.8) * 10.0
        orbit_y = math.sin(self._phase * 0.8) * 6.0

        aura_specs = [
            (cx - 28 + orbit_x, cy - 22 + orbit_y, 132.0, QColor(255, 152, 24, int(56 + 34 * pulse))),
            (cx + 24 - orbit_x, cy - 4 - orbit_y, 138.0, QColor(240, 30, 122, int(58 + 36 * pulse))),
            (cx - 20 - orbit_y, cy + 20 + orbit_x * 0.5, 132.0, QColor(124, 62, 232, int(50 + 30 * pulse))),
            (cx + 26 + orbit_x * 0.5, cy + 26 - orbit_y, 126.0, QColor(40, 200, 255, int(48 + 30 * pulse))),
        ]
        for ax, ay, rad, col in aura_specs:
            rg = QRadialGradient(QPointF(ax, ay), rad)
            rg.setColorAt(0.00, col)
            rg.setColorAt(0.28, QColor(col.red(), col.green(), col.blue(), int(col.alpha() * 0.62)))
            rg.setColorAt(0.56, QColor(col.red(), col.green(), col.blue(), int(col.alpha() * 0.24)))
            rg.setColorAt(0.82, QColor(col.red(), col.green(), col.blue(), int(col.alpha() * 0.06)))
            rg.setColorAt(1.00, QColor(col.red(), col.green(), col.blue(), 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(rg))
            p.drawEllipse(QPointF(ax, ay), rad, rad)

        # ── Multi-pass feathered glowing logo + crisp foreground logo ────────
        logo_size = 86.0
        logo_x = cx - logo_size * 0.5
        logo_y = cy - logo_size * 0.5
        if self._logo_pix is not None:
            glow_src = self._glow_pix or self._logo_pix
            for extra, alpha in (
                (36.0, 0.24 + 0.16 * pulse),
                (20.0, 0.34 + 0.20 * pulse),
                (9.0, 0.42 + 0.22 * pulse),
            ):
                p.save()
                p.setOpacity(alpha)
                glow_rect = QRectF(
                    logo_x - extra * 0.5,
                    logo_y - extra * 0.5,
                    logo_size + extra,
                    logo_size + extra,
                )
                p.drawPixmap(glow_rect.toRect(), glow_src)
                p.restore()

            p.drawPixmap(
                QRectF(logo_x, logo_y, logo_size, logo_size).toRect(),
                self._logo_pix,
            )

        # ── Wordmark: SCENOXIS at top, RUN small below it ────────────────────
        title_font = QFont("Segoe UI Variable Display", 21, QFont.Weight.Bold)
        title_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 6.5)
        p.setFont(title_font)
        p.setPen(QColor(255, 255, 255, 245))
        p.drawText(QRectF(24, 152, w - 48, 34), Qt.AlignmentFlag.AlignCenter, "SCENOXIS")

        sub_font = QFont("Segoe UI Variable", 9, QFont.Weight.DemiBold)
        sub_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 7.0)
        p.setFont(sub_font)
        p.setPen(QColor(195, 212, 245, 190))
        p.drawText(QRectF(24, 184, w - 48, 20), Qt.AlignmentFlag.AlignCenter, "RUN")

        # ── Divider above DaVinci-style footer ───────────────────────────────
        p.setPen(QPen(QColor(255, 255, 255, 20), 1.0))
        p.drawLine(QPointF(36, 224), QPointF(w - 36, 224))

        # ── Tip text ─────────────────────────────────────────────────────────
        tip_font = QFont("Segoe UI Variable", 9, QFont.Weight.Normal)
        p.setFont(tip_font)
        p.setPen(QColor(255, 255, 255, 165))
        p.drawText(
            QRectF(36, 232, w - 72, 34),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap,
            self._tip,
        )

        # ── Status text ──────────────────────────────────────────────────────
        status_font = QFont("Segoe UI Variable", 8, QFont.Weight.Medium)
        p.setFont(status_font)
        p.setPen(QColor(170, 195, 235, 185))
        p.drawText(QRectF(36, 270, w - 72, 18), Qt.AlignmentFlag.AlignCenter, self._status)

        # ── Glowing multi-color progress shimmer bar ─────────────────────────
        bar_x, bar_y, bar_w, bar_h = 44.0, h - 22.0, w - 88.0, 3.0
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 18))
        p.drawRoundedRect(QRectF(bar_x, bar_y, bar_w, bar_h), 1.5, 1.5)

        seg_w = bar_w * 0.42
        seg_x = bar_x + self._bar_phase * (bar_w + seg_w) - seg_w
        bar_grad = QLinearGradient(seg_x, 0, seg_x + seg_w, 0)
        bar_grad.setColorAt(0.0, QColor(255, 160, 30, 0))
        bar_grad.setColorAt(0.25, QColor(255, 145, 35, 225))
        bar_grad.setColorAt(0.55, QColor(240, 35, 130, 235))
        bar_grad.setColorAt(0.80, QColor(55, 195, 255, 225))
        bar_grad.setColorAt(1.0, QColor(55, 195, 255, 0))

        bar_clip = QPainterPath()
        bar_clip.addRoundedRect(QRectF(bar_x, bar_y, bar_w, bar_h), 1.5, 1.5)
        p.setClipPath(bar_clip)
        p.fillRect(QRectF(seg_x, bar_y, seg_w, bar_h), QBrush(bar_grad))

        # ── Card border ──────────────────────────────────────────────────────
        p.setClipping(False)
        border_grad = QLinearGradient(0, 0, w, h)
        border_grad.setColorAt(0.0, QColor(255, 255, 255, 55))
        border_grad.setColorAt(0.5, QColor(255, 255, 255, 22))
        border_grad.setColorAt(1.0, QColor(255, 255, 255, 38))
        p.setPen(QPen(QBrush(border_grad), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(rect, 16.0, 16.0)
        p.end()
