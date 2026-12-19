# `quafu-mcp` MCP Server 配置与工具目录

`quafu-mcp` 是 `quafu-for-ai` 提供的官方 MCP Server（基于官方 `mcp` 2.x Python SDK，走 stdio 传输），直接复用 `quafu-sdk` 的统一操作层 `quafu.operations`，保证与 `quafu` CLI 的参数、输出 schema 与错误码 100% 对齐。

## 安装

需要 Python 3.11+：

```bash
uv pip install quafu-for-ai              # 自动带入 quafu-sdk 与 mcp
# 若从本地源码安装：
uv pip install -e /path/to/quafu-for-ai
```

## 客户端配置示例

### Claude Code / Codex / OpenCode / Cursor（stdio MCP）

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

- 默认**不注册**直接调用 `gh` 提 issue 的写工具，只暴露生成脱敏草稿的 `quafu_issue_draft`。
- 若希望允许 agent 在查重与脱敏后直接通过 `gh` 向允许列表内的 QUAFU 开源仓提 issue，添加参数 `--allow-gh-issue`（或设置环境变量 `QUAFU_MCP_ALLOW_GH_ISSUE=1`），并在本机预先完成 `gh auth login`。
- 账号登录（`quafu login`）与配置（`quafu config`）刻意保留在本地终端执行，不通过 MCP 传递凭证。

## 暴露的工具（Tools）

工具名与 `quafu` CLI 严格一一对应（`quafu_` 前缀 + 下划线路径），动态从 `quafu.capabilities()` 生成：

| 分组 | 工具名 |
|---|---|
| 身份与元信息 | `quafu_whoami`, `quafu_capabilities`, `quafu_stats` |
| 设备与校准 | `quafu_devices`, `quafu_device`, `quafu_calibration` |
| 芯片选择与映射 | `quafu_layout_recommend`, `quafu_layout_compare` |
| 门电路与任务组 | `quafu_submit`, `quafu_sweep`, `quafu_open_job`, `quafu_job_status`, `quafu_job_wait`, `quafu_job_results`, `quafu_job_table`, `quafu_job_append`, `quafu_job_close`, `quafu_job_cancel` |
| 伊辛机与 QUBO | `quafu_ising_solve`, `quafu_ising_submit`, `quafu_qubo_solve`, `quafu_energy` |
| Qiskit 子包 | `quafu_qiskit_backends`, `quafu_qiskit_backend`, `quafu_qiskit_transpile`, `quafu_qiskit_bind`, `quafu_qiskit_sweep` |
| 算法库子包 | `quafu_algorithm_list`, `quafu_algorithm_describe`, `quafu_algorithm_run` |
| 网站知识库问答 | `quafu_kb_search`, `quafu_kb_get`, `quafu_kb_qa`, `quafu_kb_refresh`, `quafu_kb_status` |
| 排障与 Issue | `quafu_doctor`, `quafu_repo_list`, `quafu_issue_draft`, `quafu_issue_create`（需开启 `--allow-gh-issue`） |

查看当前版本全部工具的实时 JSON schema：

```bash
quafu-mcp --list-tools
```

## 暴露的资源（Resources & Templates）

- `quafu://capabilities` — SDK / CLI / MCP / Skill 完整能力清单
- `quafu://docs/index` — 网站知识库与官方文档缓存状态
- `quafu://repos` — QUAFU 开源仓库与文档索引
- `quafu://kb/{id}` — 读取指定词条或文档（含 `status: ready|stub|empty`）
- `quafu://devices/{target}` — 读取指定设备拓扑、原生门与资源上限
- `quafu://calibrations/{id}` — 读取不可变校准快照

## 暴露的提示模板（Prompts）

- `quafu_solve_task` — 自主按任务选算法、选芯片、试映射并分析结果
- `quafu_answer_qc_question` — 基于官网知识库回答量子计算问题并诚实标注空词条
- `quafu_file_issue` — 自检、脱敏、查重并向开源仓库提 issue
