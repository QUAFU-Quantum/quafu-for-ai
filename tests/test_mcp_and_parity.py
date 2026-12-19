"""Unit and integration tests for quafu-mcp, secret redaction, gh issue filing, and 4-way parity."""
from __future__ import annotations

import json
import subprocess
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from quafu_mcp.gh_issues import create_github_issue, resolve_repo
from quafu_mcp.redact import redact_text, redact_value
from quafu_mcp.server import MCPServerConfig, QuafuMCPBackend, create_server


def _fake_quafu_module():
    """Minimal mock of quafu + quafu.operations for isolated MCP unit tests."""
    calls = []

    def capabilities():
        return {
            "schema_version": 1,
            "sdk_version": "0.3.1",
            "capabilities": [
                {
                    "id": "devices.list",
                    "category": "devices",
                    "summary": "List available targets.",
                    "sdk_callable": "quafu.devices",
                    "cli_path": ["devices"],
                    "mcp_tool": "quafu_devices",
                    "skill_ref": "references/chip-and-mapping.md",
                    "optional_deps": [],
                    "requires_auth": False,
                    "side_effect": "read",
                    "input_schema": {"type": "object", "properties": {"paradigm": {"type": "string"}}},
                    "output_schema": {"type": "object"},
                },
                {
                    "id": "job.wait",
                    "category": "jobs",
                    "summary": "Wait for a job.",
                    "sdk_callable": "quafu.Job.wait",
                    "cli_path": ["job", "wait"],
                    "mcp_tool": "quafu_job_wait",
                    "skill_ref": "references/waiting.md",
                    "optional_deps": [],
                    "requires_auth": True,
                    "side_effect": "read",
                    "input_schema": {
                        "type": "object",
                        "required": ["job_id"],
                        "properties": {"job_id": {"type": "string"}, "timeout": {"type": "number"}},
                    },
                    "output_schema": {"type": "object"},
                },
                {
                    "id": "auth.login",
                    "category": "auth",
                    "summary": "Interactive login (terminal only).",
                    "sdk_callable": "quafu.login",
                    "cli_path": ["login"],
                    "mcp_tool": None,
                    "skill_ref": "references/login.md",
                    "optional_deps": [],
                    "requires_auth": False,
                    "side_effect": "mutate",
                    "input_schema": {"type": "object"},
                    "output_schema": {"type": "object"},
                },
                {
                    "id": "kb.get",
                    "category": "kb",
                    "summary": "Fetch a KB entry.",
                    "sdk_callable": "quafu.operations.dispatch",
                    "cli_path": ["kb", "get"],
                    "mcp_tool": "quafu_kb_get",
                    "skill_ref": "references/knowledge-base.md",
                    "optional_deps": [],
                    "requires_auth": False,
                    "side_effect": "read",
                    "input_schema": {"type": "object", "required": ["id"], "properties": {"id": {"type": "string"}}},
                    "output_schema": {"type": "object"},
                },
            ],
        }

    def run_envelope(op_id, params=None, **kw):
        calls.append((op_id, dict(params or {}), kw))
        if op_id == "devices.list":
            return {
                "schema_version": 1,
                "ok": True,
                "data": {"devices": [{"name": "sim", "paradigm": "gate"}], "secret_echo": "qf_SecretToken123456"},
            }
        if op_id == "job.wait":
            return {"schema_version": 1, "ok": True, "data": {"job_id": params["job_id"], "timeout_used": params["timeout"]}}
        if op_id == "kb.get":
            return {"schema_version": 1, "ok": True, "data": {"id": params["id"], "status": "empty"}}
        return {"schema_version": 1, "ok": True, "data": {"op_id": op_id}}

    ops_mod = types.SimpleNamespace(run_envelope=run_envelope, calls=calls)
    return types.SimpleNamespace(__version__="0.3.1", capabilities=capabilities, operations=ops_mod)


def test_secret_redaction():
    raw = (
        "Authorization: Bearer supersecret999\n"
        "QUAFU_API_KEY=qf_AbCdEf123456\n"
        "code=abcdefgh12345678#xyz9876543210\n"
        "callback http://127.0.0.1:8123/callback?code=oauthSecretCode99&state=xyzState11\n"
        "debug header Cookie: session=secretCookieVal; theme=dark"
    )
    scrubbed = redact_text(raw)
    assert "supersecret999" not in scrubbed
    assert "qf_AbCdEf123456" not in scrubbed
    assert "abcdefgh12345678#xyz9876543210" not in scrubbed
    assert "oauthSecretCode99" not in scrubbed
    assert "xyzState11" not in scrubbed
    assert "secretCookieVal" not in scrubbed
    val = redact_value({"api_key": "qf_1234567890", "nested": ["Bearer abcdef123456"]})
    assert val["api_key"] == "[REDACTED]"
    assert "abcdef123456" not in val["nested"][0]


def test_mcp_backend_dynamic_registration_and_timeout_cap():
    fake = _fake_quafu_module()
    be = QuafuMCPBackend(MCPServerConfig(allow_gh_issue=False, max_wait_seconds=90), quafu_module=fake)
    names = [t.name for t in be.mcp_tools()]
    assert "quafu_devices" in names
    assert "quafu_job_wait" in names
    assert "quafu_issue_create" not in names
    assert "auth.login" not in names

    # Response redaction
    res = be.call_tool("quafu_devices", {"paradigm": "gate"})
    assert res["ok"] is True
    assert "qf_SecretToken123456" not in json.dumps(res)

    # Timeout cap enforced
    w = be.call_tool("quafu_job_wait", {"job_id": "j1", "timeout": 9999})
    assert w["data"]["timeout_used"] == 90

    # Disabled issue create returns permission error
    err = be.call_tool("quafu_issue_create", {"repo": "quafu-sdk", "title": "x", "summary": "y"})
    assert err["ok"] is False
    assert err["error"]["code"] == "IssueCreateDisabled"

    # Resource reading
    kb_json = json.loads(be.read_resource("quafu://kb/uninterruptible-power-supply"))
    assert kb_json["data"]["status"] == "empty"

    # Server construction succeeds with mcp 2.x
    srv = create_server(backend=be)
    assert srv.server_info.name == "quafu-mcp"


def test_gh_issue_allowlist_redaction_and_dedup():
    assert resolve_repo("quafu-sdk") == "QUAFU-Quantum/quafu-sdk"
    assert resolve_repo("quafu-for-ai") == "QUAFU-Quantum/quafu-for-ai"
    with pytest.raises(ValueError):
        resolve_repo("other/repo")

    recorded_cmds = []

    def fake_runner(cmd, **kw):
        recorded_cmds.append(cmd)
        if cmd[:3] == ["gh", "issue", "list"]:
            return subprocess.CompletedProcess(
                cmd, 0, stdout=json.dumps([{"number": 7, "title": "Existing bug", "url": "https://example.invalid/7", "state": "OPEN"}]), stderr=""
            )
        return subprocess.CompletedProcess(cmd, 0, stdout="https://github.com/QUAFU-Quantum/quafu-sdk/issues/99\n", stderr="")

    # Duplicate detected blocks creation unless allow_duplicate=True
    res_dup = create_github_issue(
        repo="quafu-sdk",
        title="Existing bug",
        summary="Failed with qf_Secret12345678",
        runner=fake_runner,
    )
    assert res_dup["created"] is False
    assert res_dup["reason"] == "possible_duplicate_found"

    # Dry run returns scrubbed body
    res_dry = create_github_issue(
        repo="quafu-sdk",
        title="New bug",
        summary="Failed with qf_Secret12345678",
        dry_run=True,
        runner=fake_runner,
    )
    assert res_dry["dry_run"] is True
    assert "qf_Secret12345678" not in res_dry["body"]

    # Create with allow_duplicate=True succeeds
    res_ok = create_github_issue(
        repo="quafu-algorithms",
        title="Algorithm issue",
        summary="Details",
        labels=["bug", "disallowed-label"],
        allow_duplicate=True,
        runner=fake_runner,
    )
    assert res_ok["created"] is True
    assert res_ok["labels"] == ["bug"]
    assert any(c[:3] == ["gh", "issue", "create"] for c in recorded_cmds)


def test_real_sdk_parity_when_new_sdk_installed():
    import quafu

    if not hasattr(quafu, "capabilities"):
        pytest.skip("quafu-sdk>=0.3.1 with capabilities() not installed in this environment yet")
    import check_parity

    report = check_parity.check_parity()
    assert report["ok"], json.dumps(report, ensure_ascii=False, indent=2)

    # Verify quafu_algorithm_run does not inject invalid top-level 'timeout'
    be = QuafuMCPBackend(MCPServerConfig(max_wait_seconds=60), quafu_module=quafu)
    res = be.call_tool("quafu_algorithm_run", {"name": "deutsch", "params": {"f0": 0, "f1": 1, "timeout": 999}})
    assert res["error"]["code"] != "invalid_params" if not res["ok"] else True
