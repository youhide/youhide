"""Offline tests for the technology score card; no API requests."""

import unittest
import xml.etree.ElementTree as ET

import generate_detected as detected


class TechnologyScores(unittest.TestCase):
    def test_score_validation_and_order(self):
        payload = {
            "A": {"score": 100.0},
            "B": {"score": 25},
            "C": {"score": 25},
            "zero": {"score": 0},
            "negative": {"score": -2},
            "nan": {"score": float("nan")},
            "infinite": {"score": float("inf")},
            "bool": {"score": True},
            "text": {"score": "10"},
            "malformed": None,
            "": {"score": 90},
        }
        self.assertEqual(detected.scored_rows(payload), [("A", 100.0), ("B", 25), ("C", 25)])
        self.assertFalse(detected.has_scores([]))
        self.assertFalse(detected.has_scores({"empty": {"score": 0}}))
        self.assertTrue(detected.has_scores(payload))

    def test_proportional_bars_and_fetch_date(self):
        markup, _ = detected.build([("A", 100), ("B", 25)], fetched_on="2026-12-27")
        root = ET.fromstring(markup)
        ns = {"svg": "http://www.w3.org/2000/svg"}
        bars = [float(e.attrib["width"]) for e in root.findall(".//svg:rect", ns)
                if e.attrib.get("x") == str(detected.BAR_X)]
        self.assertEqual(bars, [620.0, 155.0])
        self.assertIn("retrieved 2026-12-27 UTC", markup)
        self.assertIn("not direct skill measurements", markup)
        self.assertIn("A score 100, B score 25", root.attrib["aria-label"])

    def test_empty_cannot_render(self):
        with self.assertRaises(ValueError):
            detected.build([])


if __name__ == "__main__":
    unittest.main()
