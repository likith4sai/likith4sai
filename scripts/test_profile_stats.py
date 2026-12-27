import unittest
from xml.etree import ElementTree
from refresh_profile_stats import summarize, panels


def repo(name, language=None, fork=False, archived=False, private=False):
    return dict(full_name="likith4sai/" + name, language=language, fork=fork,
                archived=archived, private=private)


class StatsTests(unittest.TestCase):
    def test_public_only_and_language_scope(self):
        records = [repo("likith4sai"), repo("alpha", "Python"), repo("beta", "Python"),
                   repo("empty"), repo("fork", "Go", fork=True),
                   repo("old", "Ruby", archived=True), repo("secret", "Java", private=True)]
        total, originals, counts = summarize(records)
        self.assertEqual((total, originals), (6, 3))
        self.assertEqual(dict(counts), {"Python": 2})
        self.assertNotIn("secret", "".join(panels(records, "2026-12-27")))

    def test_empty_and_duplicate_rejected(self):
        for records in [[], [repo("alpha"), repo("alpha")]]:
            with self.assertRaises(ValueError):
                summarize(records)

    def test_svg_is_valid_and_escapes_labels(self):
        for card in panels([repo("a", "A&B"), repo("b")], "2026-12-27"):
            ElementTree.fromstring(card)

    def test_more_than_six_languages_grouped(self):
        _, result = panels([repo(str(i), "Lang" + str(i)) for i in range(8)], "2026-12-27")
        self.assertIn(">Other<", result)
        ElementTree.fromstring(result)


if __name__ == "__main__":
    unittest.main()
