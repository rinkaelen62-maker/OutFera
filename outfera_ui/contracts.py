"""UI component contracts that do not depend on Qt or the web engine."""
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class DialogAction:
    action_id: str
    label: str


@dataclass(frozen=True)
class DialogSpec:
    title: str
    message: str
    actions: tuple[DialogAction, ...]
    default_action_id: str | None = None

    def __post_init__(self):
        if not self.title.strip():
            raise ValueError("A dialog title is required.")
        if not self.actions:
            raise ValueError("A dialog must have at least one action.")
        action_ids = [action.action_id for action in self.actions]
        if any(not action_id for action_id in action_ids):
            raise ValueError("Dialog action IDs must not be empty.")
        if len(action_ids) != len(set(action_ids)):
            raise ValueError("Dialog action IDs must be unique.")
        if self.default_action_id is not None and self.default_action_id not in action_ids:
            raise ValueError("The default action must be present in the dialog.")


@dataclass(frozen=True)
class BrowserMenuActions:
    new_tab: Callable[[], None]
    new_incognito_tab: Callable[[], None]
    history: Callable[[], None]
    passwords: Callable[[], None]
    settings: Callable[[], None]
    set_performance_mode: Callable[[str], None]


@dataclass(frozen=True)
class BrowserShortcutActions:
    back: Callable[[], None]
    forward: Callable[[], None]
    home: Callable[[], None]
    reload: Callable[[], None]
    focus_address: Callable[[], None]
    close_tab: Callable[[], None]
    new_tab: Callable[[], None]
    new_incognito_tab: Callable[[], None]
    close_sidebar: Callable[[], None]
