# `quafu-sdk` Python API 速查（0.3.x）

完整官方手册：<https://quafu.com.cn/docs/sdk>（英文：<https://quafu.com.cn/en/docs/sdk>）。核心包零第三方运行时依赖；需要 Qiskit 线路或本地转译时安装 `quafu-sdk[qiskit]`。

## 1. 账号、设备、校准与额度

```python
import quafu

quafu.whoami()                                   # 当前身份、凭证类型、来源与到期时间
quafu.devices()                                  # 全部门电路与伊辛机目标（含 kind / paradigm / status / queue / limits）
quafu.Client().metadata("Shangfang")             # 门集 basis_gates、可用连接 coupling_map、limits
cal = quafu.device("Shangfang").calibration()    # 当前校准快照
cal.qubit(0)["t1_us"]                            # 硬件公开参数
cal.measured_qubit(0)["readout_fidelity_0"]      # 我方实测读出覆盖层
cal.coupler(0, 6)                                # 硬件公开耦合器
cal.measured_coupler(0, 6)                       # 我方逐对普查覆盖层（pass / edge / fail / None）
quafu.calibration(r.calibration_id)              # 按不可变 ID 取历史校准快照
quafu.stats(days=30)["quota"]["real"]            # 今日额度（北京时间 23:00 重置）
```

## 2. 门电路提交、扫参与迭代任务组

```python
job = quafu.submit(qasm_or_list, target="sim", shots=1024, compiler="qiskit", name="exp")
job.id; job.status(); job.wait(timeout=60)
r = job.result()                                 # 单条线路；失败抛 JobFailed
rs = job.results()                               # 多条线路，按 seq 保序；单条失败时 counts=None
job = quafu.job("任务组号")                       # 跨会话接回
job.cancel()

r.counts                                         # {'00': 517, '11': 507}，最右一位是 c[0]
r.probabilities()                                # 归一化概率
r.measurements                                   # [{cbit, physical_qubit, virtual_qubit}]
r.executed_qasm                                  # 实际上机线路
r.calibration_id; r.backend; r.compiler          # 实际校准、后端与编译元信息
r.expectation_z([0, 1])                          # Z⊗Z 期望值
r.reorder("c0_leftmost")                         # 切换位序
```

扫参与迭代式任务组：

```python
job = quafu.sweep(template_with_theta, parameters=[("theta", "rad")], points=[0, 0.5, 1.0], target="sim")
job.table().expectation_z([0])

job = quafu.open_job("sim", template=template, parameters=[("theta", "rad")])
job.append(points=[[0.1]], iteration=0)
job.wait()
job.close()
```

## 3. 专用伊辛机（QUBO / Ising）

```python
# 直接求解 QUBO（矩阵或稀疏三元组）
samples = quafu.solve_qubo(Q, target="SPQC-1000", mode="optimization")
print(samples.best.values, samples.best.energy)

# 直接求解 Ising (J, h)
samples = quafu.solve_ising(J, h, target="SPQC-1000")

# 本地构造、算能量与异步批量提交
p = quafu.Problem.from_qubo(Q, name="maxcut-1")
print(p.energy([0, 1, 0, 1]))
job = quafu.submit_problems([p], target="SPQC-1000", name="batch-1")
results = job.results(timeout=120)               # 每项为 Samples
```

## 4. Qiskit 适配（`quafu-sdk[qiskit]`）

```python
from qiskit import QuantumCircuit, transpile
from quafu.qiskit import QuafuProvider, sweep

backend = QuafuProvider().get_backend("Xiang")   # 正确支持空耦合图（Dongling）与非零物理编号（Xiang 84–167）
tqc = transpile(qc, backend, initial_layout=[84, 91], optimization_level=2)
job = backend.run(tqc, shots=1024)
counts = job.result().get_counts()
```

## 5. 统一操作层与能力清单（CLI & MCP 共用）

```python
import quafu
from quafu import operations

manifest = quafu.capabilities()                  # 完整 SDK / CLI / MCP / Skill 能力清单
env = operations.run_envelope("devices.list", {"paradigm": "gate"})
```

## 6. 异常与语言

所有异常继承 `quafu.QuafuError`：`NotLoggedIn`、`LoginFailed`、`LoginExpired`、`LoginRevoked`、`CredentialsError`、`BadRequest`、`PrecheckError`、`QuotaError`、`DeviceUnavailable`、`JobFailed`、`JobCancelled`、`JobNotFound`、`JobClosed`、`TaskNotFound`、`Timeout`、`ServerUnavailable`、`SubmitUncertain`、`ProtocolError`、`ClientOutdated`。

语言默认英文，可通过 `quafu.set_language("zh")`、`QUAFU_LANG=zh` 或 `quafu config set language zh` 切换中文。
