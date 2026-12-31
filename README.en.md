# QUAFU for AI: Unified Skill, MCP Server, and CLI Hub

[中文](README.md)

QUAFU for AI connects AI agents to the **QuafuMind** quantum programming framework.

`QUAFU-Quantum/quafu-for-ai` (formerly `quafu-skill`) is the unified AI agent ecosystem repository for the [QUAFU Quantum Computing Cloud Platform](https://quafu.com.cn).

Driven by a single source of truth (`quafu-sdk`'s `capabilities.json` and shared `quafu.operations` layer), it guarantees 4-way parity across **Python SDK ↔ `quafu` CLI ↔ `quafu-mcp` ↔ `skills/quafu` Skill**:

- **Agent Skill (`skills/quafu/`)**: Autonomous workflow for selecting quantum paradigms and algorithms (`quafu-sdk`, `quafu.qiskit`, `quafu-algorithms`, Ising/QUBO), comparing superconducting chips and physical qubit layouts (including non-zero physical indices such as `Xiang` `84–167` and zero-coupler devices such as `Dongling`), answering quantum computing questions from the public `quafu.com.cn` knowledge base, checking official docs, filing secret-scrubbed GitHub issues via `gh`, and generating offline interactive result pages.
- **Official MCP Server (`src/quafu_mcp/`, `quafu-mcp`)**: Built on the official Python `mcp` 2.x SDK (stdio), dynamically registering all MCP tools, resources, and prompts directly from `quafu.capabilities()`.
- **Official CLI Guide (`docs/CLI.md`)**: Points directly to `quafu-sdk`'s zero-dependency `quafu` CLI with machine-readable `--json` envelopes.
- **Team Parity Workflow (`docs/TEAM_WORKFLOW.md` + `tools/check_parity.py`)**: Automated CI check enforcing that every new SDK or subpackage capability ships simultaneously across CLI, MCP, and Skill.

## Installation

```bash
# 1. SDK + full zero-dependency `quafu` CLI
uv pip install quafu-sdk
uv pip install "quafu-sdk[qiskit]"

# 2. Official MCP Server (Python 3.11+)
uv pip install quafu-for-ai
quafu-mcp --list-tools

# 3. Skill plugins & agent installs
claude plugin install quafu --marketplace QUAFU-Quantum/quafu-for-ai
codex plugin marketplace add QUAFU-Quantum/quafu-for-ai && codex plugin add quafu@quafu
npx skills add QUAFU-Quantum/quafu-for-ai -g -y    # Qwen Code / Kimi Code / OpenCode / Mimo Code
# WorkBuddy desktop: upload dist/workbuddy/quafu.zip under Skills -> Add Skill -> Upload
```

See [docs/CLI.md](docs/CLI.md), [docs/MCP.md](docs/MCP.md), and [docs/TEAM_WORKFLOW.md](docs/TEAM_WORKFLOW.md) for full configuration and team governance details.

## License

MIT
