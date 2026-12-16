import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from main import OutFeraBrowser


class LastTabExitConfirmationTests(unittest.TestCase):
    def setUp(self):
        self.tab = SimpleNamespace(is_incognito=False)
        self.tabs = Mock()
        self.tabs.count.return_value = 1
        self.tabs.widget.return_value = self.tab
        self.window = SimpleNamespace(
            tabs=self.tabs,
            confirm_action=Mock(),
            close=Mock(),
            _dispose_tab=Mock(),
        )

    def test_declining_confirmation_keeps_the_last_tab_open(self):
        self.window.confirm_action.return_value = False

        OutFeraBrowser.close_current_tab(self.window, 0)

        self.window.confirm_action.assert_called_once_with(
            "Exit OutFera",
            "This is the last open tab. Closing it will exit OutFera. Continue?",
        )
        self.window.close.assert_not_called()
        self.tabs.removeTab.assert_not_called()
        self.window._dispose_tab.assert_not_called()

    def test_accepting_confirmation_closes_the_browser(self):
        self.window.confirm_action.return_value = True

        OutFeraBrowser.close_current_tab(self.window, 0)

        self.window.confirm_action.assert_called_once()
        self.window.close.assert_called_once_with()
        self.tabs.removeTab.assert_not_called()
        self.window._dispose_tab.assert_not_called()


if __name__ == "__main__":
    unittest.main()
