"""Unit tests of netaudit/webex.py. No test sends a request to Webex.

Feature owner: Kristian Yuji M. Bagdoc (branch feature/webex-alert).
"""

import unittest
from unittest import mock

import requests

from netaudit import webex


def result(rule_id, status, actual="x"):
    return {"id": rule_id, "title": f"Rule {rule_id}", "yang_path": "/ios:native/ios:hostname",
            "check": "equals", "expected": "CDM-R1", "actual": actual,
            "severity": "high", "status": status}


def response(status_code, body=None, headers=None):
    fake = mock.MagicMock()
    fake.status_code = status_code
    fake.json.return_value = body or {}
    fake.headers = headers or {}
    return fake


class BuildAlertTest(unittest.TestCase):
    def test_alert_lists_only_failed_rules(self):
        text = webex.build_alert("router1", [result("R01", "FAIL"), result("R02", "PASS")])
        self.assertIn("**R01 Rule R01**", text)
        self.assertNotIn("R02", text)
        self.assertIn("Discrepancies: **1** of 2 checks", text)

    def test_alert_shows_not_configured(self):
        text = webex.build_alert("router1", [result("R04", "FAIL", actual=None)])
        self.assertIn("Actual: `not configured`", text)

    def test_compliant_message(self):
        text = webex.build_alert("router1", [result("R01", "PASS")])
        self.assertIn("passed all 1 checks", text)

    def test_long_alert_is_shortened(self):
        results = [result(f"R{number}", "FAIL", actual="y" * 200) for number in range(100)]
        text = webex.build_alert("router1", results)
        self.assertLessEqual(len(text), webex.MAX_MESSAGE_CHARS)
        self.assertTrue(text.endswith("(The message is too long. Refer to Jenkins.)"))

    def test_build_message(self):
        text = webex.build_build_message("SUCCESS", "cincoaudit #7", "http://jenkins/7")
        self.assertTrue(text.startswith("✅"))
        self.assertIn("cincoaudit #7", text)

    def test_build_message_unknown_status(self):
        self.assertTrue(webex.build_build_message("NOT_BUILT", "b", "u").startswith("ℹ️"))


@mock.patch("netaudit.webex.requests.post")
class SendMessageTest(unittest.TestCase):
    def test_success_returns_message_id(self, post):
        post.return_value = response(200, {"id": "MSG1"})
        self.assertEqual(webex.send_message("token", "room", "hello"), "MSG1")

    def test_request_uses_https_bearer_and_markdown(self, post):
        post.return_value = response(200, {"id": "MSG1"})
        webex.send_message("token", "room", "**hello**")
        args, kwargs = post.call_args
        self.assertEqual(args[0], "https://webexapis.com/v1/messages")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer token")
        self.assertEqual(kwargs["json"], {"roomId": "room", "markdown": "**hello**"})
        self.assertEqual(kwargs["timeout"], webex.TIMEOUT)

    def test_missing_settings(self, post):
        with self.assertRaises(webex.WebexError):
            webex.send_message("", "room", "hello")
        post.assert_not_called()

    def test_http_401(self, post):
        post.return_value = response(401)
        with self.assertRaisesRegex(webex.WebexError, "HTTP 401"):
            webex.send_message("bad", "room", "hello")

    def test_http_404(self, post):
        post.return_value = response(404)
        with self.assertRaisesRegex(webex.WebexError, "member of the space"):
            webex.send_message("token", "bad", "hello")

    def test_http_429_gives_wait_time(self, post):
        post.return_value = response(429, headers={"Retry-After": "12"})
        with self.assertRaisesRegex(webex.WebexError, "Wait 12 seconds"):
            webex.send_message("token", "room", "hello")

    def test_other_http_error(self, post):
        post.return_value = response(500)
        with self.assertRaisesRegex(webex.WebexError, "HTTP 500"):
            webex.send_message("token", "room", "hello")

    def test_connection_error(self, post):
        post.side_effect = requests.ConnectionError("offline")
        with self.assertRaisesRegex(webex.WebexError, "connection to Webex"):
            webex.send_message("token", "room", "hello")


@mock.patch("netaudit.webex.requests.get")
class ListRoomsTest(unittest.TestCase):
    def test_lists_titles_and_ids(self, get):
        get.return_value = response(200, {"items": [{"title": "L1 Support", "id": "R1"}]})
        self.assertEqual(webex.list_rooms("token"), [("L1 Support", "R1")])

    def test_missing_token(self, get):
        with self.assertRaises(webex.WebexError):
            webex.list_rooms("")
        get.assert_not_called()

    def test_http_error(self, get):
        get.return_value = response(401)
        with self.assertRaises(webex.WebexError):
            webex.list_rooms("bad")

    def test_connection_error(self, get):
        get.side_effect = requests.Timeout("slow")
        with self.assertRaises(webex.WebexError):
            webex.list_rooms("token")


if __name__ == "__main__":
    unittest.main()
