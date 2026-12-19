---
name: quafu
description: 在 QUAFU 量子计算云平台（quafu.com.cn）上替用户自主规划并运行量子程序、求解组合优化与算法任务并基于网站知识库回答量子计算问题：支持 quafu-sdk 全部能力（门电路、扫参、迭代任务组、校准查询、Qiskit 适配、Ising/QUBO 专用量子计算机）、quafu-algorithms 算法库（VQE/QAOA/Grover自适应搜索/量子核/VQC/QCBM/振幅估计/QRNG/Deutsch）、自主按任务选算法与选芯片、多芯片与多物理比特映射（qubit layout）对比重试、quafu CLI 与 quafu-mcp MCP Server、抓取 quafu.com.cn 量子百科与文档问答、排查故障查文档并用 gh 向开源仓库提 issue、以及离线交互式结果网页。Use when the user mentions QUAFU, quafu-sdk, quafu-algorithms, quafu-mcp, quantum circuits, QUBO/Ising, chip/qubit layout optimization, or quantum computing knowledge-base Q&A.
---

# QUAFU：自主规划、运行与问答的量子计算工作流

QUAFU（<https://quafu.com.cn>）是北京量子信息科学研究院的量子计算云平台，提供理想模拟器、基于真机校准数据的带噪模拟器、九鼎拓扑模拟器、多台超导门电路真机（如 Baihua、Shenglian、Dongling、Shangfang、Xiang 等）以及专用光量子伊辛机（如 SPQC-1000）。

本 skill 面向两类场景统一工作：
- **执行与实验**：从任务需求出发，自主决定范式、算法、目标芯片与物理比特映射，先模拟验证，再多芯片/多映射尝试并解释结果、生成离线交互网页；
- **问答与排障**：基于 QUAFU 官网知识库（`/quantumpedia`）和官方文档（`/docs/sdk`、`/algorithms`、`/glossary`）回答量子计算问题；遇到 SDK/算法库/工具问题时先查文档和自检，再按规范用 `gh` 向对应开源仓库提 issue。

三种等价入口（同一份能力清单 `quafu capabilities` 驱动，优先顺序按当前宿主环境选）：
1. **MCP 工具（`quafu-mcp`）**：若当前会话已接入 `quafu_*` MCP 工具，直接调用（细节见 [references/mcp.md](references/mcp.md)）；
2. **正式命令行（`quafu --json ...`）**：`quafu-sdk` 自带零依赖扩展 CLI，覆盖全部 SDK、子包、映射分析、知识库检索与诊断能力（细节见 [references/cli.md](references/cli.md)）；
3. **Python SDK & 快捷脚本**：复杂定制逻辑用 `import quafu` / `import quafu_algorithms`（见 [references/sdk.md](references/sdk.md)），快速演练经典小线路和生成结果网页可继续使用 `python "$SKILL_DIR/scripts/qf.py"`。

---

## 1. 环境准备与登录（绝不碰明文凭证）

- **查环境与自检**：优先跑 `quafu --json doctor`（或 MCP `quafu_doctor`），确认 `quafu-sdk`（`>=0.3.1`）、可选 `qiskit`（`quafu-sdk[qiskit]`）、可选 `quafu-algorithms`（`quafu_algorithms`）及登录态。
- **安装**：
  ```bash
  uv venv .venv && source .venv/bin/activate
  uv pip install quafu-sdk                      # 核心零依赖 + 完整 quafu CLI
  uv pip install "quafu-sdk[qiskit]"            # 需要 Qiskit 线路、本地转译与固定初始映射时
  # 算法库（quafu-algorithms，含 VQE/QAOA/QCBM/VQC/量子核等 9 个算法）安装见 references/algorithms-lib.md
  ```
- **防旧包冲突**：若报「另一个包占用了 quafu 名字」，立刻新建干净虚拟环境，不要在脏环境里来回卸载。
- **登录**：先查 `quafu whoami`（已登录时 `quafu whoami --json` 返回结构化身份；未登录时退出码 1 并打印登录指引，不要当成 JSON 解析）。未登录时：
  - 本机有浏览器：后台运行 `quafu login`，请用户在浏览器完成网页授权（90 天有效，游客不可授权）；
  - SSH / 容器 / 远程终端：请用户在自己的终端执行 `quafu login` 并粘贴授权码到该终端；
  - 服务器 / CI / 无头环境：请用户登录 `https://quafu.com.cn` → 右上角「个人中心 → API Key」创建密钥（`qf_` 开头），自行设到环境变量 `QUAFU_API_KEY`；
  - **WorkBuddy 等桌面沙箱环境**：若无权写入 `~/.quafu-sdk/`，先在命令前将 `QUAFU_CONFIG_DIR` 设为当前已授权工作区内的目录（如 `QUAFU_CONFIG_DIR="$PWD/.quafu-sdk"`），并提醒用户该目录仅限本人可读。
- **铁律**：绝不让用户把 API Key、OAuth 令牌、授权码发进对话，绝不写入代码、日志、网页或 GitHub Issue。登录细节见 [references/login.md](references/login.md)。

---

## 2. 自主决策：按任务类型选范式、算法与工具

收到用户任务后，不要硬套单一线路模板，先按问题本质路由（完整能力表见 [references/algorithms-lib.md](references/algorithms-lib.md) 和 [references/algorithms.md](references/algorithms.md)）：

| 任务类型 | 首选范式与工具 | 说明 |
|---|---|---|
| 组合优化（MaxCut、排班、投资组合、QUBO / Ising，10–999 变量） | **专用伊辛机** `quafu qubo solve` / `quafu ising solve`（如 `SPQC-1000`） | 先用 `quafu devices --paradigm ising` 查在线设备，本地用 `quafu energy` 验算能量 |
| 小规模组合优化与变分研究（≤8 比特门电路） | `quafu-algorithms` 的 `qaoa`（`quafu algorithm run qaoa`）或内置 `qaoa-maxcut` | 先本地或 `sim` 寻优，真机仅做定参验证 |
| 量子化学 / 哈密顿量基态能量 | `quafu-algorithms` 的 `vqe`（`quafu algorithm run vqe`）或内置 `vqe-h2` | 真机通常只做定参评估（`max_rounds=0`） |
| 非结构化/评分表搜索 | `quafu-algorithms` 的 `grover_adaptive` 或内置 `grover` | 比较经典查询次数与量子轮次 |
| 量子机器学习（分类 / 核函数 / 分布生成） | `quafu-algorithms` 的 `quantum_kernel`、`vqc`、`qcbm` | 本地精确/采样核对后，再在真机小批量验证 |
| 概率/蒙特卡洛振幅估计 | `quafu-algorithms` 的 `amplitude_estimation` | 支持分组 Grover 幂次拟合与置信区间 |
| 真随机数与可验证公平抽签 | `quafu-algorithms` 的 `qrng` / `fair_draw`（Toeplitz 提取 + 承诺复算）或内置 `qrng` | 单比特真机（如 Dongling / Shangfang）即可高保真运行 |
| 量子算法原理教学 / 自定义线路实验 | `deutsch` / `bell` / `ghz` / `deutsch-jozsa` / `bernstein-vazirani` / `teleport` / 自写 QASM 或 Qiskit | 支持 `quafu submit`、`quafu sweep`、`quafu open-job`（线路写法规范见 [references/circuits.md](references/circuits.md)） |
| 量子计算概念、架构、硬件或 SDK 问答 | **知识库工具** `quafu kb qa` / `quafu_kb_qa` | 先查 `quafu.com.cn` 知识库与文档再回答，见第 5 节 |

---

## 3. 自主选芯片、挑物理比特映射（Qubit Layout）与多轮尝试

不要盲目把线路直接扔给某一台固定芯片，按以下闭环自主探索（算法细节与避坑见 [references/chip-and-mapping.md](references/chip-and-mapping.md)）：

1. **先盘点实时目标**：跑 `quafu --json devices`（或 `quafu_devices`），检查 `paradigm`、`status`、`n_qubits`、`queue`、`limits`。
2. **永远先做无噪与带噪验证**：
   - 逻辑正确性先过 `sim`（理想模拟，几秒完成，不占真机排队）；
   - 需要看目标芯片原生门与真实连接图上的无噪表现时，跑 `<chip>-sim-jiuding`（最多 30 个活跃比特，支持 `standby` 自动冷启动）；
   - 需要预估真机噪声时，跑 `<chip>-sim`（按最新校准数据的带噪模拟）。
3. **跨芯片对比再选真机**：
   - 跑 `quafu --json layout compare <chip1> <chip2> ... --qasm-file circuit.qasm`（或 `quafu_layout_compare`）。
   - 自动避开：`offline`/`calibrating`/`maintenance` 芯片、排队极长芯片（除非用户指定）、以及**当前可用双比特耦合器为 0 的芯片**（以实时 `layout compare` / `calibration` 为准，不写死芯片名；此类芯片仅适合单比特线路，双比特线路会被自动淘汰并给出原因）。
   - **非零物理比特编号**：像 `Xiang` 的物理编号是 `84–167` 而非 `0–83`；必须按 `calibration` 与 `layout recommend` 返回的真实物理编号映射，不要假设从 `0` 开始。
4. **同芯片多组物理比特映射对比与重试**：
   - 跑 `quafu --json layout recommend <chip> --qasm-file circuit.qasm --top 3`（或 `quafu_layout_recommend`），它会结合 `metadata.coupling_map`、硬件校准（CZ/1q 保真度、T1/T2、读出保真度）与我方实测覆盖层（自动剔除 `measured` 中 `edge`/`fail` 耦合器、优先 `pass` 耦合器），给出多组候选物理子图（优先 0-SWAP 嵌入）与分项得分。
   - 当默认编译（`compiler="qiskit"`）效果不理想、或用户希望压榨更高真机保真度时：
     - 用 `quafu --json qiskit transpile --target <chip> --qasm-file circuit.qasm --initial-layout '[...]'` 按候选 Layout A / Layout B 分别本地编译并复核实际边与原生门；
     - 以 `compiler="none"` 分别提交小批量 shots 实测对比，或切换到次优在线芯片重跑对比！
   - 若单台芯片突发校准/失败（`DeviceUnavailable` 或可重试 `JobFailed`），自主切换到 `layout compare` 排名的下一台在线芯片，或使用 `all-redispatch` / `all-race`。

---

## 4. 提交、异步等待、分析与可视化

- **提交与参数化**：
  - 单/多线路：`quafu --json submit --target <target> --qasm-file my.qasm --shots 1024`
  - 参数扫描：`quafu --json sweep --target <target> --input-json @sweep.json`
  - 迭代式变分任务组：`quafu --json open-job ...` → `quafu --json job append ...` → `quafu --json job close ...`
  - 伊辛/QUBO：`quafu --json qubo solve --target SPQC-1000 --input-json @qubo.json`
- **异步等待（先短后长，绝不死等）**：
  - 提交后立即把 `job_id` 告诉用户（「这是取件码，换会话也能凭它继续取」）。
  - 模拟器用 `quafu --json job wait <job_id> --timeout 120`；真机先 `60s` → `300s`，超时不会取消任务，随时可继续 `quafu --json job status/wait/results <job_id>`（细节见 [references/waiting.md](references/waiting.md)）。
- **分析与离线交互网页**：
  - 读出结果后对比理想分布，结合 `quafu calibration <calibration_id>` 里的读出保真度与耦合器质量，用人话解释算法目标、实测偏差与噪声来源（见 [references/explain-results.md](references/explain-results.md)）。
  - 用 `python "$SKILL_DIR/scripts/qf.py" page <job_id> [<job_id2> ...]` 生成单文件、零外部依赖的离线交互网页（支持多芯片/多映射/理想-带噪-真机同页对比，规范见 [references/visualization.md](references/visualization.md)）。

---

## 5. 基于 QUAFU 网站知识库回答量子计算问题

遇到量子计算原理、物理实现、芯片架构、术语、行业案例或 SDK 用法问题时，**先查 QUAFU 官网公开知识库，再作答**（细节见 [references/knowledge-base.md](references/knowledge-base.md)）：

1. 调 `quafu --json kb qa "<问题>"`（或 MCP `quafu_kb_qa`），必要时用 `quafu --json kb search` 和 `quafu --json kb get <slug>` 读原文。
2. 知识库优先读取公开的 `/industry-frame/guide/kb-index.json`（自动回退到 `kb-index.js` + `sitemap.xml`），覆盖 `/quantumpedia`（近 500 篇量子百科）、`/docs/sdk`（中英 SDK 手册）、`/algorithms`、`/glossary` 与 `/cases`，并自动本地缓存。
3. **空词条诚实原则**：若命中词条的 `status` 为 `"empty"` 或 `"stub"`（说明网站上该词条目前尚未补写完正文），**必须明确告知用户该词条在 QUAFU 知识库中目前为空/仅有简短简介**，再结合已发布的相关词条与通用量子计算知识补充回答，并附上规范的 `https://quafu.com.cn/quantumpedia/<slug>` 链接。

---

## 6. 排障、查文档、定位开源仓库与自主用 `gh` 提 Issue

遇到报错、疑似 bug 或缺失功能时，按顺序走完排查再提 issue（完整清单见 [references/troubleshooting-and-issues.md](references/troubleshooting-and-issues.md)）：

1. **查官方文档**：先用 `quafu --json kb search "<关键词>" --section docs` 查 `https://quafu.com.cn/docs/sdk`（及 `/en/docs/sdk`、`/docs/sdk/errors`、`/docs/sdk/cli`、`/docs/sdk/ising`）。
2. **定位正确开源仓库**（`quafu --json repo list` / MCP `quafu_repo_list`）：
   - `QUAFU-Quantum/quafu-sdk`：Python SDK、`quafu` CLI、`quafu.qiskit`、Ising/QUBO、校准/映射/KB 模块
   - `QUAFU-Quantum/quafu-algorithms`：9 个量子算法实现与本地/真机执行适配
   - `QUAFU-Quantum/quafu-for-ai`：本 Agent Skill、`quafu-mcp` MCP Server、CLI/MCP 文档与团队同步工作流
3. **自检与脱敏草稿**：跑 `quafu --json doctor --online`，再用 `quafu --json issue draft --repo <repo> --title "..." --summary "..."` 生成已脱敏的复现报告和查重命令。
4. **用 `gh` 查重并提 Issue**：
   - 先查重：`gh issue list --repo QUAFU-Quantum/<repo> --state all --search "<关键词>" --limit 5`；
   - 确认无重复且已检查不包含任何 token/API Key/隐私数据后，向用户确认（或在用户已明确授权时直接执行）：
     `gh issue create --repo QUAFU-Quantum/<repo> --title "..." --body-file <scrubbed.md>`
   - 若 MCP 已开启 `quafu_issue_create`，先 `dry_run=true` 预览再提交。

---

## 不要做的事

- 不要编造实验结果、芯片状态或空词条的正文内容；没跑完就说没跑完，词条为空就明说为空。
- 不要把大量扫参线路（几十上百条）或超额 shots 直接堆到真机上；真机机时是公共资源。
- 不要使用已废弃的旧包 `pyquafu` 写法，也不要自己手拼平台 HTTP 请求；一律走 `quafu-sdk` / `quafu` CLI / `quafu-mcp`。
- 不要把任何 API Key、OAuth 令牌、Cookie 或授权码写进对话、日志、网页或 GitHub Issue。
