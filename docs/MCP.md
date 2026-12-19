# QUAFU MCP Server 指南（`quafu-mcp`）

`quafu-mcp` 位于本仓库的 `src/quafu_mcp/`，基于官方 Python `mcp` 2.x SDK 构建，通过 stdio 为支持 MCP 的 AI 客户端（Claude Code、Codex、OpenCode、Cursor 等）直接提供 QUAFU 全量能力。

## 设计原则

- **与 CLI 100% 同源**：动态读取 `quafu.capabilities()`，所有工具统一路由到 `quafu.operations.run_envelope()`，避免两套实现漂移。
- **默认最小权限**：
  - 账号交互登录（`quafu login`）与本机语言配置（`quafu config`）保留在本地终端，不经 MCP 传递凭证；
  - `quafu_issue_create`（调用本机 `gh` 向允许列表内的 QUAFU 开源仓提 issue）默认关闭，仅当宿主显式传入 `--allow-gh-issue` 或 `QUAFU_MCP_ALLOW_GH_ISSUE=1` 时注册；
  - 所有工具响应与错误消息均经过二次凭证脱敏；
  - 长阻塞等待命令受 `--max-wait-seconds`（默认 120 秒）封顶，超时后返回 `job_id` 方便后续接回。

## 安装与启动

需要 Python 3.11+：

```bash
uv pip install quafu-for-ai
quafu-mcp --list-tools          # 打印当前注册的全部 Tools / Resources / Prompts JSON
```

## 接入客户端

```json
{
  "mcpServers": {
    "quafu": {
      "command": "quafu-mcp",
      "args": ["--max-wait-seconds", "120"],
      "env": {
        "QUAFU_LANG": "zh"
      }
    }
  }
}
```

如需开启自主用 `gh` 提 Issue 能力（限 `QUAFU-Quantum/quafu-sdk`、`quafu-algorithms`、`quafu-for-ai` 三个公开仓，提交前自动脱敏并查重）：

```json
{
  "mcpServers": {
    "quafu": {
      "command": "quafu-mcp",
      "args": ["--allow-gh-issue", "--max-wait-seconds", "120"]
    }
  }
}
```

详细工具、资源与 Prompt 列表见 [skills/quafu/references/mcp.md](../skills/quafu/references/mcp.md)。
