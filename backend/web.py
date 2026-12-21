"""Qt-bound web classes: the page, request filtering and downloads, plus the contract
between the backend and any UI."""
import os
from typing import Protocol

from PySide6.QtCore import QStandardPaths
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import (
    QWebEngineDownloadRequest, QWebEngineNewWindowRequest, QWebEnginePage,
    QWebEngineSettings, QWebEngineUrlRequestInfo, QWebEngineUrlRequestInterceptor,
)

from .bridge import Bridge
from .downloads import unique_path
from .pages import internal_page_name
from .security import LOCAL_HOSTS, is_secure_origin


class UiHooks(Protocol):
    """The ONLY things the backend asks of the UI. Implement these in your window class.
    (No need to inherit from this class; having the methods is enough.)"""

    def ask_permission(self, origin: str, label: str) -> bool:
        """Ask the user whether a website may use e.g. the 'Camera'. Return True to allow."""
        ...

    def ask_download(self, filename: str, origin: str, warning: str) -> bool:
        """Ask the user whether to save a file that needs their OK. Return True to save."""
        ...

    def open_popup_tab(self, is_incognito: bool, background: bool) -> QWebEnginePage:
        """Open a new empty tab (same mode as the opener) and return its page."""
        ...

    def open_settings_sidebar(self, section: str) -> None:
        """Open a section in the panel requested by the trusted Settings page."""
        ...

    def show_message(self, text: str) -> None:
        """Show a short, non-blocking message (e.g. in a status bar)."""
        ...


def _feature_labels():
    features = QWebEnginePage.Feature
    return {
        features.MediaAudioCapture: "Microphone",
        features.MediaVideoCapture: "Camera",
        features.MediaAudioVideoCapture: "Camera & Microphone",
        features.Geolocation: "Location",
    }


class OutFeraPage(QWebEnginePage):
    """One page per tab. Handles pop-ups, site permissions and certificate errors, and gives
    the data bridge ONLY to our own internal pages."""

    DATA_PAGES = ("home", "history", "passwords", "settings")

    def __init__(self, profile, parent, services, hooks, is_incognito):
        # parent must be a QObject (the window): it owns the page's C++ object.
        super().__init__(profile, parent)
        self._hooks = hooks
        self._settings = services.settings
        self.is_incognito = is_incognito
        self._channel = None

        # Incognito tabs never get the bridge at all.
        if not is_incognito:
            self._channel = QWebChannel(self)
            self._channel.registerObject("pybridge", Bridge(self, services))

        self.featurePermissionRequested.connect(self._on_feature_permission)
        self.certificateError.connect(self._on_certificate_error)
        self.newWindowRequested.connect(self._on_new_window_requested)

    def _on_feature_permission(self, url, feature):
        """Ask before a site may use the camera, microphone or location. Only secure (HTTPS)
        sites may even ask. Anything else (notifications, screen capture, ...) is denied."""
        policy = QWebEnginePage.PermissionPolicy
        label = _feature_labels().get(feature)
        if label is None or not is_secure_origin(url.toString()):
            self.setFeaturePermission(url, feature, policy.PermissionDeniedByUser)
            return
        granted = self._hooks.ask_permission(url.toString(), label)
        self.setFeaturePermission(
            url, feature,
            policy.PermissionGrantedByUser if granted else policy.PermissionDeniedByUser,
        )

    def _on_certificate_error(self, error):
        """Never continue past a bad certificate (expired, wrong site, untrusted issuer).
        The one exception: a self-signed certificate on your own computer (development)."""
        host = error.url().host()
        if error.isOverridable() and host in LOCAL_HOSTS:
            error.acceptCertificate()
            return
        error.rejectCertificate()
        self._hooks.show_message(f"Blocked an unsafe connection to {host}: {error.description()}")

    def _on_new_window_requested(self, request):
        """target="_blank" links and window.open(). Pop-ups the user did not ask for are blocked."""
        if not request.isUserInitiated():
            self._hooks.show_message("Blocked a pop-up window (a click is needed to open one)")
            return
        destination = QWebEngineNewWindowRequest.DestinationType.InNewBackgroundTab
        page = self._hooks.open_popup_tab(self.is_incognito, request.destination() == destination)
        request.openIn(page)

    def set_force_dark_mode(self, enabled, url=None):
        attribute = getattr(QWebEngineSettings.WebAttribute, "ForceDarkMode", None)
        if attribute is None:
            return False
        target_url = url or self.url()
        is_website = target_url.scheme() in ("http", "https")
        self.settings().setAttribute(attribute, bool(enabled and is_website))
        return True

    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        if is_main_frame:
            internal = internal_page_name(url)
            if url.isLocalFile() and internal is None:
                self._hooks.show_message("Blocked access to a file on this computer")
                return False  # also covers files dragged onto a page
            remote_access = getattr(
                QWebEngineSettings.WebAttribute,
                "LocalContentCanAccessRemoteUrls",
                None,
            )
            if remote_access is not None:
                self.settings().setAttribute(remote_access, False)
            self.set_force_dark_mode(self._settings.get("force_dark_mode"), url)
            # The bridge exists only while an internal data page is loading. Websites never see it.
            if self._channel is not None:
                self.setWebChannel(self._channel if internal in self.DATA_PAGES else None)
        return super().acceptNavigationRequest(url, nav_type, is_main_frame)


class RequestFilter(QWebEngineUrlRequestInterceptor):
    """Looks at every network request: blocks known trackers and sends Global Privacy Control."""

    def __init__(self, settings, trackers, parent=None):
        super().__init__(parent)
        self._settings = settings
        self._trackers = trackers
        self.blocked_count = 0

    def interceptRequest(self, info):
        try:
            resource = QWebEngineUrlRequestInfo.ResourceType
            is_main_frame = info.resourceType() == resource.ResourceTypeMainFrame
            if not is_main_frame and self._settings.get("block_trackers"):
                if self._trackers.is_blocked(info.requestUrl().host(), info.firstPartyUrl().host()):
                    info.block(True)
                    self.blocked_count += 1
                    return
            info.setHttpHeader(b"Sec-GPC", b"1")  # "do not sell or share my data" signal
        except Exception:
            pass  # a filter bug must never break page loading


def _downloads_dir():
    path = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
    path = path or os.path.expanduser("~")
    os.makedirs(path, exist_ok=True)
    return path


class DownloadController:
    """Carries out the download rules (see downloads.py) for files a website offers."""

    def __init__(self, policy, get_hooks):
        self._policy = policy
        self._get_hooks = get_hooks  # the UI is attached after the profiles exist
        self._active = []

    def handle(self, request, is_incognito):
        hooks = self._get_hooks()
        if hooks is None:
            request.cancel()
            return
        if is_incognito:
            request.cancel()
            hooks.show_message("Downloads are disabled in Incognito mode.")
            return

        url = request.url()
        origin = url.host() or url.toString()
        review = self._policy.review(request.downloadFileName(), url.toString())
        if review.action == "confirm" and not hooks.ask_download(review.filename, origin, review.warning):
            request.cancel()
            hooks.show_message("Download cancelled")
            return

        target = unique_path(_downloads_dir(), review.filename)  # never overwrites a file
        request.setDownloadDirectory(os.path.dirname(target))
        request.setDownloadFileName(os.path.basename(target))
        request.stateChanged.connect(lambda state, r=request, path=target: self._on_state(r, state, path))
        self._active.append(request)
        request.accept()
        hooks.show_message(f"Downloading {os.path.basename(target)}…")

    def _on_state(self, request, state, path):
        states = QWebEngineDownloadRequest.DownloadState
        if state == states.DownloadCompleted:
            message = f"Downloaded {os.path.basename(path)} to {os.path.dirname(path)}"
        elif state in (states.DownloadCancelled, states.DownloadInterrupted):
            message = f"Download failed: {os.path.basename(path)}"
        else:
            return
        if request in self._active:
            self._active.remove(request)
        hooks = self._get_hooks()
        if hooks is not None:
            hooks.show_message(message)