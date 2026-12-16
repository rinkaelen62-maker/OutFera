"""Tab bookkeeping and the sleeping-tabs policy.

Pure Python (no Qt). Tabs are identified by a number, never by a widget. The UI reports
facts about its tabs and carries out the decisions; this module only decides.
"""
import time
from dataclasses import dataclass
from typing import Optional


@dataclass
class TabInfo:
    """Facts the UI reports about one open tab."""
    tab_id: int
    is_active: bool
    is_protected: bool       # internal or blank page, or playing sound: never put to sleep
    is_audible: bool = False  # playing sound right now (already counts as protected)


@dataclass(frozen=True)
class TabStatus:
    """What the UI may show about a tab's sleep state."""
    is_asleep: bool
    is_active: bool
    is_protected: bool
    is_audible: bool
    sleep_enabled: bool                 # False in Performance mode
    seconds_until_sleep: Optional[int]  # None when it will not sleep (active, protected, asleep, off)


class _Record:
    __slots__ = ("is_incognito", "last_active", "sleep_url")

    def __init__(self, is_incognito, now):
        self.is_incognito = is_incognito
        self.last_active = now
        self.sleep_url = None


class TabLifecycle:
    SLEEP_TIMEOUTS = {"Balanced": 600, "Saver": 300, "Performance": 0}  # seconds, 0 = never

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._tabs = {}
        self._next_id = 1
        self._mode = "Balanced"

    # ---- performance mode
    @property
    def mode(self):
        return self._mode

    def set_mode(self, mode):
        if mode not in self.SLEEP_TIMEOUTS:
            raise ValueError(f"Unknown performance mode: {mode}")
        self._mode = mode

    @property
    def timeout_seconds(self):
        return self.SLEEP_TIMEOUTS[self._mode]

    # ---- tab registry
    def register(self, is_incognito=False):
        tab_id = self._next_id
        self._next_id += 1
        self._tabs[tab_id] = _Record(is_incognito, self._clock())
        return tab_id

    def unregister(self, tab_id):
        self._tabs.pop(tab_id, None)

    def is_incognito(self, tab_id):
        record = self._tabs.get(tab_id)
        return bool(record and record.is_incognito)

    def touch(self, tab_id):
        record = self._tabs.get(tab_id)
        if record is not None:
            record.last_active = self._clock()

    def switch(self, previous_id, current_id):
        """The user moved from one tab to another. Leaving a tab starts its idle timer."""
        self.touch(previous_id)
        self.touch(current_id)

    # ---- sleeping
    def tabs_to_sleep(self, infos):
        timeout = self.timeout_seconds
        if timeout <= 0:
            return []
        now = self._clock()
        result = []
        for info in infos:
            record = self._tabs.get(info.tab_id)
            if record is None or info.is_active or info.is_protected or record.sleep_url is not None:
                continue
            if now - record.last_active > timeout:
                result.append(info.tab_id)
        return result

    def status(self, info):
        """Sleep state of one tab, for display (does not change anything)."""
        record = self._tabs.get(info.tab_id)
        timeout = self.timeout_seconds
        asleep = bool(record and record.sleep_url is not None)
        remaining = None
        if record is not None and timeout > 0 and not asleep and not info.is_active and not info.is_protected:
            remaining = max(0, int(timeout - (self._clock() - record.last_active)))
        return TabStatus(
            is_asleep=asleep,
            is_active=info.is_active,
            is_protected=info.is_protected,
            is_audible=info.is_audible,
            sleep_enabled=timeout > 0,
            seconds_until_sleep=remaining,
        )

    def mark_asleep(self, tab_id, url):
        record = self._tabs.get(tab_id)
        if record is not None:
            record.sleep_url = url

    def is_asleep(self, tab_id):
        record = self._tabs.get(tab_id)
        return bool(record and record.sleep_url is not None)

    def wake(self, tab_id):
        """Returns the address the tab had before it fell asleep (and clears it), or None."""
        record = self._tabs.get(tab_id)
        if record is None or record.sleep_url is None:
            return None
        url, record.sleep_url = record.sleep_url, None
        record.last_active = self._clock()
        return url