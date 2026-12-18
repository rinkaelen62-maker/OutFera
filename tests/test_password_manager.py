import json
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from backend.bridge import Bridge
from backend.data_store import PasswordManager


class PasswordManagerAvailabilityTests(unittest.TestCase):
    def test_autofill_matches_only_the_exact_https_origin(self):
        with tempfile.TemporaryDirectory() as data_dir:
            with mock.patch.dict(os.environ, {"OUTFERA_DATA_DIR": data_dir}):
                manager = PasswordManager()
                manager._store.save([
                    {
                        "id": "github",
                        "site": "GitHub",
                        "url": "https://github.com/login",
                        "username": "user",
                    },
                    {
                        "id": "subdomain",
                        "site": "GitHub Enterprise",
                        "url": "https://enterprise.github.com",
                        "username": "other",
                    },
                ])

                self.assertEqual(
                    [entry["id"] for entry in manager.matching_entries(
                        "https://github.com/session?next=%2F"
                    )],
                    ["github"],
                )
                self.assertEqual(
                    manager.matching_entries("http://github.com/login"),
                    [],
                )
                self.assertEqual(
                    manager.matching_entries("https://enterprise.github.com"),
                    [manager.list_entries()[1]],
                )

    def test_autofill_password_lookup_rejects_an_unmatched_origin(self):
        with tempfile.TemporaryDirectory() as data_dir:
            with mock.patch.dict(os.environ, {"OUTFERA_DATA_DIR": data_dir}):
                manager = PasswordManager()
                manager._store.save([{
                    "id": "github",
                    "site": "GitHub",
                    "url": "https://github.com",
                    "username": "user",
                }])
                with mock.patch.object(manager, "get_password") as get_password:
                    password = manager.get_password_for_url(
                        "github", "https://evil.example"
                    )

        self.assertIsNone(password)
        get_password.assert_not_called()

    def test_password_status_exposes_the_missing_backend_reason(self):
        manager = SimpleNamespace(
            availability_error=lambda: "Install python-keyring."
        )
        bridge = SimpleNamespace(
            _trusted=lambda page: page == "passwords",
            _services=SimpleNamespace(passwords=manager),
        )

        status = json.loads(Bridge.password_status(bridge))

        self.assertEqual(
            status,
            {"available": False, "message": "Install python-keyring."},
        )

    def test_password_delete_bridge_reports_keyring_failure(self):
        manager = SimpleNamespace(
            delete=lambda entry_id: (False, "Could not delete password.")
        )
        bridge = SimpleNamespace(
            _trusted=lambda page: page == "passwords",
            _services=SimpleNamespace(passwords=manager),
        )

        result = json.loads(Bridge.delete_password(bridge, "entry-id"))

        self.assertEqual(
            result,
            {"ok": False, "error": "Could not delete password."},
        )

    def test_missing_keyring_package_has_arch_specific_guidance(self):
        with mock.patch("backend.data_store.keyring", None):
            self.assertFalse(PasswordManager.available())
            self.assertIn("python-keyring", PasswordManager.availability_error())
            self.assertIn("Arch Linux", PasswordManager.availability_error())

    def test_failure_backend_is_reported_as_unavailable(self):
        class FailureBackend:
            class Keyring:
                pass

        keyring = SimpleNamespace(
            get_keyring=lambda: FailureBackend.Keyring(),
        )
        failure_module = SimpleNamespace(Keyring=FailureBackend.Keyring)
        with (
            mock.patch("backend.data_store.keyring", keyring),
            mock.patch("backend.data_store._keyring_fail", failure_module),
        ):
            self.assertFalse(PasswordManager.available())
            self.assertIn("keyring service", PasswordManager.availability_error())

    def test_unavailable_keyring_never_writes_password_to_disk(self):
        with tempfile.TemporaryDirectory() as data_dir:
            with mock.patch.dict(os.environ, {"OUTFERA_DATA_DIR": data_dir}):
                manager = PasswordManager()
                with mock.patch("backend.data_store.keyring", None):
                    ok, message = manager.add(
                        "Example", "https://example.com", "user", "do-not-store-this"
                    )

                with open(manager._store.path, encoding="utf-8") as store:
                    saved_entries = json.load(store)

        self.assertFalse(ok)
        self.assertIn("python-keyring", message)
        self.assertEqual(saved_entries, [])

    def test_failed_keyring_delete_preserves_password_metadata(self):
        with tempfile.TemporaryDirectory() as data_dir:
            with mock.patch.dict(os.environ, {"OUTFERA_DATA_DIR": data_dir}):
                manager = PasswordManager()
                manager._store.save([{
                    "id": "entry-id",
                    "site": "Example",
                    "url": "https://example.com",
                    "username": "user",
                }])
                keyring = SimpleNamespace(
                    get_keyring=lambda: object(),
                    delete_password=mock.Mock(side_effect=RuntimeError("locked")),
                )
                with (
                    mock.patch("backend.data_store.keyring", keyring),
                    mock.patch("backend.data_store._keyring_fail", None),
                ):
                    ok, message = manager.delete("entry-id")

                saved_entries = manager.list_entries()

        self.assertFalse(ok)
        self.assertIn("could not delete", message)
        self.assertEqual(len(saved_entries), 1)
        self.assertEqual(saved_entries[0]["id"], "entry-id")

    def test_successful_keyring_delete_removes_password_metadata(self):
        with tempfile.TemporaryDirectory() as data_dir:
            with mock.patch.dict(os.environ, {"OUTFERA_DATA_DIR": data_dir}):
                manager = PasswordManager()
                manager._store.save([{
                    "id": "entry-id",
                    "site": "Example",
                    "url": "https://example.com",
                    "username": "user",
                }])
                keyring = SimpleNamespace(
                    get_keyring=lambda: object(),
                    delete_password=mock.Mock(),
                )
                with (
                    mock.patch("backend.data_store.keyring", keyring),
                    mock.patch("backend.data_store._keyring_fail", None),
                ):
                    ok, message = manager.delete("entry-id")

                saved_entries = manager.list_entries()

        self.assertTrue(ok, message)
        self.assertEqual(saved_entries, [])


if __name__ == "__main__":
    unittest.main()
