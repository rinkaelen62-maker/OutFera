import unittest
from unittest.mock import Mock, patch

from backend.web import DownloadController


class IncognitoDownloadTests(unittest.TestCase):
    def test_incognito_download_is_cancelled_without_writing_a_file(self):
        request = Mock()
        hooks = Mock()
        policy = Mock()
        controller = DownloadController(policy, lambda: hooks)

        with patch("backend.web._downloads_dir") as downloads_dir:
            controller.handle(request, is_incognito=True)

        request.cancel.assert_called_once_with()
        request.accept.assert_not_called()
        policy.review.assert_not_called()
        downloads_dir.assert_not_called()
        hooks.show_message.assert_called_once_with(
            "Downloads are disabled in Incognito mode."
        )


if __name__ == "__main__":
    unittest.main()
