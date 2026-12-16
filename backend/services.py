"""The single door between the UI and the backend.

    services = Services()          # create once, after QApplication exists
    services.hooks = window        # the UI attaches itself (see backend.web.UiHooks)
    services.history.load()        # stores
    services.settings.get(...)     # options that survive a restart
    services.navigation.resolve()  # rules
    services.tabs / .profiles      # tab bookkeeping and web profiles
    services.privacy               # clearing data
    services.record_visit(...)     # history policy
    services.tab_report(...)       # RAM and sleep status of a tab (for tooltips)
    services.security_state(...)   # lock / "not secure" for the address bar
"""
import os

from .config import data_dir
from .data_store import (
    HistoryManager, HomepageManager, PasswordManager, SearchEngineManager, SettingsManager,
    ShortcutManager,
)
from .downloads import DownloadPolicy
from .navigation import NavigationService
from .profiles import ProfileService
from .reports import make_tab_report
from .security import engine_hardening_warnings, security_state
from .tabs import TabLifecycle
from .trackers import TrackerBlocker
from .web import DownloadController, RequestFilter

PRIVACY_OPTIONS = ("block_third_party_cookies", "block_trackers")


class PrivacyService:
    def __init__(self, profiles):
        self._profiles = profiles

    def clear_cache(self):
        for profile in self._profiles.active_profiles:
            profile.clearHttpCache()

    def clear_cache_and_cookies(self):
        for profile in self._profiles.active_profiles:
            profile.clearHttpCache()
            profile.cookieStore().deleteAllCookies()


class Services:
    def __init__(self):
        # options and data
        self.settings = SettingsManager()
        self.history = HistoryManager()
        self.homepage = HomepageManager()
        self.shortcuts = ShortcutManager()
        self.passwords = PasswordManager()
        self.search = SearchEngineManager()

        # protections
        self.trackers = TrackerBlocker(os.path.join(data_dir(), "blocklist.txt"))
        self.downloads = DownloadPolicy()
        self.hooks = None  # the UI window sets this; downloads and permission prompts need it
        self._request_filter = RequestFilter(self.settings, self.trackers)
        self._download_controller = DownloadController(self.downloads, lambda: self.hooks)

        # web engine
        self.profiles = ProfileService(
            self._request_filter, self._cookie_filter, self._download_controller.handle,
        )
        self.privacy = PrivacyService(self.profiles)

        # rules
        self.navigation = NavigationService(self.search)
        self.tabs = TabLifecycle()
        self.tabs.set_mode(self.settings.get("performance_mode"))

    # ---- protections
    def _cookie_filter(self, request):
        """Called by the web engine for every cookie. False = refuse the cookie."""
        if self.settings.get("block_third_party_cookies") and getattr(request, "thirdParty", False):
            return False
        return True

    def set_privacy_option(self, key, enabled):
        """key: one of PRIVACY_OPTIONS. Takes effect immediately and survives a restart."""
        return key in PRIVACY_OPTIONS and self.settings.set(key, bool(enabled))

    def blocked_domains(self):
        return self.trackers.domains()

    def custom_blocked_domains(self):
        return self.trackers.custom_domains()

    def add_blocked_domain(self, domain):
        return self.trackers.add_custom_domain(domain)

    def remove_blocked_domain(self, domain):
        return self.trackers.remove_custom_domain(domain)

    @property
    def blocked_tracker_count(self):
        return self._request_filter.blocked_count

    def security_state(self, url, is_internal=False):
        """"internal", "secure", "local", "insecure" or "none": what the address bar should show."""
        return security_state(url, is_internal)

    def security_warnings(self):
        """Messages about settings that weaken the engine's own protections (empty = fine)."""
        return engine_hardening_warnings()

    # ---- tabs and history
    def set_performance_mode(self, mode):
        if mode not in self.settings.PERFORMANCE_MODES:
            return False
        self.tabs.set_mode(mode)
        return self.settings.set("performance_mode", mode)

    def record_visit(self, title, url, is_incognito, ok):
        """The one place that decides what goes into history:
        only successful loads, and never anything from incognito tabs."""
        if ok and not is_incognito:
            self.history.add(title, url)

    def tab_report(self, info, render_pid, all_render_pids):
        """RAM and sleep status of one tab. info: TabInfo. The pids come from the web engine."""
        return make_tab_report(self.tabs, info, render_pid, all_render_pids)