"""Glass-styled native offer for filling a saved login."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .theme import DIALOG_STYLE


class AutofillOffer(QWidget):
    fill_requested = Signal(str)
    dismissed = Signal()

    def __init__(self, hostname, entries, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedWidth(360)
        self.setStyleSheet(DIALOG_STYLE)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(10, 10, 10, 10)

        surface = QFrame(self)
        surface.setObjectName("dialogSurface")
        shadow = QGraphicsDropShadowEffect(surface)
        shadow.setBlurRadius(26)
        shadow.setColor(QColor(18, 35, 62, 92))
        shadow.setOffset(0, 8)
        surface.setGraphicsEffect(shadow)
        outer_layout.addWidget(surface)

        layout = QVBoxLayout(surface)
        layout.setContentsMargins(18, 15, 18, 16)
        layout.setSpacing(10)

        heading = QLabel("Saved login available")
        heading.setObjectName("dialogTitle")
        layout.addWidget(heading)

        message = QLabel(f"Use a saved login for {hostname}?")
        message.setObjectName("dialogMessage")
        message.setWordWrap(True)
        layout.addWidget(message)

        self.account_combo = QComboBox()
        self.account_combo.setAccessibleName("Saved account")
        self.account_combo.setStyleSheet(
            "QComboBox { background: rgba(255,255,255,155); color: #111827; "
            "border: 1px solid rgba(239,247,255,190); border-radius: 7px; padding: 7px; }"
        )
        for entry in entries:
            label = entry["username"] or entry["site"] or "Saved account"
            self.account_combo.addItem(label, entry["id"])
        layout.addWidget(self.account_combo)

        footer = QHBoxLayout()
        footer.addStretch(1)

        dismiss_button = QPushButton("Not now")
        dismiss_button.clicked.connect(self.dismissed.emit)
        footer.addWidget(dismiss_button)

        fill_button = QPushButton("Autofill")
        fill_button.setDefault(True)
        fill_button.clicked.connect(self._request_fill)
        footer.addWidget(fill_button)
        layout.addLayout(footer)

    def _request_fill(self):
        entry_id = self.account_combo.currentData()
        if entry_id:
            self.fill_requested.emit(str(entry_id))
        self.dismissed.emit()
