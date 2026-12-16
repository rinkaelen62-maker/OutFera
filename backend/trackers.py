"""Tracker blocking: which network requests belong to known advertising/tracking companies.

Pure Python (no Qt). The list below is a SMALL, conservative starting point made of
well-known ad and analytics domains. It is not a replacement for a maintained list.
Add your own domains (one per line, "#" starts a comment) to blocklist.txt in the data folder.

Only requests to OTHER sites are blocked: opening one of these companies' own websites
works normally, and the page you navigate to is never blocked.
"""
import os
import re
import tempfile

DEFAULT_BLOCKLIST = frozenset("""
doubleclick.net googlesyndication.com googleadservices.com google-analytics.com
adservice.google.com 2mdn.net scorecardresearch.com quantserve.com quantcount.com
hotjar.com hotjar.io fullstory.com mouseflow.com crazyegg.com luckyorange.com clarity.ms
mixpanel.com bat.bing.com criteo.com criteo.net taboola.com outbrain.com adnxs.com
rubiconproject.com pubmatic.com openx.net casalemedia.com amazon-adsystem.com moatads.com
adsrvr.org demdex.net omtrdc.net 2o7.net krxd.net bluekai.com everesttech.net mathtag.com
bidswitch.net smartadserver.com yieldmo.com 33across.com sharethrough.com tapad.com
agkn.com rlcdn.com adform.net serving-sys.com ads-twitter.com media.net
""".split())

_DOMAIN = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")
_HOSTS_FILE_ADDRESSES = ("0.0.0.0", "127.0.0.1")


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