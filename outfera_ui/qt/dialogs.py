"""Qt renderer for the technology-neutral dialog contract."""
from collections.abc import Callable

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGraphicsBlurEffect,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
)

from ..contracts import DialogSpec
from .theme import dialog_style


def show_dialog(parent: QWidget, spec: DialogSpec) -> str | None:
    selected_action_id: str | None = None

    dialog = QDialog(parent, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
    dialog.setObjectName("outferaDialog")
    dialog.setWindowTitle(spec.title)
    dialog.setStyleSheet(dialog_style(parent.property("darkMode") is True))
    dialog.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    dialog.setMinimumWidth(420)
    dialog.setMaximumWidth(560)
    dialog.setModal(True)

    outer_layout = QStackedLayout(dialog)
    outer_layout.setContentsMargins(20, 20, 20, 20)
    outer_layout.setStackingMode(QStackedLayout.StackingMode.StackAll)
    backdrop = QLabel()
    backdrop.setObjectName("dialogBackdrop")
    backdrop.setScaledContents(True)
    blur = QGraphicsBlurEffect(backdrop)
    blur.setBlurRadius(26)
    backdrop.setGraphicsEffect(blur)
    outer_layout.addWidget(backdrop)

    surface = QFrame(dialog)
    surface.setObjectName("dialogSurface")
    shadow = QGraphicsDropShadowEffect(surface)
    shadow.setBlurRadius(26)
    shadow.setColor(QColor(18, 35, 62, 92))
    shadow.setOffset(0, 10)
    surface.setGraphicsEffect(shadow)
    outer_layout.addWidget(surface)
    outer_layout.setCurrentWidget(surface)

    layout = QVBoxLayout(surface)
    layout.setContentsMargins(22, 18, 22, 20)
    layout.setSpacing(18)

    header = QHBoxLayout()
    heading = QLabel(spec.title)
    heading.setObjectName("dialogTitle")
    header.addWidget(heading)
    header.addStretch(1)
    close_button = QPushButton("×")
    close_button.setObjectName("dialogClose")
    close_button.setAccessibleName("Close dialog")
    close_button.clicked.connect(dialog.reject)
    header.addWidget(close_button)
    layout.addLayout(header)

    divider = QFrame()
    divider.setObjectName("dialogDivider")
    divider.setFixedHeight(1)
    layout.addWidget(divider)

    message = QLabel(spec.message)
    message.setObjectName("dialogMessage")
    message.setWordWrap(True)
    layout.addWidget(message)

    button_row = QHBoxLayout()
    button_row.addStretch(1)

    def create_action_handler(action_id: str) -> Callable[[], None]:
        def select_action() -> None:
            nonlocal selected_action_id
            selected_action_id = action_id
            dialog.accept()

        return select_action

    for action in spec.actions:
        button = QPushButton(action.label)
        button.setDefault(action.action_id == spec.default_action_id)
        button.clicked.connect(create_action_handler(action.action_id))
        button_row.addWidget(button)
    layout.addLayout(button_row)

    dialog.adjustSize()
    dialog_x = max(0, (parent.width() - dialog.width()) // 2)
    dialog_y = max(0, (parent.height() - dialog.height()) // 2)
    dialog.move(parent.mapToGlobal(QPoint(dialog_x, dialog_y)))
    capture_rect = QRect(
        dialog_x + 20,
        dialog_y + 20,
        max(1, dialog.width() - 40),
        max(1, dialog.height() - 40),
    ).intersected(parent.rect())
    if not capture_rect.isEmpty():
        backdrop.setPixmap(parent.grab(capture_rect))

    dialog.exec()
    return selected_action_id
