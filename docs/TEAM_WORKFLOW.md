# QUAFU AI 能力同步团队工作流（SDK ↔ CLI ↔ MCP ↔ Skill ↔ 网站知识库）

> **核心铁律**：从 `quafu-sdk 0.3.1` 与 `quafu-for-ai 2.0.0` 起，**SDK 或官方子包每新增 / 变更一项能力，必须同步保证 `Python SDK`、`quafu CLI`、`quafu-mcp` 与 `skills/quafu` Skill 全部可用**，不能只改 Python 接口而让 CLI、MCP 或 Skill 掉队。

---

## 1. 单一真相源架构

```text
quafu-sdk (QUAFU-Quantum/quafu-sdk)
  ├── Python API (quafu.*, quafu.qiskit.*, optional quafu_algorithms bridge)
  ├── src/quafu/capabilities.json        <-- 单一真相源（能力 ID / schema / CLI / MCP / Skill 映射）
  ├── src/quafu/operations.py            <-- 共享操作分发与统一 v1 JSON 信封
  └── src/quafu/cli.py                   <-- 零依赖官方 CLI (`quafu --json ...`)

quafu-for-ai (QUAFU-Quantum/quafu-for-ai)
  ├── src/quafu_mcp/                     <-- 官方 MCP Server (`quafu-mcp`)，动态读取 capabilities.json 并调用 operations.py
  ├── skills/quafu/                      <-- Agent Skill（SKILL.md + references/ + scripts/qf.py）
  ├── docs/CLI.md & docs/MCP.md          <-- CLI 与 MCP 使用文档
  └── tools/check_parity.py              <-- 自动化 4-way Parity 门禁脚本

quafu-tsingge (网站门户)
  └── ops/guide-pages.py + ops/guide_index.py
        └── 构建产物 /industry-frame/guide/kb-index.json（随内容更新自动生成，标明 ready/stub/empty）
```

**为什么这样设计**：
- **零重复业务逻辑**：CLI 和 MCP 共用 `quafu.operations.dispatch()` / `run_envelope()`，避免同一功能两套实现漂移。
- **不破坏 SDK 零依赖底线**：`quafu-sdk` 保持 `dependencies = []`（纯标准库），`mcp` 依赖隔离在 `quafu-for-ai`。
- **机械可验证**：所有映射写在 `capabilities.json` 里，CI 跑 `tools/check_parity.py` 即可在合并前拦住任何遗漏。

---

## 2. 新增 / 变更 SDK 或子包能力的标准 6 步流程

当团队成员或 Agent 给 `quafu-sdk`、`quafu.qiskit` 或 `quafu-algorithms` 新增或修改用户可见能力时，按顺序完成以下 6 步才算交付完成：

### Step 1：在 `quafu-sdk` 实现底层能力与共享操作

1. 实现 Python API（遵守 `quafu-sdk/AGENTS.md`：零第三方运行时依赖、`HTTPTransport` 单入口、`_messages.py` 中英双语、`_conflict.OWN_ENTRIES` 同步、发布内容无个人名与 Issue 号）。
2. 在 `src/quafu/operations.py` 注册统一操作 `op_id`，定义稳定 JSON 输出结构（确保脱敏，不泄露凭证）。
3. 在 `src/quafu/capabilities.json` 新增或更新对应条目：
   - `id`、`category`、`summary`
   - `sdk_callable`
   - `cli_path`（精确对应 `quafu` 子命令路径）
   - `mcp_tool`（命名规范：`quafu_<下划线路径>`；仅本地终端认证/配置命令可为 `null`）
   - `skill_ref`（对应 `skills/quafu/references/*.md` 路径）
   - `optional_deps`、`requires_auth`、`side_effect`
   - `input_schema`、`output_schema`

### Step 2：在同一个 `quafu-sdk` PR 内扩展 `quafu` CLI 与单测

1. 在 `src/quafu/cli.py` 挂接对应子命令与 `--json` 输出，复用 `quafu.operations`。
2. 补齐单元测试（含 `--json` 成功/错误信封、缺可选依赖提示、边界/冲突/i18n/发布内容测试）。
3. 在 `quafu-sdk` 内运行：
   ```bash
   uv run --group dev pytest -q tests/unit
   ```

### Step 3：同步 `quafu-for-ai`（MCP + Skill + 文档）

1. **MCP Server**：
   - 常规能力由 `src/quafu_mcp/server.py` 从 `quafu.capabilities()` 自动发现并注册，无需手写胶水代码；
   - 若涉及新资源 URI、超时上限策略（`WAIT_OPS`）、新 Prompt 或额外安全护栏，同步更新 `src/quafu_mcp/server.py` 与 `tests/test_mcp_and_parity.py`。
2. **Skill 文档**：
   - 更新 `skills/quafu/SKILL.md` 决策表（如涉及新任务类型或算法路由）；
   - 更新 `capabilities.json` 中 `skill_ref` 指向的 `skills/quafu/references/*.md` 与 `references/cli.md`、`references/mcp.md`。
3. **版本同步**：
   - 同步更新 `.claude-plugin/plugin.json`、`pyproject.toml`、`src/quafu_mcp/__init__.py` 的版本号（Claude Code / Codex 插件更新依赖 `plugin.json` 版本号递增）。
   - 重新打包 WorkBuddy：`python3 tools/build_workbuddy.py`。

### Step 4：运行自动化 Parity 门禁

在 `quafu-for-ai` 根目录（安装新版 `quafu-sdk` wheel / editable 后）执行：

```bash
python3 tools/check_parity.py
python3 -m unittest discover tests
pytest -q
```

`check_parity.py` 必须 0 错误通过：
- `capabilities.json` 中每条 `cli_path` 在 `quafu.cli.build_parser()` 中真实存在；
- `capabilities.json` 中每条非空 `mcp_tool` 在 `quafu-mcp` 中真实注册；
- `capabilities.json` 中每条 `skill_ref` 在 `skills/quafu/` 中真实存在且被 `SKILL.md` 链接；
- `quafu-algorithms` 全部已发布算法在算法注册表与 Skill 文档中完整登记；
- `plugin.json`、`pyproject.toml` 与 `quafu_mcp.__version__` 三处版本一致。

### Step 5：按依赖顺序发布

**严格遵循发布顺序**：
1. 先发 `quafu-sdk`（或 `quafu-algorithms`）新版本到 PyPI；
2. 确认新版本可安装后，更新 `quafu-for-ai` 的 `pyproject.toml` 最低 `quafu-sdk` 版本、跑绿 CI、发 GitHub Release（附 `dist/workbuddy/quafu.zip`）与 PyPI `quafu-for-ai`；
3. 同步更新官网文档 `quafu-tsingge/docs/user/sdk/`。

### Step 6：验收记录

在 PR 描述中勾选 PR Checklist，并附上 `pytest` + `tools/check_parity.py` 输出结果。

---

## 3. 网站知识库 JSON 索引维护规范（`kb-index.json`）

为了确保 `quafu kb` CLI 与 `quafu-mcp` 能够高速检索网站知识库，并准确识别哪些词条尚未补写正文：

1. **自动生成，不手工编辑**：
   - `quafu-tsingge/ops/guide-pages.py build` 在构建量子百科静态页后，自动调用 `ops/guide_index.py` 生成 `/industry-frame/guide/kb-index.json`（包含每篇词条的 `slug`、`title`、`url`、`chapter`、`parent`、`breadcrumbs`、`headings`、`summary`、`body_chars` 以及 `status: "ready" | "stub" | "empty"`）。
2. **更新知识库内容必须顺带重建并推送 JSON**：
   - 每当 `quantum-computing-complete-guide` 补写了新词条、修改正文或调整章节并更新 `website/content-sources.json` 时，必须运行：
     ```bash
     python3 ops/guide-pages.py build
     python3 ops/guide-pages.py push
     python3 ops/guide-pages.py check
     ```
   - `ops/guide-pages.py check` 会自动校验线上 `/industry-frame/guide/kb-index.json` 返回 `200`、与 `SOURCE.json` 的 `commit` 和页面总数完全一致；不通过则发布验收失败。
3. **CLI / MCP 客户端行为**：
   - 优先读取 `{base_url}/industry-frame/guide/kb-index.json`；
   - 若旧部署暂未上线该文件（返回 `404`），自动回退读取 `kb-index.js` + `sitemap.xml`；
   - 依据 `SOURCE.json` 的 `commit` / `ETag` 自动刷新本地缓存，离线使用带 `stale: true` 标记的缓存；
   - 遇到 `status: "empty"` 或 `"stub"` 时，在返回结果中显式标注，禁止编造词条内容。

---

## 4. PR 检查清单（复制到每个能力 PR）

- [ ] **SDK**：底层 API 与 `src/quafu/operations.py` 已实现并通过单测（零运行时依赖、无硬编码 URL、无个人名/Issue 号）
- [ ] **Manifest**：`src/quafu/capabilities.json` 已补充/更新对应条目及 JSON Schema
- [ ] **CLI**：`quafu <subcommand> --json` 可直接调用并通过单测
- [ ] **MCP**：`quafu-mcp --list-tools` 已暴露对应工具并验证调用/错误返回
- [ ] **Skill**：`skills/quafu/SKILL.md` 及对应 `references/*.md` 已同步更新
- [ ] **Parity 门禁**：`python3 tools/check_parity.py` 全部 PASS
- [ ] **网站知识库（如涉及内容更新）**：已运行 `ops/guide-pages.py build && push && check` 验证 `kb-index.json` 同步
