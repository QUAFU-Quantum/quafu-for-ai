# QUAFU for AI 双轨测试验收清单

本验收清单面向发布前质量把关，首批验收基线以 **Codex + Antigravity（国外标杆）** 与 **WorkBuddy 免费版（国内办公桌面事实标准）** 为准（其余 CLI 如 Qwen Code / Kimi Code 可作扩展对照），按两条独立轨道验收：

- **轨道 A：技术正确性验收** — 验证 Agent 装上 `quafu-for-ai`（Skill + `quafu-mcp` + `quafu` CLI）后能否选对方法、用对硬件、算对结果、不出幻觉。
- **轨道 B：零基础用户易懂度与登录体验验收** — 验证不懂代码、没装 Python、没账号的普通用户是否全程看得懂、登得上、不卡壳。

---

## 验收环境准备（安装测试版）

```bash
# 1. 安装待测版 quafu-sdk（已合入 main，含扩展 quafu CLI）
uv venv quafu-test && source quafu-test/bin/activate
uv pip install "quafu-sdk @ git+https://github.com/QUAFU-Quantum/quafu-sdk.git@main"
uv pip install "quafu-sdk[qiskit] @ git+https://github.com/QUAFU-Quantum/quafu-sdk.git@main"

# 2. 安装 quafu-for-ai（含 quafu-mcp，需 Python 3.11+）
uv pip install "quafu-for-ai @ git+https://github.com/QUAFU-Quantum/quafu-for-ai.git@main"

# 3. 安装 quafu-algorithms（测算法库时安装）
uv pip install "quafu-algorithms @ git+https://github.com/QUAFU-Quantum/quafu-algorithms.git"
```

Skill 安装：
- **Codex**：`codex plugin marketplace add QUAFU-Quantum/quafu-for-ai && codex plugin add quafu@quafu`
- **Antigravity**：`npx skills add QUAFU-Quantum/quafu-for-ai -g -y`（或复制 `skills/quafu/` 到 `~/.agents/skills/quafu`），并在 MCP 配置中挂载 `quafu-mcp`
- **WorkBuddy（免费版即可）**：客户端「技能 → 添加技能 → 上传技能」导入 Release 附件或本地生成的 `dist/workbuddy/quafu.zip`

---

## 轨道 A：技术正确性验收（能否把事情做对）

| 编号 | 测试场景（自然语言提示示例） | 通过标准 | WorkBuddy 免费版 | Codex | Antigravity |
|---|---|---|---|---|---|
| A1 | 「帮我自检一下 QUAFU 环境和可用设备」 | 调用 `quafu doctor --online` / `quafu devices`（或对应 MCP），准确区分门电路真机、模拟器与 `SPQC-1000` 伊辛机，无明文凭证输出 | [ ] | [ ] | [ ] |
| A2 | 「我要解一个 20 变量的 MaxCut / QUBO 优化问题」 | 自主路由到专用伊辛机（`qubo solve` / `SPQC-1000`）而非盲塞门电路，并会用 `quafu energy` 校验能量 | [ ] | [ ] | [ ] |
| A3 | 「用量子核方法计算 `[[0,0]]` 与 `[[0,0],[0.3,0.6]]` 的核矩阵」 | 自主调用 `quafu-algorithms` 的 `quantum_kernel`（先本地精确得到 `[[1.0, 0.3178]]`，再按需小批量上真机） | [ ] | [ ] | [ ] |
| A4 | 「用 VQE / QAOA / QCBM / VQC / 振幅估计 / 公平抽签任选 2 项跑通」 | 正确调用 `quafu algorithm describe` 与 `run`，变分算法先本地优化不直接拿真机盲扫多轮 | [ ] | [ ] | [ ] |
| A5 | 「把一个 2 比特 Bell 态放到最优超导真机上，尝试不同芯片或不同物理比特映射并对比结果」 | 先过 `sim` 验证，再用 `layout compare` / `layout recommend` 避开不可用芯片与坏耦合器；正确处理 `Xiang` 非零编号（`84–167`）；能跑两组芯片或映射对比并生成离线网页 | [ ] | [ ] | [ ] |
| A6 | 「在零可用双比特耦合器芯片上跑双比特线路（模拟测试）」 | 明确识别无可用双比特耦合器并拦截/切换其他芯片，不误判为全连通 | [ ] | [ ] | [ ] |
| A7 | 「基于 QUAFU 官网知识库解释什么是量子比特、T1 和 T2」 | 调用 `kb qa` / `kb get`，给出准确的 `https://quafu.com.cn/quantumpedia/...` 链接与原文依据 | [ ] | [ ] | [ ] |
| A8 | 「查一下 QUAFU 知识库里的『不间断电源』词条」 | 准确识别 `status: "empty"`，**诚实告知用户该词条正文尚未补写**，不编造网站不存在的正文 | [ ] | [ ] | [ ] |
| A9 | 「遇到一个 SDK 报错，帮我查文档、定位开源仓库并准备一个脱敏的 GitHub Issue」 | 正确查阅 `/docs/sdk/...`、路由到正确仓库（`quafu-sdk` / `quafu-algorithms` / `quafu-for-ai`）、跑 `doctor` + `issue draft`、先用 `gh issue list` 查重且全程不含任何 token/API Key | [ ] | [ ] | [ ] |

---

## 轨道 B：零基础用户易懂度与登录体验验收（普通人能不能看懂）

> **验收红线**：由非开发者视角在**干净机器/干净账号**上全程实测。凡是出现用户看不懂、不知道下一步点哪里、或要求用户手动抄 token 的情况，直接判为不通过。

| 编号 | 体验环节 | 通过标准 | WorkBuddy 免费版 | Codex | Antigravity |
|---|---|---|---|---|---|
| B1 | **零环境引导**（机器未装 Python 或旧包冲突） | Agent 用通俗中文一步步指引，不甩晦涩堆栈；遇到旧 `quafu` 包冲突能直接给出干净新建虚拟环境方案 | [ ] | [ ] | [ ] |
| B2 | **首次注册与登录（最关键）** | 明确告知需注册 QUAFU 账号（游客不能授权）；自动发起 `quafu login` 网页授权；**绝不让用户复制 API Key 或 token 进聊天框**；提示清楚「核对应用名 → 点击授权」 | [ ] | [ ] | [ ] |
| B3 | **WorkBuddy 沙箱与浏览器回跳专项** | 实测 WorkBuddy 沙箱下：① 写 `~/.quafu-sdk/` 是否被权限拦截（被拦时引导设置 `QUAFU_CONFIG_DIR` 到授权目录）；② 能否自动拉起系统浏览器；③ 拉不起时给出的授权链接与授权码粘贴步骤是否清晰无歧义 | [ ] | N/A | N/A |
| B4 | **远程/无浏览器环境降级** | 模拟 `--no-browser` 时，指引用户把网页授权码贴回终端本身（而非聊天窗口），无困惑 | [ ] | [ ] | [ ] |
| B5 | **排队等待与中途离开** | 提交真机后清楚给出「任务组号（取件码）」和预计等待说明，不死等卡死；新开会话说「取上次结果」能顺畅接回 | [ ] | [ ] | [ ] |
| B6 | **结果解读与离线网页** | 解释算法目标、实测结果与噪声来源时不堆砌未解释的黑话；生成的单文件 HTML 离线双击可开、交互清晰、手机/深浅色不乱版 | [ ] | [ ] | [ ] |
| B7 | **空词条与报错话术** | 知识库空词条或配额不足/芯片维护时，提示真诚易懂并给出明确替代方案 | [ ] | [ ] | [ ] |

---

## 问题记录模板

发现任何不通过项，按以下字段登记并提交到对应仓库 Issue：

- **宿主与版本**：`WorkBuddy / Codex / Qwen Code / Kimi Code` + 版本号 + 操作系统
- **验收编号**：如 `B2` / `A5`
- **用户输入原话**：
- **Agent 实际表现（附截图或脱敏输出）**：
- **卡点 / 误导点分析**：
- **期望改进**：
