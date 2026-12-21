"""Local data storage for OutFera: history, homepage, shortcuts and saved logins.

Everything is stored by Python in files inside the channel's data folder.
Nothing is ever written into a website's localStorage.
"""
import json
import os
import random
import tempfile
import uuid
from datetime import datetime, timedelta
from urllib.parse import quote_plus, urlsplit

from .config import APP_NAME, CHANNEL, data_dir

try:  # optional dependency: secure password storage in the system keyring
    import keyring
    from keyring.backends import fail as _keyring_fail
except Exception:  # ImportError, or a broken keyring backend plugin
    keyring = None
    _keyring_fail = None


# ---------------------------------------------------------------- URL helpers
def is_http_url(url):
    """True for http(s) URLs only (never file:, about:, javascript:, data:...)."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.netloc)


def normalize_web_url(text):
    """Clean up a URL typed by the user. Returns None if it is not an acceptable http(s) address."""
    text = (text or "").strip()
    if not text:
        return None
    if "://" not in text:
        text = "https://" + text
    try:
        parts = urlsplit(text)
        host = parts.hostname
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not host:
        return None
    if "." not in host and host != "localhost":
        return None
    return text


def secure_origin(url):
    """Canonical HTTPS origin for password autofill, or None for other URLs."""
    try:
        parts = urlsplit(url or "")
        host = parts.hostname
        port = parts.port
    except ValueError:
        return None
    if parts.scheme.lower() != "https" or not host or parts.username or parts.password:
        return None
    try:
        host = host.rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError:
        return None
    if not host:
        return None
    port = port or 443
    return f"https://{host}" + (f":{port}" if port != 443 else "")


# ------------------------------------------------------------ safe JSON files
class JsonStore:
    """A JSON file that is written atomically (no half-written files after a crash)."""

    def __init__(self, filename, default):
        self.path = os.path.join(data_dir(), filename)
        self._default = default
        if not os.path.exists(self.path):
            self.save(default)

    def _fresh_default(self):
        return json.loads(json.dumps(self._default))

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return self._fresh_default()
        if not isinstance(data, type(self._default)):
            return self._fresh_default()
        return data

    def save(self, data):
        directory = os.path.dirname(self.path)
        # mkstemp creates the temporary file readable by the owner only
        fd, tmp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            os.replace(tmp_path, self.path)
            return True
        except OSError as error:
            print(f"[OutFera] Could not save {os.path.basename(self.path)}: {error}")
            try:
                os.remove(tmp_path)
            except OSError:
                pass
            return False


# -------------------------------------------------------------------- history
class HistoryManager:
    MAX_ITEMS = 500

    def __init__(self):
        self._store = JsonStore("history.json", [])

    def load(self):
        items = []
        for item in self._store.load():
            if isinstance(item, dict) and is_http_url(str(item.get("url", ""))):
                items.append({
                    "title": str(item.get("title") or item["url"]),
                    "url": str(item["url"]),
                    "time": str(item.get("time", "")),
                })
        return items

    def add(self, title, url):
        if not is_http_url(url):
            return
        items = self.load()
        if items and items[0]["url"] == url:
            # same page again (reload): only refresh the title
            if title and items[0]["title"] != title:
                items[0]["title"] = title
                self._store.save(items)
            return
        items.insert(0, {
            "title": title or url,
            "url": url,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })
        self._store.save(items[: self.MAX_ITEMS])

    def remove(self, url):
        self._store.save([i for i in self.load() if i["url"] != url])

    def clear(self):
        self._store.save([])


# ------------------------------------------------------------------ shortcuts
class ShortcutManager:
    MAX_ITEMS = 12
    DEFAULTS = [
        {"name": "GitHub", "url": "https://github.com"},
        {"name": "YouTube", "url": "https://www.youtube.com"},
        {"name": "Wikipedia", "url": "https://www.wikipedia.org"},
        {"name": "Brave", "url": "https://search.brave.com"},
    ]

    def __init__(self):
        self._store = JsonStore("shortcuts.json", self.DEFAULTS)

    def load(self):
        clean = []
        for item in self._store.load():
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            url = normalize_web_url(str(item.get("url", "")))
            if name and url:
                clean.append({"name": name, "url": url})
        return clean

    def add(self, name, url):
        """Returns (ok, error_message)."""
        name = (name or "").strip()[:30]
        clean_url = normalize_web_url(url)
        if not name:
            return False, "Please enter a name."
        if clean_url is None:
            return False, "Please enter a valid website address."
        items = self.load()
        if len(items) >= self.MAX_ITEMS:
            return False, f"You can have up to {self.MAX_ITEMS} shortcuts."
        if any(i["name"].lower() == name.lower() for i in items):
            return False, "A shortcut with that name already exists."
        items.append({"name": name, "url": clean_url})
        self._store.save(items)
        return True, ""

    def remove(self, name):
        name = (name or "").strip().lower()
        items = self.load()
        remaining = [i for i in items if i["name"].lower() != name]
        if len(remaining) == len(items):
            return False
        self._store.save(remaining)
        return True


# -------------------------------------------------------------- home screen
class HomepageManager:
    VARIANTS = ("a", "b")
    IMAGE_EXTENSIONS = (".webp", ".jpg", ".jpeg", ".png", ".bmp")
    DEFAULTS = {"carousel_enabled": False}

    def __init__(self, wallpapers_dir=None):
        self._store = JsonStore("homepage.json", self.DEFAULTS)
        self._wallpapers_dir = wallpapers_dir or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "wallpapers",
        )

    def settings(self):
        saved = self._store.load()
        enabled = saved.get("carousel_enabled") is True and not self.missing_images()
        return {"carousel_enabled": enabled}

    def _image_for_slot(self, hour, variant):
        stem = f"{hour:02d}-{variant}"
        for extension in self.IMAGE_EXTENSIONS:
            path = os.path.join(self._wallpapers_dir, stem + extension)
            if os.path.isfile(path):
                return path
        return None

    def missing_images(self):
        return [
            f"{hour:02d}-{variant}"
            for hour in range(24)
            for variant in self.VARIANTS
            if self._image_for_slot(hour, variant) is None
        ]

    def state(self, now=None):
        now = now or datetime.now().astimezone()
        enabled = self.settings()["carousel_enabled"]
        images = [
            path for variant in self.VARIANTS
            if (path := self._image_for_slot(now.hour, variant)) is not None
        ]
        image = None
        if enabled and images:
            seed = now.strftime("%Y-%m-%d-%H")
            image = random.Random(seed).choice(images)

        next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        next_change_ms = max(1, int((next_hour - now).total_seconds() * 1000))
        return {
            "carousel_enabled": enabled,
            "image": image,
            "next_change_ms": next_change_ms,
        }

    def set_carousel(self, enabled):
        if not isinstance(enabled, bool):
            return False, "Choose a valid carousel setting."
        missing = self.missing_images() if enabled else []
        if missing:
            return False, (
                f"The bundled wallpaper pack is missing {len(missing)} images. "
                "Add all 48 named files to the wallpapers folder and reinstall OutFera."
            )
        if not self._store.save({"carousel_enabled": enabled}):
            return False, "Could not save homepage settings."
        return True, ""


# -------------------------------------------------------------- search engines
class SearchEngineManager:
    """Brave is built in and always available. Users may add their own engines.

    An engine is an address template containing %s where the search words go,
    for example https://duckduckgo.com/?q=%s
    """

    MAX_CUSTOM = 8
    BRAVE = {"id": "brave", "name": "Brave", "url": "https://search.brave.com/search?q=%s"}
    LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")

    def __init__(self):
        self._store = JsonStore("search.json", {"default": "brave", "engines": []})

    @classmethod
    def validate_template(cls, url):
        """Returns (clean_url, error_message). Only https is accepted (http only for localhost)."""
        url = (url or "").strip()
        if "://" not in url:
            url = "https://" + url
        if len(url) > 300:
            return None, "That address is too long."
        if url.count("%s") != 1:
            return None, ("The address must contain %s exactly once, where the search words go.\n"
                          "Example: https://duckduckgo.com/?q=%s")
        try:
            parts = urlsplit(url.replace("%s", "test"))
            host = parts.hostname
            parts.port  # raises ValueError if the port is invalid
        except ValueError:
            return None, "That address is not valid."
        if not host:
            return None, "That address is not valid."
        if parts.username or parts.password:
            return None, "Addresses that contain a username or password are not allowed."
        is_local = host in cls.LOCAL_HOSTS
        if parts.scheme == "https" and ("." in host or is_local):
            return url, ""
        if parts.scheme == "http" and is_local:
            return url, ""
        return None, "Use an https:// address (http:// is only allowed for localhost)."

    def _custom(self):
        engines = []
        for item in self._store.load().get("engines", []):
            if not isinstance(item, dict):
                continue
            engine_id = str(item.get("id", ""))
            name = str(item.get("name", "")).strip()[:30]
            url, _error = self.validate_template(str(item.get("url", "")))
            if engine_id and engine_id != "brave" and name and url:
                engines.append({"id": engine_id, "name": name, "url": url})
        return engines[: self.MAX_CUSTOM]

    def engines(self):
        return [dict(self.BRAVE)] + self._custom()

    def default_id(self):
        wanted = self._store.load().get("default", "brave")
        return wanted if any(e["id"] == wanted for e in self.engines()) else "brave"

    def default_engine(self):
        default_id = self.default_id()
        return next(e for e in self.engines() if e["id"] == default_id)

    def search_url(self, query):
        return self.default_engine()["url"].replace("%s", quote_plus(query))

    def _save(self, default_id, custom):
        self._store.save({"default": default_id, "engines": custom})

    def add(self, name, url):
        """Returns (ok, error_message)."""
        name = (name or "").strip()[:30]
        if not name:
            return False, "Please enter a name."
        clean_url, error = self.validate_template(url)
        if clean_url is None:
            return False, error
        if any(e["name"].lower() == name.lower() for e in self.engines()):
            return False, "A search engine with that name already exists."
        custom = self._custom()
        if len(custom) >= self.MAX_CUSTOM:
            return False, f"You can add up to {self.MAX_CUSTOM} search engines."
        custom.append({"id": uuid.uuid4().hex[:8], "name": name, "url": clean_url})
        self._save(self.default_id(), custom)
        return True, ""

    def remove(self, engine_id):
        """Brave cannot be removed. Returns True if something was removed."""
        custom = self._custom()
        remaining = [e for e in custom if e["id"] != engine_id]
        if len(remaining) == len(custom):
            return False
        default_id = self.default_id()
        self._save("brave" if default_id == engine_id else default_id, remaining)
        return True

    def set_default(self, engine_id):
        if not any(e["id"] == engine_id for e in self.engines()):
            return False
        self._save(engine_id, self._custom())
        return True


# ------------------------------------------------------------------- settings
class SettingsManager:
    """Options that must survive a restart. Only known options with valid values are accepted."""

    PERFORMANCE_MODES = ("Balanced", "Saver", "Performance")
    DEFAULTS = {
        "block_third_party_cookies": True,
        "block_trackers": True,
        "performance_mode": "Balanced",
        "dark_mode": False,
        "force_dark_mode": False,
    }

    def __init__(self):
        self._store = JsonStore("settings.json", dict(self.DEFAULTS))
        self._values = self._load()  # kept in memory: the web engine reads these on every request

    @classmethod
    def _valid(cls, key, value):
        if key == "performance_mode":
            return value in cls.PERFORMANCE_MODES
        return isinstance(value, bool)

    def _load(self):
        saved = self._store.load()
        values = dict(self.DEFAULTS)
        for key in self.DEFAULTS:
            if key in saved and self._valid(key, saved[key]):
                values[key] = saved[key]
        return values

    def get(self, key):
        return self._values[key]  # KeyError for an unknown option, on purpose

    def set(self, key, value):
        """Returns True if the value was accepted and saved."""
        if key not in self.DEFAULTS or not self._valid(key, value):
            return False
        values = dict(self._values)
        values[key] = value
        if not self._store.save(values):
            return False
        self._values = values
        return True


# ------------------------------------------------------------------ passwords
class PasswordManager:
    """Saved logins. Site, address and username go in a JSON file; the PASSWORD itself
    is stored only in the system keyring (never in a file, never in localStorage)."""

    SERVICE = f"{APP_NAME}-{CHANNEL}"
    MAX_ITEMS = 200

    def __init__(self):
        self._store = JsonStore("logins.json", [])

    @staticmethod
    def availability_error():
        if keyring is None:
            return (
                "Python keyring support is not installed. On Arch Linux, install "
                "the python-keyring package with pacman."
            )
        try:
            backend = keyring.get_keyring()
        except Exception:
            return (
                "The system keyring backend could not be initialized. Check that a "
                "desktop keyring service is installed, running, and unlocked."
            )
        if _keyring_fail is not None and isinstance(backend, _keyring_fail.Keyring):
            return (
                "No supported system keyring backend is available. Install or enable "
                "a desktop keyring service, such as GNOME Keyring or KWallet."
            )
        return None

    @classmethod
    def available(cls):
        return cls.availability_error() is None

    def list_entries(self):
        entries = []
        for item in self._store.load():
            if isinstance(item, dict) and item.get("id"):
                entries.append({
                    "id": str(item["id"]),
                    "site": str(item.get("site", "")),
                    "url": str(item.get("url", "")),
                    "username": str(item.get("username", "")),
                })
        return entries

    def matching_entries(self, url):
        origin = secure_origin(url)
        if origin is None:
            return []
        return [
            entry for entry in self.list_entries()
            if secure_origin(entry["url"]) == origin
        ]

    def add(self, site, url, username, password):
        """Returns (ok, error_message)."""
        unavailable_reason = self.availability_error()
        if unavailable_reason:
            return False, unavailable_reason
        site = (site or "").strip()[:60]
        username = (username or "").strip()[:120]
        password = password or ""
        clean_url = normalize_web_url(url)
        if not site or not username or not password:
            return False, "Name, username and password are required."
        if clean_url is None:
            return False, "Please enter a valid website address."
        if len(password) > 256:
            return False, "That password is too long."
        entries = self.list_entries()
        if len(entries) >= self.MAX_ITEMS:
            return False, "The password list is full."

        entry_id = uuid.uuid4().hex
        try:
            keyring.set_password(self.SERVICE, entry_id, password)
        except Exception:
            return False, (
                "The system keyring could not save this password. Make sure its "
                "desktop service is running and unlocked."
            )
        entries.append({"id": entry_id, "site": site, "url": clean_url, "username": username})
        self._store.save(entries)
        return True, ""

    def delete(self, entry_id):
        entries = self.list_entries()
        if not any(entry["id"] == entry_id for entry in entries):
            return False, "This saved password could not be found."
        unavailable_reason = self.availability_error()
        if unavailable_reason:
            return False, unavailable_reason
        try:
            keyring.delete_password(self.SERVICE, entry_id)
        except Exception:
            return False, (
                "The system keyring could not delete this password. Make sure its "
                "desktop service is running and unlocked."
            )
        self._store.save([entry for entry in entries if entry["id"] != entry_id])
        return True, ""

    def get_password(self, entry_id):
        if not self.available():
            return None
        if not any(e["id"] == entry_id for e in self.list_entries()):
            return None
        try:
            return keyring.get_password(self.SERVICE, entry_id)
        except Exception:
            return None

    def get_password_for_url(self, entry_id, url):
        if not any(entry["id"] == entry_id for entry in self.matching_entries(url)):
            return None
        return self.get_password(entry_id)