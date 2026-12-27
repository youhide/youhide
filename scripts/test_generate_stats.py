"""Offline checks for the meaning and completeness of GitHub profile metrics."""

import contextlib
from collections import Counter
from datetime import date, datetime, timezone
import io
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import generate_stats as stats


class GitHubStats(unittest.TestCase):
    def test_card_labels_qualify_the_scope_and_anniversary(self):
        fixture = {
            "today": date(2026, 1, 1),
            "created": datetime(2013, 2, 1, tzinfo=timezone.utc),
            "days": {"2026-01-01": 3},
            "repos": 37,
            "stars": 62,
            "langs": Counter({"Rust": 2.0, "Go": 1.0}),
            "colors": {},
        }
        markup = stats.render(fixture)
        root = ET.fromstring(markup)
        self.assertIn("37 owned public non-fork repos, 62 stars on those repos", root.attrib["aria-label"])
        self.assertIn("own non-fork repos", markup)
        self.assertIn("each public non-fork repo with language data has equal weight", markup)
        self.assertIn("12 years on GitHub", markup)

    def test_incomplete_repository_page_fails_closed(self):
        response = {"user": {"createdAt": "2013-02-01T00:00:00Z",
                             "repositories": {"totalCount": 101, "nodes": [{}] * 100}}}
        with patch.object(stats, "graphql", return_value=response) as query:
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                stats.fetch("fixture-token")
            self.assertEqual(query.call_count, 1)


if __name__ == "__main__":
    unittest.main()
