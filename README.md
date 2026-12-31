# QUAFU for AI：统一承载 Skill、MCP 与 CLI 指南

[English](README.en.md)

QUAFU for AI 为 **QuafuMind** 智能量子编程框架提供 AI 智能体接入工具。

`QUAFU-Quantum/quafu-for-ai`（原 `quafu-skill`）是 [QUAFU 量子计算云平台](https://quafu.com.cn) 面向 AI Agent（Claude Code、Codex、OpenCode / Mimo Code、Cursor、WorkBuddy 等）的统一接入仓库。

它以 **`quafu-sdk` 的统一操作层与能力清单（`capabilities.json`）** 为单一真相源，确保 **Python SDK ↔ `quafu` CLI ↔ `quafu-mcp` ↔ `skills/quafu` Skill** 四端能力完全对齐：

1. **Agent Skill（`skills/quafu/`）**：让 AI Agent 能够自主按任务类型选范式与算法、对比多台超导芯片与物理比特映射（qubit layout）并自动重试、调用 `quafu-sdk` 与 `quafu-algorithms` 全部子包、基于官网知识库回答量子计算问题、查官方文档并用 `gh` 向开源仓库提 issue、生成离线可交互结果网页。
2. **官方 MCP Server（`src/quafu_mcp/`，`quafu-mcp`）**：基于官方 Python `mcp` 2.x SDK，动态暴露全部 SDK、算法库、映射分析、知识库问答与排障工具/资源/Prompt。
3. **官方 CLI 指南（`docs/CLI.md`）**：直接指向并扩展 `quafu-sdk` 自带的零依赖 `quafu` 命令（全局 `--json` 稳定信封，AI Agent 开箱即用）。
4. **团队同步工作流（`docs/TEAM_WORKFLOW.md` + `tools/check_parity.py`）**：将「SDK 每新增一个能力，CLI / MCP / Skill 必须全部同步可用」沉淀为自动化 CI 门禁与 PR 检查清单。

---

## 快速安装

### 1. 安装 Skill

| 平台 | 命令 |
|---|---|
| Claude Code | `claude plugin install quafu --marketplace QUAFU-Quantum/quafu-for-ai` |
| Codex | `codex plugin marketplace add QUAFU-Quantum/quafu-for-ai && codex plugin add quafu@quafu` |
| Antigravity | `npx skills add QUAFU-Quantum/quafu-for-ai -g -y`（装入 `~/.agents/skills/quafu`） |
| Qwen Code | `npm i -g @qwen-code/qwen-code && npx skills add QUAFU-Quantum/quafu-for-ai -g -y` |
| Kimi Code | `npx skills add QUAFU-Quantum/quafu-for-ai -g -y`（装入 `~/.agents/skills/quafu` 或 `~/.config/agents/skills/quafu`） |
| OpenCode / Mimo Code | `npx skills add QUAFU-Quantum/quafu-for-ai -g -a opencode -y` |
| WorkBuddy（免费版 / 付费版） | 客户端「技能 → 添加技能 → 上传技能」导入 Release 附件或本地生成的 `dist/workbuddy/quafu.zip` |

手动安装：把本仓库的 `skills/quafu/` 复制到 `~/.claude/skills/` 或 `~/.agents/skills/`。

### 2. 安装 `quafu` CLI（随 `quafu-sdk` 提供，零运行时依赖）

```bash
uv venv .venv && source .venv/bin/activate
uv pip install quafu-sdk                  # Python SDK + 完整 quafu CLI
uv pip install "quafu-sdk[qiskit]"        # 如需 Qiskit 线路与本地物理映射转译
# 算法库（9 类量子算法）：
uv pip install "quafu-algorithms @ git+https://github.com/QUAFU-Quantum/quafu-algorithms.git"
```

### 3. 安装并接入 `quafu-mcp`（Python 3.11+）

```bash
uv pip install quafu-for-ai
quafu-mcp --list-tools
```

在 Claude Code / Codex / Cursor 等客户端的 MCP 配置中加入：

```json
{
  "mcpServers": {
    "quafu": {
      "command": "quafu-mcp",
      "args": ["--max-wait-seconds", "120"],
      "env": { "QUAFU_LANG": "zh" }
    }
  }
}
```

详细配置与安全策略见 [docs/MCP.md](docs/MCP.md) 与 [docs/CLI.md](docs/CLI.md)。

---

## 核心能力全景

| 能力域 | 覆盖内容 | CLI 入口 | MCP 工具 |
|---|---|---|---|
| 账号与自检 | 浏览器授权登录、`QUAFU_API_KEY`、脱敏环境诊断 | `quafu login / whoami / doctor` | `quafu_whoami`, `quafu_doctor` |
| 设备与校准 | 门电路真机、理想/带噪/九鼎模拟、专用伊辛机、实测覆盖层 | `quafu devices / device / calibration / stats` | `quafu_devices`, `quafu_device`, `quafu_calibration`, `quafu_stats` |
| 自主选芯片与映射 | 跨芯片排序、0-SWAP 子图映射推荐、Xiang `84–167` 非零编号与 Dongling 零耦合器识别 | `quafu layout recommend / compare` | `quafu_layout_recommend`, `quafu_layout_compare` |
| 门电路与任务组 | 单/多线路提交、扫参、迭代式任务组、异步等待与取消 | `quafu submit / sweep / open-job / job ...` | `quafu_submit`, `quafu_sweep`, `quafu_open_job`, `quafu_job_*` |
| 专用伊辛机（QUBO/Ising） | `SPQC-1000` 求解、批量提交、本地能量验算 | `quafu ising / qubo / energy` | `quafu_ising_*`, `quafu_qubo_solve`, `quafu_energy` |
| Qiskit 适配子包 | `QuafuProvider`、固定 `initial_layout` 本地转译、参数绑定与扫参 | `quafu qiskit ...` | `quafu_qiskit_*` |
| `quafu-algorithms` 算法库 | `vqe`、`qaoa`、`grover_adaptive`、`quantum_kernel`、`vqc`、`qcbm`、`amplitude_estimation`、`qrng`/`fair_draw`、`deutsch` | `quafu algorithm list / describe / run` | `quafu_algorithm_*` |
| 网站知识库问答 | 检索 `quafu.com.cn` `/quantumpedia`、`/docs/sdk`、`/algorithms`、`/glossary`、`/cases`，优先读 `kb-index.json` 并如实标注空词条 | `quafu kb status / refresh / search / get / qa` | `quafu_kb_*` & `quafu://kb/{id}` |
| 开源仓库与 `gh` 提 Issue | 开源仓库定位、脱敏报告草稿、查重与 `gh issue create` | `quafu repo list`, `quafu issue draft` | `quafu_repo_list`, `quafu_issue_draft`, `quafu_issue_create`（可选开启） |

---

## 仓库结构

```text
src/quafu_mcp/             官方 MCP Server (quafu-mcp)，动态镜像 quafu.capabilities()
skills/quafu/              Agent Skill（SKILL.md + references/ + scripts/qf.py + assets/pages/）
docs/CLI.md                官方 quafu CLI 指南（指向 quafu-sdk）
docs/MCP.md                quafu-mcp 接入与安全指南
docs/TEAM_WORKFLOW.md      SDK <-> CLI <-> MCP <-> Skill 团队同步工作流与知识库 JSON 规范
tools/check_parity.py      自动化 4-way Parity 校验门禁
tools/build_workbuddy.py   打 WorkBuddy 上架包 dist/workbuddy/quafu.zip
.claude-plugin/            Claude Code / Codex 插件清单
tests/                     离线 Skill、MCP Server、脱敏与 Parity 测试
```

## 开发与校验

```bash
python3 -m unittest discover tests -p "test_offline.py"   # Skill 与 WorkBuddy 打包测试
pytest -q                                                 # MCP Server 与全链路测试
python3 tools/check_parity.py                             # 4-way Parity 门禁
python3 tools/build_workbuddy.py                          # 生成 dist/workbuddy/quafu.zip
```

## 相关开源仓库

- [`QUAFU-Quantum/quafu-sdk`](https://github.com/QUAFU-Quantum/quafu-sdk) — Python SDK 与官方 `quafu` CLI
- [`QUAFU-Quantum/quafu-algorithms`](https://github.com/QUAFU-Quantum/quafu-algorithms) — 量子算法库（`quafu_algorithms`）
- [`QUAFU-Quantum/quafu-for-ai`](https://github.com/QUAFU-Quantum/quafu-for-ai) — 本仓库（Skill + MCP + CLI 指南 + 同步工作流）

## 许可

MIT
