"""OutFera window (UI only).

All decisions and all data live in the backend. This file draws the window and carries
out what the backend decides. To redesign the UI you only need to touch this file,
sidebar.py and the *.html pages.
"""
import sys

from PySide6.QtCore import QEvent, QLineF, QPoint, QRect, QRectF, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QAction, QActionGroup, QColor, QCursor, QKeySequence, QPainter, QPainterPath, QPen, QPixmap,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QApplication, QDialog, QFrame, QGraphicsBlurEffect, QGraphicsDropShadowEffect,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QPushButton,
    QSizePolicy, QStackedLayout, QTabBar, QTabWidget, QToolBar, QToolButton,
    QToolTip, QVBoxLayout, QWidget,
)

from backend.config import APP_NAME, window_title
from backend.pages import internal_page_name, internal_page_url, url_to_str
from backend.services import Services
from backend.tabs import TabInfo
from backend.web import OutFeraPage
from sidebar import SettingsSidebar
from tab_tooltip import build_tab_tooltip

SEARCH_SETTINGS_URL = "https://search.brave.com/settings"

# (menu label, backend mode name)
PERFORMANCE_MODES = [
    ("Balanced (sleep after 10 min)", "Balanced"),
    ("Saver (sleep after 5 min)", "Saver"),
    ("Performance (never sleep)", "Performance"),
]

APP_STYLE = """
QMainWindow { background: #f5f5f7; }
QStatusBar { background: rgba(226, 234, 247, 145); }
QStatusBar { color: #6e6e73; }
QToolBar {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(255, 255, 255, 142), stop:1 rgba(214, 227, 247, 112));
    border: none; border-bottom: 1px solid rgba(255, 255, 255, 135);
    padding: 6px 8px; spacing: 6px;
}
QToolBar QToolButton {
    border: none; border-radius: 6px; padding: 2px 10px;
    font-size: 20px; color: #1d1d1f; background: transparent;
}
QToolBar QToolButton:hover { background: rgba(255, 255, 255, 180); }
QToolBar QToolButton:pressed { background: rgba(205, 217, 236, 190); }
QToolButton::menu-indicator { image: none; }
QLabel#securityLabel { padding: 0 4px; font-size: 13px; color: #1d1d1f; }
QLineEdit#urlBar {
    background: rgba(205, 220, 241, 92); color: #1d1d1f;
    border: 1px solid rgba(255, 255, 255, 110);
    border-radius: 10px; padding: 6px 12px; font-size: 13px;
    selection-background-color: #007aff;
}
QLineEdit#urlBar:focus { background: rgba(255, 255, 255, 248); border: 1px solid #8eaff0; }
QLineEdit#urlBar[incognito="true"] { background: rgba(60, 64, 67, 235); color: #e8eaed; }
QLineEdit#urlBar[incognito="true"]:focus { background: #202124; border: 1px solid #8ab4f8; }
QTabWidget::pane { border: none; }
QTabBar {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(235, 241, 250, 235), stop:1 rgba(218, 228, 243, 220));
    border-bottom: 1px solid rgba(145, 163, 190, 110);
}
QTabBar::tab {
    background: transparent; color: #626a78; padding: 7px 16px 6px;
    min-width: 90px; max-width: 220px; border: none; border-bottom: 3px solid transparent;
    margin: 0;
}
QTabBar::tab:selected {
    background: rgba(255, 255, 255, 72);
    color: #1d1d1f;
    border-bottom: 3px solid #4d82dc;
}
QTabBar::tab:hover:!selected {
    background: rgba(255, 255, 255, 54);
    color: #30343b;
}
QMenu {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(216, 231, 252, 224), stop:0.5 rgba(183, 205, 237, 210),
        stop:1 rgba(153, 180, 218, 198));
    color: #111827;
    border: 1px solid rgba(239, 247, 255, 190);
    border-bottom-color: rgba(73, 99, 139, 125);
    border-radius: 12px;
    padding: 7px;
}
QMenu::item {
    background: transparent; color: #111827; padding: 8px 26px;
    border-radius: 7px; margin: 1px 2px;
}
QMenu::item:selected { background: rgba(87, 136, 209, 155); color: #101722; }
QMenu::separator {
    height: 1px; background: rgba(255, 255, 255, 155); margin: 6px 9px;
}
"""

APP_DIALOG_STYLE = """
QDialog#outferaDialog {
    background: transparent;
    border: none;
}
QFrame#dialogSurface {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(205, 224, 250, 132), stop:0.5 rgba(176, 202, 238, 112),
        stop:1 rgba(147, 177, 220, 96));
    color: #111827;
    border: 1px solid rgba(240, 247, 255, 165);
    border-bottom-color: rgba(73, 99, 139, 110);
    border-radius: 16px;
}
QLabel#dialogTitle { color: #101722; font-size: 16px; font-weight: 700; }
QLabel#dialogMessage { color: #172131; font-size: 14px; }
QPushButton {
    background: rgba(104, 132, 174, 48);
    color: #111827;
    border: 1px solid rgba(235, 244, 255, 120);
    border-radius: 7px;
    min-width: 82px;
    padding: 8px 14px;
}
QPushButton:hover { background: rgba(184, 209, 245, 130); }
QPushButton:default {
    background: rgba(108, 151, 216, 130);
    color: #101722;
    border-color: rgba(235, 244, 255, 170);
}
QPushButton:default:hover { background: rgba(124, 166, 229, 170); }
QPushButton#dialogClose {
    min-width: 32px;
    max-width: 32px;
    padding: 4px;
    border: none;
    background: transparent;
    color: #263348;
    font-size: 17px;
}
QPushButton#dialogClose:hover { background: rgba(184, 209, 245, 110); }
QFrame#dialogDivider {
    border: none;
    background: rgba(242, 248, 255, 110);
    max-height: 1px;
}
"""


def _https_lock_icon():
    pixmap = QPixmap(18, 18)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor("#6e6e73"), 1.6)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    shackle = QPainterPath()
    shackle.moveTo(5.5, 8)
    shackle.lineTo(5.5, 6)
    shackle.cubicTo(5.5, 1.5, 12.5, 1.5, 12.5, 6)
    shackle.lineTo(12.5, 8)
    painter.drawPath(shackle)
    painter.drawRoundedRect(QRectF(3.5, 8, 11, 8), 1.5, 1.5)
    painter.drawEllipse(QRectF(8.35, 10.5, 1.3, 1.3))
    painter.drawLine(QLineF(9, 11.8, 9, 13.4))
    painter.end()
    return pixmap


class ClickCatcher(QWidget):
    """A see-through layer over the page area, shown only while the settings panel is open.
    Clicking it closes the panel. (Used instead of watching every event in the application,
    which crashed PySide6.)"""

    clicked = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.hide()

    def mousePressEvent(self, event):
        self.clicked.emit()
        event.accept()


class TabBar(QTabBar):
    """Shows live RAM and sleep status when the mouse rests on a tab."""

    def __init__(self, tooltip_for_tab, parent=None):
        super().__init__(parent)
        self._tooltip_for_tab = tooltip_for_tab

    def event(self, event):
        if event.type() == QEvent.Type.ToolTip:
            try:
                pos, global_pos = event.pos(), event.globalPos()
            except AttributeError:
                global_pos = QCursor.pos()
                pos = self.mapFromGlobal(global_pos)
            index = self.tabAt(pos)
            if index >= 0:
                QToolTip.showText(global_pos, self._tooltip_for_tab(index), self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)


class BrowserTabs(QTabWidget):
    def __init__(self, tooltip_for_tab):
        super().__init__()
        self.setTabBar(TabBar(tooltip_for_tab, self))


class OutFeraBrowser(QMainWindow):
    def __init__(self, services):
        super().__init__()
        self.services = services
        self.services.hooks = self  # downloads, permissions and pop-ups report back to this window
        self.setWindowTitle(window_title())
        self.resize(1100, 760)
        self.setStyleSheet(APP_STYLE)

        self._last_tab_id = None
        self._url_bar_incognito = None
        self._settings_sidebar_tab_id = None

        self._build_ui()
        self.add_new_tab()

        self.sleep_timer = QTimer(self)
        self.sleep_timer.timeout.connect(self.check_sleeping_tabs)
        self.sleep_timer.start(15000)

        warnings = self.services.security_warnings()
        for warning in warnings:
            print(f"[OutFera] SECURITY WARNING: {warning}", file=sys.stderr)
        if warnings:
            self.show_message(warnings[0])


    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.tabs = BrowserTabs(self.tab_tooltip)
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.setElideMode(Qt.TextElideMode.ElideRight)
        self.tabs.tabCloseRequested.connect(self.close_current_tab)
        self.tabs.currentChanged.connect(self.current_tab_changed)
        layout.addWidget(self.tabs)

        self.sidebar = SettingsSidebar(self, central)
        self.sidebar.hide()
        self.click_catcher = ClickCatcher(central)
        self.click_catcher.clicked.connect(self.close_sidebar)
        self.setCentralWidget(central)

        self._build_shortcuts()
        self._build_toolbar()

    def _build_shortcuts(self):
        def bind(shortcuts, slot):
            action = QAction(self)
            action.setShortcuts([QKeySequence(s) for s in shortcuts])
            action.triggered.connect(slot)
            self.addAction(action)

        bind(["Alt+Left"], self.go_back)
        bind(["Alt+Right"], self.go_forward)
        bind(["Alt+Home"], self.go_home)
        bind(["Ctrl+R", "F5"], self.reload_page)
        bind(["Ctrl+L"], self.focus_url_bar)
        bind(["Ctrl+W"], self.close_active_tab)
        bind(["Ctrl+T"], self.new_tab)
        bind(["Ctrl+Shift+N"], self.new_incognito_tab)

        self._escape_action = QAction(self)
        self._escape_action.setShortcut(QKeySequence("Esc"))
        self._escape_action.setEnabled(False)  # only while the settings panel is open
        self._escape_action.triggered.connect(self.close_sidebar)
        self.addAction(self._escape_action)

    def _tool_button(self, text, tooltip, slot):
        button = QToolButton()
        button.setText(text)
        button.setToolTip(tooltip)
        button.setAutoRaise(True)
        button.clicked.connect(slot)
        return button

    def _build_toolbar(self):
        navbar = QToolBar("Navigation")
        navbar.setMovable(False)
        navbar.setFloatable(False)

        navbar.addWidget(self._tool_button("‹", "Back", self.go_back))
        navbar.addWidget(self._tool_button("›", "Forward", self.go_forward))
        navbar.addWidget(self._tool_button("↻", "Reload", self.reload_page))
        navbar.addWidget(self._tool_button("⌂", "Home", self.go_home))

        self.security_label = QLabel()
        self.security_label.setObjectName("securityLabel")
        self._https_lock_pixmap = _https_lock_icon()
        navbar.addWidget(self.security_label)

        self.url_bar = QLineEdit()
        self.url_bar.setObjectName("urlBar")
        self.url_bar.setClearButtonEnabled(True)
        self.url_bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.url_bar.setPlaceholderText(self.address_placeholder())
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        navbar.addWidget(self.url_bar)

        navbar.addWidget(self._tool_button("+", "New Tab", self.new_tab))

        self.menu_button = QToolButton()
        self.menu_button.setText("⋯")
        self.menu_button.setToolTip("Menu")
        self.menu_button.setAutoRaise(True)
        self.menu_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.menu_button.setMenu(self._build_menu())
        navbar.addWidget(self.menu_button)

        self.addToolBar(navbar)

    def _build_menu(self):
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        menu.addAction("New Tab", self.new_tab)
        menu.addAction("New Incognito Tab", self.new_incognito_tab)
        menu.addSeparator()
        menu.addAction("History", self.open_history)
        menu.addAction("Passwords", self.open_passwords)
        menu.addSeparator()

        performance_menu = menu.addMenu("Performance")
        performance_menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        group = QActionGroup(self)
        group.setExclusive(True)
        for label, mode in PERFORMANCE_MODES:
            action = performance_menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(mode == self.services.tabs.mode)
            group.addAction(action)
            action.triggered.connect(lambda _checked=False, m=mode: self.set_performance_mode(m))

        menu.addAction("Settings", self.open_settings)
        return menu

    def show_message(self, text):
        self.statusBar().showMessage(text, 4000)

    def address_placeholder(self):
        return f"Search with {self.services.search.default_engine()['name']} or enter website name"

    # ------------------------------------- hooks the backend calls (UiHooks)
    def _show_dialog(self, icon, title, text, buttons, default_button):
        del icon
        dialog = QDialog(self, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        dialog.setObjectName("outferaDialog")
        dialog.setWindowTitle(title)
        dialog.setStyleSheet(APP_DIALOG_STYLE)
        dialog.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        dialog.setMinimumWidth(420)
        dialog.setMaximumWidth(560)
        dialog.setModal(True)

        outer_layout = QStackedLayout(dialog)
        outer_layout.setContentsMargins(20, 20, 20, 20)
        outer_layout.setStackingMode(QStackedLayout.StackingMode.StackAll)
        backdrop = QLabel()
        backdrop.setObjectName("dialogBackdrop")
        backdrop.setScaledContents(True)
        blur = QGraphicsBlurEffect(backdrop)
        blur.setBlurRadius(26)
        backdrop.setGraphicsEffect(blur)
        outer_layout.addWidget(backdrop)

        surface = QFrame(dialog)
        surface.setObjectName("dialogSurface")
        shadow = QGraphicsDropShadowEffect(surface)
        shadow.setBlurRadius(26)
        shadow.setColor(QColor(18, 35, 62, 92))
        shadow.setOffset(0, 10)
        surface.setGraphicsEffect(shadow)
        outer_layout.addWidget(surface)
        outer_layout.setCurrentWidget(surface)

        layout = QVBoxLayout(surface)
        layout.setContentsMargins(22, 18, 22, 20)
        layout.setSpacing(18)

        header = QHBoxLayout()
        heading = QLabel(title)
        heading.setObjectName("dialogTitle")
        header.addWidget(heading)
        header.addStretch(1)
        close_button = QPushButton("×")
        close_button.setObjectName("dialogClose")
        close_button.setAccessibleName("Close dialog")
        close_button.clicked.connect(dialog.reject)
        header.addWidget(close_button)
        layout.addLayout(header)

        divider = QFrame()
        divider.setObjectName("dialogDivider")
        divider.setFixedHeight(1)
        layout.addWidget(divider)

        message = QLabel(text)
        message.setObjectName("dialogMessage")
        message.setWordWrap(True)
        layout.addWidget(message)

        button_row = QHBoxLayout()
        button_row.addStretch(1)
        button_map = (
            (QMessageBox.StandardButton.No, "No"),
            (QMessageBox.StandardButton.Yes, "Yes"),
            (QMessageBox.StandardButton.Ok, "OK"),
        )
        for standard_button, label in button_map:
            if not buttons & standard_button:
                continue
            button = QPushButton(label)
            button.setDefault(standard_button == default_button)
            button.clicked.connect(
                lambda _checked=False, result=standard_button: dialog.done(int(result))
            )
            button_row.addWidget(button)
        layout.addLayout(button_row)

        dialog.adjustSize()
        dialog_x = max(0, (self.width() - dialog.width()) // 2)
        dialog_y = max(0, (self.height() - dialog.height()) // 2)
        dialog.move(self.mapToGlobal(QPoint(dialog_x, dialog_y)))
        capture_rect = QRect(
            dialog_x + 20,
            dialog_y + 20,
            max(1, dialog.width() - 40),
            max(1, dialog.height() - 40),
        ).intersected(self.rect())
        if not capture_rect.isEmpty():
            backdrop.setPixmap(self.grab(capture_rect))
        return dialog.exec()

    def show_warning(self, title, text):
        return self._show_dialog(
            QMessageBox.Icon.Warning, title, text,
            QMessageBox.StandardButton.Ok, QMessageBox.StandardButton.Ok,
        )

    def show_information(self, title, text):
        return self._show_dialog(
            QMessageBox.Icon.Information, title, text,
            QMessageBox.StandardButton.Ok, QMessageBox.StandardButton.Ok,
        )

    def confirm_action(self, title, text):
        buttons = QMessageBox.StandardButton
        return self._show_dialog(
            QMessageBox.Icon.Question, title, text,
            buttons.Yes | buttons.No, buttons.No,
        ) == buttons.Yes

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
        self.url_bar.setFocus()
        self.url_bar.selectAll()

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
            browser = self.current_browser()
            if self._settings_sidebar_tab_id is None and browser is not None:
                self._settings_sidebar_tab_id = browser.tab_id
            self.sidebar.setFixedWidth(max(1, self.centralWidget().width() // 2))
        self.sidebar.setVisible(visible)
        self._escape_action.setEnabled(visible)
        if visible:
            self._resize_sidebar()
            browser = self.current_browser()
            if browser and internal_page_name(browser.url()) == "settings":
                self.click_catcher.hide()
            else:
                self.click_catcher.show()
                self.click_catcher.raise_()
            self.sidebar.raise_()
        else:
            self.click_catcher.hide()
            self._settings_sidebar_tab_id = None

    def _place_click_catcher(self):
        """Cover everything in the window body except the panel itself."""
        area = self.centralWidget().rect()
        area.setWidth(max(0, area.width() - self.sidebar.width()))
        self.click_catcher.setGeometry(area)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.sidebar.isVisible():
            QTimer.singleShot(0, self._resize_sidebar)  # after the layout has settled

    def _resize_sidebar(self):
        central = self.centralWidget()
        width = max(1, central.width() // 2)
        self.sidebar.setFixedWidth(width)
        self.sidebar.setGeometry(
            central.width() - width, 0, width, central.height(),
        )
        self._place_click_catcher()
        self.click_catcher.raise_()
        self.sidebar.raise_()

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
        if mode == "Performance":
            self.wake_sleeping_tabs()
        if not saved:
            self.show_warning(
                "Performance",
                "The mode is active for this session, but could not be saved.",
            )
            return
        self.show_message(f"Performance mode: {mode}")

    def set_privacy_option(self, key, enabled):
        if self.services.set_privacy_option(key, enabled):
            self.show_message("Privacy setting saved")
        else:
            self.show_warning("Settings", "Could not save this setting.")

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
            return
        if self.sidebar.isVisible() and current.tab_id != self._settings_sidebar_tab_id:
            self.set_sidebar_visible(False)

        url = self.services.tabs.wake(current.tab_id)  # wake a sleeping tab
        if url:
            current.setUrl(QUrl(url))
        self.update_url_bar(current, force=True)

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
            all_pids = [self._render_pid(self.tabs.widget(i)) for i in range(self.tabs.count())]
            report = self.services.tab_report(
                self._tab_info(browser, self.current_browser()),
                self._render_pid(browser),
                all_pids,
            )
            return build_tab_tooltip(browser.title(), browser.is_incognito, report)
        except Exception:  # e.g. the tab was closed while the tooltip was being prepared
            return ""

    def check_sleeping_tabs(self):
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
        navigation = self.services.navigation.resolve(self.url_bar.text())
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

    def on_url_changed(self, browser):
        if (
            self.sidebar.isVisible()
            and browser.tab_id == self._settings_sidebar_tab_id
            and internal_page_name(browser.url()) != "settings"
        ):
            self.set_sidebar_visible(False)
        if browser == self.current_browser():
            self.update_url_bar(browser)

    def update_tab_title(self, browser, title):
        index = self.tabs.indexOf(browser)
        if index == -1:
            return
        text = ("Incognito · " if browser.is_incognito else "") + (title or "New Tab")
        self.tabs.setTabText(index, text)

    def _set_url_bar_incognito(self, is_incognito):
        if self._url_bar_incognito == is_incognito:
            return
        self._url_bar_incognito = is_incognito
        self.url_bar.setProperty("incognito", "true" if is_incognito else "false")
        self.url_bar.style().unpolish(self.url_bar)
        self.url_bar.style().polish(self.url_bar)

    def update_url_bar(self, browser, force=False):
        url = browser.url()
        name = internal_page_name(url)
        self._set_url_bar_incognito(browser.is_incognito)

        placeholder = self.address_placeholder()
        if name in (None, "home"):
            text = "" if name == "home" or url.toString() in ("", "about:blank") else url.toString()
        else:
            text = f"outfera://{name}"
        if browser.is_incognito:
            placeholder = "Incognito · " + placeholder

        self.url_bar.setPlaceholderText(placeholder)
        if force or not self.url_bar.hasFocus():  # never overwrite what the user is typing
            self.url_bar.setText(text)
        self._show_security_state(self.services.security_state(url_to_str(url), name is not None))

    def _show_security_state(self, state):
        if state == "secure":
            tip = "Connection encrypted with HTTPS. This does not guarantee that the website itself is trustworthy."
            style = "color: #16803c; font-weight: 600;"
            self.security_label.setPixmap(self._https_lock_pixmap)
        elif state == "insecure":
            text, style = "Not secure", "color: #d70015; font-weight: 600;"
            tip = "This site does not use HTTPS. Others on the network could read or change what you send."
            self.security_label.setText(text)
        else:
            tip, style = "", ""
            self.security_label.clear()
        self.security_label.setToolTip(tip)
        self.security_label.setStyleSheet(style)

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