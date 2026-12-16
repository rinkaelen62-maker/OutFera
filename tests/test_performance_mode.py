import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from PySide6.QtCore import QUrl

from backend.data_store import SettingsManager
from backend.services import Services
from backend.tabs import TabInfo, TabLifecycle
from main import OutFeraBrowser


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class TabLifecycleTests(unittest.TestCase):
    def test_saver_sleeps_inactive_tab_after_five_minutes(self):
        clock = FakeClock()
        tabs = TabLifecycle(clock)
        tab_id = tabs.register()
        tabs.set_mode("Saver")
        info = TabInfo(tab_id, is_active=False, is_protected=False)

        clock.advance(300)
        self.assertEqual(tabs.tabs_to_sleep([info]), [])
        clock.advance(1)
        self.assertEqual(tabs.tabs_to_sleep([info]), [tab_id])

    def test_performance_mode_never_sleeps_tabs(self):
        clock = FakeClock()
        tabs = TabLifecycle(clock)
        tab_id = tabs.register()
        tabs.set_mode("Performance")
        clock.advance(3600)

        self.assertEqual(
            tabs.tabs_to_sleep([TabInfo(tab_id, is_active=False, is_protected=False)]),
            [],
        )

    def test_waking_a_tab_restarts_its_idle_timeout(self):
        clock = FakeClock()
        tabs = TabLifecycle(clock)
        tab_id = tabs.register()
        tabs.set_mode("Saver")
        clock.advance(301)
        tabs.mark_asleep(tab_id, "https://example.com")
        clock.advance(900)

        self.assertEqual(tabs.wake(tab_id), "https://example.com")
        status = tabs.status(TabInfo(tab_id, is_active=False, is_protected=False))
        self.assertEqual(status.seconds_until_sleep, 300)


class PerformanceModePersistenceTests(unittest.TestCase):
    def setUp(self):
        self.data_dir = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {"OUTFERA_DATA_DIR": self.data_dir.name})
        self.env.start()
        self.settings = SettingsManager()
        self.tabs = TabLifecycle(FakeClock())
        self.services = SimpleNamespace(settings=self.settings, tabs=self.tabs)

    def tearDown(self):
        self.env.stop()
        self.data_dir.cleanup()

    def test_mode_is_applied_and_restored_after_reloading_settings(self):
        self.assertTrue(Services.set_performance_mode(self.services, "Saver"))
        self.assertEqual(self.tabs.mode, "Saver")
        self.assertEqual(SettingsManager().get("performance_mode"), "Saver")

    def test_invalid_mode_is_rejected_without_changing_current_mode(self):
        self.assertFalse(Services.set_performance_mode(self.services, "Unknown"))
        self.assertEqual(self.tabs.mode, "Balanced")
        self.assertEqual(self.settings.get("performance_mode"), "Balanced")

    def test_failed_save_does_not_change_persisted_settings(self):
        with mock.patch.object(self.settings._store, "save", return_value=False):
            self.assertFalse(self.settings.set("performance_mode", "Performance"))

        self.assertEqual(self.settings.get("performance_mode"), "Balanced")

    def test_failed_save_keeps_runtime_mode_but_reports_failure(self):
        with mock.patch.object(self.settings, "set", return_value=False):
            self.assertFalse(Services.set_performance_mode(self.services, "Performance"))

        self.assertEqual(self.tabs.mode, "Performance")
        self.assertEqual(self.settings.get("performance_mode"), "Balanced")


class PerformanceModeUiTests(unittest.TestCase):
    def test_selecting_performance_mode_wakes_sleeping_tabs(self):
        tabs = SimpleNamespace(mode="Saver")

        def set_mode(mode):
            tabs.mode = mode
            return True

        wake = mock.Mock()
        show_message = mock.Mock()
        window = SimpleNamespace(
            services=SimpleNamespace(tabs=tabs, set_performance_mode=set_mode),
            wake_sleeping_tabs=wake,
            show_message=show_message,
        )

        OutFeraBrowser.set_performance_mode(window, "Performance")

        wake.assert_called_once_with()
        show_message.assert_called_once_with("Performance mode: Performance")

    def test_waking_sleeping_tabs_restores_each_saved_url(self):
        class Browser:
            def __init__(self):
                self.url = None

            def setUrl(self, url):
                self.url = url.toString()

        class Tabs:
            def __init__(self, browsers):
                self.browsers = browsers

            def count(self):
                return len(self.browsers)

            def widget(self, index):
                return self.browsers[index]

        class Lifecycle:
            def __init__(self):
                self.sleeping = {1: "https://one.example", 2: "https://two.example"}

            def wake(self, tab_id):
                return self.sleeping.pop(tab_id, None)

        browsers = [Browser(), Browser(), Browser()]
        browsers[0].tab_id = 1
        browsers[1].tab_id = 2
        browsers[2].tab_id = 3
        window = SimpleNamespace(
            tabs=Tabs(browsers),
            services=SimpleNamespace(tabs=Lifecycle()),
        )

        OutFeraBrowser.wake_sleeping_tabs(window)

        self.assertEqual(browsers[0].url, "https://one.example")
        self.assertEqual(browsers[1].url, "https://two.example")
        self.assertIsNone(browsers[2].url)


if __name__ == "__main__":
    unittest.main()
