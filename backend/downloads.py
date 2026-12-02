"""Download safety rules. Pure Python (no Qt), so they can be tested without a window.

What happens when a website offers a file:
  * the file name is cleaned (no folders, no tricks) and never overwrites an existing file;
  * files that can run programs, or that arrive over plain HTTP, need the user's OK first.
"""
import os
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

MAX_NAME_LENGTH = 150

# Types that can start a program or script when opened.
RISKY_EXTENSIONS = frozenset((
    ".exe", ".msi", ".bat", ".cmd", ".com", ".scr", ".pif", ".ps1", ".psm1", ".vbs", ".vbe",
    ".wsf", ".hta", ".cpl", ".reg", ".lnk", ".jar", ".sh", ".run", ".bin", ".appimage",
    ".desktop", ".deb", ".rpm", ".apk", ".dmg", ".pkg", ".app", ".command",
))

_WINDOWS_RESERVED = frozenset(
    ["con", "prn", "aux", "nul"]
    + [f"com{i}" for i in range(1, 10)]
    + [f"lpt{i}" for i in range(1, 10)]
)


@dataclass(frozen=True)
class DownloadReview:
    action: str          # "allow" or "confirm" (ask the user first)
    filename: str        # the cleaned file name
    warning: str = ""    # why the user is being asked


def safe_filename(name):
    """A file name that is safe to create inside the downloads folder."""
    name = (name or "").replace("\\", "/").split("/")[-1]            # no folders
    name = re.sub(r"[\x00-\x1f\x7f]", "", name)                        # no control characters
    name = re.sub(r'[<>:"|?*]', "_", name)                             # characters some systems reject
    name = name.strip().lstrip(".").rstrip(". ")                       # no hidden files, no trailing dots
    if not name:
        return "download"

    stem, extension = os.path.splitext(name)
    if stem.lower() in _WINDOWS_RESERVED:
        stem = "_" + stem
    if len(stem) + len(extension) > MAX_NAME_LENGTH:
        stem = stem[: max(1, MAX_NAME_LENGTH - len(extension))]
    return stem + extension


def unique_path(directory, filename, exists=os.path.exists):
    """directory/filename, or directory/"filename (1)" ... so nothing is ever overwritten."""
    path = os.path.join(directory, filename)
    if not exists(path):
        return path
    stem, extension = os.path.splitext(filename)
    for number in range(1, 1000):
        candidate = os.path.join(directory, f"{stem} ({number}){extension}")
        if not exists(candidate):
            return candidate
    return os.path.join(directory, f"{stem} (copy){extension}")


class DownloadPolicy:
    def review(self, filename, url):
        clean = safe_filename(filename)
        warnings = []
        if os.path.splitext(clean)[1].lower() in RISKY_EXTENSIONS:
            warnings.append("This type of file can run programs on your computer.")
        try:
            scheme = urlsplit(url or "").scheme
        except ValueError:
            scheme = ""
        if scheme == "http":
            warnings.append("It is being downloaded over an insecure connection (HTTP).")
        if warnings:
            return DownloadReview("confirm", clean, " ".join(warnings))
        return DownloadReview("allow", clean)