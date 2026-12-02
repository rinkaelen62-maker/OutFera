from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QLabel, QLineEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

SIDEBAR_STYLE = """
#settingsSidebar { background: #f5f5f7; border-left: 1px solid #d2d2d7; }
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QLabel { color: #1d1d1f; }
QLabel#title { font-size: 18px; font-weight: 700; }
QLabel#section { font-size: 12px; font-weight: 600; color: #6e6e73; }
QCheckBox { color: #1d1d1f; spacing: 8px; }
QLabel#note { font-size: 11px; color: #6e6e73; }
QLineEdit {
    padding: 6px 10px; background: #ffffff; color: #1d1d1f;
    border: 1px solid #d2d2d7; border-radius: 8px; selection-background-color: #007aff;
}
QLineEdit:focus { border: 1px solid #007aff; }
QComboBox {
    padding: 6px 10px; background: #ffffff; color: #1d1d1f;
    border: 1px solid #d2d2d7; border-radius: 8px;
}
QComboBox QAbstractItemView {
    background: #ffffff; color: #1d1d1f; selection-background-color: #007aff; selection-color: #ffffff;
}
QPushButton {
    background: #e9e9ed; color: #1d1d1f; border: none;
    padding: 7px 10px; border-radius: 8px; font-weight: 600;
}
QPushButton:hover { background: #dcdce1; }
QPushButton#primary { background: #007aff; color: #ffffff; }
QPushButton#primary:hover { background: #0062cc; }
QPushButton#danger { color: #d70015; }
QPushButton#danger:hover { background: #f6d9dc; }
"""


class SettingsSidebar(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.init_ui()

    def init_ui(self):
        self.setObjectName("settingsSidebar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedWidth(260)
        self.setStyleSheet(SIDEBAR_STYLE)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(16, 20, 16, 20)
        layout.setSpacing(8)

        title = QLabel("Settings")
        title.setObjectName("title")
        layout.addWidget(title)

        # Privacy
        layout.addWidget(self.section("PRIVACY"))
        incognito_btn = QPushButton("New Incognito Tab")
        incognito_btn.clicked.connect(self.main_window.new_incognito_tab)
        layout.addWidget(incognito_btn)

        settings = self.main_window.services.settings
        for key, label in (
            ("block_third_party_cookies", "Block third-party cookies"),
            ("block_trackers", "Block known trackers"),
        ):
            box = QCheckBox(label)
            box.setChecked(settings.get(key))
            box.toggled.connect(lambda checked, k=key: self.main_window.set_privacy_option(k, checked))
            layout.addWidget(box)
        privacy_note = QLabel("Add your own domains to blocklist.txt in the OutFera data folder.")
        privacy_note.setObjectName("note")
        privacy_note.setWordWrap(True)
        layout.addWidget(privacy_note)

        clear_btn = QPushButton("Clear Cache && Cookies")
        clear_btn.setObjectName("danger")
        clear_btn.clicked.connect(self.main_window.clear_browsing_data)
        layout.addWidget(clear_btn)

        # Passwords
        layout.addSpacing(8)
        layout.addWidget(self.section("PASSWORDS"))
        passwords_btn = QPushButton("Manage Passwords")
        passwords_btn.clicked.connect(self.main_window.open_passwords)
        layout.addWidget(passwords_btn)

        # History
        layout.addSpacing(8)
        layout.addWidget(self.section("HISTORY"))
        history_btn = QPushButton("Open History")
        history_btn.clicked.connect(self.main_window.open_history)
        layout.addWidget(history_btn)

        # Search
        layout.addSpacing(8)
        layout.addWidget(self.section("SEARCH ENGINE"))
        self.engine_combo = QComboBox()
        self.engine_combo.currentIndexChanged.connect(self.on_engine_selected)
        layout.addWidget(self.engine_combo)

        remove_engine_btn = QPushButton("Remove Selected Engine")
        remove_engine_btn.setObjectName("danger")
        remove_engine_btn.clicked.connect(
            lambda: self.main_window.remove_search_engine(self.engine_combo.currentData())
        )
        layout.addWidget(remove_engine_btn)

        self.engine_name = QLineEdit()
        self.engine_name.setPlaceholderText("Name (e.g. DuckDuckGo)")
        self.engine_url = QLineEdit()
        self.engine_url.setPlaceholderText("https://duckduckgo.com/?q=%s")
        layout.addWidget(self.engine_name)
        layout.addWidget(self.engine_url)

        add_engine_btn = QPushButton("Add Search Engine")
        add_engine_btn.setObjectName("primary")
        add_engine_btn.clicked.connect(
            lambda: self.main_window.add_search_engine(self.engine_name, self.engine_url)
        )
        layout.addWidget(add_engine_btn)

        note = QLabel("Put %s in the address where the search words go. "
                      "A search engine can see what you search for and your IP address.")
        note.setObjectName("note")
        note.setWordWrap(True)
        layout.addWidget(note)

        brave_btn = QPushButton("Brave Search Settings")
        brave_btn.clicked.connect(self.main_window.open_search_settings)
        layout.addWidget(brave_btn)

        # Shortcuts
        layout.addSpacing(8)
        layout.addWidget(self.section("SHORTCUTS"))
        self.input_name = QLineEdit()
        self.input_name.setPlaceholderText("Name (e.g. GitHub)")
        self.input_url = QLineEdit()
        self.input_url.setPlaceholderText("Address (e.g. github.com)")
        layout.addWidget(self.input_name)
        layout.addWidget(self.input_url)

        add_btn = QPushButton("Add Shortcut")
        add_btn.setObjectName("primary")
        add_btn.clicked.connect(lambda: self.main_window.add_shortcut(self.input_name, self.input_url))
        layout.addWidget(add_btn)

        remove_btn = QPushButton("Remove Shortcut (by name)")
        remove_btn.setObjectName("danger")
        remove_btn.clicked.connect(lambda: self.main_window.delete_shortcut(self.input_name))
        layout.addWidget(remove_btn)

        layout.addStretch()
        scroll.setWidget(container)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        self.refresh_engines()

    def refresh_engines(self):
        store = self.main_window.services.search
        default_id = store.default_id()
        self.engine_combo.blockSignals(True)  # filling the list must not change the default
        self.engine_combo.clear()
        for engine in store.engines():
            self.engine_combo.addItem(engine["name"], engine["id"])
        self.engine_combo.setCurrentIndex(max(self.engine_combo.findData(default_id), 0))
        self.engine_combo.blockSignals(False)

    def on_engine_selected(self, index):
        engine_id = self.engine_combo.itemData(index)
        if engine_id:
            self.main_window.set_default_search_engine(engine_id)

    @staticmethod
    def section(text):
        label = QLabel(text)
        label.setObjectName("section")
        return label