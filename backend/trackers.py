"""Tracker blocking: which network requests belong to known advertising/tracking companies.

Pure Python (no Qt). The list below is a SMALL, conservative starting point made of
well-known ad and analytics domains. It is not a replacement for a maintained list.
Add your own domains (one per line, "#" starts a comment) to blocklist.txt in the data folder.

Only requests to OTHER sites are blocked: opening one of these companies' own websites
works normally, and the page you navigate to is never blocked.
"""
import re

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
        self._domains = set(DEFAULT_BLOCKLIST)
        if custom_file:
            self.load_custom(custom_file)

    def __len__(self):
        return len(self._domains)

    def load_custom(self, path):
        """Add domains from a text file. Invalid lines are ignored. Returns how many were added."""
        try:
            with open(path, "r", encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            return 0
        added = 0
        for line in lines:
            entry = line.split("#", 1)[0].strip().lower()
            parts = entry.split()
            if len(parts) == 2 and parts[0] in _HOSTS_FILE_ADDRESSES:  # "0.0.0.0 example.com" style
                entry = parts[1]
            if _DOMAIN.match(entry):
                self._domains.add(entry)
                added += 1
        return added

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