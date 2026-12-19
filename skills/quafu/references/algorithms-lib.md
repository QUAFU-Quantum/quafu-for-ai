# `quafu-algorithms` 算法库子包指南

开源仓库：`QUAFU-Quantum/quafu-algorithms`（包名 `quafu-algorithms`，导入名 `quafu_algorithms`）。它提供 9 类可直接用于本地模拟与 QUAFU 云端评估的量子算法，以及回执校验与离线复算能力。

## 安装

> 当前版本依赖 Python `>=3.9,<3.14`、`numpy`、`scipy`、`qiskit>=2.2`。若尚未正式发布稳定版到 PyPI，可从 GitHub 标签或指定提交安装：

```bash
uv pip install "quafu-algorithms @ git+https://github.com/QUAFU-Quantum/quafu-algorithms.git"
# 同步使用 QUAFU 真机与模拟器（配合 quafu-sdk >= 0.3.0）：
uv pip install quafu-sdk
```

验证安装：

```bash
quafu --json algorithm list
```

## 全部 9 类算法与任务路由

| 算法名 (`name`) | Python 入口 | 适用任务 | 本地模拟 | QUAFU 云端注意 |
|---|---|---|---|---|
| `vqe` | `vqe(hamiltonian, ansatz, ...)` | 哈密顿量基态能量 / 量子化学 | 完整变分优化 | 真机通常只做定参评估（`max_rounds=0`） |
| `qaoa` | `qaoa(problem, layers, ...)` | QUBO / 组合优化（支持 CVaR、基数约束、热启动） | 完整变分优化 | 大于 ~8 变量优先改用 `SPQC-1000` 伊辛机；门真机做定参评估 |
| `grover_adaptive` | `grover_adaptive_search(scores, ...)` | 离散评分表上的自适应最优搜索 | 支持 | 注意比特数与 Grover 轮次导致的深度增长 |
| `quantum_kernel` | `fidelity_kernel(X_a, X_b, ...)` | 量子保真度核矩阵 / 核方法分类 | `shots=None` 精确态重叠或采样 | 真机核值 = 全零位串计数 / 总 shots，适合 2–4 特征小批量 |
| `vqc` | `vqc(data, mode="train"|"predict", ...)` | 变分量子二分类器训练与预测 | 支持训练与预测 | 推荐本地训练得到模型参数后，再在真机执行 `predict` |
| `qcbm` | `qcbm(data, mode="train"|"sample", ...)` | 量子线路玻恩机（离散分布学习与采样） | 支持训练与采样 | 推荐本地训练后，把最优参数交给真机做 `sample` |
| `amplitude_estimation` | `amplitude_estimation(...)` / `estimate_amplitude(...)` | 最大似然振幅估计（概率 / 蒙特卡洛积分） | 支持 | 控制 `powers` 上限，避免高幂次线路被真机噪声淹没 |
| `qrng` / `fair_draw` | `qrng(...)`, `toeplitz_extract(...)`, `commit_draw(...)`, `fair_draw(...)` | 真随机数提取与可验证无放回公平抽签 | 支持与 `replay` 复算 | 极适合单比特/少比特超导真机（含 Dongling） |
| `deutsch` | `deutsch(f0, f1, ...)` | 判断单比特布尔函数为常数或平衡 | 支持 | 2 比特浅线路，适合真机教学与基准验证 |

## CLI 与 MCP 调用方式

- 查看算法列表与安装状态：
  - CLI：`quafu --json algorithm list`
  - MCP：`quafu_algorithm_list`
- 查看某个算法的精确参数 schema、默认值与支持后端：
  - CLI：`quafu --json algorithm describe quantum_kernel`
  - MCP：`quafu_algorithm_describe(name="quantum_kernel")`
- 运行算法（CLI 通过 `--input` 传 JSON，MCP 直接传 `name` 与 `params`）：
  ```bash
  # 本地精确计算量子核示例（无需登录）
  echo '{"params": {"X_a": [[0.0, 0.0]], "X_b": [[0.0, 0.0], [0.3, 0.6]], "backend": "simulator", "shots": null}}' \
    | quafu --json algorithm run quantum_kernel --input-json -
  ```
  ```bash
  # 真机运行（已登录 QUAFU）
  echo '{"params": {"X_a": [[0.0, 0.0]], "X_b": [[0.3, 0.6]], "backend": "Shangfang", "shots": 1024, "timeout": 180}}' \
    | quafu --json algorithm run quantum_kernel --input-json -
  ```

## 与 `quafu-sdk` 协同的实践准则

1. **先本地后云端**：所有算法先以 `backend="simulator"`（必要时 `shots=None` 算精确值）跑通输入与指标，再切到带噪模拟（`<chip>-sim`）或真机。
2. **变分算法不在真机盲跑多轮优化**：VQE / QAOA / VQC / QCBM 先本地求得优质参数，再在真机做单轮定参验证与误差对照，节省公共真机机时。
3. **回执与离线复算**：`quafu-algorithms` 内置回执校验与 `replay` 路径，可把云端实测计数保存后离线复算指标。
4. **报障定位**：算法数学逻辑、参数校验或 `quafu_algorithms` 自身 bug 提至 `QUAFU-Quantum/quafu-algorithms`；底层提交流程、认证或平台接口问题提至 `QUAFU-Quantum/quafu-sdk`。
