"""Tests of cincoip/rdns.py.

These tests replace socket.gethostbyaddr. They send no DNS requests.
"""

import concurrent.futures
import socket
import unittest
from unittest import mock

from cincoip import rdns


class LookupTests(unittest.TestCase):

    @mock.patch("cincoip.rdns.socket.gethostbyaddr")
    def test_ipv4_address_with_ptr_record(self, fake_lookup):
        fake_lookup.return_value = ("dns.google", [], ["8.8.8.8"])
        self.assertEqual(
            rdns.lookup("8.8.8.8"), {"hostname": "dns.google", "error": None}
        )
        fake_lookup.assert_called_once_with("8.8.8.8")

    @mock.patch("cincoip.rdns.socket.gethostbyaddr")
    def test_ipv6_address_uses_the_short_form(self, fake_lookup):
        fake_lookup.return_value = ("dns.google", [], [])
        rdns.lookup("2001:4860:4860:0000:0000:0000:0000:8888")
        fake_lookup.assert_called_once_with("2001:4860:4860::8888")

    @mock.patch("cincoip.rdns.socket.gethostbyaddr")
    def test_trailing_dot_is_removed(self, fake_lookup):
        fake_lookup.return_value = ("one.one.one.one.", [], [])
        self.assertEqual(rdns.lookup("1.1.1.1")["hostname"], "one.one.one.one")

    @mock.patch("cincoip.rdns.socket.gethostbyaddr")
    def test_no_ptr_record(self, fake_lookup):
        fake_lookup.side_effect = socket.herror(1, "Unknown host")
        result = rdns.lookup("203.0.113.9")
        self.assertIsNone(result["hostname"])
        self.assertIn("No PTR record", result["error"])

    @mock.patch("cincoip.rdns.socket.gethostbyaddr")
    def test_resolver_error(self, fake_lookup):
        fake_lookup.side_effect = socket.gaierror(-2, "Name or service not known")
        self.assertIn("No PTR record", rdns.lookup("203.0.113.9")["error"])

    @mock.patch("cincoip.rdns.socket.gethostbyaddr")
    def test_other_network_error(self, fake_lookup):
        fake_lookup.side_effect = OSError("Network is unreachable")
        result = rdns.lookup("8.8.8.8")
        self.assertIsNone(result["hostname"])
        self.assertIn("Network is unreachable", result["error"])

    @mock.patch("cincoip.rdns.socket.gethostbyaddr")
    def test_name_that_is_the_address_is_not_a_host_name(self, fake_lookup):
        fake_lookup.return_value = ("8.8.4.4", [], [])
        self.assertIsNone(rdns.lookup("8.8.4.4")["hostname"])

    def test_timeout(self):
        future = mock.MagicMock()
        future.result.side_effect = concurrent.futures.TimeoutError()
        with mock.patch.object(rdns._EXECUTOR, "submit", return_value=future):
            result = rdns.lookup("8.8.8.8", timeout=0.5)
        self.assertIsNone(result["hostname"])
        self.assertIn("0.5 seconds", result["error"])
        future.result.assert_called_once_with(timeout=0.5)

    def test_invalid_address_raises_value_error(self):
        with self.assertRaises(ValueError):
            rdns.lookup("not-an-address")


if __name__ == "__main__":
    unittest.main()
