"""Command-line options and the sequence of CincoAudit.

Sequence: read the settings, get the running configuration (NETCONF or a
saved XML file), compare it with the baseline, print the report, and send a
Webex alert when the device has a discrepancy.

Exit codes: 0 = compliant, 1 = discrepancies found, 2 = error.

Feature owner: Aaron Christopher S. Ramos (branch feature/audit-cli).
"""

import argparse
import os
import sys
import xml.dom.minidom

from netaudit import APP_NAME, __version__, compare, netconf_client, report, webex

EXIT_OK = 0
EXIT_DISCREPANCY = 1
EXIT_ERROR = 2


def load_env_file(path=".env"):
    """Put the KEY=VALUE lines of the file into the environment.

    A variable that the environment already has keeps its value. Thus a
    Jenkins credential has priority over the .env file. Return the number of
    variables that the function set.
    """
    if not os.path.isfile(path):
        return 0
    count = 0
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
                count += 1
    return count


def build_parser():
    parser = argparse.ArgumentParser(
        prog="audit.py",
        description=("Read the running configuration of a Cisco IOS XE device with "
                     "NETCONF, compare it with the YANG-based standard, and alert "
                     "the L1 Support Engineers through Webex."))
    parser.add_argument("--host", default=os.environ.get("NETCONF_HOST"),
                        help="address of the device (default: NETCONF_HOST)")
    parser.add_argument("--port", type=int,
                        default=int(os.environ.get("NETCONF_PORT") or "830"),
                        help="NETCONF port (default: NETCONF_PORT or 830)")
    parser.add_argument("--xml-file", metavar="FILE",
                        help="audit a saved XML file, not a live device")
    parser.add_argument("--baseline", metavar="FILE", default=compare.DEFAULT_BASELINE,
                        help="baseline file (default: netaudit/baselines/ios_xe_standard.json)")
    parser.add_argument("--show-config", action="store_true",
                        help="print the running configuration XML before the report")
    parser.add_argument("--save-xml", metavar="FILE",
                        help="save the running configuration XML to a file")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument("--no-color", action="store_true", help="print without colors")
    parser.add_argument("--notify", action="store_true",
                        help="send a Webex alert when the device has a discrepancy")
    parser.add_argument("--list-rooms", action="store_true",
                        help="list the Webex spaces of the bot and their IDs")
    parser.add_argument("--build-status", metavar="STATUS",
                        help="send a Jenkins build result to Webex and stop")
    parser.add_argument("--build-name", default="CincoAudit", help="name of the build")
    parser.add_argument("--build-url", default="", help="link to the build")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    return parser


def pretty_xml(xml_text):
    """Return the XML text with indents and without empty lines."""
    pretty = xml.dom.minidom.parseString(xml_text).toprettyxml(indent="  ")
    return "\n".join(line for line in pretty.splitlines() if line.strip())


def get_config(args):
    """Return (XML text, device name) from the XML file or from the device."""
    if args.xml_file:
        with open(args.xml_file, encoding="utf-8") as handle:
            return handle.read(), args.xml_file
    xml_text = netconf_client.fetch_running_config(
        args.host, os.environ.get("NETCONF_USERNAME"), os.environ.get("NETCONF_PASSWORD"),
        port=args.port)
    return xml_text, args.host


def _error(message):
    print(f"Error: {message}", file=sys.stderr)
    return EXIT_ERROR


def list_rooms_command():
    try:
        rooms = webex.list_rooms(os.environ.get("WEBEX_TOKEN"))
    except webex.WebexError as exc:
        return _error(exc)
    if not rooms:
        print("The bot is not a member of a space. Add the bot to the space first.")
    for title, room_id in rooms:
        print(f"{title}\n  {room_id}")
    return EXIT_OK


def build_status_command(args):
    message = webex.build_build_message(args.build_status, args.build_name, args.build_url)
    try:
        webex.send_message(os.environ.get("WEBEX_TOKEN"), os.environ.get("WEBEX_ROOM_ID"),
                           message)
    except webex.WebexError as exc:
        return _error(exc)
    print(f"Webex message sent: build {args.build_status}.")
    return EXIT_OK


def main(argv=None):
    load_env_file()
    args = build_parser().parse_args(argv)
    if args.list_rooms:
        return list_rooms_command()
    if args.build_status:
        return build_status_command(args)

    try:
        baseline = compare.load_baseline(args.baseline)
        xml_text, device = get_config(args)
        results = compare.run_audit(xml_text, baseline)
    except (compare.BaselineError, compare.ConfigError, netconf_client.NetconfError,
            OSError) as exc:
        return _error(exc)

    if args.save_xml:
        try:
            with open(args.save_xml, "w", encoding="utf-8") as handle:
                handle.write(xml_text)
        except OSError as exc:
            return _error(f"Cannot save {args.save_xml}: {exc}")
    if args.show_config:
        print(pretty_xml(xml_text))
        print()

    color = not args.no_color and sys.stdout.isatty()
    if args.json:
        print(report.format_json(device, results))
    else:
        print(f"{APP_NAME} {__version__} - baseline: {baseline.get('name', '')}")
        print(report.format_report(device, results, color=color))

    failed = compare.summarize(results)["failed"]
    if args.notify and failed:
        try:
            webex.send_message(os.environ.get("WEBEX_TOKEN"), os.environ.get("WEBEX_ROOM_ID"),
                               webex.build_alert(device, results))
        except webex.WebexError as exc:
            return _error(f"The alert was not sent. {exc}")
        print(f"Webex alert sent to the L1 Support space ({failed} discrepancies).",
              file=sys.stderr)
    return EXIT_DISCREPANCY if failed else EXIT_OK
