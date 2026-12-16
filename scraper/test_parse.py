# -*- coding: utf-8 -*-
"""RSS 解析容错测试：python3 scraper/test_parse.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scrape

FEED = ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><item>'
        '<title>{title}</title><link>https://example.com/a?x=1&amp;y=2</link>'
        '<pubDate>Tue, 15 Dec 2026 00:49:54 +0000</pubDate></item></channel></rss>')


class ParseRssTest(unittest.TestCase):
    def parse(self, xml):
        return scrape.parse_rss(xml.encode("utf-8"), "S", "T2", "行业媒体")

    def test_blank_lines_before_declaration(self):
        items = self.parse("\n\n" + FEED.format(title="NCC reforms"))
        self.assertEqual([i["titleOriginal"] for i in items], ["NCC reforms"])

    def test_html_entities(self):
        items = self.parse(FEED.format(title="Year 3&nbsp;R&amp;D &ndash; &lt;7-star&gt;"))
        self.assertEqual(items[0]["titleOriginal"], "Year 3 R&D – <7-star>")
        self.assertEqual(items[0]["sourceUrl"], "https://example.com/a?x=1&y=2")

    def test_non_rss_still_rejected(self):
        self.assertEqual(self.parse("<html><body><p>Access denied</body></html>"), [])


if __name__ == "__main__":
    unittest.main()
