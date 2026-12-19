# `quafu` CLI 速查（AI Agent 友好模式）

`quafu` 命令行由 `quafu-sdk` 直接提供（零第三方运行时依赖，安装 `uv pip install quafu-sdk` 即得），覆盖全部核心 SDK 能力、可选子包桥接、芯片映射分析、网站知识库检索与排障诊断。

## 全局参数与 JSON 合同

```bash
quafu [--base-url URL] [--json] <command> ...
```

- **全局 `--json`**：输出单条 UTF-8 JSON，供 Agent / 脚本可靠解析：
  - 成功：`{"schema_version": 1, "ok": true, "data": ...}`
  - 失败：`{"schema_version": 1, "ok": false, "error": {"code": "...", "type": "...", "message": "...", "category": "...", "retryable": false, "details": {}}}`
  - 注：`quafu whoami --json` 为保持历史兼容性仍返回平铺身份对象。
- **退出码**：`0` 成功；`1` SDK/业务/未登录错误；`2` 参数用法错误；`130` Ctrl-C 中断。
- **输入方式**：凡接收 JSON 参数的命令均支持 `--input-json JSON|@FILE|-`（`-` 读 stdin）；门电路命令同时支持 `--qasm TEXT|@FILE` 与 `--qasm-file FILE`。

## 命令全景

### 1. 账号与配置（本地终端操作）

```bash
quafu login [--no-browser] [--force] [--api-key -]
quafu logout
quafu whoami [--json]
quafu config get language
quafu config set language zh|en
```

### 2. 设备、校准与额度

```bash
quafu --json devices [--paradigm gate|ising]
quafu --json device <TARGET> [--topology] [--limits]
quafu --json calibration --calibration-id <CALIBRATION_ID>
quafu --json calibration <CHIP>
quafu --json stats [--days 30]
```

### 3. 自主芯片对比与物理比特映射

```bash
# 在单台芯片上推荐 Top-K 物理比特映射（自动处理 Xiang 84–167 非零编号、Dongling 0 耦合器与实测覆盖层）
quafu --json layout recommend <CHIP> --qasm-file circuit.qasm --top 3

# 横向对比多台在线芯片，给出排序、最佳映射与淘汰理由
quafu --json layout compare Shangfang Shenglian Xiang Dongling --qasm-file circuit.qasm --top 3
```

### 4. 门电路提交、扫参、迭代与任务组管理

```bash
quafu --json submit --target sim --qasm-file bell.qasm --shots 1024 --compiler qiskit --name "bell-test"
quafu --json sweep --target sim --input-json @sweep.json --shots 1024
quafu --json open-job --target sim --input-json @open_job.json

quafu --json job status <JOB_ID>
quafu --json job wait <JOB_ID> --timeout 120
quafu --json job results <JOB_ID> [--timeout 120] [--no-wait]
quafu --json job table <JOB_ID> [--timeout 120] [--no-wait]
quafu --json job append <JOB_ID> --input-json @batch.json [--iteration 1] [--evaluation-index 0]
quafu --json job close <JOB_ID>
quafu --json job cancel <JOB_ID>
```

### 5. 伊辛机与 QUBO 求解（专用量子计算机）

```bash
quafu --json ising solve --target SPQC-1000 --input-json @ising.json --timeout 120
quafu --json qubo solve --target SPQC-1000 --input-json @qubo.json --timeout 120
quafu --json ising submit --target SPQC-1000 --input-json @problems_batch.json --name "opt-batch"
quafu --json energy --input-json @energy_eval.json
```

### 6. Qiskit 适配子包（需 `quafu-sdk[qiskit]`）

```bash
quafu --json qiskit backends
quafu --json qiskit backend <TARGET>
quafu --json qiskit transpile --target Xiang --qasm-file bell.qasm --initial-layout '[84,91]' --optimization-level 2
quafu --json qiskit bind --input-json @bind_spec.json
quafu --json qiskit sweep --target sim --input-json @qiskit_sweep.json --shots 1024
```

### 7. 算法库子包（需 `quafu-algorithms`）

```bash
quafu --json algorithm list
quafu --json algorithm describe vqe
quafu --json algorithm run quantum_kernel --input-json @kernel_input.json
```

### 8. 网站知识库与官方文档检索

```bash
quafu --json kb status
quafu --json kb refresh
quafu --json kb search "超导量子比特" --section all --limit 10
quafu --json kb get qubit
quafu --json kb qa "什么是退相干以及 T1 和 T2 的区别？" --limit 5
```

### 9. 诊断、开源仓库、Issue 草稿与能力清单

```bash
quafu --json doctor [--online]
quafu --json repo list
quafu --json issue draft --repo quafu-sdk --title "Brief title" --summary "What happened" [--job-id ID]
quafu --json capabilities
```
