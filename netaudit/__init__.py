"""CincoAudit - automated network configuration auditor of team Cinco De Mayo.

CincoAudit reads the running configuration of a Cisco IOS XE device with
NETCONF. It compares the configuration with a team standard that uses paths
of the Cisco-IOS-XE-native YANG data model. When it finds a discrepancy, it
sends an alert to the Webex space of the Level 1 (L1) Support Engineers.

The modules use one result format for each audit rule:

    {
        "id": "R01",
        "title": "Host name obeys the naming standard",
        "yang_path": "/ios:native/ios:hostname",
        "check": "pattern",
        "expected": "CDM-[A-Z0-9-]+",
        "actual": "csr1000v-1",         # None when the item is not set
        "severity": "medium",           # low, medium, or high
        "status": "FAIL",               # PASS or FAIL
    }

Feature owner: Aaron Christopher S. Ramos (branch feature/auditor-foundation).
"""

APP_NAME = "CincoAudit"
__version__ = "1.0.0"
