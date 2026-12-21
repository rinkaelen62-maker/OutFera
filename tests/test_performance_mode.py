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

    def test_dark_mode_preference_is_saved_and_restored(self):
        self.assertFalse(self.settings.get("dark_mode"))
        self.assertTrue(self.settings.set("dark_mode", True))

        self.assertTrue(SettingsManager().get("dark_mode"))

    def test_dark_mode_rejects_non_boolean_values(self):
        self.assertFalse(self.settings.set("dark_mode", "enabled"))
        self.assertFalse(self.settings.get("dark_mode"))

    def test_website_force_dark_mode_is_a_separate_persisted_preference(self):
        self.assertFalse(self.settings.get("force_dark_mode"))
        self.assertTrue(self.settings.set("force_dark_mode", True))

        reloaded = SettingsManager()
        self.assertTrue(reloaded.get("force_dark_mode"))
        self.assertFalse(reloaded.get("dark_mode"))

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


class AppearanceModeUiTests(unittest.TestCase):
    def test_selecting_dark_mode_persists_and_updates_native_ui(self):
        settings = mock.Mock()
        settings.set.return_value = True
        sidebar = mock.Mock()
        toolbar = mock.Mock()
        window = SimpleNamespace(
            services=SimpleNamespace(settings=settings),
            dark_mode=False,
            setProperty=mock.Mock(),
            setStyleSheet=mock.Mock(),
            sidebar=sidebar,
            toolbar=toolbar,
            content_area=SimpleNamespace(autofill_offer=None),
            tabs=SimpleNamespace(count=lambda: 0),
            show_message=mock.Mock(),
        )

        OutFeraBrowser.set_dark_mode(window, True)

        settings.set.assert_called_once_with("dark_mode", True)
        self.assertTrue(window.dark_mode)
        window.setProperty.assert_called_once_with("darkMode", True)
        sidebar.set_dark_mode.assert_called_once_with(True)
        toolbar.set_dark_mode.assert_called_once_with(True)
        window.show_message.assert_called_once_with("Dark mode enabled")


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
            sleep_timer=mock.Mock(),
            wake_sleeping_tabs=wake,
            show_message=show_message,
        )
        window.sleep_timer.isActive.return_value = True
        window._update_sleep_timer = lambda: OutFeraBrowser._update_sleep_timer(window)

        OutFeraBrowser.set_performance_mode(window, "Performance")

        window.sleep_timer.stop.assert_called_once_with()
        wake.assert_called_once_with()
        show_message.assert_called_once_with("Performance mode: Performance")

    def test_returning_to_a_sleeping_mode_restarts_the_sleep_timer(self):
        tabs = SimpleNamespace(mode="Performance")

        def set_mode(mode):
            tabs.mode = mode
            return True

        timer = mock.Mock()
        timer.isActive.return_value = False
        window = SimpleNamespace(
            services=SimpleNamespace(tabs=tabs, set_performance_mode=set_mode),
            sleep_timer=timer,
            wake_sleeping_tabs=mock.Mock(),
            show_message=mock.Mock(),
        )
        window._update_sleep_timer = lambda: OutFeraBrowser._update_sleep_timer(window)

        OutFeraBrowser.set_performance_mode(window, "Saver")

        timer.start.assert_called_once_with(15000)

    def test_performance_mode_skips_sleep_scans(self):
        window = SimpleNamespace(
            services=SimpleNamespace(tabs=SimpleNamespace(mode="Performance")),
        )

        OutFeraBrowser.check_sleeping_tabs(window)

    def test_tab_tooltip_reads_each_render_process_id_once(self):
        first = SimpleNamespace()
        active = SimpleNamespace(title=lambda: "Example", is_incognito=False)
        tabs = SimpleNamespace(
            count=lambda: 2,
            widget=lambda index: (first, active)[index],
        )
        report = object()
        info = object()
        tab_report = mock.Mock(return_value=report)
        render_pid = mock.Mock(side_effect=(101, 202))
        window = SimpleNamespace(
            tabs=tabs,
            services=SimpleNamespace(tab_report=tab_report),
            current_browser=lambda: active,
            _tab_info=mock.Mock(return_value=info),
            _render_pid=render_pid,
        )

        with mock.patch("main.build_tab_tooltip", return_value="tooltip") as build_tooltip:
            result = OutFeraBrowser.tab_tooltip(window, 1)

        self.assertEqual(result, "tooltip")
        self.assertEqual(render_pid.call_count, 2)
        tab_report.assert_called_once_with(info, 202, [101, 202])
        build_tooltip.assert_called_once_with("Example", False, report)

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
