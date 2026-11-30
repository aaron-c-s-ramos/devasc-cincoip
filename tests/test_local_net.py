"""Tests of cincoip/local_net.py.

These tests replace the socket with a fake socket. They send no network
requests and they do not depend on the network of the computer.
"""

import socket
import unittest
from unittest import mock

from cincoip import local_net


def fake_socket(local=None, error=None):
    """Return a fake socket class that gives the local address."""
    probe = mock.MagicMock()
    if error is not None:
        probe.connect.side_effect = error
    probe.getsockname.return_value = (local, 0)
    return mock.MagicMock(return_value=probe), probe


class LocalAddressTests(unittest.TestCase):

    def test_ipv4_private_address(self):
        factory, probe = fake_socket("192.168.1.25")
        with mock.patch("cincoip.local_net.socket.socket", factory):
            self.assertEqual(local_net.local_address(4), "192.168.1.25")
        factory.assert_called_once_with(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect.assert_called_once_with(("8.8.8.8", 53))
        probe.close.assert_called_once_with()

    def test_ipv6_address_without_zone(self):
        factory, _ = fake_socket("2001:db8::25%eth0")
        with mock.patch("cincoip.local_net.socket.socket", factory):
            self.assertEqual(local_net.local_address(6), "2001:db8::25")
        factory.assert_called_once_with(socket.AF_INET6, socket.SOCK_DGRAM)

    def test_no_route_gives_none(self):
        factory, probe = fake_socket(error=OSError("Network is unreachable"))
        with mock.patch("cincoip.local_net.socket.socket", factory):
            self.assertIsNone(local_net.local_address(6))
        probe.close.assert_called_once_with()

    def test_no_support_for_the_ip_version_gives_none(self):
        factory = mock.MagicMock(side_effect=OSError("Address family not supported"))
        with mock.patch("cincoip.local_net.socket.socket", factory):
            self.assertIsNone(local_net.local_address(6))

    def test_unspecified_address_gives_none(self):
        factory, _ = fake_socket("0.0.0.0")
        with mock.patch("cincoip.local_net.socket.socket", factory):
            self.assertIsNone(local_net.local_address(4))

    def test_wrong_version_raises_value_error(self):
        with self.assertRaises(ValueError):
            local_net.local_address(5)


class NatStatusTests(unittest.TestCase):

    def test_same_address_means_no_nat(self):
        self.assertEqual(
            local_net.nat_status("8.8.8.8", "8.8.8.8"), local_net.STATUS_NO_NAT
        )

    def test_same_ipv6_address_in_two_forms_means_no_nat(self):
        self.assertEqual(
            local_net.nat_status("2001:db8:0:0::1", "2001:db8::1"),
            local_net.STATUS_NO_NAT,
        )

    def test_private_local_address_means_nat(self):
        self.assertEqual(
            local_net.nat_status("192.168.1.25", "8.8.8.8"), local_net.STATUS_NAT
        )

    def test_shared_local_address_means_cgnat(self):
        self.assertEqual(
            local_net.nat_status("100.72.10.5", "8.8.8.8"), local_net.STATUS_CGNAT
        )

    def test_two_different_public_addresses(self):
        self.assertEqual(
            local_net.nat_status("1.1.1.1", "8.8.8.8"), local_net.STATUS_OTHER
        )

    def test_missing_address_means_unknown(self):
        self.assertEqual(local_net.nat_status(None, "8.8.8.8"), local_net.STATUS_UNKNOWN)
        self.assertEqual(local_net.nat_status("192.168.1.25", None), local_net.STATUS_UNKNOWN)


class CheckTests(unittest.TestCase):

    def test_check_gives_the_two_keys(self):
        with mock.patch("cincoip.local_net.local_address", return_value="10.0.0.8"):
            result = local_net.check(4, "8.8.8.8")
        self.assertEqual(
            result,
            {"local_address": "10.0.0.8", "nat_status": local_net.STATUS_NAT},
        )


if __name__ == "__main__":
    unittest.main()
