# -*- coding: utf-8 -*-
"""信源解析测试：python3 scraper/test_parse.py"""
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


LIST = ('<li><a href="/n/ministers-meeting">Building Ministers’ Meeting</a><time>2026-10-16</time></li>'
        '<li><a href="/n/finance">Finance Forum</a><time>2026-10-29</time></li>')
SRC = {"name": "S", "url": "https://example.com/n", "tier": "T1", "sourceType": "官方源",
       "item_re": r'<a href="(?P<link>[^"]+)">(?P<title>[^<]*)</a><time>(?P<date>[^<]*)</time>'}


class HtmlListTest(unittest.TestCase):
    def test_keep_re_filters_but_counts_all(self):
        items, parsed = scrape.parse_html_list(LIST.encode("utf-8"), {**SRC, "keep_re": "building ministers", "fetch_body": True})
        self.assertEqual([i["sourceUrl"] for i in items], ["https://example.com/n/ministers-meeting"])
        self.assertEqual(parsed, 2)
        self.assertTrue(items[0]["_fetchBody"])

    def test_layout_change_parses_nothing(self):
        self.assertEqual(scrape.parse_html_list(b"<div>redesigned</div>", SRC), ([], 0))

    def test_extract_body_skips_navigation_and_scripts(self):
        para = "Ministers committed to modernise the National Construction Code this year."
        page = f"<nav><p>{para} nav</p></nav><script>x</script><p>Short</p><p>{para}</p>"
        self.assertEqual(scrape.extract_body(page.encode("utf-8")), para)


class QueryOptionsTest(unittest.TestCase):
    def item(self, title):
        return {"titleOriginal": title, "summaryOriginal": "", "source": "Dept", "sourceTier": "T3",
                "sourceType": "市场观察", "date": "2026-11-19", "_trusted": False}

    def test_no_options_leaves_item_alone(self):
        it = self.item("A")
        scrape.apply_query_options(it, {})
        self.assertEqual(it, self.item("A"))

    def test_official_site_query(self):
        it = self.item("Untitled")
        scrape.apply_query_options(it, {"trusted": True, "source": "ATRC", "tier": "T1", "context": "ctx"})
        self.assertEqual((it["_trusted"], it["source"], it["sourceTier"], it["summaryOriginal"]), (True, "ATRC", "T1", "ctx"))
        self.assertIn("2026-11-19", it["titleOriginal"])

    def test_untitled_document_never_uses_ai_wording(self):
        it = {**self.item("Untitled"), "sourceUrl": "u"}
        scrape.apply_query_options(it, {"tier": "T1", "untitled": {"title": "标题未识别", "summary": "待确认"}})
        ai = {"relevant": True, "title": "澳洲发起调查", "summary": "AI 猜测", "substance": "high"}
        out = scrape.assemble([it], {0: ai}, {})[0]
        self.assertEqual((out["title"], out["summary"]), ("标题未识别", "待确认"))


if __name__ == "__main__":
    unittest.main()
