import unittest

from tools.update_tracker_blocklist import (
    extract_outfera_additions,
    parse_easyprivacy,
    render_blocklist,
)


class TrackerBlocklistUpdateTests(unittest.TestCase):
    def test_parser_keeps_only_exact_third_party_domain_rules(self):
        source = "\n".join((
            "! Version: 202612170216",
            "! Commit: abc123",
            "||tracker.example^$third-party",
            "||assets.example^$script,third-party",
            "@@||allowed.example^$third-party",
            "||127.0.0.1^$third-party",
        ))

        version, commit, domains = parse_easyprivacy(source)

        self.assertEqual(version, "202612170216")
        self.assertEqual(commit, "abc123")
        self.assertEqual(domains, {"tracker.example"})

    def test_renderer_preserves_outfera_additions_for_future_refreshes(self):
        additions = {"legacy-tracker.example"}
        contents = render_blocklist(
            "version", "commit", {"legacy-tracker.example", "new-tracker.example"}, additions
        )

        self.assertEqual(extract_outfera_additions(contents), additions)
        self.assertIn("new-tracker.example", contents)


if __name__ == "__main__":
    unittest.main()
