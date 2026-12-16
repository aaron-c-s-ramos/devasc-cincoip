"""Webex Teams alerts of CincoAudit.

This module sends Markdown messages to a Webex space through the Webex REST
API over HTTPS (POST https://webexapis.com/v1/messages). It uses the access
token of a Webex bot. The bot must be a member of the space.

Feature owner: Kristian Yuji M. Bagdoc (branch feature/webex-alert).
"""

import requests

API_URL = "https://webexapis.com/v1"
TIMEOUT = 10
# Webex accepts a maximum of 7439 bytes in one message. This limit keeps a
# safety margin for multi-byte characters.
MAX_MESSAGE_CHARS = 7000
STATUS_ICONS = {"SUCCESS": "✅", "UNSTABLE": "⚠️", "FAILURE": "❌", "ABORTED": "⏹️"}


class WebexError(Exception):
    """Webex did not accept the request."""


def _headers(token):
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def _shorten(markdown):
    if len(markdown) <= MAX_MESSAGE_CHARS:
        return markdown
    note = "\n\n(The message is too long. Refer to Jenkins.)"
    return markdown[:MAX_MESSAGE_CHARS - len(note)] + note


def build_alert(device, results):
    """Return the Markdown alert for the L1 Support Engineers."""
    failed = [result for result in results if result["status"] == "FAIL"]
    if not failed:
        return f"✅ **CincoAudit**: `{device}` passed all {len(results)} checks."
    lines = [
        "🚨 **CincoAudit alert for L1 Support**",
        f"Device: `{device}`",
        f"Discrepancies: **{len(failed)}** of {len(results)} checks",
        "",
    ]
    for result in failed:
        actual = result["actual"] if result["actual"] is not None else "not configured"
        lines.append(
            f"- **{result['id']} {result['title']}** ({result['severity']})  \n"
            f"  Expected: `{result['expected']}`. Actual: `{actual}`.  \n"
            f"  YANG path: `{result['yang_path']}`")
    lines += ["", "Action: correct the configuration, then run the audit again."]
    return _shorten("\n".join(lines))


def build_build_message(status, build_name, build_url):
    """Return the Markdown message for the result of a Jenkins build."""
    icon = STATUS_ICONS.get(status, "ℹ️")
    return f"{icon} **Jenkins build {build_name}**: {status}  \n{build_url}"


def _explain(response):
    code = response.status_code
    if code == 401:
        return "Webex rejected the token (HTTP 401). Make sure that WEBEX_TOKEN is correct."
    if code == 404:
        return ("Webex did not find the space (HTTP 404). Make sure that WEBEX_ROOM_ID "
                "is correct and that the bot is a member of the space.")
    if code == 429:
        wait = response.headers.get("Retry-After", "60")
        return f"Webex received too many requests (HTTP 429). Wait {wait} seconds."
    return f"Webex returned HTTP {code}."


def send_message(token, room_id, markdown, timeout=TIMEOUT):
    """Send a Markdown message to the space. Return the ID of the message."""
    if not token or not room_id:
        raise WebexError("Set WEBEX_TOKEN and WEBEX_ROOM_ID before you use --notify.")
    try:
        response = requests.post(f"{API_URL}/messages", headers=_headers(token),
                                 json={"roomId": room_id, "markdown": markdown},
                                 timeout=timeout)
    except requests.RequestException as exc:
        raise WebexError(f"The connection to Webex failed: {exc}") from exc
    if response.status_code != 200:
        raise WebexError(_explain(response))
    return response.json().get("id", "")


def list_rooms(token, timeout=TIMEOUT):
    """Return (title, room ID) for each space that the bot is a member of."""
    if not token:
        raise WebexError("Set WEBEX_TOKEN before you use --list-rooms.")
    try:
        response = requests.get(f"{API_URL}/rooms", headers=_headers(token),
                                params={"max": 100}, timeout=timeout)
    except requests.RequestException as exc:
        raise WebexError(f"The connection to Webex failed: {exc}") from exc
    if response.status_code != 200:
        raise WebexError(_explain(response))
    return [(room.get("title", ""), room.get("id", ""))
            for room in response.json().get("items", [])]
