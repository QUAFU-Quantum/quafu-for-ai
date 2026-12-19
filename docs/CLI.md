# QUAFU CLI 指南（统一指向 `quafu-sdk` 的 `quafu` 命令）

`quafu-for-ai` 不另造分裂的命令行工具：**官方 CLI 直接由 [`quafu-sdk`](https://github.com/QUAFU-Quantum/quafu-sdk) 提供的 `quafu` 命令承载**，零第三方运行时依赖，一次安装即可同时供人类开发者与 AI Agent 使用。

## 安装

```bash
uv pip install quafu-sdk                  # 安装 SDK + 完整 quafu CLI
uv pip install "quafu-sdk[qiskit]"        # 如需 Qiskit 本地转译与初始物理映射
```

## AI Agent 最佳实践

1. **统一开启 `--json`**：所有新命令支持顶层 `quafu --json <subcommand>`，返回稳定 v1 信封：
   ```json
   { "schema_version": 1, "ok": true, "data": { ... } }
   ```
   出错时返回 `ok: false` 与结构化 `error`（含 `code`、`category`、`retryable`、`details`），退出码 `1`，绝不打印明文凭证。
2. **查看当前版本全部支持的能力清单**：
   ```bash
   quafu --json capabilities
   ```
3. **完整命令参考**：见 [skills/quafu/references/cli.md](../skills/quafu/references/cli.md)。

## 典型 AI 自主工作流示例

```bash
# 1. 环境自检与设备盘点
quafu --json doctor --online
quafu --json devices

# 2. 跨芯片对比并推荐物理比特映射（支持 Xiang 84-167 非零编号、自动排除 0 耦合器芯片）
quafu --json layout compare Shangfang Shenglian Xiang Dongling --qasm-file bell.qasm --top 3

# 3. 先理想模拟，再真机提交与异步等待
quafu --json submit --target sim --qasm-file bell.qasm --shots 1024
quafu --json job wait <JOB_ID> --timeout 60
quafu --json job results <JOB_ID>

# 4. 专用伊辛机求解 QUBO（SPQC-1000）
quafu --json qubo solve --target SPQC-1000 --input-json @qubo.json --timeout 120

# 5. 调用 quafu-algorithms 算法库
quafu --json algorithm list
quafu --json algorithm run quantum_kernel --input-json @kernel.json

# 6. 基于官网知识库回答量子计算问题
quafu --json kb qa "什么是超导量子比特的退相干？"

# 7. 排障并生成脱敏 GitHub Issue 草稿（随后配合 gh issue create 提交）
quafu --json issue draft --repo quafu-sdk --title "..." --summary "..."
```
