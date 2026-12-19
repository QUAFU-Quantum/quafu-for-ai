"""CLI entry point for ``quafu-mcp``."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys

from . import __version__
from .server import MCPServerConfig, QuafuMCPBackend, run_stdio


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="quafu-mcp",
        description="Official QUAFU Quantum Cloud MCP Server (stdio).",
    )
    p.add_argument("--version", action="version", version=f"quafu-mcp {__version__}")
    p.add_argument("--base-url", default=None, help="Override QUAFU platform base URL.")
    p.add_argument(
        "--allow-gh-issue",
        action="store_true",
        default=os.environ.get("QUAFU_MCP_ALLOW_GH_ISSUE", "").strip().lower() in ("1", "true", "yes"),
        help="Enable host-gated quafu_issue_create tool (or set QUAFU_MCP_ALLOW_GH_ISSUE=1).",
    )
    p.add_argument(
        "--max-wait-seconds",
        type=int,
        default=120,
        help="Maximum wait timeout (seconds) for blocking MCP calls (default: 120).",
    )
    p.add_argument(
        "--list-tools",
        action="store_true",
        help="Print registered MCP tools as JSON and exit (for inspection and CI parity checks).",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = MCPServerConfig(
        base_url=args.base_url,
        allow_gh_issue=bool(args.allow_gh_issue),
        max_wait_seconds=max(1, int(args.max_wait_seconds)),
    )
    if args.list_tools:
        be = QuafuMCPBackend(config)
        print(
            json.dumps(
                {
                    "server": "quafu-mcp",
                    "version": __version__,
                    "tools": be.tool_specs(),
                    "resources": [r.model_dump(mode="json", exclude_none=True) for r in be.mcp_resources()],
                    "resource_templates": [
                        r.model_dump(mode="json", exclude_none=True) for r in be.mcp_resource_templates()
                    ],
                    "prompts": [p.model_dump(mode="json", exclude_none=True) for p in be.mcp_prompts()],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    try:
        asyncio.run(run_stdio(config))
        return 0
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
