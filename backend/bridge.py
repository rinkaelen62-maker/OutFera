"""The bridge that lets OUR OWN internal pages (and nothing else) read browser data.

Every call re-checks WHICH page is asking, so even if a website somehow reached this
object, every method would refuse.
"""
import json

from PySide6.QtCore import QObject, QTimer, QUrl, Slot
from PySide6.QtGui import QGuiApplication

from .pages import internal_page_name


def _json(value):
    return json.dumps(value, ensure_ascii=False)


def _result(ok, error=""):
    return _json({"ok": ok, "error": error})


def _clear_clipboard_if_unchanged(copied_text):
    clipboard = QGuiApplication.clipboard()
    if clipboard.text() == copied_text:
        clipboard.clear()


class Bridge(QObject):
    CLIPBOARD_SECONDS = 30
    SETTINGS_SECTIONS = frozenset({
        "data", "passwords", "history", "search", "homepage", "security", "appearance",
    })

    def __init__(self, page, services):
        super().__init__(page)
        self._page = page
        self._services = services

    def _trusted(self, page_name):
        return (not self._page.is_incognito) and internal_page_name(self._page.url()) == page_name

    # ---- shortcuts (home page)
    @Slot(result=str)
    def get_shortcuts(self):
        if not self._trusted("home"):
            return "[]"
        return _json(self._services.shortcuts.load())

    @Slot(result=str)
    def get_homepage(self):
        if not self._trusted("home"):
            return _json({"carousel_enabled": False, "image": None, "next_change_ms": 0})
        state = self._services.homepage.state()
        if state["image"]:
            state["image"] = QUrl.fromLocalFile(state["image"]).toString()
        return _json(state)

    @Slot(str)
    def open_settings_sidebar(self, section):
        if (
            self._trusted("settings")
            and section in self.SETTINGS_SECTIONS
            and self._services.hooks is not None
        ):
            self._services.hooks.open_settings_sidebar(section)

    # ---- history (history page)
    @Slot(result=str)
    def get_history(self):
        if not self._trusted("history"):
            return "[]"
        return _json(self._services.history.load())

    @Slot(str, result=str)
    def delete_history_item(self, url):
        if not self._trusted("history"):
            return _result(False, "Not allowed.")
        self._services.history.remove(url)
        return _result(True)

    @Slot(result=str)
    def clear_history(self):
        if not self._trusted("history"):
            return _result(False, "Not allowed.")
        self._services.history.clear()
        return _result(True)

    # ---- passwords (passwords page)
    @Slot(result=str)
    def password_status(self):
        if not self._trusted("passwords"):
            return _json({"available": False})
        message = self._services.passwords.availability_error()
        return _json({"available": message is None, "message": message})

    @Slot(result=str)
    def get_passwords(self):
        if not self._trusted("passwords"):
            return "[]"
        return _json(self._services.passwords.list_entries())  # never includes passwords

    @Slot(str, str, str, str, result=str)
    def add_password(self, site, url, username, password):
        if not self._trusted("passwords"):
            return _result(False, "Not allowed.")
        ok, error = self._services.passwords.add(site, url, username, password)
        return _result(ok, error)

    @Slot(str, result=str)
    def delete_password(self, entry_id):
        if not self._trusted("passwords"):
            return _result(False, "Not allowed.")
        ok, error = self._services.passwords.delete(entry_id)
        return _result(ok, error)

    @Slot(str, result=str)
    def copy_password(self, entry_id):
        """Copies a password to the clipboard and clears it again after a short time."""
        if not self._trusted("passwords"):
            return _result(False, "Not allowed.")
        password = self._services.passwords.get_password(entry_id)
        if not password:
            return _result(False, "Could not read this password.")
        QGuiApplication.clipboard().setText(password)
        QTimer.singleShot(
            self.CLIPBOARD_SECONDS * 1000,
            lambda copied=password: _clear_clipboard_if_unchanged(copied),
        )
        return _result(True)