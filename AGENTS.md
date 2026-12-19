# quafu-for-ai · 协作规则

`QUAFU-Quantum/quafu-for-ai`（原 `quafu-skill`）是 QUAFU 量子计算云平台的 AI 统一接入仓，承载：
- **Agent Skill**：`skills/quafu/`（`SKILL.md`、`references/`、`scripts/qf.py`、`assets/pages/`）
- **官方 MCP Server**：`src/quafu_mcp/`（`quafu-mcp`，基于官方 `mcp` 2.x Python SDK）
- **CLI 用法正本**：`docs/CLI.md` 与 `skills/quafu/references/cli.md`（实际 CLI 由 `quafu-sdk` 的 `quafu` 命令提供）
- **团队同步工作流与门禁**：`docs/TEAM_WORKFLOW.md` 与 `tools/check_parity.py`

## 核心红线

1. **SDK ↔ CLI ↔ MCP ↔ Skill 4-way Parity**：
   - `quafu-sdk` 的 `src/quafu/capabilities.json` 与 `src/quafu/operations.py` 是单一真相源；
   - `quafu-mcp` 动态读取 `quafu.capabilities()`，禁止在 MCP 层复制 SDK 业务逻辑；
   - 每次 SDK 或子包新增/改动能力，必须按 `docs/TEAM_WORKFLOW.md` 同步更新并跑通 `python3 tools/check_parity.py`。
2. **安全与脱敏**：
   - 绝不向对话、日志、网页或 GitHub Issue 输出任何 API Key、OAuth token、Cookie 或授权码；
   - `quafu_issue_create` 默认关闭，仅在显式开启 `--allow-gh-issue` 或 `QUAFU_MCP_ALLOW_GH_ISSUE=1` 时注册，且严格限定在允许列表内的三个公开仓库（`quafu-sdk`、`quafu-algorithms`、`quafu-for-ai`）。
3. **发布内容客观干净**：
   - 公开文件与打包产物中不出现个人姓名、未脱敏凭证或私有仓库内部信息；
   - 每次对外发版同步递增 `.claude-plugin/plugin.json`、`pyproject.toml`、`src/quafu_mcp/__init__.py` 三处版本号，并重跑 `python3 tools/build_workbuddy.py`。

## 开发与校验命令

```bash
python3 -m unittest discover tests               # 离线模板、Skill 格式与 WorkBuddy 打包检查
.venv/bin/pytest -q                              # MCP Server 与全链路单元测试
.venv/bin/python tools/check_parity.py           # SDK <-> CLI <-> MCP <-> Skill 4-way Parity 检查
python3 tools/build_workbuddy.py                 # 生成 dist/workbuddy/quafu.zip
```
