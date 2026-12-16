import subprocess
import sys
import unittest
from pathlib import Path

from outfera_ui import DialogAction, DialogSpec


class DialogSpecTests(unittest.TestCase):
    def test_accepts_valid_actions_and_default(self):
        spec = DialogSpec(
            "Confirm",
            "Continue?",
            (DialogAction("cancel", "Cancel"), DialogAction("continue", "Continue")),
            "cancel",
        )

        self.assertEqual(spec.default_action_id, "cancel")

    def test_rejects_empty_title_duplicate_actions_and_missing_default(self):
        actions = (DialogAction("ok", "OK"),)
        invalid_specs = (
            (" ", "Message", actions, "ok"),
            ("Title", "Message", (), None),
            ("Title", "Message", (DialogAction("", "OK"),), None),
            ("Title", "Message", (DialogAction("ok", "OK"), DialogAction("ok", "Again")), "ok"),
            ("Title", "Message", actions, "missing"),
        )

        for args in invalid_specs:
            with self.subTest(args=args), self.assertRaises(ValueError):
                DialogSpec(*args)

    def test_contract_import_does_not_load_qt(self):
        repo_root = Path(__file__).resolve().parents[1]
        subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys, outfera_ui; "
                "assert not any(name.startswith('PySide6') for name in sys.modules)",
            ],
            cwd=repo_root,
            check=True,
        )


if __name__ == "__main__":
    unittest.main()
