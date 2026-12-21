"""Reusable Qt controls for OutFera's native UI."""
from PySide6.QtCore import Qt, QRectF, QSize
from PySide6.QtGui import QColor, QFontMetrics, QPainter
from PySide6.QtWidgets import QCheckBox


class ToggleSwitch(QCheckBox):
    """A compact, keyboard-accessible toggle used for boolean settings."""

    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(34)

    def sizeHint(self):
        return QSize(58 + QFontMetrics(self.font()).horizontalAdvance(self.text()), 34)

    def paintEvent(self, event):
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        track = QRectF(2, (self.height() - 22) / 2, 42, 22)
        dark_mode = self.window().property("darkMode") is True
        if not self.isEnabled():
            track_color = QColor("#545b65" if dark_mode else "#c7c9ce")
        else:
            track_color = QColor(
                "#8ab4f8" if self.isChecked() and dark_mode
                else "#2864dc" if self.isChecked()
                else "#545b65" if dark_mode
                else "#c7c9ce"
            )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track_color)
        painter.drawRoundedRect(track, 11, 11)
        knob_x = 24 if self.isChecked() else 5
        painter.setBrush(QColor("#ffffff"))
        painter.drawEllipse(QRectF(knob_x, (self.height() - 16) / 2, 16, 16))
        painter.setPen(QColor(
            "#e8eaed" if dark_mode and self.isEnabled()
            else "#202124" if self.isEnabled()
            else "#9aa0a6" if dark_mode
            else "#8a8d93"
        ))
        painter.drawText(
            QRectF(54, 0, max(0, self.width() - 54), self.height()),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            self.text(),
        )
