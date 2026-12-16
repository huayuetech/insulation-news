# -*- coding: utf-8 -*-
"""日报出刊规则测试：python3 scraper/test_daily.py"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scrape

OK = {"sources": 3, "failed": [], "aiBatches": 1, "aiFailed": 0}


def item(id_, title, country="GB", score=80, category="企业展会", featured=True):
    return {"id": id_, "title": title, "titleOriginal": title, "summary": "", "category": category,
            "country": country, "source": "S", "sourceUrl": "u/" + id_, "sourceTier": "T2",
            "date": "2026-12-10", "impact": "high", "impactNote": "", "score": score, "featured": featured}


A = item("a", "Knauf starts building new plant in Wales")
B = item("b", "Iran glass wool prices jump thirty percent", "IR")


class DailyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def run_at(self, when, items, health=OK):
        now = datetime.fromisoformat(when + "+08:00")
        return scrape.generate_daily(items, health, now, self.dir)

    def ids(self, rep):
        return [r["id"] for s in rep["sections"] for r in s["items"]]

    def test_item_reported_once(self):
        self.assertEqual(self.ids(self.run_at("2026-12-10T09:00:00", [A])), ["a"])
        self.assertEqual(self.ids(self.run_at("2026-12-11T09:00:00", [A, B])), ["b"])
        self.assertEqual(self.run_at("2026-12-12T09:00:00", [A, B])["status"], "empty")

    def test_same_day_rerun_keeps_issue(self):
        self.run_at("2026-12-10T09:00:00", [A])
        self.assertIsNone(self.run_at("2026-12-10T19:00:00", [A, B]))
        self.assertEqual(self.ids(self.run_at("2026-12-11T09:00:00", [A, B])), ["b"])

    def test_delayed_run_past_midnight_waits(self):
        self.assertIsNone(self.run_at("2026-12-11T00:05:00", [A]))
        self.assertEqual(self.ids(self.run_at("2026-12-11T12:47:00", [A, B])), ["a", "b"])

    def test_skipped_day_is_caught_up(self):
        self.run_at("2026-12-10T09:00:00", [A])
        self.assertEqual(self.ids(self.run_at("2026-12-13T09:00:00", [A, B])), ["b"])

    def test_total_failure_marked_then_recovered(self):
        for bad in ({**OK, "failed": ["x", "y", "z"]}, {**OK, "aiFailed": 1}):
            rep = self.run_at("2026-12-10T09:00:00", [A], bad)
            self.assertEqual((rep["status"], rep["sections"]), ("failed", []))
        self.assertEqual(self.ids(self.run_at("2026-12-10T19:00:00", [A])), ["a"])

    def test_partial_failure_is_disclosed(self):
        rep = self.run_at("2026-12-10T09:00:00", [A], {**OK, "failed": ["x"]})
        self.assertEqual((rep["status"], rep["failedSources"]), ("ok", ["x"]))

    def test_same_event_merged_and_not_repeated(self):
        dup = item("a2", "Knauf starts building new plant in north Wales", score=70)
        rep = self.run_at("2026-12-10T09:00:00", [A, dup])
        self.assertEqual(self.ids(rep), ["a"])
        self.assertEqual(rep["sections"][0]["items"][0]["related"][0]["id"], "a2")
        self.assertEqual(self.run_at("2026-12-11T09:00:00", [A, dup])["status"], "empty")

    def test_later_similar_report_kept_as_follow_up(self):
        self.run_at("2026-12-10T09:00:00", [A])
        later = item("a3", "Knauf stops building new plant in Wales")
        row = self.run_at("2026-12-11T09:00:00", [A, later])["sections"][0]["items"][0]
        self.assertEqual((row["id"], row["followUpOf"]["issue"]), ("a3", "2026-12-10"))

    def test_overflow_rolls_to_next_issue(self):
        words = "alpha bravo carbon delta echo foxtrot gamma".split()
        many = [item(str(n), f"{w} {w}1 {w}2", score=90 - n) for n, w in enumerate(words)]
        self.assertEqual(len(self.ids(self.run_at("2026-12-10T09:00:00", many))), 5)
        self.assertEqual(self.ids(self.run_at("2026-12-11T09:00:00", many)), ["5", "6"])

    def test_legacy_reports_count_as_published(self):
        with open(os.path.join(self.dir, "2026-12-09.json"), "w") as f:
            json.dump({"date": "2026-12-09", "sections": [{"title": "t", "items": [{"id": "a"}]}]}, f)
        self.assertEqual(self.ids(self.run_at("2026-12-10T09:00:00", [A, B])), ["b"])


if __name__ == "__main__":
    unittest.main()
