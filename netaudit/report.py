"""Terminal report of CincoAudit.

This module prints the audit results as a table. A passed check shows in
green and a failed check shows in red. It can also print the results as JSON
for other programs.

Feature owner: Arnold Janssen S. Martinez (branch feature/audit-report).
"""

import json

GREEN = "\033[92m"
RED = "\033[91m"
RESET = "\033[0m"
COLUMNS = (("ID", 3), ("Status", 6), ("Check", 44), ("Expected", 24), ("Actual", 24))


def shorten(text, width):
    """Return the text on one line, with a maximum of 'width' characters."""
    if text is None or text == "":
        text = "-"
    text = " ".join(str(text).split())
    if len(text) <= width:
        return text
    return text[:width - 3] + "..."


def status_text(status, color):
    """Return PASS or FAIL, in green or red when color is on."""
    padded = status.ljust(6)
    if not color:
        return padded
    return f"{GREEN if status == 'PASS' else RED}{padded}{RESET}"


def format_summary(results):
    """Return one line with the number of checks, passes, and failures."""
    failed = sum(1 for result in results if result["status"] == "FAIL")
    if failed == 0:
        return f"Result: {len(results)} checks, all passed. The device is compliant."
    passed = len(results) - failed
    return f"Result: {len(results)} checks, {passed} passed, {failed} failed."


def format_report(device, results, color=True):
    """Return the table of the audit results."""
    border = "+" + "+".join("-" * (width + 2) for _, width in COLUMNS) + "+"
    header = "| " + " | ".join(name.ljust(width) for name, width in COLUMNS) + " |"
    lines = [f"Configuration audit of {device}", border, header, border]
    for result in results:
        cells = [
            shorten(result["id"], 3).ljust(3),
            status_text(result["status"], color),
            shorten(result["title"], 44).ljust(44),
            shorten(result["expected"], 24).ljust(24),
            shorten(result["actual"], 24).ljust(24),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append(border)
    lines.append(format_summary(results))
    return "\n".join(lines)


def format_json(device, results):
    """Return the audit results as JSON text."""
    failed = sum(1 for result in results if result["status"] == "FAIL")
    data = {
        "device": device,
        "summary": {"total": len(results), "passed": len(results) - failed,
                    "failed": failed},
        "results": results,
    }
    return json.dumps(data, indent=2)
