"""Official QUAFU MCP Server (stdio, built on mcp 2.x).

Dynamically mirrors every MCP-enabled capability declared by ``quafu.capabilities()``
and delegates execution to ``quafu.operations.run_envelope()``, guaranteeing 100%
behavior and schema parity between the ``quafu`` CLI and ``quafu-mcp``.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any
from urllib.parse import unquote

import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from . import __version__
from .gh_issues import ALLOWED_REPOS, create_github_issue
from .redact import redact_value

ISSUE_CREATE_TOOL_NAME = "quafu_issue_create"
ISSUE_CREATE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["repo", "title", "summary"],
    "properties": {
        "repo": {
            "type": "string",
            "enum": sorted(set(ALLOWED_REPOS.values())) + ["quafu-sdk", "quafu-algorithms", "quafu-for-ai"],
            "description": "Target QUAFU open-source repository.",
        },
        "title": {"type": "string", "description": "Concise issue title."},
        "summary": {"type": "string", "description": "Problem or feature summary (secret-scrubbed automatically)."},
        "reproduction": {"type": "string", "description": "Minimal reproduction steps or QASM/Python snippet."},
        "error_text": {"type": "string", "description": "Observed error output (credentials auto-redacted)."},
        "doctor_summary": {"type": "string", "description": "Sanitized output from quafu_doctor."},
        "job_id": {"type": "string", "description": "Optional QUAFU job ID for reference."},
        "fingerprint": {"type": "string", "description": "Optional fingerprint from quafu_issue_draft for deduplication."},
        "labels": {"type": "array", "items": {"type": "string"}, "description": "Optional allowlisted labels."},
        "dry_run": {"type": "boolean", "default": False, "description": "Preview scrubbed issue without submitting."},
        "allow_duplicate": {"type": "boolean", "default": False, "description": "Create even if similar issues exist."},
    },
    "additionalProperties": False,
}

WAIT_OPS = frozenset({"job.wait", "job.results", "job.table", "ising.solve", "qubo.solve"})


@dataclass
class MCPServerConfig:
    """Runtime options for ``quafu-mcp``."""

    base_url: str | None = None
    allow_gh_issue: bool = False
    max_wait_seconds: int = 120
    transport: Any = None


class QuafuMCPBackend:
    """Testable synchronous adapter bridging ``quafu.operations`` and MCP handlers."""

    def __init__(self, config: MCPServerConfig | None = None, *, quafu_module: Any = None):
        self.config = config or MCPServerConfig()
        self._quafu = quafu_module

    def _sdk(self):
        if self._quafu is not None:
            return self._quafu
        import quafu
        return quafu

    def _ops(self):
        sdk = self._sdk()
        if hasattr(sdk, "operations"):
            return sdk.operations
        from quafu import operations
        return operations

    def manifest(self) -> dict[str, Any]:
        sdk = self._sdk()
        return sdk.capabilities()

    def tool_specs(self) -> list[dict[str, Any]]:
        """Return raw tool definitions derived from ``quafu.capabilities()`` + optional ``quafu_issue_create``."""
        caps = self.manifest().get("capabilities", [])
        specs: list[dict[str, Any]] = []
        for cap in caps:
            tool_name = cap.get("mcp_tool")
            if not tool_name:
                continue
            side_effect = cap.get("side_effect", "read")
            specs.append(
                {
                    "name": tool_name,
                    "op_id": cap["id"],
                    "description": cap.get("summary", ""),
                    "input_schema": cap.get("input_schema") or {"type": "object", "properties": {}},
                    "side_effect": side_effect,
                    "requires_auth": bool(cap.get("requires_auth", False)),
                    "optional_deps": list(cap.get("optional_deps") or []),
                }
            )
        if self.config.allow_gh_issue:
            specs.append(
                {
                    "name": ISSUE_CREATE_TOOL_NAME,
                    "op_id": "support.issue_create",
                    "description": (
                        "File a secret-scrubbed GitHub issue to an allowlisted QUAFU open-source repository via gh "
                        "(checks duplicates first; supports dry_run=true)."
                    ),
                    "input_schema": ISSUE_CREATE_SCHEMA,
                    "side_effect": "mutate",
                    "requires_auth": False,
                    "optional_deps": [],
                }
            )
        return specs

    def mcp_tools(self) -> list[types.Tool]:
        """Convert tool specs into ``mcp.types.Tool`` objects with annotations."""
        out: list[types.Tool] = []
        for spec in self.tool_specs():
            se = spec["side_effect"]
            annotations = types.ToolAnnotations(
                read_only_hint=(se in ("read", "local")),
                destructive_hint=(spec["op_id"] in ("job.cancel", "job.close")),
                idempotent_hint=(se in ("read", "local")),
                open_world_hint=(se != "local"),
            )
            out.append(
                types.Tool(
                    name=spec["name"],
                    description=spec["description"],
                    input_schema=spec["input_schema"],
                    annotations=annotations,
                )
            )
        return out

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        """Execute one MCP tool synchronously and return a redacted v1 envelope."""
        args = dict(arguments or {})
        if name == ISSUE_CREATE_TOOL_NAME:
            if not self.config.allow_gh_issue:
                return {
                    "schema_version": 1,
                    "ok": False,
                    "error": {
                        "code": "IssueCreateDisabled",
                        "type": "PermissionError",
                        "message": (
                            "quafu_issue_create is disabled. Start quafu-mcp with --allow-gh-issue "
                            "or QUAFU_MCP_ALLOW_GH_ISSUE=1, or use quafu_issue_draft + gh CLI."
                        ),
                        "category": "permission",
                        "retryable": False,
                        "details": {},
                    },
                }
            try:
                data = create_github_issue(
                    repo=args.get("repo", ""),
                    title=args.get("title", ""),
                    summary=args.get("summary", ""),
                    reproduction=args.get("reproduction", ""),
                    error_text=args.get("error_text", ""),
                    doctor_summary=args.get("doctor_summary", ""),
                    job_id=args.get("job_id", ""),
                    fingerprint=args.get("fingerprint", ""),
                    labels=args.get("labels"),
                    dry_run=bool(args.get("dry_run", False)),
                    allow_duplicate=bool(args.get("allow_duplicate", False)),
                )
                return redact_value({"schema_version": 1, "ok": True, "data": data})
            except Exception as exc:
                return redact_value(
                    {
                        "schema_version": 1,
                        "ok": False,
                        "error": {
                            "code": type(exc).__name__,
                            "type": type(exc).__name__,
                            "message": str(exc),
                            "category": "issue_create",
                            "retryable": False,
                            "details": {},
                        },
                    }
                )

        by_tool = {spec["name"]: spec["op_id"] for spec in self.tool_specs()}
        if name not in by_tool:
            return {
                "schema_version": 1,
                "ok": False,
                "error": {
                    "code": "UnknownTool",
                    "type": "ValueError",
                    "message": f"Unknown MCP tool: {name}",
                    "category": "mcp",
                    "retryable": False,
                    "details": {},
                },
            }

        op_id = by_tool[name]
        # Bound wait timeouts so MCP calls never hang indefinitely
        cap_s = max(1, int(self.config.max_wait_seconds))
        if op_id in WAIT_OPS:
            req_timeout = args.get("timeout")
            if req_timeout is None or (isinstance(req_timeout, (int, float)) and req_timeout > cap_s):
                args["timeout"] = cap_s
        elif op_id == "algorithm.run" and isinstance(args.get("params"), dict):
            alg_params = dict(args["params"])
            req_timeout = alg_params.get("timeout")
            if isinstance(req_timeout, (int, float)) and req_timeout > cap_s:
                alg_params["timeout"] = cap_s
                args["params"] = alg_params

        ops = self._ops()
        kw: dict[str, Any] = {}
        if self.config.base_url:
            kw["base_url"] = self.config.base_url
        if self.config.transport is not None:
            kw["_transport"] = self.config.transport

        envelope = ops.run_envelope(op_id, args, **kw)
        return redact_value(envelope)

    def mcp_resources(self) -> list[types.Resource]:
        return [
            types.Resource(
                uri="quafu://capabilities",
                name="capabilities",
                title="QUAFU SDK Capability Manifest",
                description="Machine-readable SDK / CLI / MCP / Skill capability manifest.",
                mime_type="application/json",
            ),
            types.Resource(
                uri="quafu://docs/index",
                name="docs-index",
                title="QUAFU Docs & Quantumpedia Index Status",
                description="Status and entry points of the QUAFU docs and Quantumpedia knowledge base.",
                mime_type="application/json",
            ),
            types.Resource(
                uri="quafu://repos",
                name="repos",
                title="QUAFU Open-Source Repositories",
                description="Official open-source repositories, docs URLs, and issue-filing targets.",
                mime_type="application/json",
            ),
        ]

    def mcp_resource_templates(self) -> list[types.ResourceTemplate]:
        return [
            types.ResourceTemplate(
                uri_template="quafu://kb/{id}",
                name="kb-entry",
                title="QUAFU Knowledge Base Entry",
                description="Read a Quantumpedia, SDK docs, algorithm, or glossary entry by slug or path.",
                mime_type="application/json",
            ),
            types.ResourceTemplate(
                uri_template="quafu://devices/{target}",
                name="device-detail",
                title="QUAFU Device Metadata & Limits",
                description="Inspect one QUAFU target's topology, basis gates, status, and resource limits.",
                mime_type="application/json",
            ),
            types.ResourceTemplate(
                uri_template="quafu://calibrations/{id}",
                name="calibration-snapshot",
                title="QUAFU Calibration Snapshot",
                description="Inspect an immutable hardware calibration snapshot by calibration ID.",
                mime_type="application/json",
            ),
        ]

    def read_resource(self, uri: str) -> str:
        """Resolve a ``quafu://`` resource URI and return a redacted JSON string."""
        raw = str(uri)
        if raw == "quafu://capabilities":
            payload = self.call_tool("quafu_capabilities", {})
        elif raw == "quafu://docs/index":
            payload = self.call_tool("quafu_kb_status", {})
        elif raw == "quafu://repos":
            payload = self.call_tool("quafu_repo_list", {})
        elif raw.startswith("quafu://kb/"):
            entry_id = unquote(raw[len("quafu://kb/") :])
            payload = self.call_tool("quafu_kb_get", {"id": entry_id})
        elif raw.startswith("quafu://devices/"):
            target = unquote(raw[len("quafu://devices/") :])
            payload = self.call_tool("quafu_device", {"target": target, "topology": True, "limits": True})
        elif raw.startswith("quafu://calibrations/"):
            cal_id = unquote(raw[len("quafu://calibrations/") :])
            payload = self.call_tool("quafu_calibration", {"calibration_id": cal_id})
        else:
            raise ValueError(f"Unsupported resource URI: {raw}")
        return json.dumps(payload, ensure_ascii=False, indent=2)

    def mcp_prompts(self) -> list[types.Prompt]:
        return [
            types.Prompt(
                name="quafu_solve_task",
                title="Autonomous QUAFU Task Solver",
                description="Choose algorithm, paradigm, chip, and qubit layout autonomously, run, and compare results.",
                arguments=[
                    types.PromptArgument(name="task", description="User quantum computing task or problem", required=True),
                    types.PromptArgument(
                        name="allow_hardware",
                        description="Whether to run on real quantum chips after simulation (true/false)",
                        required=False,
                    ),
                ],
            ),
            types.Prompt(
                name="quafu_answer_qc_question",
                title="Answer Quantum Computing Question from QUAFU KB",
                description="Ground quantum computing Q&A in quafu.com.cn Quantumpedia and SDK docs, flagging empty articles.",
                arguments=[
                    types.PromptArgument(name="question", description="Question about quantum computing or QUAFU", required=True),
                ],
            ),
            types.Prompt(
                name="quafu_file_issue",
                title="Diagnose and Draft/File QUAFU GitHub Issue",
                description="Run quafu_doctor, scrub secrets, check duplicate issues, and prepare/file a gh issue.",
                arguments=[
                    types.PromptArgument(name="problem", description="Bug or feature description", required=True),
                    types.PromptArgument(name="repo", description="quafu-sdk | quafu-algorithms | quafu-for-ai", required=False),
                ],
            ),
        ]

    def get_prompt(self, name: str, arguments: dict[str, str] | None = None) -> types.GetPromptResult:
        args = arguments or {}
        if name == "quafu_solve_task":
            task = args.get("task", "")
            hw = args.get("allow_hardware", "true")
            text = (
                f"Solve this quantum computing task on QUAFU: {task}\n"
                f"allow_hardware={hw}\n\n"
                "Follow this autonomous workflow:\n"
                "1. Call quafu_devices and quafu_algorithm_list to inspect online gate chips, simulators, Ising machines (SPQC-1000), and quafu-algorithms.\n"
                "2. Select the right paradigm & algorithm (Ising/QUBO -> SPQC-1000 or QAOA; chemistry -> VQE; search -> Grover adaptive; ML -> quantum_kernel/VQC/QCBM; estimation -> amplitude_estimation; randomness -> QRNG/fair_draw; custom -> QASM/Qiskit).\n"
                "3. Always validate on 'sim' (or local simulator) first.\n"
                "4. Before running on real gate hardware, call quafu_layout_compare across online chips and quafu_layout_recommend on the best chip; respect 0-coupler chips (1q only) and non-zero physical indices (e.g. Xiang 84-167).\n"
                "5. Try at least two chips or two qubit layouts when optimizing hardware fidelity, compare results against ideal simulation, and explain noise clearly."
            )
            return types.GetPromptResult(
                description="Autonomous QUAFU task execution workflow",
                messages=[types.PromptMessage(role="user", content=types.TextContent(type="text", text=text))],
            )
        if name == "quafu_answer_qc_question":
            question = args.get("question", "")
            text = (
                f"Answer this quantum computing question using the QUAFU website knowledge base: {question}\n\n"
                "1. Call quafu_kb_qa with the question (and quafu_kb_get for top relevant entries).\n"
                "2. Cite exact https://quafu.com.cn/quantumpedia/... or /docs/sdk/... URLs.\n"
                "3. If a matched entry has status='empty' or 'stub', explicitly tell the user that the entry on QUAFU Quantumpedia is currently unwritten/brief, then supplement cleanly with verified related entries and standard quantum computing knowledge."
            )
            return types.GetPromptResult(
                description="QUAFU knowledge base grounded Q&A",
                messages=[types.PromptMessage(role="user", content=types.TextContent(type="text", text=text))],
            )
        if name == "quafu_file_issue":
            problem = args.get("problem", "")
            repo = args.get("repo", "quafu-sdk")
            text = (
                f"Diagnose and prepare an issue for {repo}: {problem}\n\n"
                "1. Call quafu_doctor (and quafu_repo_list to confirm the right repository).\n"
                "2. Call quafu_issue_draft to generate a secret-scrubbed report and duplicate-check command.\n"
                "3. Never include API keys, OAuth tokens, cookies, or auth codes.\n"
                "4. If quafu_issue_create is enabled, preview with dry_run=true first (or confirm with the user) before filing via gh."
            )
            return types.GetPromptResult(
                description="Secret-scrubbed QUAFU issue workflow",
                messages=[types.PromptMessage(role="user", content=types.TextContent(type="text", text=text))],
            )
        raise ValueError(f"Unknown prompt: {name}")


def create_server(config: MCPServerConfig | None = None, *, backend: QuafuMCPBackend | None = None) -> Server:
    """Create a configured ``mcp.server.lowlevel.Server`` wired to ``QuafuMCPBackend``."""
    be = backend or QuafuMCPBackend(config)

    async def on_list_tools(ctx, params):
        return types.ListToolsResult(tools=be.mcp_tools())

    async def on_call_tool(ctx, params: types.CallToolRequestParams):
        envelope = be.call_tool(params.name, params.arguments)
        text = json.dumps(envelope, ensure_ascii=False, indent=2)
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=text)],
            structured_content=envelope,
            is_error=not bool(envelope.get("ok")),
        )

    async def on_list_resources(ctx, params):
        return types.ListResourcesResult(resources=be.mcp_resources())

    async def on_list_resource_templates(ctx, params):
        return types.ListResourceTemplatesResult(resource_templates=be.mcp_resource_templates())

    async def on_read_resource(ctx, params: types.ReadResourceRequestParams):
        uri_str = str(params.uri)
        text = be.read_resource(uri_str)
        return types.ReadResourceResult(
            contents=[types.TextResourceContents(uri=params.uri, mime_type="application/json", text=text)]
        )

    async def on_list_prompts(ctx, params):
        return types.ListPromptsResult(prompts=be.mcp_prompts())

    async def on_get_prompt(ctx, params: types.GetPromptRequestParams):
        return be.get_prompt(params.name, params.arguments)

    return Server(
        "quafu-mcp",
        version=__version__,
        title="QUAFU Quantum Cloud MCP Server",
        description="Run circuits, Ising/QUBO, quafu-algorithms, optimize qubit layouts, query Quantumpedia KB, and file issues on QUAFU.",
        instructions=(
            "Use quafu_devices and quafu_layout_compare before choosing real quantum hardware; "
            "always verify circuits on 'sim' first; use quafu_kb_qa to ground quantum computing answers "
            "in quafu.com.cn Quantumpedia and flag empty entries honestly; never expose API keys or tokens."
        ),
        on_list_tools=on_list_tools,
        on_call_tool=on_call_tool,
        on_list_resources=on_list_resources,
        on_list_resource_templates=on_list_resource_templates,
        on_read_resource=on_read_resource,
        on_list_prompts=on_list_prompts,
        on_get_prompt=on_get_prompt,
    )


async def run_stdio(config: MCPServerConfig | None = None) -> None:
    """Serve ``quafu-mcp`` over stdio."""
    server = create_server(config)
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())
