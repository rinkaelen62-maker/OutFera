import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from backend.navigation import NavigationService
from backend.services import PrivacyService
from backend.trackers import TrackerBlocker


class SettingsNavigationTests(unittest.TestCase):
    def test_settings_is_internal_and_forces_incognito_to_normal_profile(self):
        navigation = NavigationService(search=Mock())

        self.assertEqual(
            (navigation.resolve("outfera://settings").kind,
             navigation.resolve("outfera://settings").value),
            ("internal", "settings"),
        )
        plan = navigation.plan_internal("settings", from_incognito=True)
        self.assertEqual(plan.page, "settings")
        self.assertTrue(plan.force_normal)

    def test_about_page_is_available_as_an_internal_page(self):
        navigation = NavigationService(search=Mock())

        self.assertEqual(
            (navigation.resolve("outfera://about").kind,
             navigation.resolve("outfera://about").value),
            ("internal", "about"),
        )
        plan = navigation.plan_internal("about", from_incognito=False)
        self.assertEqual(plan.page, "about")
        self.assertFalse(plan.force_normal)


class CustomBlocklistTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.directory.name, "blocklist.txt")
        with open(self.path, "w", encoding="utf-8") as blocklist:
            blocklist.write("# keep this comment\n127.0.0.1 existing.example\n")

    def tearDown(self):
        self.directory.cleanup()

    def test_bundled_easyprivacy_domain_blocks_third_party_requests(self):
        blocker = TrackerBlocker(self.path)

        self.assertTrue(blocker.is_blocked("cdn.0stats.com", "news.example"))
        self.assertFalse(blocker.is_blocked("cdn.0stats.com", "www.0stats.com"))

    def test_custom_domain_is_blocked_persisted_and_removable(self):
        blocker = TrackerBlocker(self.path)

        ok, error = blocker.add_custom_domain(" Track.Example.Test ")
        self.assertTrue(ok, error)
        self.assertTrue(blocker.is_blocked("cdn.track.example.test", "news.example"))

        reloaded = TrackerBlocker(self.path)
        self.assertIn("track.example.test", reloaded.custom_domains())
        self.assertTrue(reloaded.is_blocked("track.example.test", "news.example"))

        ok, error = reloaded.remove_custom_domain("track.example.test")
        self.assertTrue(ok, error)
        self.assertFalse(reloaded.is_blocked("track.example.test", "news.example"))
        with open(self.path, encoding="utf-8") as blocklist:
            saved = blocklist.read()
        self.assertIn("# keep this comment", saved)
        self.assertIn("existing.example", saved)
        self.assertNotIn("track.example.test", saved)

    def test_invalid_and_duplicate_domains_are_rejected(self):
        blocker = TrackerBlocker(self.path)

        self.assertFalse(blocker.add_custom_domain("not a domain")[0])
        self.assertFalse(blocker.add_custom_domain("existing.example")[0])


class PrivacyCacheTests(unittest.TestCase):
    @staticmethod
    def _profile():
        profile = Mock()
        profile.cookieStore.return_value = Mock()
        return profile

    def test_cache_only_preserves_cookies_for_all_active_profiles(self):
        normal = self._profile()
        incognito = self._profile()
        privacy = PrivacyService(SimpleNamespace(active_profiles=(normal, incognito)))

        privacy.clear_cache()

        normal.clearHttpCache.assert_called_once_with()
        incognito.clearHttpCache.assert_called_once_with()
        normal.cookieStore.assert_not_called()
        incognito.cookieStore.assert_not_called()

    def test_full_clear_removes_cache_and_cookies_for_active_profiles(self):
        normal = self._profile()
        incognito = self._profile()
        privacy = PrivacyService(SimpleNamespace(active_profiles=(normal, incognito)))

        privacy.clear_cache_and_cookies()

        for profile in (normal, incognito):
            profile.clearHttpCache.assert_called_once_with()
            profile.cookieStore.return_value.deleteAllCookies.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
