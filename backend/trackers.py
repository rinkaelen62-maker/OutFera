"""Tracker blocking using a bundled EasyPrivacy domain subset and user additions.

Pure Python (no Qt). The bundled list contains only exact third-party domain rules,
not the full EasyPrivacy filter syntax. Add user domains to blocklist.txt in the data folder.

Only requests to OTHER sites are blocked: opening one of these companies' own websites
works normally, and the page you navigate to is never blocked.
"""
import ipaddress
import os
import re
import tempfile

_DOMAIN = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")
_HOSTS_FILE_ADDRESSES = ("0.0.0.0", "127.0.0.1")
_DEFAULT_BLOCKLIST_PATH = os.path.join(os.path.dirname(__file__), "default_blocklist.txt")


def _load_default_blocklist():
    try:
        with open(_DEFAULT_BLOCKLIST_PATH, "r", encoding="utf-8") as blocklist:
            domains = {
                entry for line in blocklist
                if (entry := line.split("#", 1)[0].strip().lower())
            }
    except (OSError, UnicodeDecodeError) as error:
        raise RuntimeError("Could not read the bundled tracker blocklist.") from error

    invalid = sorted(domain for domain in domains if not _DOMAIN.fullmatch(domain))
    invalid.extend(
        domain for domain in domains
        if _DOMAIN.fullmatch(domain)
        and _is_ip_address(domain)
    )
    invalid.sort()
    if invalid:
        raise ValueError(f"Invalid domain in bundled tracker blocklist: {invalid[0]}")
    if not domains:
        raise ValueError("The bundled tracker blocklist is empty.")
    return frozenset(domains)


def _is_ip_address(value):
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return False
    return True


DEFAULT_BLOCKLIST = _load_default_blocklist()


class TrackerBlocker:
    def __init__(self, custom_file=None):
        self._custom_file = custom_file
        self._custom_domains = set()
        self._domains = set(DEFAULT_BLOCKLIST)
        if custom_file:
            self.load_custom(custom_file)

    def __len__(self):
        return len(self._domains)

    def domains(self):
        return sorted(self._domains)

    def custom_domains(self):
        return sorted(self._custom_domains)

    @staticmethod
    def _parse_line(line):
        entry = line.split("#", 1)[0].strip().lower()
        parts = entry.split()
        if len(parts) == 2 and parts[0] in _HOSTS_FILE_ADDRESSES:
            entry = parts[1]
        return entry if _DOMAIN.match(entry) else None

    def load_custom(self, path):
        """Add domains from a text file. Invalid lines are ignored. Returns how many were added."""
        try:
            with open(path, "r", encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            return 0
        self._custom_file = path
        added = 0
        for line in lines:
            entry = self._parse_line(line)
            if entry:
                if entry not in self._custom_domains:
                    added += 1
                self._custom_domains.add(entry)
                self._domains.add(entry)
        return added

    def add_custom_domain(self, domain):
        if not self._custom_file:
            return False, "Custom blocklist storage is not available."
        domain = (domain or "").strip().lower().rstrip(".")
        if not _DOMAIN.fullmatch(domain):
            return False, "Enter a valid domain, such as example.com."
        if domain in self._domains:
            return False, "That domain is already blocked."
        directory = os.path.dirname(self._custom_file) or "."
        try:
            os.makedirs(directory, exist_ok=True)
            with open(self._custom_file, "a+", encoding="utf-8") as f:
                f.seek(0)
                content = f.read()
                f.seek(0, os.SEEK_END)
                if content and not content.endswith(("\n", "\r")):
                    f.write("\n")
                f.write(domain + "\n")
        except (OSError, UnicodeDecodeError) as error:
            return False, f"Could not update the blocklist: {error}"
        self._custom_domains.add(domain)
        self._domains.add(domain)
        return True, ""

    def remove_custom_domain(self, domain):
        if domain not in self._custom_domains or not self._custom_file:
            return False, "That custom domain was not found."
        try:
            with open(self._custom_file, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except (OSError, UnicodeDecodeError) as error:
            return False, f"Could not read the blocklist: {error}"

        remaining = [line for line in lines if self._parse_line(line) != domain]
        directory = os.path.dirname(self._custom_file) or "."
        temp_path = None
        try:
            fd, temp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.writelines(remaining)
            os.replace(temp_path, self._custom_file)
        except OSError as error:
            if temp_path is not None:
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
            return False, f"Could not update the blocklist: {error}"

        self._custom_domains.remove(domain)
        self._domains = set(DEFAULT_BLOCKLIST) | self._custom_domains
        return True, ""

    def _entry(self, host):
        """The blocklist entry that covers this host (the host itself or a parent domain), or None."""
        labels = (host or "").lower().rstrip(".").split(".")
        for i in range(len(labels) - 1):
            candidate = ".".join(labels[i:])
            if candidate in self._domains:
                return candidate
        return None

    def is_blocked(self, host, first_party_host=""):
        """True if a request to `host`, made by a page on `first_party_host`, should be blocked."""
        entry = self._entry(host)
        if entry is None:
            return False
        # Same company as the page you are on (e.g. you opened its own website): not a tracker here.
        return entry != self._entry(first_party_host)