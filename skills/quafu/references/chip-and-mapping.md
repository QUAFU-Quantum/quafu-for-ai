# 自主选芯片、物理比特映射（Qubit Layout）与多轮对比重试

超导量子芯片的物理比特质量与耦合器连通性在空间与时间上差异很大。Agent 在提交真机任务前，应自主完成**芯片筛选 → 物理子图映射推荐 → 多芯片或多映射对比试跑**。

## 1. 目标芯片与范式分类

先跑 `quafu --json devices`（或 MCP `quafu_devices`）看实时列表：

| 目标形态 | `paradigm` | 说明与用途 |
|---|---|---|
| `sim` | `gate` | 理想态矢量模拟器（无噪，最快，所有逻辑线路的第一站） |
| `<chip>-sim` | `gate` | 基于该真机最新校准数据的带噪模拟器（低成本预估真机噪声） |
| `<chip>-sim-jiuding` | `gate` | 九鼎模拟器：无噪，但严格按该真机比特编号、连接图与原生门集运行（支持最多 30 个活跃比特；`standby` 时照常提交会自动冷启动） |
| `<chip>`（如 `Shangfang`、`Shenglian`、`Xiang`、`Baihua`、`Dongling`） | `gate` | 超导门电路真机；必须检查 `status == "online"`、排队数与可用耦合器数 |
| `all-race` / `all-redispatch` | `gate` | 平台自动多真机竞速或故障重派 |
| `SPQC-1000` 等伊辛机 | `ising` | 专用光量子伊辛机，适合大规模 QUBO / Ising 组合优化（最高 999 变量），不接门电路 |

## 2. 必须避开的硬件陷阱

1. **零可用双比特耦合器芯片（按实时校准判断）**：
   - 某些芯片在特定校准周期下可能出现 `coupling_map` 为空或全部耦合器不可用（以实时 `device --topology` 与 `calibration` 为准，不写死某台芯片名）；此时**绝对不能视为全连通**，只能跑单比特线路（如 `qrng`、`rotation`），含任何双比特门的线路会被 `layout recommend/compare` 自动淘汰并说明理由。
2. **非零物理比特编号（如 Xiang：`84–167`）**：
   - 芯片比特编号未必从 `0` 开始！例如 `Xiang` 共 84 个比特，物理编号为 `84` 到 `167`。
   - 调用 `quafu device Xiang --topology` 和 `quafu calibration --target Xiang` 读取真实物理 ID；传给 `qiskit transpile --initial-layout` 时必须使用真实物理 ID（如 `84,91`），导出物理 QASM 时寄存器宽度按最大物理编号 + 1（`qreg q[168]`），参与计算比特数仍按 `active` 上限校验。
3. **我方实测覆盖层（`calibration.measured`）**：
   - 校准快照同时包含硬件方公开值（`qubits` / `couplers`）与平台实测覆盖层（`measured.qubits` 的读出状态与读出保真度、`measured.couplers` 的逐对普查结果 `census`）。
   - 映射评分规则：实测 `census` 为 `fail` 或 `edge` 的耦合器自动排除；`pass` 提升置信度加分；未测（`null`）按未知保留但置信度低于 `pass`。
   - 注意不要把三基逐对实测值混淆成裸门保真度。

## 3. 自主选片与挑映射标准流程

### 第一步：跨芯片横向对比

```bash
quafu --json layout compare Shangfang Shenglian Xiang Baihua Dongling --qasm-file circuit.qasm --top 3
```

返回内容包含每台芯片的：
- `eligible`（是否满足范式、状态、比特数、连通分量要求）与淘汰原因（`rejection_reasons`）；
- Top-K 物理比特映射（`virtual_to_physical`、`physical_qubits`）；
- `estimated_swaps`（优先 0-SWAP 无换位嵌入）；
- 分项得分（耦合器 CZ 保真度、读出保真度、T1/T2、实测覆盖率、队列长度）；
- 对应的 `calibration_id`（可复现追溯）。

### 第二步：单芯片多映射探索与 `compiler="none"` 精控

当你想验证同一台芯片上「物理区域 A vs 物理区域 B」或「自选映射 vs 平台默认编译」的真实表现差异时：

1. 取候选映射：
   ```bash
   quafu --json layout recommend Shangfang --qasm-file circuit.qasm --top 3
   ```
2. 用 Qiskit 子包按候选物理比特列表本地编译（保留原生门与连通性核验）：
   ```bash
   quafu --json qiskit transpile --target Shangfang --qasm-file circuit.qasm --initial-layout '[12,18]' --optimization-level 2
   ```
3. 将生成的物理 QASM 以 `--compiler none` 提交小批量 shots（如 `1024`），同时可并行提交第二组映射或默认 `--compiler qiskit` 对照：
   ```bash
   quafu --json submit --target Shangfang --qasm-file mapped_A.qasm --shots 1024 --compiler none --name "layout-A"
   quafu --json submit --target Shangfang --qasm-file mapped_B.qasm --shots 1024 --compiler none --name "layout-B"
   ```
4. 结果回来后，用 `quafu calibration <calibration_id>` 对照两条映射的读出保真度与双比特门误差，把实测差异与推荐方案一并报告给用户。

## 4. 自动重试与降级策略

- **目标突发维护/校准（`DeviceUnavailable`）**：直接切到 `layout compare` 排名下一台 `online` 芯片；
- **可重试执行失败（`JobFailed` 且 `retryable: true`）**：换一组物理映射或换次优在线芯片重跑；
- **排队过长**：先给用户回报 `<chip>-sim` 带噪模拟结果和备选低排队芯片（如 `Shangfang` vs `Baihua`），征得同意或按目标时延自动切换。
