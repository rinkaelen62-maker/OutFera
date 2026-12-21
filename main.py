"""OutFera window (UI only).

All decisions and all data live in the backend. This file draws the window and carries
out what the backend decides. To redesign the UI you only need to touch this file,
sidebar.py, outfera_ui and the *.html pages.
"""
import sys

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtWebEngineCore import QWebEngineScript, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QMainWindow

from backend.autofill import LOGIN_FORM_PROBE_SCRIPT, build_fill_script
from backend.config import APP_NAME, window_title
from backend.data_store import secure_origin
from backend.pages import internal_page_name, internal_page_url, url_to_str
from backend.services import Services
from backend.tabs import TabInfo
from backend.web import OutFeraPage
from outfera_ui import (
    BrowserMenuActions,
    BrowserShortcutActions,
    DialogAction,
    DialogSpec,
)
from outfera_ui.qt.content_area import BrowserContentArea
from outfera_ui.qt.autofill import AutofillOffer
from outfera_ui.qt.dialogs import show_dialog
from outfera_ui.qt.menu import build_browser_menu
from outfera_ui.qt.shortcuts import install_browser_shortcuts
from outfera_ui.qt.theme import app_style, dialog_style
from outfera_ui.qt.tabs import BrowserTabs
from outfera_ui.qt.toolbar import BrowserToolbar
from sidebar import SettingsSidebar
from tab_tooltip import build_tab_tooltip

SEARCH_SETTINGS_URL = "https://search.brave.com/settings"

# (menu label, backend mode name)
PERFORMANCE_MODES = [
    ("Balanced (sleep after 10 min)", "Balanced"),
    ("Saver (sleep after 5 min)", "Saver"),
    ("Performance (never sleep)", "Performance"),
]
THEMED_INTERNAL_PAGES = ("home", "history", "passwords", "settings")

class OutFeraBrowser(QMainWindow):
    def __init__(self, services):
        super().__init__()
        self.services = services
        self.services.hooks = self  # downloads, permissions and pop-ups report back to this window
        self.setWindowTitle(window_title())
        self.resize(1100, 760)
        self.dark_mode = self.services.settings.get("dark_mode")
        self.setProperty("darkMode", self.dark_mode)
        self.setStyleSheet(app_style(self.dark_mode))

        self._last_tab_id = None
        self._settings_sidebar_tab_id = None
        self._autofill_scan_tokens = {}
        self._autofill_dismissed_pages = set()
        self._autofill_offer_browser = None
        self._autofill_offer_url = None

        self._build_ui()
        self.add_new_tab()

        self.sleep_timer = QTimer(self)
        self.sleep_timer.timeout.connect(self.check_sleeping_tabs)
        self._update_sleep_timer()

        warnings = self.services.security_warnings()
        for warning in warnings:
            print(f"[OutFera] SECURITY WARNING: {warning}", file=sys.stderr)
        if warnings:
            self.show_message(warnings[0])


    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        self.tabs = BrowserTabs(self.tab_tooltip)
        self.tabs.tabCloseRequested.connect(self.close_current_tab)
        self.tabs.currentChanged.connect(self.current_tab_changed)

        self.sidebar = SettingsSidebar(self)
        self.sidebar.hide()
        self.content_area = BrowserContentArea(self.tabs, self.sidebar)
        self.content_area.outside_click.connect(self.close_sidebar)
        self.setCentralWidget(self.content_area)

        self._build_shortcuts()
        self._build_toolbar()

    def _build_shortcuts(self):
        self._escape_action = install_browser_shortcuts(
            self,
            BrowserShortcutActions(
                back=self.go_back,
                forward=self.go_forward,
                home=self.go_home,
                reload=self.reload_page,
                focus_address=self.focus_url_bar,
                close_tab=self.close_active_tab,
                new_tab=self.new_tab,
                new_incognito_tab=self.new_incognito_tab,
                close_sidebar=self.close_sidebar,
            ),
        )

    def _build_toolbar(self):
        actions = BrowserMenuActions(
            new_tab=self.new_tab,
            new_incognito_tab=self.new_incognito_tab,
            history=self.open_history,
            passwords=self.open_passwords,
            settings=self.open_settings,
            set_performance_mode=self.set_performance_mode,
        )
        menu = build_browser_menu(
            self, actions, tuple(PERFORMANCE_MODES), self.services.tabs.mode,
        )
        self.toolbar = BrowserToolbar(self, self.address_placeholder(), menu)
        self.toolbar.set_dark_mode(self.dark_mode)
        self.toolbar.back_requested.connect(self.go_back)
        self.toolbar.forward_requested.connect(self.go_forward)
        self.toolbar.reload_requested.connect(self.reload_page)
        self.toolbar.home_requested.connect(self.go_home)
        self.toolbar.address_submitted.connect(self.navigate_to_url)
        self.toolbar.new_tab_requested.connect(self.new_tab)
        self.addToolBar(self.toolbar)

    def show_message(self, text):
        self.statusBar().showMessage(text, 4000)

    def address_placeholder(self):
        return f"Search with {self.services.search.default_engine()['name']} or enter website name"

    # ------------------------------------- hooks the backend calls (UiHooks)
    def _show_dialog(self, title, text, actions, default_action_id):
        return show_dialog(
            self,
            DialogSpec(title, text, tuple(actions), default_action_id),
        )

    def show_warning(self, title, text):
        return self._show_dialog(
            title, text, (DialogAction("ok", "OK"),), "ok",
        )

    def show_information(self, title, text):
        return self._show_dialog(
            title, text, (DialogAction("ok", "OK"),), "ok",
        )

    def confirm_action(self, title, text):
        return self._show_dialog(
            title,
            text,
            (DialogAction("no", "No"), DialogAction("yes", "Yes")),
            "no",
        ) == "yes"

    def ask_permission(self, origin, label):
        return self.confirm_action(
            "Permission Request",
            f"Website:\n{origin}\n\nwants to use your {label}. Allow?",
        )

    def ask_download(self, filename, origin, warning):
        text = f'Download "{filename}" from {origin}?'
        if warning:
            text += f"\n\n{warning}"
        return self.confirm_action("Download", text)

    def open_popup_tab(self, is_incognito, background):
        """target="_blank" links and window.open() end up here."""
        browser = self.add_new_tab(is_incognito=is_incognito, background=background, blank=True)
        return browser.page()

    def open_settings_sidebar(self, section):
        browser = self.current_browser()
        if browser is None or internal_page_name(browser.url()) != "settings":
            return
        self._settings_sidebar_tab_id = browser.tab_id
        self.sidebar.open_section(section)
        self.set_sidebar_visible(True)

    # ------------------------------------------------------- simple actions
    def current_browser(self):
        return self.tabs.currentWidget()

    def go_back(self, *_):
        browser = self.current_browser()
        if browser:
            browser.back()

    def go_forward(self, *_):
        browser = self.current_browser()
        if browser:
            browser.forward()

    def reload_page(self, *_):
        browser = self.current_browser()
        if browser:
            browser.reload()

    def go_home(self, *_):
        """Send the current tab back to the home page (the incognito page in incognito tabs)."""
        browser = self.current_browser()
        if browser is None:
            return
        plan = self.services.navigation.plan_internal("home", browser.is_incognito)
        browser.setUrl(internal_page_url(plan.page))
        self.services.tabs.touch(browser.tab_id)

    def focus_url_bar(self, *_):
        self.toolbar.focus_address()

    def new_tab(self, *_):
        self.add_new_tab()

    def new_incognito_tab(self, *_):
        self.add_new_tab(is_incognito=True)

    def close_active_tab(self, *_):
        self.close_current_tab(self.tabs.currentIndex())

    def toggle_sidebar(self, *_):
        self.set_sidebar_visible(not self.sidebar.isVisible())

    def open_settings(self, *_):
        self.set_sidebar_visible(False)
        self.add_new_tab(internal_page_url("settings"))

    def close_sidebar(self, *_):
        self.set_sidebar_visible(False)

    def set_sidebar_visible(self, visible):
        if visible:
            self._hide_autofill_offer()
            browser = self.current_browser()
            if self._settings_sidebar_tab_id is None and browser is not None:
                self._settings_sidebar_tab_id = browser.tab_id
            close_on_outside_click = not (
                browser is not None and internal_page_name(browser.url()) == "settings"
            )
        else:
            close_on_outside_click = False

        self.content_area.set_sidebar_visible(visible, close_on_outside_click)
        self._escape_action.setEnabled(visible)
        if not visible:
            self._settings_sidebar_tab_id = None

    def open_history(self, *_):
        self.set_sidebar_visible(False)
        self.add_new_tab(internal_page_url("history"))

    def open_passwords(self, *_):
        self.set_sidebar_visible(False)
        self.add_new_tab(internal_page_url("passwords"))

    def open_brave_search_settings(self, *_):
        self.set_sidebar_visible(False)
        self.add_new_tab(QUrl(SEARCH_SETTINGS_URL))

    def set_performance_mode(self, mode):
        saved = self.services.set_performance_mode(mode)
        if self.services.tabs.mode != mode:
            self.show_warning("Performance", "Unknown performance mode.")
            return
        self._update_sleep_timer()
        if mode == "Performance":
            self.wake_sleeping_tabs()
        if not saved:
            self.show_warning(
                "Performance",
                "The mode is active for this session, but could not be saved.",
            )
            return
        self.show_message(f"Performance mode: {mode}")

    def _update_sleep_timer(self):
        if self.services.tabs.mode == "Performance":
            self.sleep_timer.stop()
        elif not self.sleep_timer.isActive():
            self.sleep_timer.start(15000)

    def set_privacy_option(self, key, enabled):
        if self.services.set_privacy_option(key, enabled):
            self.show_message("Privacy setting saved")
        else:
            self.show_warning("Settings", "Could not save this setting.")

    def set_dark_mode(self, enabled):
        if not self.services.settings.set("dark_mode", enabled):
            self.show_warning("Appearance", "Could not save the appearance setting.")
            self.sidebar.refresh_setting_toggles()
            return
        self.dark_mode = enabled
        self.setProperty("darkMode", enabled)
        self.setStyleSheet(app_style(enabled))
        self.sidebar.set_dark_mode(enabled)
        self.toolbar.set_dark_mode(enabled)
        if self.content_area.autofill_offer is not None:
            self.content_area.autofill_offer.setStyleSheet(dialog_style(enabled))
        for index in range(self.tabs.count()):
            browser = self.tabs.widget(index)
            if internal_page_name(browser.url()) in THEMED_INTERNAL_PAGES:
                self._apply_page_theme(browser)
        self.show_message("Dark mode enabled" if enabled else "Dark mode disabled")

    def set_force_dark_mode(self, enabled):
        attribute = getattr(QWebEngineSettings.WebAttribute, "ForceDarkMode", None)
        if attribute is None:
            self.show_warning(
                "Appearance",
                "Force dark mode is not supported by this Qt WebEngine version.",
            )
            self.sidebar.refresh_setting_toggles()
            return
        if not self.services.settings.set("force_dark_mode", enabled):
            self.show_warning("Appearance", "Could not save the website appearance setting.")
            self.sidebar.refresh_setting_toggles()
            return
        for index in range(self.tabs.count()):
            browser = self.tabs.widget(index)
            browser.page().set_force_dark_mode(enabled)
        self.sidebar.set_force_dark_mode(enabled)
        self.show_message(
            "Force dark mode on websites enabled"
            if enabled else "Force dark mode on websites disabled"
        )

    def _apply_page_theme(self, browser):
        theme = "dark" if self.dark_mode else "light"
        browser.page().runJavaScript(
            f"document.documentElement.dataset.theme = '{theme}';"
        )

    # ----------------------------------------------------------------- tabs
    def add_new_tab(self, qurl=None, is_incognito=False, background=False, blank=False):
        profile = self.services.profiles.acquire(is_incognito)
        page = OutFeraPage(profile, self, self.services, self, is_incognito)

        browser = QWebEngineView()
        browser.setPage(page)
        browser.is_incognito = is_incognito
        browser.tab_id = self.services.tabs.register(is_incognito)

        browser.titleChanged.connect(lambda title, b=browser: self.update_tab_title(b, title))
        browser.urlChanged.connect(lambda _url, b=browser: self.on_url_changed(b))
        browser.loadFinished.connect(lambda ok, b=browser: self.on_load_finished(b, ok))

        if not blank:
            browser.setUrl(qurl or internal_page_url("incognito" if is_incognito else "home"))

        index = self.tabs.addTab(browser, "Incognito" if is_incognito else "New Tab")
        if not background:
            self.tabs.setCurrentIndex(index)
        return browser

    def _dispose_tab(self, widget):
        """Fully release a closed tab (stops audio/video and frees memory)."""
        self._autofill_scan_tokens.pop(widget.tab_id, None)
        self._autofill_dismissed_pages = {
            key for key in self._autofill_dismissed_pages if key[0] != widget.tab_id
        }
        self._hide_autofill_offer(widget)
        try:
            widget.titleChanged.disconnect()
            widget.urlChanged.disconnect()
            widget.loadFinished.disconnect()
        except (RuntimeError, TypeError):
            pass
        widget.stop()
        widget.page().deleteLater()  # page first, then the view, then the profile
        widget.deleteLater()
        self.services.tabs.unregister(widget.tab_id)
        self.services.profiles.release(widget.is_incognito)

    def close_current_tab(self, index):
        widget = self.tabs.widget(index)
        if widget is None:
            return

        if self.tabs.count() == 1:
            if not self.confirm_action(
                "Exit OutFera",
                "This is the last open tab. Closing it will exit OutFera. Continue?",
            ):
                return
            self.close()
            return

        self.tabs.removeTab(index)
        self._dispose_tab(widget)

    def closeEvent(self, event):
        self.sleep_timer.stop()
        while self.tabs.count():
            widget = self.tabs.widget(0)
            self.tabs.removeTab(0)
            self._dispose_tab(widget)
        super().closeEvent(event)

    def current_tab_changed(self, _index):
        current = self.current_browser()
        current_id = current.tab_id if current is not None else None
        self.services.tabs.switch(self._last_tab_id, current_id)
        self._last_tab_id = current_id
        if current is None:
            self._hide_autofill_offer()
            return
        if current is not self._autofill_offer_browser:
            self._hide_autofill_offer()
        if self.sidebar.isVisible() and current.tab_id != self._settings_sidebar_tab_id:
            self.set_sidebar_visible(False)

        url = self.services.tabs.wake(current.tab_id)  # wake a sleeping tab
        if url:
            current.setUrl(QUrl(url))
        self.update_url_bar(current, force=True)
        self._schedule_autofill_scan(current)

    def _tab_info(self, browser, active):
        """Facts the backend needs about one tab (the backend decides, we only report)."""
        url = browser.url()
        audible = browser.page().recentlyAudible()
        protected = (
            internal_page_name(url) is not None
            or url.toString() in ("", "about:blank")
            or audible
        )
        return TabInfo(browser.tab_id, browser is active, protected, audible)

    @staticmethod
    def _render_pid(browser):
        """Process that renders this tab (0 if unknown, or if this Qt version cannot tell)."""
        getter = getattr(browser.page(), "renderProcessPid", None)
        try:
            return int(getter()) if callable(getter) else 0
        except (TypeError, ValueError):
            return 0

    def tab_tooltip(self, index):
        """Rich text shown when the mouse rests on a tab: RAM and sleep status."""
        try:
            browser = self.tabs.widget(index)
            if browser is None:
                return ""
            render_pids = [
                self._render_pid(self.tabs.widget(i)) for i in range(self.tabs.count())
            ]
            report = self.services.tab_report(
                self._tab_info(browser, self.current_browser()),
                render_pids[index],
                render_pids,
            )
            return build_tab_tooltip(browser.title(), browser.is_incognito, report)
        except Exception:  # e.g. the tab was closed while the tooltip was being prepared
            return ""

    def check_sleeping_tabs(self):
        if self.services.tabs.mode == "Performance":
            return
        active = self.current_browser()
        infos = []
        browsers = {}
        for i in range(self.tabs.count()):
            browser = self.tabs.widget(i)
            infos.append(self._tab_info(browser, active))
            browsers[browser.tab_id] = browser

        for tab_id in self.services.tabs.tabs_to_sleep(infos):
            browser = browsers[tab_id]
            self.services.tabs.mark_asleep(tab_id, url_to_str(browser.url()))
            browser.setUrl(QUrl("about:blank"))

    def wake_sleeping_tabs(self):
        for i in range(self.tabs.count()):
            browser = self.tabs.widget(i)
            url = self.services.tabs.wake(browser.tab_id)
            if url:
                browser.setUrl(QUrl(url))

    # ---------------------------------------------------------- navigation
    def navigate_to_url(self):
        browser = self.current_browser()
        navigation = self.services.navigation.resolve(self.toolbar.address_text)
        if browser is None or navigation.kind == "ignore":
            return
        if navigation.kind == "internal":
            self.open_internal(navigation.value)
            return
        browser.setUrl(QUrl(navigation.value))
        self.services.tabs.touch(browser.tab_id)

    def open_url_smart(self, qurl, force_normal=False):
        """Reuse the current tab if it shows an internal page, otherwise open a new tab.
        force_normal: never show it inside an incognito tab."""
        browser = self.current_browser()
        incognito = bool(browser and browser.is_incognito) and not force_normal
        can_reuse = (
            browser is not None
            and internal_page_name(browser.url()) is not None
            and not (force_normal and browser.is_incognito)
        )
        if can_reuse:
            browser.setUrl(qurl)
        else:
            self.add_new_tab(qurl, is_incognito=incognito)

    def open_internal(self, name):
        browser = self.current_browser()
        plan = self.services.navigation.plan_internal(name, bool(browser and browser.is_incognito))
        if plan is None:
            return
        self.open_url_smart(internal_page_url(plan.page), force_normal=plan.force_normal)

    # ------------------------------------------------- history & tab titles
    def on_load_finished(self, browser, ok):
        self.services.record_visit(browser.title(), url_to_str(browser.url()), browser.is_incognito, ok)
        if ok:
            page_name = internal_page_name(browser.url())
            if page_name in THEMED_INTERNAL_PAGES:
                self._apply_page_theme(browser)
            if page_name == "home":
                remote_access = getattr(
                    QWebEngineSettings.WebAttribute,
                    "LocalContentCanAccessRemoteUrls",
                    None,
                )
                if remote_access is not None:
                    browser.page().settings().setAttribute(remote_access, True)
                QTimer.singleShot(
                    250,
                    lambda current=browser: self._reload_home_shortcuts(current),
                )
            self._schedule_autofill_scan(browser)

    def _reload_home_shortcuts(self, browser):
        if internal_page_name(browser.url()) == "home":
            browser.page().runJavaScript(
                "if (typeof bridge !== 'undefined' && bridge && "
                "typeof loadShortcuts === 'function') { loadShortcuts(); }"
            )

    def on_url_changed(self, browser):
        self._hide_autofill_offer(browser)
        page_url = browser.url().toString()
        self._autofill_dismissed_pages = {
            key for key in self._autofill_dismissed_pages
            if key[0] != browser.tab_id or key[1] == page_url
        }
        if (
            self.sidebar.isVisible()
            and browser.tab_id == self._settings_sidebar_tab_id
            and internal_page_name(browser.url()) != "settings"
        ):
            self.set_sidebar_visible(False)
        if browser == self.current_browser():
            self.update_url_bar(browser)
            self._schedule_autofill_scan(browser)

    def _schedule_autofill_scan(self, browser):
        token = object()
        self._autofill_scan_tokens[browser.tab_id] = token
        if browser.is_incognito:
            return
        page_url = browser.url().toString()
        if (browser.tab_id, page_url) in self._autofill_dismissed_pages:
            return
        if secure_origin(page_url) is None:
            return
        if not self.services.passwords.available():
            return
        if not self.services.passwords.matching_entries(page_url):
            return

        QTimer.singleShot(
            500,
            lambda b=browser, url=page_url, scan_token=token:
                self._scan_login_form(b, url, scan_token),
        )

    def _scan_login_form(self, browser, page_url, token):
        if (
            self._autofill_scan_tokens.get(browser.tab_id) is not token
            or browser != self.current_browser()
            or browser.is_incognito
            or browser.url().toString() != page_url
            or self.tabs.indexOf(browser) < 0
        ):
            return
        if not self.services.passwords.matching_entries(page_url):
            return
        browser.page().runJavaScript(
            LOGIN_FORM_PROBE_SCRIPT,
            int(QWebEngineScript.ScriptWorldId.ApplicationWorld),
            lambda detected, b=browser, url=page_url, scan_token=token:
                self._on_login_form_probe(b, url, scan_token, detected),
        )

    def _on_login_form_probe(self, browser, page_url, token, detected):
        if (
            self._autofill_scan_tokens.get(browser.tab_id) is not token
            or browser != self.current_browser()
            or browser.is_incognito
            or browser.url().toString() != page_url
            or self.tabs.indexOf(browser) < 0
        ):
            return
        if not detected:
            QTimer.singleShot(
                1500,
                lambda b=browser, url=page_url, scan_token=token:
                    self._scan_login_form(b, url, scan_token),
            )
            return
        entries = self.services.passwords.matching_entries(page_url)
        if not entries:
            return
        if (
            self._autofill_offer_browser is browser
            and self._autofill_offer_url == page_url
        ):
            return
        self._autofill_scan_tokens.pop(browser.tab_id, None)
        offer = AutofillOffer(browser.url().host(), entries)
        offer.setStyleSheet(dialog_style(self.dark_mode))
        self._autofill_offer_browser = browser
        self._autofill_offer_url = page_url
        offer.fill_requested.connect(
            lambda entry_id, b=browser, url=page_url:
                self._fill_saved_login(b, url, entry_id)
        )
        offer.dismissed.connect(lambda current=offer: self._dismiss_autofill_offer(current))
        self.content_area.show_autofill_offer(offer)

    def _dismiss_autofill_offer(self, offer):
        if self.content_area.autofill_offer is not offer:
            return
        if self._autofill_offer_browser is not None and self._autofill_offer_url is not None:
            tab_id = self._autofill_offer_browser.tab_id
            self._autofill_dismissed_pages.add((tab_id, self._autofill_offer_url))
            self._autofill_scan_tokens.pop(tab_id, None)
        self._autofill_offer_browser = None
        self._autofill_offer_url = None
        self.content_area.hide_autofill_offer()

    def _hide_autofill_offer(self, browser=None):
        if browser is not None and browser is not self._autofill_offer_browser:
            return
        self._autofill_offer_browser = None
        self._autofill_offer_url = None
        self.content_area.hide_autofill_offer()

    def _fill_saved_login(self, browser, page_url, entry_id):
        if (
            browser is not self.current_browser()
            or browser.is_incognito
            or self.tabs.indexOf(browser) < 0
            or browser.url().toString() != page_url
        ):
            return
        entries = self.services.passwords.matching_entries(page_url)
        entry = next((item for item in entries if item["id"] == entry_id), None)
        if entry is None:
            self.show_message("That saved login no longer matches this page.")
            return

        origin = secure_origin(page_url)
        if origin is None:
            return

        browser.page().runJavaScript(
            LOGIN_FORM_PROBE_SCRIPT,
            int(QWebEngineScript.ScriptWorldId.ApplicationWorld),
            lambda detected, b=browser, url=page_url, saved_entry=entry,
                expected_origin=origin:
                    self._complete_saved_login_fill(
                        b, url, saved_entry, expected_origin, detected
                    ),
        )

    def _complete_saved_login_fill(self, browser, page_url, entry, origin, detected):
        if (
            not detected
            or browser is not self.current_browser()
            or browser.is_incognito
            or self.tabs.indexOf(browser) < 0
            or browser.url().toString() != page_url
            or secure_origin(browser.url().toString()) != origin
        ):
            self.show_message("No login form is available on this page.")
            return
        password = self.services.passwords.get_password_for_url(entry["id"], page_url)
        if not password:
            self.show_warning(
                "Autofill",
                "OutFera could not read this password from the system keyring.",
            )
            return

        script = build_fill_script(entry["username"], password, origin)
        browser.page().runJavaScript(
            script,
            int(QWebEngineScript.ScriptWorldId.ApplicationWorld),
            lambda filled, b=browser, url=page_url:
                self._on_saved_login_filled(b, url, filled),
        )

    def _on_saved_login_filled(self, browser, page_url, filled):
        if browser.url().toString() != page_url:
            return
        if filled:
            self.show_message("Login filled. Review it before submitting.")
        else:
            self.show_message("No login form is available on this page.")

    def update_tab_title(self, browser, title):
        index = self.tabs.indexOf(browser)
        if index == -1:
            return
        text = ("Incognito · " if browser.is_incognito else "") + (title or "New Tab")
        self.tabs.setTabText(index, text)

    def update_url_bar(self, browser, force=False):
        url = browser.url()
        name = internal_page_name(url)
        self.toolbar.set_incognito(browser.is_incognito)

        placeholder = self.address_placeholder()
        if name in (None, "home"):
            text = "" if name == "home" or url.toString() in ("", "about:blank") else url.toString()
        else:
            text = f"outfera://{name}"
        if browser.is_incognito:
            placeholder = "Incognito · " + placeholder

        self.toolbar.update_address(text, placeholder, force)
        self.toolbar.show_security_state(
            self.services.security_state(url_to_str(url), name is not None)
        )

    # ------------------------------------------------- sidebar: shortcuts
    def refresh_home_pages(self):
        script = (
            "if (typeof loadShortcuts === 'function') { loadShortcuts(); }"
            "if (typeof loadHomepage === 'function') { loadHomepage(); }"
        )
        for i in range(self.tabs.count()):
            browser = self.tabs.widget(i)
            if internal_page_name(browser.url()) == "home":
                browser.page().runJavaScript(script)

    def set_homepage_carousel(self, enabled):
        ok, error = self.services.homepage.set_carousel(enabled)
        if not ok:
            self.show_warning("Wallpaper Carousel", error)
            self.sidebar.refresh_setting_toggles()
            return
        self.refresh_home_pages()
        self.show_message("Wallpaper carousel enabled" if enabled else "Wallpaper carousel disabled")

    def add_shortcut(self, name_input, url_input):
        ok, error = self.services.shortcuts.add(name_input.text(), url_input.text())
        if not ok:
            self.show_warning("Shortcuts", error)
            return
        name_input.clear()
        url_input.clear()
        self.sidebar.refresh_shortcuts()
        self.refresh_home_pages()
        self.show_message("Shortcut added")

    def remove_homepage_shortcut(self, name):
        name = (name or "").strip()
        if not name:
            self.show_warning("Shortcuts", "Select the shortcut to remove.")
            return
        if not self.services.shortcuts.remove(name):
            self.show_warning("Shortcuts", f'No shortcut named "{name}".')
            return
        self.sidebar.refresh_shortcuts()
        self.refresh_home_pages()
        self.show_message("Shortcut removed")

    # ------------------------------------------------- sidebar: search engines
    def refresh_address_placeholder(self):
        browser = self.current_browser()
        if browser is not None:
            self.update_url_bar(browser)

    def add_search_engine(self, name_input, url_input):
        ok, error = self.services.search.add(name_input.text(), url_input.text())
        if not ok:
            self.show_warning("Search Engines", error)
            return
        name_input.clear()
        url_input.clear()
        self.sidebar.refresh_search_engines()
        self.show_message("Search engine added")

    def remove_search_engine(self, engine_id):
        if not engine_id or not self.services.search.remove(engine_id):
            self.show_information("Search Engines", "Brave is built in and cannot be removed.")
            return
        self.sidebar.refresh_search_engines()
        self.refresh_address_placeholder()
        self.show_message("Search engine removed")

    def set_default_search_engine(self, engine_id):
        if self.services.search.set_default(engine_id):
            self.refresh_address_placeholder()
            self.show_message(f"Default search engine: {self.services.search.default_engine()['name']}")

    # ------------------------------------------------- sidebar: privacy
    def add_blocked_domain(self, domain):
        ok, error = self.services.add_blocked_domain(domain)
        if not ok:
            self.show_warning("Block List", error)
            return
        self.sidebar.refresh_blocked_domains()
        self.sidebar.blocked_domain_input.clear()
        self.show_message(f"Added {domain.strip().lower().rstrip('.')} to the block list")

    def remove_blocked_domain(self, domain):
        ok, error = self.services.remove_blocked_domain(domain)
        if not ok:
            self.show_warning("Block List", error)
            return
        self.sidebar.refresh_blocked_domains()
        self.show_message(f"Removed {domain} from the custom block list")

    def clear_cache_only(self, *_):
        self.services.privacy.clear_cache()
        self.show_message("Cache cleared; cookies and sign-ins were kept")

    def confirm_clear_cache_and_cookies(self, *_):
        confirmed = self.confirm_action(
            "Clear Cache and Cookies",
            "This clears the cache and all cookies from OutFera's normal and active "
            "incognito profiles. Websites may sign you out. Continue?",
        )
        if not confirmed:
            return
        self.services.privacy.clear_cache_and_cookies()
        self.show_message("Cache and cookies cleared")


if __name__ == "__main__":
    QApplication.setApplicationName(APP_NAME)
    QApplication.setOrganizationName(APP_NAME)
    app = QApplication(sys.argv)
    app.setDesktopFileName("outfera")
    window = OutFeraBrowser(Services())
    window.show()
    sys.exit(app.exec())