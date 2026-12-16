"""Shared settings for OutFera.

To build the stable release, change CHANNEL to "stable". Beta and stable then use
separate profiles and data folders, so they never share or overwrite each other's data.

This module imports no Qt at load time, so the pure backend logic can be tested
without a display (see the tests folder).
"""
import os

APP_NAME = "OutFera"
CHANNEL = "beta"  # "beta" or "stable"
VERSION = "1.0"

# Internal pages: name -> file in the OutFera folder (next to main.py).
INTERNAL_PAGES = {
    "home": "home.html",
    "incognito": "incognito.html",
    "history": "history.html",
    "passwords": "passwords.html",
    "settings": "settings.html",
    "about": "about.html",
}


def window_title():
    return "OutFera browser"


def profile_name():
    return f"{APP_NAME}-{CHANNEL}"


def data_dir():
    """Folder for everything OutFera stores on disk (one folder per channel).

    The OUTFERA_DATA_DIR environment variable overrides the base folder. The automated
    tests use it so they never touch real user data.
    """
    base = os.environ.get("OUTFERA_DATA_DIR")
    if not base:
        from PySide6.QtCore import QStandardPaths
        base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    path = os.path.join(base, CHANNEL)
    os.makedirs(path, exist_ok=True)
    return path