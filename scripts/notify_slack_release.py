"""Notify Slack of a published major or minor GitHub Release."""

import html
import http.client
import json
import os
import re
import subprocess
from collections.abc import Iterable
from datetime import datetime
from itertools import accumulate
from pathlib import Path
from typing import Any, TypedDict
from urllib.parse import quote, urlsplit

type Version = tuple[int, int, int]


class Release(TypedDict):
    id: int
    tag_name: str
    published_at: str | None
    draft: bool
    prerelease: bool
    body: str | None
    html_url: str


class SlackMessage(TypedDict):
    text: str
    mrkdwn: bool
    unfurl_links: bool
    unfurl_media: bool
    blocks: list[dict[str, str | dict[str, str]]]


TAG = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
HEADING = re.compile(r"^#{2,6}\s+(.+)")
MARKDOWN_LINK = re.compile(r"\[([^\]]+)\]\(https?://[^\s)]+\)")
SECTION_LIMIT = 3000
OMITTED = "\n\nAdditional changes are listed in GitHub."
SLACK_TIMEOUT_SECONDS = 15


def stable_version(release: Release) -> Version | None:
    if (
        release["draft"]
        or release["prerelease"]
        or not release["published_at"]
    ):
        return None
    match = TAG.fullmatch(release["tag_name"])
    if match is None:
        return None
    major, minor, patch = match.groups()
    return int(major), int(minor), int(patch)


def previous_version(
    release: Release, history: Iterable[Release]
) -> Version | None:
    timestamp = release["published_at"]
    if timestamp is None:
        return None
    published_at = datetime.fromisoformat(timestamp)
    versions = (
        version
        for other in history
        if other["id"] != release["id"]
        if (version := stable_version(other)) is not None
        if (other_timestamp := other["published_at"]) is not None
        if datetime.fromisoformat(other_timestamp) < published_at
    )
    return max(versions, default=None)


def release_kind(current: Version, previous: Version) -> str | None:
    if current[0] > previous[0]:
        return "Major"
    if current[0] == previous[0] and current[1] > previous[1]:
        return "Minor"
    return None


def format_note(line: str) -> str:
    text = MARKDOWN_LINK.sub(r"\1", line)
    return "• " + text[2:] if text.startswith(("* ", "- ")) else text


def note_sections(body: str) -> list[tuple[str, list[str]]]:
    sections: list[tuple[str, list[str]]] = [("", [])]
    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("## ["):
            continue
        heading = HEADING.fullmatch(line)
        if heading:
            sections.append((heading[1], []))
        else:
            sections[-1][1].append(format_note(line))
    return sorted(
        sections,
        key=lambda section: "breaking change" not in section[0].casefold(),
    )


def note_items(body: str) -> Iterable[str]:
    for heading, lines in note_sections(body):
        if not lines:
            continue
        prefix = f"{heading}\n" if heading else ""
        yield "\n\n" + prefix + lines[0]
        yield from ("\n" + line for line in lines[1:])


def note_excerpt(body: str) -> str:
    items = list(note_items(body))
    full_text = "".join(items).lstrip("\n")
    if len(full_text) <= SECTION_LIMIT:
        return full_text

    lengths = accumulate(map(len, items))
    budget = SECTION_LIMIT - len(OMITTED) + 2
    excerpt = "".join(
        item
        for item, length in zip(items, lengths, strict=True)
        if length <= budget
    )
    return (excerpt + OMITTED).lstrip("\n")


def slack_message(repo: str, release: Release, kind: str) -> SlackMessage:
    title = f"{repo.split('/')[-1]} {release['tag_name']} · {kind} release"
    release_url = release["html_url"]
    excerpt = note_excerpt(release["body"] or "")
    blocks: list[dict[str, str | dict[str, str]]] = [
        {"type": "header", "text": {"type": "plain_text", "text": title}},
    ]
    if excerpt:
        blocks.append(
            {
                "type": "section",
                "text": {"type": "plain_text", "text": excerpt},
            }
        )
    blocks.append(
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"<{release_url}|Full release notes on GitHub>",
            },
        }
    )
    return {
        "text": "\n\n".join(filter(None, (title, excerpt, release_url))),
        "mrkdwn": False,
        "unfurl_links": False,
        "unfurl_media": False,
        "blocks": blocks,
    }


def github_api(endpoint: str, *flags: str) -> Any:
    env = os.environ.copy()
    env.pop("SLACK_RELEASE_WEBHOOK_URL", None)
    result = subprocess.run(
        ["gh", "api", endpoint, *flags],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            f"GitHub release lookup failed (exit {result.returncode})."
        )
    return json.loads(result.stdout)


def release_history(repo: str) -> Iterable[Release]:
    pages: list[list[Release]] = github_api(
        f"repos/{repo}/releases?per_page=100", "--paginate", "--slurp"
    )
    for page in pages:
        yield from page


def slack_webhook_path(webhook_url: str) -> str:
    url = urlsplit(webhook_url)
    if (
        url.scheme != "https"
        or url.netloc != "hooks.slack.com"
        or not url.path.startswith("/services/")
        or url.query
        or url.fragment
    ):
        raise ValueError(
            "SLACK_RELEASE_WEBHOOK_URL must be a Slack Incoming Webhook."
        )
    return url.path


def send_slack_request(
    connection: http.client.HTTPSConnection, path: str, message: SlackMessage
) -> None:
    connection.request(
        "POST",
        path,
        body=json.dumps(message).encode(),
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    response = connection.getresponse()
    if response.status != 200 or response.read(3) != b"ok":
        raise RuntimeError(
            f"Slack rejected the request (HTTP {response.status})."
        )


def post_to_slack(webhook_url: str, message: SlackMessage) -> None:
    path = slack_webhook_path(webhook_url)
    connection = http.client.HTTPSConnection(
        "hooks.slack.com", timeout=SLACK_TIMEOUT_SECONDS
    )
    try:
        send_slack_request(connection, path, message)
    except TimeoutError:
        raise RuntimeError(
            "Slack request timed out; delivery is unknown."
        ) from None
    except (OSError, http.client.HTTPException) as error:
        raise RuntimeError(
            f"Slack connection failed ({type(error).__name__}); "
            "delivery is unknown."
        ) from None
    finally:
        connection.close()


def report(summary: Path, result: str, preview: str = "") -> None:
    print(result)
    with summary.open("a", encoding="utf-8") as output:
        output.write(f"<p>{html.escape(result)}</p>\n")
        if preview:
            output.write(f"<pre>{html.escape(preview)}</pre>\n")


def notification_kind(repo: str, release: Release) -> tuple[str | None, str]:
    current = stable_version(release)
    if current is None:
        return None, "only published stable tags qualify"
    previous = previous_version(release, release_history(repo))
    if previous is None:
        return None, "no earlier stable release"
    return release_kind(current, previous), "no major or minor increase"


def notify(repo: str, release: Release, dry_run: bool, summary: Path) -> None:
    tag = release["tag_name"]
    kind, reason = notification_kind(repo, release)
    if kind is None:
        report(summary, f"{tag}: skipped ({reason}).")
        return
    message = slack_message(repo, release, kind)
    if dry_run:
        report(
            summary,
            f"{tag}: preview of {kind.lower()} release.",
            message["text"],
        )
        return
    deliver(tag, message, summary)


def deliver(tag: str, message: SlackMessage, summary: Path) -> None:
    webhook_url = os.environ.get("SLACK_RELEASE_WEBHOOK_URL")
    if not webhook_url:
        raise RuntimeError("SLACK_RELEASE_WEBHOOK_URL is not configured.")
    post_to_slack(webhook_url, message)
    report(summary, f"{tag}: Slack accepted the release notification.")


def published_release(repo: str, tag: str) -> Release:
    if TAG.fullmatch(tag) is None:
        raise ValueError(
            "Enter a stable release tag in vMAJOR.MINOR.PATCH format."
        )
    release: Release = github_api(
        f"repos/{repo}/releases/tags/{quote(tag, safe='')}"
    )
    return release


def release_request(repo: str, event: dict[str, Any]) -> tuple[Release, bool]:
    if os.environ["GITHUB_EVENT_NAME"] == "release":
        return event["release"], False
    inputs = event["inputs"]
    return published_release(repo, inputs["tag"]), inputs.get(
        "dry_run"
    ) not in (
        False,
        "false",
    )


def main() -> int:
    event = json.loads(
        Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8")
    )
    repo = os.environ["GITHUB_REPOSITORY"]
    summary = Path(os.environ["GITHUB_STEP_SUMMARY"])
    tag = event.get("release", event.get("inputs", {})).get(
        "tag_name"
    ) or event.get("inputs", {}).get("tag")
    try:
        release, dry_run = release_request(repo, event)
        notify(repo, release, dry_run, summary)
    except (ValueError, RuntimeError) as error:
        report(summary, f"{tag!r}: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
