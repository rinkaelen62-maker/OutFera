"""Qt tab components used by the browser UI."""
from collections.abc import Callable

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QTabBar, QTabWidget, QToolTip


class TabBar(QTabBar):
    """Shows caller-provided information when the mouse rests on a tab."""

    def __init__(self, tooltip_for_tab: Callable[[int], str], parent=None):
        super().__init__(parent)
        self._tooltip_for_tab = tooltip_for_tab

    def event(self, event):
        if event.type() == QEvent.Type.ToolTip:
            try:
                pos, global_pos = event.pos(), event.globalPos()
            except AttributeError:
                global_pos = QCursor.pos()
                pos = self.mapFromGlobal(global_pos)
            index = self.tabAt(pos)
            if index >= 0:
                QToolTip.showText(global_pos, self._tooltip_for_tab(index), self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)


class BrowserTabs(QTabWidget):
    def __init__(self, tooltip_for_tab: Callable[[int], str], parent=None):
        super().__init__(parent)
        self.setTabBar(TabBar(tooltip_for_tab, self))
        self.setDocumentMode(True)
        self.setTabsClosable(True)
        self.setMovable(True)
        self.setElideMode(Qt.TextElideMode.ElideRight)
