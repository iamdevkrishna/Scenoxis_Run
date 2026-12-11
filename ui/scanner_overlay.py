"""
ui/scanner_overlay.py
A full-screen transparent overlay that displays a neon splash-matched
scanning animation while the vision model analyzes the screen, without
blocking PC usage.
"""
from __future__ import annotations

import math
from typing import Optional

from PySide6.QtCore import Qt, QTimer, Property, QPointF, QRectF
from PySide6.QtGui import (
    QBrush,
    QColor,
    QConicalGradient,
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


# Scenoxis neon spectrum (matches ScenoxisSplash aura palette)
_NEON_AMBER = QColor(255, 152, 24)
_NEON_MAGENTA = QColor(240, 30, 122)
_NEON_VIOLET = QColor(124, 62, 232)
_NEON_CYAN = QColor(40, 200, 255)


class ScannerOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        # Cover primary screen
        screen = QGuiApplication.primaryScreen()
        if screen:
            self.setGeometry(screen.geometry())

        self._angle = 0.0
        self._phase = 0.0
        self._scan_pos = 0.0

        self._logo_pix: Optional[QPixmap] = None
        self._glow_pix: Optional[QPixmap] = None
        self._load_logo()
        self._model_label = self._load_model_label()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    @staticmethod
    def _load_model_label() -> str:
        try:
            from core.config import get_vision_model
            model = get_vision_model()
            return model.split("/")[-1] if "/" in model else model
        except Exception:
            return "qwen3.8-27b"

    def _load_logo(self) -> None:
        try:
            from core.config import get_resource_path
            pix = QPixmap(get_resource_path("assets", "icon.png"))
            if not pix.isNull():
                self._logo_pix = pix
                tiny = pix.scaled(
                    12, 12,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self._glow_pix = tiny.scaled(
                    64, 64,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
        except Exception:
            pass

    def _tick(self) -> None:
        self._angle = (self._angle + 2.8) % 360.0
        self._phase = (self._phase + 0.065) % (math.pi * 2.0)
        self._scan_pos = (self._scan_pos + 0.011) % 1.0
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._timer.isActive():
            self._timer.start(16)

    def hideEvent(self, event):
        super().hideEvent(event)
        self._timer.stop()

    def get_angle(self) -> float:
        return self._angle

    def set_angle(self, val: float):
        self._angle = val
        self.update()

    angle = Property(float, get_angle, set_angle)

    @staticmethod
    def _make_neon_conical(cx: float, cy: float, angle: float, alpha: int) -> QConicalGradient:
        grad = QConicalGradient(cx, cy, angle)
        stops = (
            (0.00, _NEON_AMBER),
            (0.25, _NEON_MAGENTA),
            (0.50, _NEON_VIOLET),
            (0.75, _NEON_CYAN),
            (1.00, _NEON_AMBER),
        )
        for pos, col in stops:
            grad.setColorAt(pos, QColor(col.red(), col.green(), col.blue(), alpha))
        return grad

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        w = float(self.width())
        h = float(self.height())
        cx, cy = w * 0.5, h * 0.5
        pulse = 0.5 + 0.5 * math.sin(self._phase)

        # ── 1. Soft orbiting corner neon auras (splash-matched palette) ───────
        drift_x = math.cos(self._phase) * 32.0
        drift_y = math.sin(self._phase) * 24.0
        corner_auras = [
            (w * 0.08 + drift_x, h * 0.08 + drift_y, max(w, h) * 0.24, _NEON_AMBER, int(36 + 22 * pulse)),
            (w * 0.92 - drift_x, h * 0.12 - drift_y, max(w, h) * 0.26, _NEON_MAGENTA, int(40 + 24 * pulse)),
            (w * 0.10 - drift_y, h * 0.90 + drift_x, max(w, h) * 0.24, _NEON_VIOLET, int(36 + 22 * pulse)),
            (w * 0.90 + drift_x, h * 0.88 - drift_y, max(w, h) * 0.25, _NEON_CYAN, int(38 + 24 * pulse)),
        ]
        painter.setPen(Qt.PenStyle.NoPen)
        for ax, ay, rad, col, alpha in corner_auras:
            rg = QRadialGradient(QPointF(ax, ay), rad)
            rg.setColorAt(0.00, QColor(col.red(), col.green(), col.blue(), alpha))
            rg.setColorAt(0.45, QColor(col.red(), col.green(), col.blue(), int(alpha * 0.35)))
            rg.setColorAt(1.00, QColor(col.red(), col.green(), col.blue(), 0))
            painter.setBrush(QBrush(rg))
            painter.drawEllipse(QPointF(ax, ay), rad, rad)

        # ── 2. Sweeping horizontal neon scan beam ────────────────────────────
        scan_y = self._scan_pos * h
        beam_h = 90.0
        wake = QLinearGradient(0.0, scan_y - beam_h, 0.0, scan_y + 18.0)
        wake.setColorAt(0.00, QColor(40, 200, 255, 0))
        wake.setColorAt(0.60, QColor(124, 62, 232, int(22 + 12 * pulse)))
        wake.setColorAt(0.84, QColor(240, 30, 122, int(46 + 18 * pulse)))
        wake.setColorAt(0.88, QColor(255, 190, 220, int(90 + 30 * pulse)))
        wake.setColorAt(1.00, QColor(40, 200, 255, 0))
        painter.setBrush(QBrush(wake))
        painter.drawRect(QRectF(0.0, scan_y - beam_h, w, beam_h + 18.0))

        # Razor neon line on the wavefront
        line_grad = QLinearGradient(0.0, scan_y, w, scan_y)
        line_grad.setColorAt(0.00, QColor(255, 152, 24, 90))
        line_grad.setColorAt(0.35, QColor(240, 30, 122, 165))
        line_grad.setColorAt(0.68, QColor(124, 62, 232, 165))
        line_grad.setColorAt(1.00, QColor(40, 200, 255, 110))
        painter.setPen(QPen(QBrush(line_grad), 1.8))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(QPointF(0.0, scan_y), QPointF(w, scan_y))

        # ── 3. Layered feathered neon perimeter border ───────────────────────
        perimeter_layers = (
            (28.0, int(42 + 18 * pulse), 14.0),
            (15.0, int(92 + 28 * pulse), 8.0),
            (6.0, int(190 + 35 * pulse), 3.0),
        )
        for thickness, alpha, inset in perimeter_layers:
            grad = self._make_neon_conical(cx, cy, self._angle, alpha)
            pen = QPen(QBrush(grad), thickness)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.drawRoundedRect(QRectF(inset, inset, w - inset * 2.0, h - inset * 2.0), 12.0, 12.0)

        # Bright luminous inner highlight rim
        core_grad = self._make_neon_conical(cx, cy, self._angle + 18.0, 240)
        core_pen = QPen(QBrush(core_grad), 2.0)
        painter.setPen(core_pen)
        painter.drawRoundedRect(QRectF(1.5, 1.5, w - 3.0, h - 3.0), 10.0, 10.0)

        # ── 4. Top-right neon glass HUD pill ─────────────────────────────────
        box_w, box_h = 256.0, 54.0
        box_x = w - box_w - 36.0
        box_y = 32.0
        pill_rect = QRectF(box_x, box_y, box_w, box_h)

        # Soft outer neon glow behind pill
        pill_glow = QRadialGradient(pill_rect.center(), box_w * 0.65)
        pill_glow.setColorAt(0.0, QColor(240, 30, 122, int(42 + 24 * pulse)))
        pill_glow.setColorAt(0.6, QColor(40, 200, 255, int(20 + 14 * pulse)))
        pill_glow.setColorAt(1.0, QColor(40, 200, 255, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(pill_glow))
        painter.drawRoundedRect(pill_rect.adjusted(-16.0, -10.0, 16.0, 10.0), 20.0, 20.0)

        # Glass background
        pill_clip = QPainterPath()
        pill_clip.addRoundedRect(pill_rect, 13.0, 13.0)
        painter.save()
        painter.setClipPath(pill_clip)

        bg = QLinearGradient(box_x, box_y, box_x + box_w, box_y + box_h)
        bg.setColorAt(0.0, QColor(14, 16, 24, 240))
        bg.setColorAt(1.0, QColor(20, 22, 34, 240))
        painter.fillRect(pill_rect, QBrush(bg))

        # Bottom neon shimmer strip inside pill
        bar_y = box_y + box_h - 3.0
        shimmer = QLinearGradient(box_x, bar_y, box_x + box_w, bar_y)
        shift = (self._angle / 360.0)
        shimmer.setColorAt(0.0, _NEON_CYAN if shift > 0.5 else _NEON_AMBER)
        shimmer.setColorAt(0.35, _NEON_MAGENTA)
        shimmer.setColorAt(0.70, _NEON_VIOLET)
        shimmer.setColorAt(1.0, _NEON_CYAN)
        painter.fillRect(QRectF(box_x, bar_y, box_w, 3.0), QBrush(shimmer))
        painter.restore()

        # Neon border around pill
        border_grad = self._make_neon_conical(
            pill_rect.center().x(), pill_rect.center().y(), -self._angle, 210
        )
        painter.setPen(QPen(QBrush(border_grad), 1.4))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(pill_rect, 13.0, 13.0)

        # Glowing mini logo inside pill
        if self._logo_pix is not None:
            logo_rect = QRectF(box_x + 12.0, box_y + 11.0, 30.0, 30.0)
            if self._glow_pix is not None:
                painter.save()
                painter.setOpacity(0.55 + 0.30 * pulse)
                painter.drawPixmap(logo_rect.adjusted(-4.0, -4.0, 4.0, 4.0).toRect(), self._glow_pix)
                painter.restore()
            painter.drawPixmap(logo_rect.toRect(), self._logo_pix)

        # HUD Text
        text_x = box_x + 52.0
        painter.setPen(QColor(246, 248, 255, 245))
        painter.setFont(QFont("Segoe UI Variable Text", 11, QFont.Weight.DemiBold))
        painter.drawText(
            QRectF(text_x, box_y + 8.0, box_w - 62.0, 22.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            "Analyzing screen...",
        )

        painter.setPen(QColor(175, 210, 255, 195))
        painter.setFont(QFont("Segoe UI Variable Text", 9, QFont.Weight.Normal))
        painter.drawText(
            QRectF(text_x, box_y + 27.0, box_w - 62.0, 18.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            f"VISION AI  •  {self._model_label}",
        )

        painter.end()
