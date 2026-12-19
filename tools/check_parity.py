#!/usr/bin/env python3
"""Automated 4-way parity verifier for QUAFU: SDK <-> CLI <-> MCP <-> Skill.

Checks:
1. Every capability in ``quafu.capabilities()`` maps to a real ``quafu`` CLI subcommand path.
2. Every MCP-enabled capability is dynamically registered in ``QuafuMCPBackend.tool_specs()``.
3. Every ``skill_ref`` exists under ``skills/quafu/`` and is referenced by ``skills/quafu/SKILL.md``.
4. Every ``quafu-algorithms`` algorithm (all 9 families) is exposed via ``algorithm.list`` and documented in Skill.
5. Version parity across ``.claude-plugin/plugin.json``, ``pyproject.toml``, and ``src/quafu_mcp/__init__.py``.

Usage:
    python3 tools/check_parity.py [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "quafu"
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

EXPECTED_ALGORITHMS = (
    "vqe",
    "qaoa",
    "grover_adaptive",
    "quantum_kernel",
    "vqc",
    "qcbm",
    "amplitude_estimation",
    "qrng",
    "fair_draw",
    "deutsch",
)


def _walk_parser_paths(parser, prefix: tuple[str, ...] = ()) -> set[tuple[str, ...]]:
    """Collect every command and subcommand path registered on an argparse.ArgumentParser."""
    paths: set[tuple[str, ...]] = set()
    if prefix:
        paths.add(prefix)
    for action in getattr(parser, "_actions", ()):
        if isinstance(action, argparse._SubParsersAction):
            for name, subparser in action.choices.items():
                paths.update(_walk_parser_paths(subparser, prefix + (name,)))
    return paths


def _read_pyproject_version() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'(?m)^version\s*=\s*"([^"]+)"', text)
    return m.group(1) if m else ""


def check_parity() -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    import quafu
    from quafu import cli as quafu_cli
    from quafu import operations as quafu_ops
    from quafu_mcp import __version__ as mcp_version
    from quafu_mcp.server import MCPServerConfig, QuafuMCPBackend

    manifest = quafu.capabilities()
    caps = manifest.get("capabilities") or []
    if not caps:
        errors.append("quafu.capabilities() returned an empty capability list")

    # 1. CLI parser parity
    parser = quafu_cli.build_parser()
    cli_paths = _walk_parser_paths(parser)
    for cap in caps:
        cid = cap.get("id", "<missing-id>")
        cpath = tuple(cap.get("cli_path") or ())
        if not cpath:
            errors.append(f"Capability {cid} has empty cli_path")
        elif cpath not in cli_paths:
            errors.append(f"Capability {cid} declares cli_path={list(cpath)} not found in quafu.cli.build_parser()")

    # 2. MCP tool parity
    backend = QuafuMCPBackend(MCPServerConfig(allow_gh_issue=True), quafu_module=quafu)
    mcp_tools = {spec["name"]: spec for spec in backend.tool_specs()}
    for cap in caps:
        cid = cap.get("id", "<missing-id>")
        tool = cap.get("mcp_tool")
        if tool is not None and tool not in mcp_tools:
            errors.append(f"Capability {cid} declares mcp_tool={tool!r} not registered in quafu-mcp")

    # Verify host-gated quafu_issue_create is hidden by default and present when enabled
    default_backend = QuafuMCPBackend(MCPServerConfig(allow_gh_issue=False), quafu_module=quafu)
    default_names = {s["name"] for s in default_backend.tool_specs()}
    if "quafu_issue_create" in default_names:
        errors.append("quafu_issue_create must NOT be registered when allow_gh_issue=False")
    if "quafu_issue_create" not in mcp_tools:
        errors.append("quafu_issue_create must be registered when allow_gh_issue=True")

    # 3. Skill documentation parity
    skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    linked_refs = set(re.findall(r"\]\((references/[^)]+)\)", skill_md))
    for cap in caps:
        cid = cap.get("id", "<missing-id>")
        ref = cap.get("skill_ref")
        if not ref:
            errors.append(f"Capability {cid} is missing skill_ref")
            continue
        ref_path = SKILL_DIR / ref
        if not ref_path.exists():
            errors.append(f"Capability {cid} skill_ref={ref!r} does not exist under skills/quafu/")
        elif ref not in linked_refs:
            errors.append(f"Capability {cid} skill_ref={ref!r} is not linked from skills/quafu/SKILL.md")

    # 4. quafu-algorithms catalog parity
    algo_env = quafu_ops.run_envelope("algorithm.list", {})
    if not algo_env.get("ok"):
        errors.append(f"algorithm.list failed: {algo_env.get('error')}")
    else:
        listed = {
            item["name"] if isinstance(item, dict) else str(item)
            for item in (algo_env.get("data", {}).get("algorithms") or [])
        }
        algo_doc = (SKILL_DIR / "references" / "algorithms-lib.md").read_text(encoding="utf-8")
        for alg in EXPECTED_ALGORITHMS:
            if alg not in listed:
                errors.append(f"Algorithm {alg!r} missing from quafu algorithm.list")
            if alg not in algo_doc:
                errors.append(f"Algorithm {alg!r} missing from skills/quafu/references/algorithms-lib.md")

    # 5. Version parity across quafu-for-ai manifests
    plugin_ver = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")).get("version", "")
    pyproject_ver = _read_pyproject_version()
    if not (plugin_ver and plugin_ver == pyproject_ver == mcp_version):
        errors.append(
            f"Version mismatch in quafu-for-ai: plugin.json={plugin_ver!r}, "
            f"pyproject.toml={pyproject_ver!r}, quafu_mcp={mcp_version!r}"
        )

    return {
        "ok": len(errors) == 0,
        "sdk_version": getattr(quafu, "__version__", ""),
        "quafu_for_ai_version": plugin_ver,
        "capability_count": len(caps),
        "cli_leaf_paths": len(cli_paths),
        "mcp_tool_count": len(default_names),
        "mcp_tool_count_with_gh_issue": len(mcp_tools),
        "errors": errors,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify SDK <-> CLI <-> MCP <-> Skill parity.")
    ap.add_argument("--json", action="store_true", help="Print machine-readable JSON result.")
    args = ap.parse_args(argv)
    report = check_parity()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        status = "PASS" if report["ok"] else "FAIL"
        print(
            f"[{status}] SDK={report['sdk_version']} quafu-for-ai={report['quafu_for_ai_version']} "
            f"capabilities={report['capability_count']} mcp_tools={report['mcp_tool_count']}"
        )
        for w in report["warnings"]:
            print(f"  WARN: {w}")
        for e in report["errors"]:
            print(f"  ERR:  {e}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
