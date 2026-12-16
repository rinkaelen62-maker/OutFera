"""Web profiles: the normal one (on disk) and the incognito one (RAM only)."""
import os
import re

from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEngineSettings

from .config import data_dir, profile_name


def _apply_settings(profile):
    attributes = QWebEngineSettings.WebAttribute
    wanted = (
        ("JavascriptEnabled", True),
        ("LocalStorageEnabled", True),
        ("WebRTCPublicInterfacesOnly", True),       # do not leak local network addresses
        ("AllowRunningInsecureContent", False),     # no HTTP scripts inside HTTPS pages
        ("LocalContentCanAccessRemoteUrls", False),
        ("NavigateOnDropEnabled", False),           # dropping a file onto a page must not open it
        ("ScreenCaptureEnabled", False),
    )
    settings = profile.settings()
    for attribute_name, value in wanted:
        attribute = getattr(attributes, attribute_name, None)  # skip options this Qt version lacks
        if attribute is not None:
            settings.setAttribute(attribute, value)

    # Keep the REAL Chromium version and only drop the "QtWebEngine/x.y.z" token.
    # A made-up or unusual user agent (or one that does not match the real engine)
    # makes search engines treat the browser as a bot and also makes it easy to fingerprint.
    default_ua = profile.httpUserAgent()
    profile.setHttpUserAgent(re.sub(r"\s*QtWebEngine/\S+", "", default_ua).strip())


def _create_normal_profile():
    """Normal mode: a named profile, so cookies, cache and storage persist on disk."""
    web_dir = os.path.join(data_dir(), "web")
    os.makedirs(os.path.join(web_dir, "cache"), exist_ok=True)

    profile = QWebEngineProfile(profile_name())
    profile.setPersistentStoragePath(web_dir)
    profile.setCachePath(os.path.join(web_dir, "cache"))
    profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
    profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
    _apply_settings(profile)
    return profile


def _create_incognito_profile():
    """Incognito: a profile without a name is off-the-record, so everything stays in RAM."""
    profile = QWebEngineProfile()
    profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.MemoryHttpCache)
    profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.NoPersistentCookies)
    _apply_settings(profile)
    return profile


class ProfileService:
    """Owns both profiles and gives each one the same protections (tracker blocking, cookie
    filter, download handling). The UI calls acquire() when it creates a tab and release()
    when that tab is gone; the incognito session is dropped when its last tab is released."""

    def __init__(self, request_filter, cookie_filter, on_download):
        self._request_filter = request_filter
        self._cookie_filter = cookie_filter
        self._on_download = on_download
        self._normal = self._protect(_create_normal_profile(), is_incognito=False)
        self._incognito = None
        self._incognito_tabs = 0

    def _protect(self, profile, is_incognito):
        profile.setUrlRequestInterceptor(self._request_filter)
        profile.cookieStore().setCookieFilter(self._cookie_filter)
        profile.downloadRequested.connect(
            lambda request, incognito=is_incognito: self._on_download(request, incognito)
        )
        return profile

    @property
    def normal(self):
        return self._normal

    @property
    def active_profiles(self):
        return tuple(profile for profile in (self._normal, self._incognito) if profile is not None)

    def acquire(self, is_incognito):
        if not is_incognito:
            return self._normal
        if self._incognito is None:
            self._incognito = self._protect(_create_incognito_profile(), is_incognito=True)
        self._incognito_tabs += 1
        return self._incognito

    def release(self, is_incognito):
        """Call after the tab's page has been scheduled for deletion (page first, profile last)."""
        if not is_incognito:
            return
        self._incognito_tabs = max(0, self._incognito_tabs - 1)
        if self._incognito_tabs == 0 and self._incognito is not None:
            self._incognito.deleteLater()  # cookies, cache and storage vanish with it
            self._incognito = None