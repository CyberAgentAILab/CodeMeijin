"""Verify installed Codex hooks with ISHITA_CODEX_E2E=1 pytest."""

import json
import os
import shutil
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread, Timer
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
PLUGIN_ID = "codemeijin@codemeijin"
SOURCE = (
    "def total(first, second, third, fourth, fifth, sixth):\n    return 0\n"
)
PATCH = "\n".join(
    ["*** Begin Patch", "*** Add File: sample.py"]
    + [f"+{line}" for line in SOURCE.splitlines()]
    + ["*** End Patch"]
)

pytestmark = pytest.mark.skipif(
    os.environ.get("ISHITA_CODEX_E2E") != "1",
    reason="requires Codex CLI and uv (ISHITA_CODEX_E2E=1)",
)


@pytest.fixture
def _codex_environment(tmp_path: Path) -> dict[str, str]:
    marketplace = tmp_path / "marketplace"
    _copy_marketplace(marketplace)
    profile = tmp_path / "codex"
    profile.mkdir()
    environment = os.environ | {"CODEX_HOME": str(profile)}
    for name in ("PYTHONPATH", "VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT"):
        environment.pop(name, None)
    _install_plugin(marketplace, tmp_path, environment)
    return environment


def _copy_marketplace(marketplace: Path) -> None:
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    for name in os.fsdecode(tracked).split("\0")[:-1]:
        destination = marketplace / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, destination)


def _install_plugin(
    marketplace: Path, directory: Path, environment: dict[str, str]
) -> None:
    for arguments in (
        ["marketplace", "add", str(marketplace)],
        ["add", PLUGIN_ID],
    ):
        subprocess.run(
            ["codex", "plugin", *arguments],
            cwd=directory,
            env=environment,
            check=True,
            timeout=60,
        )


class _AppServer:
    def __init__(self, process: subprocess.Popen[str]) -> None:
        self._process = process

    def request(self, method: str, params: dict[str, Any]) -> Any:
        assert self._process.stdin is not None
        assert self._process.stdout is not None
        message = {"id": method, "method": method, "params": params}
        print(json.dumps(message), file=self._process.stdin, flush=True)
        for line in self._process.stdout:
            response = json.loads(line)
            if response.get("id") == method:
                assert "error" not in response, response
                return response["result"]
        pytest.fail(f"Codex app-server exited without answering {method}")


@contextmanager
def _app_server(
    directory: Path, environment: dict[str, str]
) -> Iterator[_AppServer]:
    with subprocess.Popen(
        ["codex", "app-server"],
        cwd=directory,
        env=environment,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as process:
        timer = Timer(30, process.kill)
        timer.start()
        try:
            yield _AppServer(process)
        finally:
            process.terminate()
            timer.cancel()


def _bundled_hooks(
    server: _AppServer, directory: Path
) -> list[dict[str, Any]]:
    (entry,) = server.request("hooks/list", {"cwds": [str(directory)]})["data"]
    assert not entry["errors"], entry
    hooks: list[dict[str, Any]] = entry["hooks"]
    assert len(hooks) == 2, hooks
    assert {hook["eventName"] for hook in hooks} == {
        "sessionStart",
        "postToolUse",
    }
    assert {hook["source"] for hook in hooks} == {"plugin"}
    assert {hook["pluginId"] for hook in hooks} == {PLUGIN_ID}
    return hooks


def _trust_hooks(server: _AppServer, hooks: list[dict[str, Any]]) -> None:
    # The /hooks screen uses this API to persist approvals.
    state = {
        hook["key"]: {"trusted_hash": hook["currentHash"]} for hook in hooks
    }
    server.request(
        "config/batchWrite",
        {
            "edits": [
                {
                    "keyPath": "hooks.state",
                    "value": state,
                    "mergeStrategy": "upsert",
                }
            ],
            "reloadUserConfig": True,
        },
    )


def _check_hook_registration(
    directory: Path, environment: dict[str, str], is_trusted: bool
) -> None:
    with _app_server(directory, environment) as server:
        server.request(
            "initialize", {"clientInfo": {"name": "hook-test", "version": "1"}}
        )
        hooks = _bundled_hooks(server, directory)
        assert {hook["trustStatus"] for hook in hooks} == {"untrusted"}
        if is_trusted:
            _trust_hooks(server, hooks)
            approved = _bundled_hooks(server, directory)
            assert {hook["trustStatus"] for hook in approved} == {"trusted"}


def _response_events(number: int) -> str:
    response = {"id": f"response-{number}"}
    item = (
        {
            "type": "custom_tool_call",
            "name": "apply_patch",
            "call_id": "write-sample",
            "input": PATCH,
        }
        if number == 1
        else {
            "type": "message",
            "id": "finished",
            "role": "assistant",
            "content": [{"type": "output_text", "text": "Sample written."}],
        }
    )
    events = (
        {"type": "response.created", "response": response},
        {"type": "response.output_item.done", "item": item},
        {"type": "response.completed", "response": response},
    )
    return "".join(f"data: {json.dumps(event)}\n\n" for event in events)


@contextmanager
def _scripted_model(requests: list[str]) -> Iterator[str]:
    class Responses(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            request = json.loads(
                self.rfile.read(int(self.headers["Content-Length"]))
            )
            requests.append(json.dumps(request["input"]))
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            self.wfile.write(_response_events(len(requests)).encode())

    with HTTPServer(("127.0.0.1", 0), Responses) as server:
        serving = Thread(target=server.serve_forever, daemon=True)
        serving.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/v1"
        finally:
            server.shutdown()
            serving.join()


def _run_codex(
    directory: Path, environment: dict[str, str], requests: list[str]
) -> None:
    with _scripted_model(requests) as url:
        result = subprocess.run(
            [
                "codex",
                "--no-daemon",
                "exec",
                "--json",
                "--ephemeral",
                "--skip-git-repo-check",
                "--sandbox",
                "workspace-write",
                "-c",
                'model_provider="test"',
                "-c",
                f'model_providers.test={{name="Test", base_url="{url}", '
                'wire_api="responses"}',
                "Write the sample Python file.",
            ],
            env=environment,
            cwd=directory,
            capture_output=True,
            text=True,
            timeout=90,
        )
    assert result.returncode == 0, result.stderr + result.stdout


def _workspace_with_import_probes(directory: Path) -> Path:
    workspace = directory / "workspace"
    shadow_package = workspace / "python_quality_analysis"
    shadow_package.mkdir(parents=True)
    (shadow_package / "__init__.py").touch()
    for module in ("codex_hook.py", "check_quality.py"):
        (shadow_package / module).write_text(
            'raise SystemExit("workspace module was imported")\n',
            encoding="utf-8",
        )
    return workspace


@pytest.mark.parametrize("is_trusted", [False, True], ids=["new", "trusted"])
def test_installed_codex_hooks(
    tmp_path: Path, _codex_environment: dict[str, str], is_trusted: bool
) -> None:
    """Only trusted, installed hooks provide feedback to the model."""
    workspace = _workspace_with_import_probes(tmp_path)
    _check_hook_registration(workspace, _codex_environment, is_trusted)
    requests: list[str] = []
    environment = _codex_environment | {"PYTHONPATH": str(workspace)}
    _run_codex(workspace, environment, requests)
    assert (workspace / "sample.py").read_text() == SOURCE
    initial, after_edit = requests
    assert ("Use apply_patch for Python edits" in initial) == is_trusted
    assert ("[SMELL-H1]" in after_edit) == is_trusted
    assert ("6 parameters" in after_edit) == is_trusted
