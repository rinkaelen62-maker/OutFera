"""OutFera's UI component library.

Technology-neutral component contracts live here. Platform-specific renderers
are isolated in subpackages such as ``outfera_ui.qt``.
"""
from .contracts import (
    BrowserMenuActions,
    BrowserShortcutActions,
    DialogAction,
    DialogSpec,
)

__all__ = [
    "BrowserMenuActions",
    "BrowserShortcutActions",
    "DialogAction",
    "DialogSpec",
]
