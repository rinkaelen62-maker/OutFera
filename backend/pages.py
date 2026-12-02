"""Trusted internal pages (home, history, passwords, incognito)."""
import os

from PySide6.QtCore import QUrl

from .config import INTERNAL_PAGES

# Folder that holds the internal HTML pages: the OutFera folder, next to main.py.
# If the UI ever moves its pages elsewhere, change this one line.
PAGES_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def internal_page_url(name):
    return QUrl.fromLocalFile(os.path.join(PAGES_DIR, INTERNAL_PAGES[name]))


def internal_page_name(url):
    """Name of the internal page a QUrl points to, or None.

    Compares the exact file path. A plain "home.html" substring check would let a website
    such as https://evil.example/history.html pass itself off as an internal page.
    """
    if not url.isLocalFile():
        return None
    path = os.path.normcase(os.path.abspath(url.toLocalFile()))
    for name, filename in INTERNAL_PAGES.items():
        if path == os.path.normcase(os.path.join(PAGES_DIR, filename)):
            return name
    return None


def url_to_str(url):
    """Fully percent-encoded URL string (safe to store)."""
    return bytes(url.toEncoded()).decode("utf-8", errors="replace")