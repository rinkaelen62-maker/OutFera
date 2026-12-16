"""Qt implementation of the browser's main menu."""
from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import QMenu, QWidget

from ..contracts import BrowserMenuActions


def _performance_mode_handler(
    actions: BrowserMenuActions, mode: str
) -> Callable[[], None]:
    def select_mode() -> None:
        actions.set_performance_mode(mode)

    return select_mode


def build_browser_menu(
    parent: QWidget,
    actions: BrowserMenuActions,
    performance_modes: tuple[tuple[str, str], ...],
    selected_performance_mode: str,
) -> QMenu:
    menu = QMenu(parent)
    menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    menu.addAction("New Tab", actions.new_tab)
    menu.addAction("New Incognito Tab", actions.new_incognito_tab)
    menu.addSeparator()
    menu.addAction("History", actions.history)
    menu.addAction("Passwords", actions.passwords)
    menu.addSeparator()

    performance_menu = menu.addMenu("Performance")
    performance_menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    group = QActionGroup(parent)
    group.setExclusive(True)
    for label, mode in performance_modes:
        action = performance_menu.addAction(label)
        action.setCheckable(True)
        action.setChecked(mode == selected_performance_mode)
        group.addAction(action)
        action.triggered.connect(_performance_mode_handler(actions, mode))

    menu.addAction("Settings", actions.settings)
    return menu
