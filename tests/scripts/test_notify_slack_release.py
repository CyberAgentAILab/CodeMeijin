import http.client
import importlib.util
import json
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[2] / "scripts/notify_slack_release.py"
)
spec = importlib.util.spec_from_file_location("notify_slack_release", SCRIPT)
assert spec is not None and spec.loader is not None
notifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(notifier)

type ReleasePayload = dict[str, str | int | bool | None]

REPO = "CyberAgentAILab/CodeMeijin"
WEBHOOK = "https://hooks.slack.com/services/test/channel/token"


def release(
    tag: str,
    published_at: str = "2026-12-04T12:00:00Z",
    *,
    release_id: int = 2,
    body: str | None = None,
) -> ReleasePayload:
    return {
        "id": release_id,
        "tag_name": tag,
        "published_at": published_at,
        "draft": False,
        "prerelease": False,
        "body": body,
        "html_url": f"https://github.com/{REPO}/releases/tag/{tag}",
    }


@pytest.mark.parametrize(
    ("tag", "expected"),
    [
        ("v11.0.0", "Major"),
        ("v10.10.0", "Minor"),
        ("v10.9.1", None),
        ("v10.9.0", None),
        ("v9.99.0", None),
    ],
)
def test_release_kind(tag: str, expected: str | None) -> None:
    version = notifier.stable_version(release(tag))
    assert version is not None
    assert notifier.release_kind(version, (10, 9, 0)) == expected


@pytest.mark.parametrize(
    "candidate",
    [
        release("v11.0.0-rc.1"),
        release("v11.0.0") | {"draft": True},
        release("v11.0.0") | {"prerelease": True},
        release("v010.9.0"),
        release("10.9.0"),
        release("v10.9.0", published_at=""),
    ],
)
def test_only_published_stable_tags_qualify(
    candidate: ReleasePayload,
) -> None:
    assert notifier.stable_version(candidate) is None


def test_history_uses_all_pages_and_original_publication_time() -> None:
    current = release("v11.0.1")
    pages = [
        [
            release("v12.0.0", "2026-12-05T12:00:00Z", release_id=5),
            current,
            release("v10.6.3", "2026-12-03T12:00:00Z", release_id=4),
        ],
        [
            release("v11.0.0", "2026-12-02T12:00:00Z", release_id=3),
            release("v13.0.0-rc.1", "2026-12-02T12:00:00Z", release_id=1),
        ],
    ]
    with patch.object(notifier, "github_api", return_value=pages) as api:
        previous = notifier.previous_version(
            current, notifier.release_history(REPO)
        )

    api.assert_called_once_with(
        f"repos/{REPO}/releases?per_page=100", "--paginate", "--slurp"
    )
    assert previous == (11, 0, 0)
    assert notifier.release_kind((11, 0, 1), previous) is None


def test_first_stable_release_has_no_baseline() -> None:
    current = release("v1.0.0")
    assert notifier.previous_version(current, [current]) is None


def test_message_prioritizes_breaking_changes_and_keeps_mentions_literal() -> (
    None
):
    current = release(
        "v11.0.0",
        body=(
            "## [11.0.0](https://github.com/example/compare)\n"
            "### New Features\n"
            "* New check ([#1](https://github.com/example/issues/1))\n"
            f"* {'x' * notifier.SECTION_LIMIT}\n"
            "### ⚠ BREAKING CHANGES\n"
            "* Rename a flag <!channel>\n"
        ),
    )

    message = notifier.slack_message(REPO, current, "Major")

    assert message["mrkdwn"] is False
    details = message["blocks"][1]["text"]
    assert isinstance(details, dict)
    assert details["type"] == "plain_text"
    assert details["text"] == (
        "⚠ BREAKING CHANGES\n• Rename a flag <!channel>\n\n"
        "New Features\n• New check (#1)" + notifier.OMITTED
    )
    assert len(details["text"]) <= notifier.SECTION_LIMIT
    assert current["html_url"] in message["text"]


def test_empty_notes_still_link_to_release() -> None:
    current = release("v11.0.0")
    message = notifier.slack_message(REPO, current, "Major")

    assert len(message["blocks"]) == 2
    assert current["html_url"] in message["text"]


@pytest.fixture
def slack_connection() -> Iterator[Mock]:
    connection = Mock()
    with patch.object(http.client, "HTTPSConnection", return_value=connection):
        yield connection


def test_slack_accepts_json(slack_connection: Mock) -> None:
    slack_connection.getresponse.return_value.status = 200
    slack_connection.getresponse.return_value.read.return_value = b"ok"
    message = notifier.slack_message(REPO, release("v11.0.0"), "Major")

    notifier.post_to_slack(WEBHOOK, message)

    request = slack_connection.request.call_args
    assert request.args == ("POST", "/services/test/channel/token")
    assert json.loads(request.kwargs["body"]) == message


@pytest.mark.parametrize("status, body", [(200, b"no"), (403, b"no")])
def test_slack_rejection(
    status: int, body: bytes, slack_connection: Mock
) -> None:
    slack_connection.getresponse.return_value.status = status
    slack_connection.getresponse.return_value.read.return_value = body
    message = notifier.slack_message(REPO, release("v11.0.0"), "Major")

    with pytest.raises(RuntimeError, match=f"HTTP {status}"):
        notifier.post_to_slack(WEBHOOK, message)


def test_ambiguous_timeout_is_reported_without_retry() -> None:
    connection = Mock()
    connection.getresponse.side_effect = TimeoutError

    with patch.object(http.client, "HTTPSConnection", return_value=connection):
        message = notifier.slack_message(REPO, release("v11.0.0"), "Major")
        with pytest.raises(RuntimeError, match="delivery is unknown"):
            notifier.post_to_slack(WEBHOOK, message)

    connection.request.assert_called_once()
    connection.close.assert_called_once()


@pytest.fixture
def actions_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, Path]:
    event = tmp_path / "event.json"
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    monkeypatch.setenv("GITHUB_REPOSITORY", REPO)
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setenv("SLACK_RELEASE_WEBHOOK_URL", WEBHOOK)
    return event, summary


def test_manual_dry_run_previews_without_posting(
    actions_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    event, summary = actions_files
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    event.write_text(
        json.dumps({"inputs": {"tag": "v10.6.0", "dry_run": "true"}})
    )
    current = release("v10.6.0", body="* Fix <unsafe> & preserve text.")
    previous = release("v10.5.0", "2026-12-02T12:00:00Z", release_id=1)

    with (
        patch.object(
            notifier, "github_api", side_effect=[current, [[previous]]]
        ),
        patch.object(notifier, "post_to_slack") as post,
    ):
        assert notifier.main() == 0

    post.assert_not_called()
    assert "preview of minor release" in summary.read_text()
    assert "Fix &lt;unsafe&gt; &amp; preserve text." in summary.read_text()


@pytest.mark.parametrize("send_fails", [False, True])
def test_publication_event_sends_only_the_new_release(
    send_fails: bool,
    actions_files: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    event, summary = actions_files
    monkeypatch.setenv("GITHUB_EVENT_NAME", "release")
    current = release("v11.0.0")
    previous = release("v10.9.0", "2026-12-02T12:00:00Z", release_id=1)
    event.write_text(json.dumps({"release": current}))
    failure = RuntimeError("Slack request timed out") if send_fails else None

    with (
        patch.object(notifier, "release_history", return_value=[previous]),
        patch.object(notifier, "post_to_slack", side_effect=failure) as post,
    ):
        assert notifier.main() == int(send_fails)

    post.assert_called_once_with(
        WEBHOOK, notifier.slack_message(REPO, current, "Major")
    )
    assert (
        "Slack request timed out" if send_fails else "Slack accepted"
    ) in summary.read_text()
