"""Qt keyboard shortcuts for common browser actions."""
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QMainWindow

from ..contracts import BrowserShortcutActions


def install_browser_shortcuts(
    window: QMainWindow, actions: BrowserShortcutActions
) -> QAction:
    bindings = (
        (("Alt+Left",), actions.back),
        (("Alt+Right",), actions.forward),
        (("Alt+Home",), actions.home),
        (("Ctrl+R", "F5"), actions.reload),
        (("Ctrl+L",), actions.focus_address),
        (("Ctrl+W",), actions.close_tab),
        (("Ctrl+T",), actions.new_tab),
        (("Ctrl+Shift+N",), actions.new_incognito_tab),
    )
    for shortcuts, callback in bindings:
        action = QAction(window)
        action.setShortcuts([QKeySequence(shortcut) for shortcut in shortcuts])
        action.triggered.connect(callback)
        window.addAction(action)

    escape_action = QAction(window)
    escape_action.setShortcut(QKeySequence("Esc"))
    escape_action.setEnabled(False)
    escape_action.triggered.connect(actions.close_sidebar)
    window.addAction(escape_action)
    return escape_action
