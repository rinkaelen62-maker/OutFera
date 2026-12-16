import os
import tempfile
import unittest
from datetime import datetime

from backend.data_store import HomepageManager


class EnabledStore:
    def load(self):
        return {"carousel_enabled": True}


class HomepageCarouselClockTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        for hour in range(24):
            for variant in HomepageManager.VARIANTS:
                path = os.path.join(self.directory.name, f"{hour:02d}-{variant}.webp")
                with open(path, "wb"):
                    pass
        self.homepage = HomepageManager(self.directory.name)
        self.homepage._store = EnabledStore()

    def tearDown(self):
        self.directory.cleanup()

    def test_wallpaper_and_refresh_delay_follow_each_local_hour(self):
        local_now = datetime.now().astimezone()
        before_boundary = local_now.replace(hour=14, minute=59, second=30, microsecond=0)
        at_boundary = local_now.replace(hour=15, minute=0, second=0, microsecond=0)

        before = self.homepage.state(before_boundary)
        same_hour = self.homepage.state(before_boundary)
        after = self.homepage.state(at_boundary)

        self.assertRegex(os.path.basename(before["image"]), r"^14-[ab]\.webp$")
        self.assertEqual(before["image"], same_hour["image"])
        self.assertEqual(before["next_change_ms"], 30_000)
        self.assertRegex(os.path.basename(after["image"]), r"^15-[ab]\.webp$")
        self.assertEqual(after["next_change_ms"], 3_600_000)


if __name__ == "__main__":
    unittest.main()
