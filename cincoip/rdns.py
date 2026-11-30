"""Reverse DNS lookup of CincoIP (backlog item B-04).

This module gets the host name of an IP address from its PTR record. A PTR
record is a DNS record that points from an address to a name, for example
8.8.8.8 to "dns.google". The host name often shows the owner of an address
more clearly than the ISP name.

The module uses the DNS settings of the computer (socket.gethostbyaddr).
It uses no API and no API key.

Feature owner: Martin Raymund C. Piñol (branch feature/reverse-dns).
"""

import concurrent.futures
import socket

from cincoip import validators

# socket.gethostbyaddr() has no timeout setting. The module runs it in a
# second thread and waits this number of seconds for the result.
TIMEOUT_SECONDS = 3.0

# One thread is sufficient, because the application does one lookup at a
# time. The executor stays for the life of the program.
_EXECUTOR = concurrent.futures.ThreadPoolExecutor(max_workers=1)


def lookup(address, timeout=TIMEOUT_SECONDS):
    """Return the host name of an IP address.

    The result is a dictionary with two keys:
        "hostname": the host name as text, or None.
        "error":    the cause when there is no host name, or None.

    The function raises ValueError if the address is not valid.
    """
    # Use the standard form. The function then sends only a valid address
    # to the DNS resolver.
    address = validators.normalize_ip(address)
    future = _EXECUTOR.submit(socket.gethostbyaddr, address)
    try:
        hostname = future.result(timeout=timeout)[0]
    except concurrent.futures.TimeoutError:
        return {
            "hostname": None,
            "error": "No reply from the DNS server in %g seconds" % timeout,
        }
    except (socket.herror, socket.gaierror):
        # herror and gaierror occur when the address has no PTR record.
        return {"hostname": None, "error": "No PTR record for this address"}
    except OSError as error:
        return {"hostname": None, "error": "Lookup failed (%s)" % error}

    hostname = str(hostname).rstrip(".")
    if not hostname or hostname == address:
        return {"hostname": None, "error": "No PTR record for this address"}
    return {"hostname": hostname, "error": None}
