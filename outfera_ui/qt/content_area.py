"""Qt content area containing browser tabs and an overlay sidebar."""
from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QHBoxLayout, QWidget


class ClickCatcher(QWidget):
    clicked = Signal()

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.hide()

    def mousePressEvent(self, event):
        self.clicked.emit()
        event.accept()


class BrowserContentArea(QWidget):
    outside_click = Signal()

    def __init__(self, tabs: QWidget, sidebar: QWidget, parent: QWidget | None = None):
        super().__init__(parent)
        self.sidebar = sidebar
        self.sidebar.setParent(self)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(tabs)

        self.click_catcher = ClickCatcher(self)
        self.click_catcher.clicked.connect(self.outside_click)

    def set_sidebar_visible(
        self, visible: bool, close_on_outside_click: bool = True
    ) -> None:
        if visible:
            self.sidebar.setFixedWidth(max(1, self.width() // 2))
        self.sidebar.setVisible(visible)
        if visible:
            self._resize_sidebar()
            if close_on_outside_click:
                self.click_catcher.show()
                self.click_catcher.raise_()
            else:
                self.click_catcher.hide()
            self.sidebar.raise_()
        else:
            self.click_catcher.hide()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.sidebar.isVisible():
            QTimer.singleShot(0, self._resize_sidebar)

    def _resize_sidebar(self) -> None:
        width = max(1, self.width() // 2)
        self.sidebar.setFixedWidth(width)
        self.sidebar.setGeometry(self.width() - width, 0, width, self.height())

        area = self.rect()
        area.setWidth(max(0, area.width() - self.sidebar.width()))
        self.click_catcher.setGeometry(area)
        self.click_catcher.raise_()
        self.sidebar.raise_()
