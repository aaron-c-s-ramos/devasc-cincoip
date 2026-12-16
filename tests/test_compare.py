"""Unit tests of netaudit/compare.py and the team baseline.

Feature owner: Shean Terrence M. Bondoc (branch feature/config-compare).
"""

import json
import os
import tempfile
import unittest
from pathlib import Path

from netaudit import compare

FIXTURES = Path(__file__).resolve().parent / "fixtures"
NS = {"ios": "http://cisco.com/ns/yang/Cisco-IOS-XE-native"}


def read_fixture(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


def native(body):
    return f'<native xmlns="{NS["ios"]}">{body}</native>'


def rule(check, path="ios:hostname", expected=None, **extra):
    data = {"id": "T1", "title": "Test rule", "path": path, "check": check}
    if expected is not None:
        data["expected"] = expected
    data.update(extra)
    return data


def check_one(body, test_rule):
    element = compare.find_native(native(body), NS)
    return compare.evaluate_rule(element, test_rule, NS)


class BaselineFileTest(unittest.TestCase):
    def test_team_baseline_loads(self):
        baseline = compare.load_baseline()
        self.assertEqual(len(baseline["rules"]), 8)
        self.assertEqual(baseline["yang_module"], "Cisco-IOS-XE-native")

    def test_missing_file(self):
        with self.assertRaises(compare.BaselineError):
            compare.load_baseline("no_such_baseline.json")

    def test_bad_json(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            handle.write("{not json")
        self.addCleanup(os.remove, handle.name)
        with self.assertRaises(compare.BaselineError):
            compare.load_baseline(handle.name)

    def test_rule_without_path(self):
        data = {"namespaces": NS, "rules": [{"id": "X", "title": "t", "check": "present"}]}
        with self.assertRaisesRegex(compare.BaselineError, "path"):
            compare.validate_baseline(data)

    def test_unknown_check(self):
        data = {"namespaces": NS, "rules": [rule("bigger", expected="1")]}
        with self.assertRaisesRegex(compare.BaselineError, "unknown check"):
            compare.validate_baseline(data)

    def test_equals_without_expected(self):
        data = {"namespaces": NS, "rules": [rule("equals")]}
        with self.assertRaisesRegex(compare.BaselineError, "expected"):
            compare.validate_baseline(data)

    def test_duplicate_id(self):
        data = {"namespaces": NS, "rules": [rule("present"), rule("present")]}
        with self.assertRaisesRegex(compare.BaselineError, "two rules"):
            compare.validate_baseline(data)

    def test_bad_pattern(self):
        data = {"namespaces": NS, "rules": [rule("pattern", expected="[A-")]}
        with self.assertRaisesRegex(compare.BaselineError, "bad pattern"):
            compare.validate_baseline(data)

    def test_missing_namespaces(self):
        with self.assertRaises(compare.BaselineError):
            compare.validate_baseline({"rules": []})

    def test_missing_ios_namespace(self):
        with self.assertRaises(compare.BaselineError):
            compare.validate_baseline({"namespaces": {}, "rules": []})


class FindNativeTest(unittest.TestCase):
    def test_native_is_root(self):
        element = compare.find_native(native("<hostname>R1</hostname>"), NS)
        self.assertTrue(element.tag.endswith("native"))

    def test_native_inside_rpc_reply(self):
        element = compare.find_native(read_fixture("running_config_sample.xml"), NS)
        self.assertTrue(element.tag.endswith("native"))

    def test_bad_xml(self):
        with self.assertRaises(compare.ConfigError):
            compare.find_native("<data><native>", NS)

    def test_no_native(self):
        with self.assertRaises(compare.ConfigError):
            compare.find_native("<data/>", NS)


class CheckTypesTest(unittest.TestCase):
    def test_equals_pass_and_fail(self):
        self.assertEqual(check_one("<hostname>R1</hostname>", rule("equals", expected="R1"))
                         ["status"], "PASS")
        self.assertEqual(check_one("<hostname>R2</hostname>", rule("equals", expected="R1"))
                         ["status"], "FAIL")

    def test_pattern(self):
        test_rule = rule("pattern", expected="CDM-[A-Z0-9-]+")
        self.assertEqual(check_one("<hostname>CDM-EDGE-01</hostname>", test_rule)["status"],
                         "PASS")
        self.assertEqual(check_one("<hostname>csr1000v</hostname>", test_rule)["status"],
                         "FAIL")

    def test_pattern_missing_value(self):
        result = check_one("", rule("pattern", expected="R.*"))
        self.assertEqual(result["status"], "FAIL")
        self.assertIsNone(result["actual"])

    def test_contains_ignores_case(self):
        path = "ios:banner/ios:motd/ios:banner"
        body = "<banner><motd><banner>AUTHORIZED ACCESS ONLY</banner></motd></banner>"
        result = check_one(body, rule("contains", path=path, expected="Authorized access"))
        self.assertEqual(result["status"], "PASS")

    def test_includes(self):
        body = "<x>1.1.1.1</x><x>2.2.2.2</x>"
        result = check_one(body, rule("includes", path="ios:x", expected="2.2.2.2"))
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["actual"], "1.1.1.1, 2.2.2.2")

    def test_present_and_absent(self):
        body = "<service><password-encryption/></service>"
        path = "ios:service/ios:password-encryption"
        self.assertEqual(check_one(body, rule("present", path=path))["status"], "PASS")
        self.assertEqual(check_one(body, rule("absent", path=path))["status"], "FAIL")
        self.assertEqual(check_one("", rule("absent", path=path))["actual"], "not configured")

    def test_each_has_lists_missing_items(self):
        body = ("<interface><GigabitEthernet><name>1</name><description>A</description>"
                "</GigabitEthernet><GigabitEthernet><name>2</name></GigabitEthernet>"
                "</interface>")
        test_rule = rule("each_has", path="ios:interface/ios:GigabitEthernet",
                         expected="ios:description", key="ios:name")
        result = check_one(body, test_rule)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["actual"], "missing on GigabitEthernet2")
        self.assertEqual(result["expected"], "description on each item")

    def test_each_has_without_items_fails(self):
        test_rule = rule("each_has", path="ios:interface/ios:GigabitEthernet",
                         expected="ios:description")
        self.assertEqual(check_one("", test_rule)["status"], "FAIL")

    def test_result_has_yang_path(self):
        result = check_one("<hostname>R1</hostname>", rule("equals", expected="R1"))
        self.assertEqual(result["yang_path"], "/ios:native/ios:hostname")


class RunAuditTest(unittest.TestCase):
    def setUp(self):
        self.baseline = compare.load_baseline()

    def test_compliant_device_passes_all_rules(self):
        results = compare.run_audit(read_fixture("running_config_compliant.xml"),
                                    self.baseline)
        self.assertEqual(compare.summarize(results), {"total": 8, "passed": 8, "failed": 0})

    def test_sample_device_fails_all_rules(self):
        results = compare.run_audit(read_fixture("running_config_sample.xml"),
                                    self.baseline)
        self.assertEqual(compare.summarize(results)["failed"], 8)
        by_id = {result["id"]: result for result in results}
        self.assertEqual(by_id["R05"]["actual"], "true")
        self.assertEqual(by_id["R08"]["actual"],
                         "missing on GigabitEthernet2, GigabitEthernet3")

    def test_results_are_json_ready(self):
        results = compare.run_audit(read_fixture("running_config_sample.xml"),
                                    self.baseline)
        self.assertIn("R01", json.dumps(results))


if __name__ == "__main__":
    unittest.main()
