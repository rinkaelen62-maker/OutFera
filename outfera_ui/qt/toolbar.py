"""Qt toolbar component with browser actions exposed as signals."""
from collections.abc import Callable

from PySide6.QtCore import QLineF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QLabel, QLineEdit, QMenu, QSizePolicy, QToolBar, QToolButton, QWidget,
)


def _https_lock_icon(color) -> QPixmap:
    pixmap = QPixmap(18, 18)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color), 1.6)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    shackle = QPainterPath()
    shackle.moveTo(5.5, 8)
    shackle.lineTo(5.5, 6)
    shackle.cubicTo(5.5, 1.5, 12.5, 1.5, 12.5, 6)
    shackle.lineTo(12.5, 8)
    painter.drawPath(shackle)
    painter.drawRoundedRect(QRectF(3.5, 8, 11, 8), 1.5, 1.5)
    painter.drawEllipse(QRectF(8.35, 10.5, 1.3, 1.3))
    painter.drawLine(QLineF(9, 11.8, 9, 13.4))
    painter.end()
    return pixmap


class BrowserToolbar(QToolBar):
    back_requested = Signal()
    forward_requested = Signal()
    reload_requested = Signal()
    home_requested = Signal()
    address_submitted = Signal()
    new_tab_requested = Signal()

    def __init__(self, parent: QWidget, placeholder: str, menu: QMenu):
        super().__init__("Navigation", parent)
        self.setMovable(False)
        self.setFloatable(False)

        self._is_incognito: bool | None = None
        self._dark_mode = False
        self._security_state = "none"
        self._add_button("‹", "Back", self.back_requested.emit)
        self._add_button("›", "Forward", self.forward_requested.emit)
        self._add_button("↻", "Reload", self.reload_requested.emit)
        self._add_button("⌂", "Home", self.home_requested.emit)

        self._security_label = QLabel()
        self._security_label.setObjectName("securityLabel")
        self._https_lock_pixmap = _https_lock_icon("#6e6e73")
        self.addWidget(self._security_label)

        self._address_edit = QLineEdit()
        self._address_edit.setObjectName("urlBar")
        self._address_edit.setClearButtonEnabled(True)
        self._address_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._address_edit.setPlaceholderText(placeholder)
        self._address_edit.returnPressed.connect(self.address_submitted)
        self.addWidget(self._address_edit)
        self._add_button("+", "New Tab", self.new_tab_requested.emit)

        menu_button = QToolButton()
        menu_button.setText("⋯")
        menu_button.setToolTip("Menu")
        menu_button.setAutoRaise(True)
        menu_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu_button.setMenu(menu)
        self.addWidget(menu_button)

    @property
    def address_text(self) -> str:
        return self._address_edit.text()

    def focus_address(self) -> None:
        self._address_edit.setFocus()
        self._address_edit.selectAll()

    def set_incognito(self, is_incognito: bool) -> None:
        if self._is_incognito == is_incognito:
            return
        self._is_incognito = is_incognito
        self._address_edit.setProperty("incognito", "true" if is_incognito else "false")
        self._address_edit.style().unpolish(self._address_edit)
        self._address_edit.style().polish(self._address_edit)

    def update_address(self, text: str, placeholder: str, force: bool = False) -> None:
        self._address_edit.setPlaceholderText(placeholder)
        if force or not self._address_edit.hasFocus():
            self._address_edit.setText(text)

    def show_security_state(self, state: str) -> None:
        self._security_state = state
        if state == "secure":
            tip = "Connection encrypted with HTTPS. This does not guarantee that the website itself is trustworthy."
            style = (
                "color: #81c995; font-weight: 600;"
                if self._dark_mode else "color: #16803c; font-weight: 600;"
            )
            self._security_label.setPixmap(self._https_lock_pixmap)
        elif state == "insecure":
            text = "Not secure"
            style = (
                "color: #f28b82; font-weight: 600;"
                if self._dark_mode else "color: #d70015; font-weight: 600;"
            )
            tip = "This site does not use HTTPS. Others on the network could read or change what you send."
            self._security_label.setText(text)
        else:
            tip, style = "", ""
            self._security_label.clear()
        self._security_label.setToolTip(tip)
        self._security_label.setStyleSheet(style)

    def set_dark_mode(self, enabled: bool) -> None:
        self._dark_mode = enabled
        self._https_lock_pixmap = _https_lock_icon("#bdc1c6" if enabled else "#6e6e73")
        self.show_security_state(self._security_state)

    def _add_button(self, text: str, tooltip: str, action: Callable[..., None]) -> None:
        button = QToolButton()
        button.setText(text)
        button.setToolTip(tooltip)
        button.setAutoRaise(True)
        button.clicked.connect(action)
        self.addWidget(button)
