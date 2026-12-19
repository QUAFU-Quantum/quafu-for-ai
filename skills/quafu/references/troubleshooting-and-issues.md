# 排障、官方文档导航、开源仓库与用 `gh` 提 Issue 流程

遇到报错、功能边界疑问、疑似 SDK / 算法库 / MCP bug 或新需求时，按本流程自主排查与提报，不要盲目猜测。

## 1. 先查哪里的文档

优先用 `quafu --json kb search "<报错词或主题>" --section docs` 直接在线/缓存检索；各主题对应官方文档位置：

| 遇到的问题 | 对应官方文档 |
|---|---|
| 安装失败、旧 `quafu` 包冲突、Python 版本 | `https://quafu.com.cn/docs/sdk/install` |
| 浏览器授权失败、远程 SSH 粘贴码、API Key | `https://quafu.com.cn/docs/sdk/login` · `.../api-keys` |
| 提交线路报错、`PrecheckError`、九鼎模拟、`compiler="none"` | `https://quafu.com.cn/docs/sdk/submit` |
| 扫参、迭代任务组 `open_job` / `append` / `close` | `https://quafu.com.cn/docs/sdk/sweep` |
| 读结果、位序、期待值、用量与额度 `stats` | `https://quafu.com.cn/docs/sdk/results` |
| Qiskit `QuafuProvider`、本地转译、物理拓扑 | `https://quafu.com.cn/docs/sdk/qiskit` |
| 设备列表、校准快照、实测覆盖层与资源上限 | `https://quafu.com.cn/docs/sdk/devices` |
| 专用伊辛机、QUBO / Ising 求解与能量计算 | `https://quafu.com.cn/docs/sdk/ising` |
| `quafu` 命令行与退出码、语言配置、代理/CA 证书 | `https://quafu.com.cn/docs/sdk/cli` · `.../config` |
| 全量异常对照表（`QuotaError` / `ServerUnavailable` / `Timeout` 等） | `https://quafu.com.cn/docs/sdk/errors` |
| 算法库用法与首批实测说明 | `https://github.com/QUAFU-Quantum/quafu-algorithms/blob/main/docs/getting-started.md` |

英文文档只需把 `/docs/sdk` 换成 `/en/docs/sdk`。

## 2. 开源仓库分工（`quafu --json repo list`）

| 仓库 | 负责范围 |
|---|---|
| `QUAFU-Quantum/quafu-sdk` | 核心 Python SDK、`quafu` CLI、`quafu.qiskit` 适配、Ising/QUBO、芯片映射与知识库检索模块、协议契约 |
| `QUAFU-Quantum/quafu-algorithms` | `quafu_algorithms` 9 类量子算法实现、局部/云端回执校验与离线复算 |
| `QUAFU-Quantum/quafu-for-ai` | 本 Agent Skill（`skills/quafu/`）、`quafu-mcp` MCP Server、CLI/MCP 文档与 SDK→CLI→MCP→Skill 团队同步工作流 |

## 3. 自检与生成脱敏 Issue 草稿

```bash
# 1. 收集安全脱敏的环境诊断（加 --online 同时探测公开接口与知识库连通性）
quafu --json doctor --online

# 2. 生成脱敏后的 Issue 报告、问题指纹与查重/提交命令
quafu --json issue draft \
  --repo quafu-sdk \
  --title "Short reproducible summary" \
  --summary "Observed behavior vs expected behavior" \
  --job-id "<optional_job_id>"
```

## 4. 用 `gh` 查重并提 Issue（严禁泄露凭证）

1. **检查 `gh` 登录态**：`gh auth status`（未登录则请用户执行 `gh auth login`）。
2. **先查重，不发重复 Issue**：
   ```bash
   gh issue list --repo QUAFU-Quantum/<repo> --state all --search "<关键词或指纹>" --limit 5
   ```
   若已有相同未关闭 issue，把新复现信息作为评论补充（`gh issue comment`），不要重复开新单。
3. **最终安全检查**：确认标题与正文里没有任何 `qf_*` API Key、Bearer/OAuth token、Cookie、授权码、私有域名或个人隐私信息。
4. **提交 Issue**：
   - 将 `quafu issue draft` 生成的 Markdown 写入临时文件 `/tmp/quafu-issue.md`；
   - 向用户展示标题、目标仓库与正文摘要（或在用户已明确授权直接提报时）执行：
     ```bash
     gh issue create --repo QUAFU-Quantum/<repo> --title "<title>" --body-file /tmp/quafu-issue.md
     ```
   - 若使用 `quafu-mcp` 且宿主开启了 `--allow-gh-issue`，先调用 `quafu_issue_create(..., dry_run=true)` 预览查重结果，再正式提交。
5. **汇报**：把新建的 Issue URL 发给用户，并删掉临时正文文件。
