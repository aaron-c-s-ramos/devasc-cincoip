"""Unit tests of netaudit/netconf_client.py. No test opens a connection.

Feature owner: Martin Raymund C. Piñol (branch feature/netconf-client).
"""

import unittest
from unittest import mock

from ncclient.operations import RPCError
from ncclient.transport.errors import AuthenticationError, SSHError, TransportError

from netaudit import netconf_client

NATIVE_CAP = ("http://cisco.com/ns/yang/Cisco-IOS-XE-native?"
              "module=Cisco-IOS-XE-native&revision=2023-07-01")
BASE_CAP = "urn:ietf:params:netconf:base:1.1"


def make_session(capabilities=(BASE_CAP, NATIVE_CAP), data_xml="<data/>"):
    """Return a fake ncclient session that works as a context manager."""
    session = mock.MagicMock()
    session.__enter__.return_value = session
    session.__exit__.return_value = False
    session.server_capabilities = list(capabilities)
    session.get_config.return_value.data_xml = data_xml
    return session


class SupportsNativeModelTest(unittest.TestCase):
    def test_native_capability_found(self):
        self.assertTrue(netconf_client.supports_native_model([BASE_CAP, NATIVE_CAP]))

    def test_native_capability_missing(self):
        self.assertFalse(netconf_client.supports_native_model([BASE_CAP]))

    def test_other_cisco_module_is_not_native(self):
        other = "http://cisco.com/ns/yang/Cisco-IOS-XE-ntp?module=Cisco-IOS-XE-ntp"
        self.assertFalse(netconf_client.supports_native_model([other]))


@mock.patch("netaudit.netconf_client.manager.connect")
class FetchRunningConfigTest(unittest.TestCase):
    def test_returns_data_xml(self, connect):
        connect.return_value = make_session(data_xml="<data><native/></data>")
        xml = netconf_client.fetch_running_config("router1", "admin", "secret")
        self.assertEqual(xml, "<data><native/></data>")

    def test_connect_arguments(self, connect):
        connect.return_value = make_session()
        netconf_client.fetch_running_config("router1", "admin", "secret", port="830")
        kwargs = connect.call_args.kwargs
        self.assertEqual(kwargs["host"], "router1")
        self.assertEqual(kwargs["port"], 830)
        self.assertEqual(kwargs["device_params"], {"name": "iosxe"})
        self.assertFalse(kwargs["hostkey_verify"])

    def test_get_config_uses_running_and_native_filter(self, connect):
        session = make_session()
        connect.return_value = session
        netconf_client.fetch_running_config("router1", "admin", "secret")
        session.get_config.assert_called_once_with(
            source="running", filter=("subtree", netconf_client.NATIVE_FILTER))

    def test_missing_host(self, connect):
        with self.assertRaises(netconf_client.NetconfError):
            netconf_client.fetch_running_config("", "admin", "secret")
        connect.assert_not_called()

    def test_missing_credentials(self, connect):
        with self.assertRaises(netconf_client.NetconfError):
            netconf_client.fetch_running_config("router1", "admin", None)
        connect.assert_not_called()

    def test_device_without_native_model(self, connect):
        connect.return_value = make_session(capabilities=[BASE_CAP])
        with self.assertRaisesRegex(netconf_client.NetconfError, "does not support"):
            netconf_client.fetch_running_config("router1", "admin", "secret")

    def test_authentication_error(self, connect):
        connect.side_effect = AuthenticationError("bad password")
        with self.assertRaisesRegex(netconf_client.NetconfError, "rejected the user name"):
            netconf_client.fetch_running_config("router1", "admin", "wrong")

    def test_ssh_error(self, connect):
        connect.side_effect = SSHError("no route")
        with self.assertRaisesRegex(netconf_client.NetconfError, "SSH connection"):
            netconf_client.fetch_running_config("router1", "admin", "secret")

    def test_session_closed_during_request(self, connect):
        session = make_session()
        session.get_config.side_effect = TransportError("Not connected to NETCONF server")
        connect.return_value = session
        with self.assertRaisesRegex(netconf_client.NetconfError, "SSH connection"):
            netconf_client.fetch_running_config("router1", "admin", "secret")

    def test_rpc_error(self, connect):
        session = make_session()
        session.get_config.side_effect = RPCError(mock.MagicMock())
        connect.return_value = session
        with self.assertRaisesRegex(netconf_client.NetconfError, "get-config"):
            netconf_client.fetch_running_config("router1", "admin", "secret")

    def test_os_error(self, connect):
        connect.side_effect = TimeoutError("timed out")
        with self.assertRaisesRegex(netconf_client.NetconfError, "connection to router1"):
            netconf_client.fetch_running_config("router1", "admin", "secret")


if __name__ == "__main__":
    unittest.main()
