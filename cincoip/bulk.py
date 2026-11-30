"""Bulk lookup of CincoIP (backlog item B-03).

This module reads a list of IP addresses from a text file. The command
line option --file uses this module. The technician can then examine many
addresses with one command:

    python main.py --file addresses.txt --save report.csv

Rules for the file:
    - Write one address on each line, or write more addresses on one line
      with commas or spaces between them.
    - Text after "#" is a comment. The module ignores it.
    - The module ignores empty lines and addresses that occur two times.
    - The file can contain a maximum of MAX_ADDRESSES addresses. This limit
      keeps the requests in the daily quota of the free location APIs.

Feature owner: Arnold Janssen S. Martinez (branch feature/bulk-lookup).
"""

import re

from cincoip import validators

MAX_ADDRESSES = 100

# Commas, semicolons, and white space can separate addresses.
_SEPARATORS = re.compile(r"[,;\s]+")


def parse_lines(lines):
    """Return the list of address texts in a sequence of lines.

    The function keeps the sequence of the file. It removes comments,
    empty items, and addresses that occur two times. It does not remove
    text that is not a valid address. The application shows an error
    message for that text.
    """
    addresses = []
    seen = set()
    for line in lines:
        content = line.split("#", 1)[0]
        for item in _SEPARATORS.split(content):
            if not item:
                continue
            # Compare valid addresses in their standard form. Then
            # "2001:DB8::1" and "2001:db8:0::1" are the same address.
            key = validators.normalize_ip(item) if validators.is_valid_ip(item) else item
            if key in seen:
                continue
            seen.add(key)
            addresses.append(item)
    return addresses


def read_addresses(path, limit=MAX_ADDRESSES):
    """Read the file and return the list of address texts.

    The function raises OSError if the file cannot be read.
    The function raises ValueError if the file contains no address, or
    more addresses than the limit.
    """
    # "utf-8-sig" also reads a file that Excel or Notepad saved with a
    # byte order mark at the start.
    with open(path, "r", encoding="utf-8-sig") as handle:
        addresses = parse_lines(handle)
    if not addresses:
        raise ValueError("The file '%s' contains no address." % path)
    if len(addresses) > limit:
        raise ValueError(
            "The file '%s' contains %d addresses. The maximum is %d."
            % (path, len(addresses), limit)
        )
    return addresses
