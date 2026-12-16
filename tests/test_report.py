"""Unit tests of netaudit/report.py.

Feature owner: Arnold Janssen S. Martinez (branch feature/audit-report).
"""

import json
import unittest

from netaudit import report

PASSED = {"id": "R01", "title": "Host name obeys the naming standard",
          "yang_path": "/ios:native/ios:hostname", "check": "pattern",
          "expected": "CDM-[A-Z0-9-]+", "actual": "CDM-EDGE-01",
          "severity": "low", "status": "PASS"}
FAILED = {"id": "R04", "title": "Service password-encryption is on",
          "yang_path": "/ios:native/ios:service/ios:password-encryption",
          "check": "present", "expected": "configured", "actual": None,
          "severity": "high", "status": "FAIL"}


class ShortenTest(unittest.TestCase):
    def test_short_text_stays(self):
        self.assertEqual(report.shorten("abc", 10), "abc")

    def test_long_text_is_cut(self):
        self.assertEqual(report.shorten("abcdefghij", 6), "abc...")

    def test_empty_value_shows_dash(self):
        self.assertEqual(report.shorten(None, 5), "-")

    def test_new_lines_are_removed(self):
        self.assertEqual(report.shorten("line 1\nline 2", 20), "line 1 line 2")


class StatusTextTest(unittest.TestCase):
    def test_without_color(self):
        self.assertEqual(report.status_text("PASS", False), "PASS  ")

    def test_pass_is_green(self):
        self.assertTrue(report.status_text("PASS", True).startswith(report.GREEN))

    def test_fail_is_red(self):
        self.assertTrue(report.status_text("FAIL", True).startswith(report.RED))


class FormatReportTest(unittest.TestCase):
    def test_summary_with_failures(self):
        self.assertEqual(report.format_summary([PASSED, FAILED]),
                         "Result: 2 checks, 1 passed, 1 failed.")

    def test_summary_compliant(self):
        self.assertIn("all passed", report.format_summary([PASSED]))

    def test_table_has_one_row_per_result(self):
        text = report.format_report("router1", [PASSED, FAILED], color=False)
        lines = text.splitlines()
        self.assertEqual(lines[0], "Configuration audit of router1")
        self.assertEqual(len(lines), 8)
        self.assertIn("| R04 | FAIL   |", text)

    def test_all_table_lines_have_the_same_width(self):
        text = report.format_report("router1", [PASSED, FAILED], color=False)
        widths = {len(line) for line in text.splitlines()[1:-1]}
        self.assertEqual(len(widths), 1)

    def test_json_output(self):
        data = json.loads(report.format_json("router1", [PASSED, FAILED]))
        self.assertEqual(data["summary"], {"total": 2, "passed": 1, "failed": 1})
        self.assertEqual(data["results"][1]["id"], "R04")


if __name__ == "__main__":
    unittest.main()
