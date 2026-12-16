"""Comparison of a running configuration with the YANG-based standard.

The standard (the baseline) is a JSON file. Each rule of the baseline gives
a path in the Cisco-IOS-XE-native YANG model, a check type, and the expected
value. This module finds each path in the XML of the running configuration
and gives one result for each rule (PASS or FAIL).

Check types:
    equals    the first value is the same as the expected value.
    pattern   the first value matches the regular expression.
    contains  the first value contains the expected text (case is ignored).
    includes  one of the values is the same as the expected value.
    present   the item is in the configuration.
    absent    the item is not in the configuration.
    each_has  each item of a list has the expected child item.

Feature owner: Shean Terrence M. Bondoc (branch feature/config-compare).
"""

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

DEFAULT_BASELINE = Path(__file__).resolve().parent / "baselines" / "ios_xe_standard.json"
CHECKS = ("equals", "pattern", "contains", "includes", "present", "absent", "each_has")
REQUIRED_KEYS = ("id", "title", "path", "check")


class BaselineError(ValueError):
    """The baseline file is missing or not correct."""


class ConfigError(ValueError):
    """The configuration XML is not correct."""


def load_baseline(path=DEFAULT_BASELINE):
    """Read the baseline file, examine it, and return it as a dictionary."""
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise BaselineError(f"Cannot read the baseline file {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise BaselineError(f"The baseline file {path} is not valid JSON: {exc}") from exc
    validate_baseline(data)
    return data


def validate_baseline(data):
    """Raise BaselineError when the baseline does not have the correct format."""
    if not isinstance(data, dict) or "rules" not in data or "namespaces" not in data:
        raise BaselineError("The baseline must have 'namespaces' and 'rules'.")
    if "ios" not in data["namespaces"]:
        raise BaselineError("The baseline must give the 'ios' namespace.")
    seen = set()
    for rule in data["rules"]:
        missing = [key for key in REQUIRED_KEYS if key not in rule]
        if missing:
            raise BaselineError(
                f"Rule {rule.get('id', '?')} has no {', '.join(missing)}.")
        if rule["check"] not in CHECKS:
            raise BaselineError(f"Rule {rule['id']} has an unknown check: {rule['check']}.")
        if rule["check"] not in ("present", "absent") and "expected" not in rule:
            raise BaselineError(f"Rule {rule['id']} has no expected value.")
        if rule["id"] in seen:
            raise BaselineError(f"The baseline has two rules with the ID {rule['id']}.")
        seen.add(rule["id"])
        if rule["check"] == "pattern":
            try:
                re.compile(rule["expected"])
            except re.error as exc:
                raise BaselineError(f"Rule {rule['id']} has a bad pattern: {exc}") from exc


def find_native(xml_text, namespaces):
    """Return the <native> element of the configuration XML."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ConfigError(f"The configuration is not valid XML: {exc}") from exc
    if root.tag == "{%s}native" % namespaces["ios"]:
        return root
    native = root.find(".//ios:native", namespaces)
    if native is None:
        raise ConfigError("The configuration has no Cisco-IOS-XE-native data.")
    return native


def yang_path(path):
    """Return the full YANG path of a baseline path."""
    return "/ios:native/" + path


def _text(element):
    return (element.text or "").strip()


def _item_name(element, key_path, namespaces):
    tag = element.tag.split("}")[-1]
    key = element.find(key_path, namespaces)
    return tag + (_text(key) if key is not None else "")


def evaluate_rule(native, rule, namespaces):
    """Do the check of one rule and return its result dictionary."""
    check = rule["check"]
    expected = rule.get("expected")
    elements = native.findall(rule["path"], namespaces)
    values = [_text(element) for element in elements]
    first = values[0] if values else None
    shown = expected

    if check == "equals":
        passed = first == str(expected)
        actual = first
    elif check == "pattern":
        passed = first is not None and re.fullmatch(expected, first) is not None
        actual = first
    elif check == "contains":
        passed = first is not None and str(expected).lower() in first.lower()
        actual = first
    elif check == "includes":
        passed = str(expected) in values
        actual = ", ".join(values) if values else None
    elif check == "present":
        passed = bool(elements)
        actual = "configured" if elements else None
        shown = "configured"
    elif check == "absent":
        passed = not elements
        actual = "configured" if elements else "not configured"
        shown = "not configured"
    else:  # each_has
        key_path = rule.get("key", "ios:name")
        missing = [_item_name(element, key_path, namespaces) for element in elements
                   if element.find(expected, namespaces) is None]
        passed = bool(elements) and not missing
        if not elements:
            actual = None
        elif missing:
            actual = "missing on " + ", ".join(missing)
        else:
            actual = f"set on all {len(elements)} items"
        shown = f"{expected.split(':')[-1]} on each item"

    return {
        "id": rule["id"],
        "title": rule["title"],
        "yang_path": yang_path(rule["path"]),
        "check": check,
        "expected": shown,
        "actual": actual,
        "severity": rule.get("severity", "medium"),
        "status": "PASS" if passed else "FAIL",
    }


def run_audit(xml_text, baseline):
    """Compare the configuration XML with all the rules of the baseline."""
    namespaces = baseline["namespaces"]
    native = find_native(xml_text, namespaces)
    return [evaluate_rule(native, rule, namespaces) for rule in baseline["rules"]]


def summarize(results):
    """Return the number of checks, passes, and failures."""
    failed = sum(1 for result in results if result["status"] == "FAIL")
    return {"total": len(results), "passed": len(results) - failed, "failed": failed}
