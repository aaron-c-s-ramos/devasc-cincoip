"""NETCONF client of CincoAudit.

This module connects to a Cisco IOS XE device on the NETCONF port (830) over
SSH. It makes sure that the device supports the Cisco-IOS-XE-native YANG
model. Then it reads the running configuration with a <get-config> operation
and a subtree filter for the <native> container.

Feature owner: Martin Raymund C. Piñol (branch feature/netconf-client).
"""

from ncclient import manager
from ncclient.operations import RPCError
from ncclient.transport.errors import AuthenticationError, TransportError

NATIVE_MODULE = "Cisco-IOS-XE-native"
NATIVE_NAMESPACE = "http://cisco.com/ns/yang/Cisco-IOS-XE-native"
NATIVE_FILTER = f'<native xmlns="{NATIVE_NAMESPACE}"/>'
DEFAULT_PORT = 830
DEFAULT_TIMEOUT = 30


class NetconfError(Exception):
    """The device did not give the running configuration."""


def supports_native_model(capabilities):
    """Return True when the hello names the native module or the YANG library."""
    return any(f"module={NATIVE_MODULE}" in str(item)
               or ":yang-library:" in str(item) for item in capabilities)


def fetch_running_config(host, username, password, port=DEFAULT_PORT,
                         timeout=DEFAULT_TIMEOUT):
    """Return the running configuration of the device as XML text.

    The XML text starts with the <data> element of the NETCONF reply.
    The function raises NetconfError for each connection or protocol error.
    """
    if not host:
        raise NetconfError("No device address. Set NETCONF_HOST or use --host.")
    if not username or not password:
        raise NetconfError("Set NETCONF_USERNAME and NETCONF_PASSWORD.")
    try:
        # hostkey_verify=False accepts an unknown host key. This setting is
        # permitted only in a lab (refer to the limitations in README.md).
        with manager.connect(
            host=host,
            port=int(port),
            username=username,
            password=password,
            hostkey_verify=False,
            device_params={"name": "iosxe"},
            allow_agent=False,
            look_for_keys=False,
            timeout=timeout,
        ) as session:
            if not supports_native_model(session.server_capabilities):
                raise NetconfError(
                    f"{host} does not support the {NATIVE_MODULE} YANG model.")
            reply = session.get_config(source="running",
                                       filter=("subtree", NATIVE_FILTER))
            return reply.data_xml
    except AuthenticationError as exc:
        raise NetconfError(
            f"{host} rejected the user name or the password.") from exc
    except TransportError as exc:
        # TransportError includes SSHError. It also occurs when the device
        # closes the NETCONF session during a request.
        raise NetconfError(
            f"The SSH connection to {host}:{port} failed: {exc}") from exc
    except RPCError as exc:
        raise NetconfError(f"{host} rejected the get-config request: {exc}") from exc
    except OSError as exc:
        raise NetconfError(f"The connection to {host}:{port} failed: {exc}") from exc
