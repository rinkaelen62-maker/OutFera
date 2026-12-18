import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QHelpEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QToolButton,
    QWidget,
)

from outfera_ui import BrowserMenuActions, BrowserShortcutActions
from outfera_ui.qt.autofill import AutofillOffer
from outfera_ui.qt.content_area import BrowserContentArea
from outfera_ui.qt.controls import ToggleSwitch
from outfera_ui.qt.menu import build_browser_menu
from outfera_ui.qt.shortcuts import install_browser_shortcuts
from outfera_ui.qt.tabs import BrowserTabs, TabBar
from outfera_ui.qt.toolbar import BrowserToolbar


class OutFeraUiComponentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_toolbar_emits_browser_actions_and_submitted_address(self):
        parent = QWidget()
        menu = QMenu(parent)
        toolbar = BrowserToolbar(parent, "Search...", menu)
        requested = []
        toolbar.back_requested.connect(lambda: requested.append("back"))
        toolbar.forward_requested.connect(lambda: requested.append("forward"))
        toolbar.reload_requested.connect(lambda: requested.append("reload"))
        toolbar.home_requested.connect(lambda: requested.append("home"))
        toolbar.new_tab_requested.connect(lambda: requested.append("new_tab"))
        toolbar.address_submitted.connect(lambda: requested.append("address"))

        buttons = {button.toolTip(): button for button in toolbar.findChildren(QToolButton)}
        for tooltip in ("Back", "Forward", "Reload", "Home", "New Tab"):
            buttons[tooltip].click()

        address = toolbar.findChild(QLineEdit, "urlBar")
        address.setText("https://example.com")
        address.returnPressed.emit()

        self.assertEqual(
            requested,
            ["back", "forward", "reload", "home", "new_tab", "address"],
        )
        self.assertEqual(toolbar.address_text, "https://example.com")

    def test_toggle_switch_exposes_checkbox_state_changes(self):
        switch = ToggleSwitch("Feature")
        changes = []
        switch.toggled.connect(changes.append)

        switch.setChecked(True)
        switch.setChecked(False)

        self.assertEqual(changes, [True, False])
        self.assertGreaterEqual(switch.minimumHeight(), 34)

    def test_toolbar_updates_address_security_and_incognito_state(self):
        parent = QWidget()
        toolbar = BrowserToolbar(parent, "Search...", QMenu(parent))
        parent.resize(800, 100)
        parent.show()
        toolbar.show()
        self.app.processEvents()

        address = toolbar.findChild(QLineEdit, "urlBar")
        address.setText("https://typed.example")
        address.setFocus()
        self.app.processEvents()
        self.assertTrue(address.hasFocus())

        toolbar.update_address("outfera://home", "Incognito · Search...")
        self.assertEqual(address.text(), "https://typed.example")
        toolbar.update_address("outfera://home", "Incognito · Search...", force=True)
        toolbar.set_incognito(True)
        toolbar.show_security_state("insecure")

        security_label = toolbar.findChild(QLabel, "securityLabel")
        self.assertEqual(address.text(), "outfera://home")
        self.assertEqual(address.placeholderText(), "Incognito · Search...")
        self.assertEqual(address.property("incognito"), "true")
        self.assertEqual(security_label.text(), "Not secure")
        parent.close()

    def test_tabs_use_the_caller_supplied_tooltip_provider(self):
        requested = []
        tabs = BrowserTabs(lambda index: requested.append(index) or "tab details")
        tabs.addTab(QWidget(), "Example")
        self.assertTrue(tabs.documentMode())
        self.assertTrue(tabs.tabsClosable())
        self.assertTrue(tabs.isMovable())
        self.assertEqual(tabs.elideMode(), Qt.TextElideMode.ElideRight)
        tabs.resize(400, 200)
        tabs.show()
        self.app.processEvents()

        tab_bar = tabs.tabBar()
        self.assertIsInstance(tab_bar, TabBar)
        tab_rect = tab_bar.tabRect(0)
        event = QHelpEvent(
            QEvent.Type.ToolTip,
            tab_rect.center(),
            tab_bar.mapToGlobal(tab_rect.center()),
        )

        self.assertTrue(tab_bar.event(event))
        self.assertEqual(requested, [0])
        tabs.close()

    def test_content_area_positions_sidebar_and_routes_outside_clicks(self):
        area = BrowserContentArea(QWidget(), QWidget())
        area.resize(800, 600)
        area.show()
        self.app.processEvents()
        requested = []
        area.outside_click.connect(lambda: requested.append(True))

        area.set_sidebar_visible(True)
        self.app.processEvents()

        self.assertTrue(area.sidebar.isVisible())
        self.assertTrue(area.click_catcher.isVisible())
        self.assertEqual(area.sidebar.geometry().x(), 400)
        self.assertEqual(area.sidebar.width(), 400)
        self.assertEqual(area.click_catcher.width(), 400)

        QTest.mouseClick(area.click_catcher, Qt.MouseButton.LeftButton)
        self.assertEqual(requested, [True])

        area.set_sidebar_visible(True, close_on_outside_click=False)
        self.assertFalse(area.click_catcher.isVisible())
        area.close()

    def test_autofill_offer_emits_the_selected_saved_login(self):
        offer = AutofillOffer(
            "github.com",
            [
                {"id": "first", "site": "GitHub", "username": "first@example.com"},
                {"id": "second", "site": "GitHub", "username": "second@example.com"},
            ],
        )
        selected = []
        dismissed = []
        offer.fill_requested.connect(selected.append)
        offer.dismissed.connect(lambda: dismissed.append(True))
        offer.account_combo.setCurrentIndex(1)

        buttons = offer.findChildren(QPushButton)
        next(button for button in buttons if button.text() == "Autofill").click()

        self.assertEqual(selected, ["second"])
        self.assertEqual(dismissed, [True])
        offer.close()

    def test_autofill_offer_is_positioned_over_the_browser_content(self):
        area = BrowserContentArea(QWidget(), QWidget())
        area.resize(800, 600)
        area.show()
        offer = AutofillOffer(
            "github.com",
            [{"id": "github", "site": "GitHub", "username": "user"}],
        )

        area.show_autofill_offer(offer)
        self.app.processEvents()

        self.assertTrue(offer.isVisible())
        self.assertEqual(offer.y(), 18)
        self.assertEqual(offer.x(), area.width() - offer.width() - 18)
        area.hide_autofill_offer()
        area.close()

    def test_browser_menu_actions_and_performance_mode_selection(self):
        parent = QWidget()
        calls = []
        actions = BrowserMenuActions(
            new_tab=lambda: calls.append("new_tab"),
            new_incognito_tab=lambda: calls.append("new_incognito_tab"),
            history=lambda: calls.append("history"),
            passwords=lambda: calls.append("passwords"),
            settings=lambda: calls.append("settings"),
            set_performance_mode=lambda mode: calls.append(mode),
        )
        menu = build_browser_menu(
            parent,
            actions,
            (("Balanced", "Balanced"), ("Performance", "Performance")),
            "Balanced",
        )

        self.assertEqual(
            [action.text() for action in menu.actions()],
            ["New Tab", "New Incognito Tab", "", "History", "Passwords", "", "Performance", "Settings"],
        )
        menu.actions()[0].trigger()
        performance_actions = menu.actions()[6].menu().actions()
        self.assertTrue(performance_actions[0].isChecked())
        performance_actions[1].trigger()

        self.assertEqual(calls, ["new_tab", "Performance"])
        self.assertTrue(performance_actions[1].isChecked())
        self.assertFalse(performance_actions[0].isChecked())

    def test_shortcut_component_installs_browser_bindings_and_escape_gate(self):
        from PySide6.QtWidgets import QMainWindow

        parent = QMainWindow()
        calls = []
        actions = BrowserShortcutActions(
            back=lambda: calls.append("back"),
            forward=lambda: calls.append("forward"),
            home=lambda: calls.append("home"),
            reload=lambda: calls.append("reload"),
            focus_address=lambda: calls.append("focus"),
            close_tab=lambda: calls.append("close_tab"),
            new_tab=lambda: calls.append("new_tab"),
            new_incognito_tab=lambda: calls.append("new_incognito_tab"),
            close_sidebar=lambda: calls.append("close_sidebar"),
        )

        escape_action = install_browser_shortcuts(parent, actions)
        shortcut_to_action = {
            sequence.toString(): action
            for action in parent.actions()
            for sequence in action.shortcuts()
        }

        self.assertEqual(
            set(shortcut_to_action),
            {
                "Alt+Left",
                "Alt+Right",
                "Alt+Home",
                "Ctrl+R",
                "F5",
                "Ctrl+L",
                "Ctrl+W",
                "Ctrl+T",
                "Ctrl+Shift+N",
                "Esc",
            },
        )
        self.assertFalse(escape_action.isEnabled())
        escape_action.trigger()
        escape_action.setEnabled(True)
        escape_action.trigger()
        shortcut_to_action["Ctrl+T"].trigger()
        self.assertEqual(calls, ["close_sidebar", "new_tab"])


if __name__ == "__main__":
    unittest.main()
