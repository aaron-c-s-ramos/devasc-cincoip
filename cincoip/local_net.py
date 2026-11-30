"""Local address and NAT detection of CincoIP (backlog item B-02).

This module finds the local address that the computer uses for internet
traffic. It then compares the local address with the public address and
gives the NAT status.

NAT (network address translation) occurs when a router changes the private
address of the computer into a different public address. CGNAT
(carrier-grade NAT) occurs when the internet service provider does a
second translation. Many customers then share one public address.

The module sends no packet to the network. A UDP socket that connects to
an address only makes the operating system select a route and a local
address. UDP has no handshake, thus nothing goes out of the computer.

Feature owner: Shean Terrence M. Bondoc (branch feature/nat-detection).
"""

import socket

from cincoip import validators

# The module connects a UDP socket to these addresses (the public DNS
# servers of Google) to find the route to the internet. No data is sent.
PROBE_TARGETS = {
    4: ("8.8.8.8", 53),
    6: ("2001:4860:4860::8888", 53),
}

FAMILIES = {4: socket.AF_INET, 6: socket.AF_INET6}

STATUS_UNKNOWN = "Unknown (no local address or no public address)"
STATUS_NO_NAT = "No NAT (the computer has the public address)"
STATUS_NAT = "NAT (the router changes the private address)"
STATUS_CGNAT = "CGNAT (the local address is in 100.64.0.0/10)"
STATUS_OTHER = "Address translation (the two addresses are different)"


def local_address(version):
    """Return the local address that the computer uses for internet
    traffic, or None.

    version: 4 or 6.

    The function returns None when the computer has no route for that IP
    version (for example, a network without IPv6).
    """
    if version not in FAMILIES:
        raise ValueError("The IP version must be 4 or 6.")
    try:
        probe = socket.socket(FAMILIES[version], socket.SOCK_DGRAM)
    except OSError:
        # The operating system does not support this IP version.
        return None
    try:
        probe.connect(PROBE_TARGETS[version])
        address = probe.getsockname()[0]
    except OSError:
        return None
    finally:
        probe.close()

    # An IPv6 link-local address can end with a zone, for example "%eth0".
    address = str(address).split("%")[0]
    if not validators.is_valid_ip(address):
        return None
    if validators.classify_ip(address) == "unspecified":
        return None
    return validators.normalize_ip(address)


def nat_status(local, public):
    """Return the NAT status as text.

    local:  the local address of the computer, or None.
    public: the public address that the internet sees, or None.
    """
    if not local or not public:
        return STATUS_UNKNOWN
    if validators.normalize_ip(local) == validators.normalize_ip(public):
        return STATUS_NO_NAT
    category = validators.classify_ip(local)
    if category == "shared (CGNAT)":
        return STATUS_CGNAT
    if category in ("private", "link-local"):
        return STATUS_NAT
    return STATUS_OTHER


def check(version, public):
    """Return the local address and the NAT status for one IP version.

    The result is a dictionary with the keys "local_address" and
    "nat_status".
    """
    local = local_address(version)
    return {"local_address": local, "nat_status": nat_status(local, public)}
