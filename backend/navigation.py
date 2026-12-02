"""What should happen when the user types something in the address bar?

Pure Python (no Qt), so the rules can be tested without a window.
"""
from dataclasses import dataclass

from .config import INTERNAL_PAGES


@dataclass(frozen=True)
class Navigation:
    kind: str        # "url" (open value), "internal" (open the internal page named value) or "ignore"
    value: str = ""


@dataclass(frozen=True)
class InternalPlan:
    page: str            # which internal page to show
    force_normal: bool   # True: must NOT be shown inside an incognito tab


class NavigationService:
    TYPED_INTERNAL_PAGES = ("home", "history", "passwords")  # what outfera://... may open
    PRIVATE_DATA_PAGES = ("history", "passwords")            # never shown inside incognito tabs

    def __init__(self, search):
        self._search = search  # SearchEngineManager

    def resolve(self, text):
        text = (text or "").strip()
        if not text:
            return Navigation("ignore")
        lowered = text.lower()

        if lowered.startswith("outfera://"):
            name = text[len("outfera://"):].strip("/ ").lower()
            if name in self.TYPED_INTERNAL_PAGES:
                return Navigation("internal", name)
            return Navigation("ignore")

        if lowered.startswith(("http://", "https://")):
            return Navigation("url", text)

        host = text.split("/")[0].split(":")[0].lower()
        if host == "localhost":
            return Navigation("url", "http://" + text)
        if " " not in text and "." in text:  # looks like a domain name
            return Navigation("url", "https://" + text)
        return Navigation("url", self._search.search_url(text))

    def plan_internal(self, name, from_incognito):
        """Decide how an internal page may be shown. Returns None for an unknown page."""
        if name not in INTERNAL_PAGES:
            return None
        if name == "home" and from_incognito:
            name = "incognito"
        return InternalPlan(page=name, force_normal=name in self.PRIVATE_DATA_PAGES)