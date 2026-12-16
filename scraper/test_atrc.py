# -*- coding: utf-8 -*-
"""ATRC 案件雷达解析测试（不联网，纯解析）"""
import unittest

import atrc

LIST_HTML = """
<table>
<tr><th>Commodity</th><th>Case number</th><th>Case type</th><th>Country</th>
<th>Next milestone</th><th>Last updated</th><th>Status</th></tr>
<tr><td>Certain glass wool</td>
    <td><a href="/australian-trade-remedies-commission/current-cases-and-electronic-public-record-epr/723">723</a></td>
    <td>Investigation</td><td>China, Malaysia</td><td>Final Report</td>
    <td>11/12/2026</td><td>Updated</td></tr>
<tr><td>Aluminium extrusions</td>
    <td><a href="/australian-trade-remedies-commission/current-cases-and-electronic-public-record-epr/732">732</a></td>
    <td>Accelerated Review</td><td>China</td><td>Final Report</td>
    <td>14/12/2026</td><td>New</td></tr>
</table>
"""

CASE_HTML = """
<p>The goods the subject of the application (the goods) are:</p>
<p>Glass wool insulation products, being pre-formed segments, cut pieces, or rolls
(commonly referred to as 'batts') of fibrous insulation material manufactured from
glass fibres, with a declared density of between 6 and 48 kilograms per cubic metre.</p>
<table><tr><th>Case information</th></tr>
<tr><td>Applicant</td><td>CSR Building Products Ltd</td><td>Tariff Classification</td><td>7019.80.00</td></tr>
</table>
<table><tr><th>Key Dates</th></tr>
<tr><td>Initiation Date</td><td>23 October 2026</td><td>Initial submissions due</td><td>30 November 2026</td></tr>
<tr><td>PAD* earliest date</td><td>22 December 2026</td><td>SEF* no later than</td><td>10 February 2027</td></tr>
</table>
<table>
<tr><th>EPR number</th><th>Document type</th><th>Title</th><th>Date</th></tr>
<tr><td>18</td><td>Submission</td>
    <td><a href="/sites/default/files/atrc/public-record/2026-12/723-18-submission-exporter.pdf">Exporter submission</a></td>
    <td>11/12/2026</td></tr>
<tr><td>3</td><td>Notice - TRN</td>
    <td><a href="/sites/default/files/atrc/public-record/2026-10/723-3-notice.pdf">TRN 2026/152</a></td>
    <td>23/10/2026</td></tr>
</table>
<p>Showing results from 1 to 2 of 2.</p>
"""


class ParseCaseListTest(unittest.TestCase):
    def test_rows_and_fields(self):
        cases = atrc.parse_case_list(LIST_HTML)
        self.assertEqual(len(cases), 2)
        c = cases[0]
        self.assertEqual(c["caseNo"], "723")
        self.assertEqual(c["commodity"], "Certain glass wool")
        self.assertEqual(c["country"], "China, Malaysia")
        self.assertEqual(c["lastUpdated"], "11/12/2026")
        self.assertTrue(c["url"].endswith("electronic-public-record-epr/723"))
        self.assertTrue(c["url"].startswith("https://www.industry.gov.au/"))

    def test_header_row_skipped(self):
        self.assertEqual(len(atrc.parse_case_list(LIST_HTML)), 2)


class ParseEprTest(unittest.TestCase):
    def test_docs(self):
        docs, (shown, total) = atrc.parse_epr(CASE_HTML)
        self.assertEqual(len(docs), 2)
        self.assertEqual(docs[0]["eprNo"], "18")
        self.assertEqual(docs[0]["docType"], "Submission")
        self.assertTrue(docs[0]["url"].startswith("https://www.industry.gov.au/sites/default"))
        self.assertEqual(docs[1]["docType"], "Notice - TRN")
        self.assertEqual(total, 2)

    def test_case_context(self):
        ctx = atrc.parse_case_context(CASE_HTML)
        self.assertIn("CSR Building Products", ctx.get("applicant", ""))
        self.assertIn("Glass wool insulation products", ctx.get("goods", ""))
        self.assertEqual(ctx.get("initiation"), "23 October 2026")
        self.assertEqual(ctx.get("pad"), "22 December 2026")


class RelevanceTest(unittest.TestCase):
    def test_insulation_case_relevant(self):
        self.assertTrue(atrc._relevant({"commodity": "Certain glass wool", "caseType": "Investigation"}))
        self.assertTrue(atrc._relevant({"commodity": "Insulation batts", "caseType": ""}))

    def test_unrelated_case_not_relevant(self):
        self.assertFalse(atrc._relevant({"commodity": "Aluminium extrusions", "caseType": "Review"}))


class DateTest(unittest.TestCase):
    def test_dd_mm_yyyy(self):
        dt = atrc._parse_au_date("11/12/2026")
        self.assertEqual((dt.year, dt.month, dt.day), (2026, 12, 11))

    def test_long_date(self):
        dt = atrc._parse_au_date("23 October 2026")
        self.assertEqual((dt.year, dt.month, dt.day), (2026, 10, 23))

    def test_bad_date_none(self):
        self.assertIsNone(atrc._parse_au_date("待定"))


if __name__ == "__main__":
    unittest.main()
