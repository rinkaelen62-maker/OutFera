"""Right-side settings panel opened from the internal Settings tab."""
from PySide6.QtCore import Qt, QUrl
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from backend.pages import internal_page_name, internal_page_url
from backend.web import OutFeraPage
from outfera_ui.qt.controls import ToggleSwitch
from outfera_ui.qt.theme import sidebar_style


SEARCH_SETTINGS_URL = "https://search.brave.com/settings"


class SettingsSidebar(QWidget):
    def __init__(self, main_window, parent=None):
        super().__init__(parent if parent is not None else main_window)
        self.main = main_window
        self.setObjectName("settingsSidebar")
        self.setStyleSheet(sidebar_style(self.main.dark_mode))
        self.setMinimumWidth(1)
        self._section_pages = {}
        self._embedded_panel = None
        self._embedded_view = None
        self._embedded_back_section = "data"

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 14)
        root.setSpacing(10)

        header = QHBoxLayout()
        self.panel_title = QLabel("Settings")
        self.panel_title.setObjectName("settingsTitle")
        header.addWidget(self.panel_title)
        header.addStretch(1)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.main.close_sidebar)
        header.addWidget(close_button)
        root.addLayout(header)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)

        self._build_data_page()
        self._build_search_page()
        self._build_homepage_page()
        self._build_security_page()
        self._build_appearance_page()
        self.stack.setCurrentWidget(self._section_pages["data"])

        self.refresh_search_engines()
        self.refresh_shortcuts()
        self.refresh_blocked_domains()
        self.refresh_setting_toggles()

    def _new_section(self, key, title):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(4, 4, 4, 12)
        layout.setSpacing(10)
        heading = QLabel(title)
        heading.setObjectName("sectionTitle")
        layout.addWidget(heading)
        scroll.setWidget(content)
        self.stack.addWidget(scroll)
        self._section_pages[key] = scroll
        return layout

    def _build_data_page(self):
        layout = self._new_section("data", "Data and History")
        layout.addWidget(self._hint(
            "Clearing cache keeps cookies and sign-ins. Clearing cookies may sign you out."
        ))
        self._button(layout, "Clear Cache (Keep Cookies)", self.main.clear_cache_only)
        self._button(
            layout,
            "Clear Cache and Cookies...",
            self.main.confirm_clear_cache_and_cookies,
        )
        self._button(
            layout, "Manage Passwords",
            lambda _checked=False: self.open_section("passwords"),
        )
        self._button(
            layout, "History",
            lambda _checked=False: self.open_section("history"),
        )
        layout.addStretch(1)

    def _build_search_page(self):
        layout = self._new_section("search", "Search Engine")
        self.search_combo = QComboBox()
        self.search_combo.currentIndexChanged.connect(self._select_search_engine)
        layout.addWidget(self.search_combo)
        self.remove_engine_btn = QPushButton("Remove Selected Search Engine")
        self.remove_engine_btn.clicked.connect(self._remove_search_engine)
        layout.addWidget(self.remove_engine_btn)
        self.engine_name = QLineEdit()
        self.engine_name.setPlaceholderText("Engine name")
        self.engine_url = QLineEdit()
        self.engine_url.setPlaceholderText("Search URL with %s")
        layout.addWidget(self.engine_name)
        layout.addWidget(self.engine_url)
        self._button(layout, "Add Search Engine", self._add_search_engine)
        self._button(layout, "Brave Search Settings", self._open_brave_search_settings)
        layout.addStretch(1)

    def _build_homepage_page(self):
        layout = self._new_section("homepage", "Home Page")
        self.carousel_toggle = ToggleSwitch("Wallpaper carousel")
        self.carousel_toggle.toggled.connect(self.main.set_homepage_carousel)
        layout.addWidget(self.carousel_toggle)
        layout.addWidget(self._hint("Wallpaper changes automatically every hour."))
        shortcuts_title = QLabel("Homepage Shortcuts")
        shortcuts_title.setObjectName("sectionTitle")
        layout.addWidget(shortcuts_title)
        self.shortcut_name = QLineEdit()
        self.shortcut_name.setPlaceholderText("Shortcut name")
        self.shortcut_url = QLineEdit()
        self.shortcut_url.setPlaceholderText("https://example.com")
        layout.addWidget(self.shortcut_name)
        layout.addWidget(self.shortcut_url)
        self._button(layout, "Add Shortcut", self._add_shortcut)
        self.shortcut_list = QListWidget()
        self.shortcut_list.setMaximumHeight(120)
        layout.addWidget(self.shortcut_list)
        self._button(layout, "Remove Selected Shortcut", self._remove_shortcut)
        layout.addStretch(1)

    def _build_security_page(self):
        layout = self._new_section("security", "Security Settings")
        self.third_party_toggle = ToggleSwitch("Block third-party cookies")
        self.third_party_toggle.toggled.connect(
            lambda checked: self.main.set_privacy_option("block_third_party_cookies", checked)
        )
        layout.addWidget(self.third_party_toggle)
        self.tracker_toggle = ToggleSwitch("Block known trackers")
        self.tracker_toggle.toggled.connect(
            lambda checked: self.main.set_privacy_option("block_trackers", checked)
        )
        layout.addWidget(self.tracker_toggle)
        layout.addWidget(self._hint("Custom domains block matching third-party requests."))
        domain_row = QHBoxLayout()
        self.blocked_domain_input = QLineEdit()
        self.blocked_domain_input.setPlaceholderText("example.com")
        self.blocked_domain_input.returnPressed.connect(self._add_blocked_domain)
        domain_row.addWidget(self.blocked_domain_input)
        add_domain_button = QPushButton("Add")
        add_domain_button.clicked.connect(self._add_blocked_domain)
        domain_row.addWidget(add_domain_button)
        layout.addLayout(domain_row)
        self.blocked_domains_list = QListWidget()
        self.blocked_domains_list.setMaximumHeight(180)
        self.blocked_domains_list.currentItemChanged.connect(self._update_remove_domain_button)
        layout.addWidget(self.blocked_domains_list)
        self.remove_domain_btn = QPushButton("Remove Selected Custom Domain")
        self.remove_domain_btn.setEnabled(False)
        self.remove_domain_btn.clicked.connect(self._remove_blocked_domain)
        layout.addWidget(self.remove_domain_btn)
        layout.addStretch(1)

    def _build_appearance_page(self):
        layout = self._new_section("appearance", "Appearance")
        self.dark_mode_toggle = ToggleSwitch("Dark mode")
        self.dark_mode_toggle.toggled.connect(self.main.set_dark_mode)
        layout.addWidget(self.dark_mode_toggle)
        layout.addWidget(self._hint(
            "Changes OutFera's interface and built-in pages."
        ))
        self.force_dark_mode_toggle = ToggleSwitch("Force dark mode on websites")
        self.force_dark_mode_toggle.toggled.connect(self.main.set_force_dark_mode)
        supported = getattr(QWebEngineSettings.WebAttribute, "ForceDarkMode", None) is not None
        self.force_dark_mode_toggle.setEnabled(supported)
        layout.addWidget(self.force_dark_mode_toggle)
        self._force_dark_mode_hint = self._hint(
            "Experimental: Forces dark colors on websites, which may cause layout issues, "
            "low contrast, or inverted colors on some pages."
        )
        if not supported:
            self._force_dark_mode_hint.setText(
                "This Qt WebEngine version does not support forcing dark colors on websites."
            )
        layout.addWidget(self._force_dark_mode_hint)
        layout.addStretch(1)

    @staticmethod
    def _hint(text):
        label = QLabel(text)
        label.setObjectName("settingsHint")
        label.setWordWrap(True)
        return label

    @staticmethod
    def _button(layout, text, callback):
        button = QPushButton(text)
        button.clicked.connect(callback)
        layout.addWidget(button)
        return button

    def open_section(self, section):
        if section in self._section_pages:
            self.panel_title.setText(self._section_title(section))
            self.stack.setCurrentWidget(self._section_pages[section])
            return
        if section in ("passwords", "history", "brave_search"):
            self._show_embedded_page(section)

    @staticmethod
    def _section_title(section):
        return {
            "data": "Data and History",
            "search": "Search Engine",
            "homepage": "Home Page",
            "security": "Security Settings",
            "appearance": "Appearance",
        }[section]

    def _show_embedded_page(self, section):
        if self._embedded_panel is None:
            self._embedded_panel = QWidget()
            layout = QVBoxLayout(self._embedded_panel)
            layout.setContentsMargins(0, 0, 0, 0)
            self._embedded_back_button = QPushButton()
            self._embedded_back_button.clicked.connect(self._go_back_from_embedded)
            layout.addWidget(self._embedded_back_button)
            self._embedded_view = QWebEngineView(self._embedded_panel)
            page = OutFeraPage(
                self.main.services.profiles.normal,
                self.main,
                self.main.services,
                self.main,
                False,
            )
            self._embedded_view.setPage(page)
            self._embedded_view.loadFinished.connect(self._apply_embedded_page_theme)
            layout.addWidget(self._embedded_view, 1)
            self.stack.addWidget(self._embedded_panel)

        self._embedded_back_section = "search" if section == "brave_search" else "data"
        self._embedded_back_button.setText(
            "Back to Search Engine"
            if self._embedded_back_section == "search"
            else "Back to Data and History"
        )
        self.panel_title.setText({
            "passwords": "Manage Passwords",
            "history": "History",
            "brave_search": "Brave Search Settings",
        }[section])
        target = (
            QUrl(SEARCH_SETTINGS_URL)
            if section == "brave_search"
            else internal_page_url(section)
        )
        if self._embedded_view.url() != target:
            self._embedded_view.setUrl(target)
        self.stack.setCurrentWidget(self._embedded_panel)

    def _go_back_from_embedded(self):
        self.open_section(self._embedded_back_section)

    def _open_brave_search_settings(self, *_):
        self.open_section("brave_search")

    def refresh_setting_toggles(self):
        self.dark_mode_toggle.blockSignals(True)
        self.dark_mode_toggle.setChecked(self.main.dark_mode)
        self.dark_mode_toggle.blockSignals(False)
        self.force_dark_mode_toggle.blockSignals(True)
        self.force_dark_mode_toggle.setChecked(
            self.main.services.settings.get("force_dark_mode")
        )
        self.force_dark_mode_toggle.blockSignals(False)
        self.carousel_toggle.blockSignals(True)
        self.carousel_toggle.setChecked(
            self.main.services.homepage.settings()["carousel_enabled"]
        )
        self.carousel_toggle.blockSignals(False)
        for key, switch in (
            ("block_third_party_cookies", self.third_party_toggle),
            ("block_trackers", self.tracker_toggle),
        ):
            switch.blockSignals(True)
            switch.setChecked(self.main.services.settings.get(key))
            switch.blockSignals(False)

    def set_dark_mode(self, enabled):
        self.setStyleSheet(sidebar_style(enabled))
        self.refresh_setting_toggles()
        if (
            self._embedded_view is not None
            and internal_page_name(self._embedded_view.url()) is not None
        ):
            self.main._apply_page_theme(self._embedded_view)

    def set_force_dark_mode(self, enabled):
        if (
            self._embedded_view is not None
            and hasattr(self._embedded_view.page(), "set_force_dark_mode")
        ):
            self._embedded_view.page().set_force_dark_mode(enabled)
        self.refresh_setting_toggles()

    def _apply_embedded_page_theme(self, loaded):
        if loaded and internal_page_name(self._embedded_view.url()) is not None:
            self.main._apply_page_theme(self._embedded_view)

    def refresh_search_engines(self):
        current = self.main.services.search.default_id()
        self.search_combo.blockSignals(True)
        self.search_combo.clear()
        for engine in self.main.services.search.engines():
            self.search_combo.addItem(engine["name"], engine["id"])
        index = self.search_combo.findData(current)
        if index >= 0:
            self.search_combo.setCurrentIndex(index)
        self.search_combo.blockSignals(False)
        self.remove_engine_btn.setEnabled(self.search_combo.currentData() != "brave")

    def refresh_shortcuts(self):
        self.shortcut_list.clear()
        for shortcut in self.main.services.shortcuts.load():
            item = QListWidgetItem(f'{shortcut["name"]}  -  {shortcut["url"]}')
            item.setData(Qt.ItemDataRole.UserRole, shortcut["name"])
            self.shortcut_list.addItem(item)

    def refresh_blocked_domains(self):
        self.blocked_domains_list.clear()
        custom = set(self.main.services.custom_blocked_domains())
        for domain in self.main.services.blocked_domains():
            is_custom = domain in custom
            suffix = " (custom)" if is_custom else ""
            item = QListWidgetItem(domain + suffix)
            item.setData(Qt.ItemDataRole.UserRole, domain)
            item.setData(Qt.ItemDataRole.UserRole + 1, is_custom)
            self.blocked_domains_list.addItem(item)
        self._update_remove_domain_button()

    def _update_remove_domain_button(self, *_):
        item = self.blocked_domains_list.currentItem()
        self.remove_domain_btn.setEnabled(
            item is not None and bool(item.data(Qt.ItemDataRole.UserRole + 1))
        )

    def _select_search_engine(self, index):
        engine_id = self.search_combo.itemData(index)
        if engine_id:
            self.main.set_default_search_engine(engine_id)
        self.remove_engine_btn.setEnabled(engine_id != "brave")

    def _remove_search_engine(self):
        engine_id = self.search_combo.currentData()
        if engine_id and engine_id != "brave":
            self.main.remove_search_engine(engine_id)

    def _add_search_engine(self):
        self.main.add_search_engine(self.engine_name, self.engine_url)

    def _add_shortcut(self):
        self.main.add_shortcut(self.shortcut_name, self.shortcut_url)

    def _remove_shortcut(self):
        item = self.shortcut_list.currentItem()
        if item:
            self.main.remove_homepage_shortcut(item.data(Qt.ItemDataRole.UserRole))

    def _add_blocked_domain(self):
        self.main.add_blocked_domain(self.blocked_domain_input.text())

    def _remove_blocked_domain(self):
        item = self.blocked_domains_list.currentItem()
        if item and item.data(Qt.ItemDataRole.UserRole + 1):
            self.main.remove_blocked_domain(item.data(Qt.ItemDataRole.UserRole))
