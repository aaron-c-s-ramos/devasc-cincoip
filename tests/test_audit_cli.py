"""Unit tests of netaudit/cli.py. No test opens a connection.

Feature owner: Aaron Christopher S. Ramos (branch feature/audit-cli).
"""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from netaudit import cli, netconf_client, webex

FIXTURES = Path(__file__).resolve().parent / "fixtures"
SAMPLE = str(FIXTURES / "running_config_sample.xml")
COMPLIANT = str(FIXTURES / "running_config_compliant.xml")
CLEAN_ENV = {"NETCONF_USERNAME": "admin", "NETCONF_PASSWORD": "secret",
             "WEBEX_TOKEN": "token", "WEBEX_ROOM_ID": "room"}


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(args)
    return code, out.getvalue(), err.getvalue()


@mock.patch.dict(os.environ, CLEAN_ENV, clear=True)
@mock.patch("netaudit.cli.load_env_file", return_value=0)
class AuditCommandTest(unittest.TestCase):
    def test_compliant_file_exit_0(self, _env):
        code, out, _ = run(["--xml-file", COMPLIANT, "--no-color"])
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn("all passed", out)

    def test_sample_file_exit_1(self, _env):
        code, out, _ = run(["--xml-file", SAMPLE, "--no-color"])
        self.assertEqual(code, cli.EXIT_DISCREPANCY)
        self.assertIn("8 failed", out)

    def test_json_output(self, _env):
        code, out, _ = run(["--xml-file", SAMPLE, "--json"])
        self.assertEqual(code, cli.EXIT_DISCREPANCY)
        self.assertIn('"failed": 8', out)

    def test_show_config_prints_xml(self, _env):
        _, out, _ = run(["--xml-file", COMPLIANT, "--show-config", "--no-color"])
        self.assertIn("<hostname>CDM-EDGE-01</hostname>", out)

    def test_save_xml(self, _env):
        with tempfile.TemporaryDirectory() as folder:
            target = os.path.join(folder, "running.xml")
            run(["--xml-file", COMPLIANT, "--save-xml", target, "--no-color"])
            self.assertTrue(os.path.isfile(target))

    def test_save_xml_error(self, _env):
        code, _, err = run(["--xml-file", COMPLIANT, "--save-xml",
                            os.path.join("no", "such", "folder", "x.xml")])
        self.assertEqual(code, cli.EXIT_ERROR)
        self.assertIn("Cannot save", err)

    def test_missing_xml_file(self, _env):
        code, _, err = run(["--xml-file", "missing.xml"])
        self.assertEqual(code, cli.EXIT_ERROR)
        self.assertIn("Error:", err)

    def test_bad_baseline(self, _env):
        code, _, _ = run(["--xml-file", SAMPLE, "--baseline", "missing.json"])
        self.assertEqual(code, cli.EXIT_ERROR)

    @mock.patch("netaudit.cli.netconf_client.fetch_running_config")
    def test_live_device(self, fetch, _env):
        fetch.return_value = Path(COMPLIANT).read_text(encoding="utf-8")
        code, out, _ = run(["--host", "router1", "--port", "830", "--no-color"])
        self.assertEqual(code, cli.EXIT_OK)
        fetch.assert_called_once_with("router1", "admin", "secret", port=830)
        self.assertIn("Configuration audit of router1", out)

    @mock.patch("netaudit.cli.netconf_client.fetch_running_config")
    def test_netconf_error(self, fetch, _env):
        fetch.side_effect = netconf_client.NetconfError("connection refused")
        code, _, err = run(["--host", "router1"])
        self.assertEqual(code, cli.EXIT_ERROR)
        self.assertIn("connection refused", err)

    @mock.patch("netaudit.cli.webex.send_message", return_value="MSG1")
    def test_notify_sends_alert_on_discrepancy(self, send, _env):
        code, _, err = run(["--xml-file", SAMPLE, "--notify", "--no-color"])
        self.assertEqual(code, cli.EXIT_DISCREPANCY)
        send.assert_called_once()
        self.assertIn("Webex alert sent", err)

    @mock.patch("netaudit.cli.webex.send_message")
    def test_notify_skips_compliant_device(self, send, _env):
        run(["--xml-file", COMPLIANT, "--notify", "--no-color"])
        send.assert_not_called()

    @mock.patch("netaudit.cli.webex.send_message")
    def test_notify_error(self, send, _env):
        send.side_effect = webex.WebexError("HTTP 401")
        code, _, err = run(["--xml-file", SAMPLE, "--notify", "--no-color"])
        self.assertEqual(code, cli.EXIT_ERROR)
        self.assertIn("The alert was not sent", err)


@mock.patch.dict(os.environ, CLEAN_ENV, clear=True)
@mock.patch("netaudit.cli.load_env_file", return_value=0)
class WebexCommandTest(unittest.TestCase):
    @mock.patch("netaudit.cli.webex.list_rooms", return_value=[("L1 Support", "R1")])
    def test_list_rooms(self, _rooms, _env):
        code, out, _ = run(["--list-rooms"])
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn("L1 Support\n  R1", out)

    @mock.patch("netaudit.cli.webex.list_rooms", return_value=[])
    def test_list_rooms_empty(self, _rooms, _env):
        _, out, _ = run(["--list-rooms"])
        self.assertIn("not a member", out)

    @mock.patch("netaudit.cli.webex.list_rooms", side_effect=webex.WebexError("HTTP 401"))
    def test_list_rooms_error(self, _rooms, _env):
        self.assertEqual(run(["--list-rooms"])[0], cli.EXIT_ERROR)

    @mock.patch("netaudit.cli.webex.send_message", return_value="MSG1")
    def test_build_status(self, send, _env):
        code, out, _ = run(["--build-status", "SUCCESS", "--build-name", "job #1",
                            "--build-url", "http://jenkins/1"])
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn("SUCCESS", send.call_args.args[2])
        self.assertIn("build SUCCESS", out)

    @mock.patch("netaudit.cli.webex.send_message", side_effect=webex.WebexError("HTTP 404"))
    def test_build_status_error(self, _send, _env):
        self.assertEqual(run(["--build-status", "FAILURE"])[0], cli.EXIT_ERROR)


class EnvFileTest(unittest.TestCase):
    def test_reads_values_and_keeps_existing(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, ".env")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("# comment\nNETCONF_HOST=router1\nWEBEX_ROOM_ID='abc'\n"
                             "BAD LINE\nNETCONF_PORT=830\n")
            with mock.patch.dict(os.environ, {"NETCONF_PORT": "2830"}, clear=True):
                count = cli.load_env_file(path)
                self.assertEqual(count, 2)
                self.assertEqual(os.environ["NETCONF_HOST"], "router1")
                self.assertEqual(os.environ["WEBEX_ROOM_ID"], "abc")
                self.assertEqual(os.environ["NETCONF_PORT"], "2830")

    def test_missing_file(self):
        self.assertEqual(cli.load_env_file("no_such.env"), 0)

    def test_pretty_xml_has_no_empty_lines(self):
        text = cli.pretty_xml("<a>\n\n<b>1</b></a>")
        self.assertNotIn("\n\n", text)
        self.assertIn("<b>1</b>", text)


if __name__ == "__main__":
    unittest.main()
