# QUAFU 网站知识库与官方文档问答指南

当用户询问量子计算原理、硬件物理实现、系统架构、技术路线、术语概念、行业案例或 QUAFU 平台/SDK 用法时，Agent 应优先检索 `https://quafu.com.cn` 的公开知识库与文档，而不是仅凭记忆回答。

## 1. 公开数据源与索引机制

`quafu kb` 与 `quafu_kb_*` MCP 工具全部通过 `quafu-sdk` 的无凭证 `HTTPTransport` 抓取公开站点，**不依赖任何私有仓库**：

| 栏目 (`section`) | 公开网址 | 内容 |
|---|---|---|
| `quantumpedia` | `https://quafu.com.cn/quantumpedia/<slug>` | 近 500 篇量子计算百科词条（原理与计算模型、系统构成、技术路线、发展简史） |
| `docs` | `https://quafu.com.cn/docs/sdk/...`（英文 `/en/docs/sdk/...`） | QUAFU SDK 完整使用手册（安装、登录、提交、扫参、Qiskit、设备校准、伊辛机、CLI、报错） |
| `algorithms` | `https://quafu.com.cn/algorithms/...` | 平台公开算法讲解与实测记录 |
| `glossary` | `https://quafu.com.cn/glossary` | 中英对照量子计算术语表 |
| `cases` | `https://quafu.com.cn/cases/...` | 量子计算行业应用案例 |

### 快速 JSON 索引与自动回退

- **首选索引**：`{base_url}/industry-frame/guide/kb-index.json`（由网站 `ops/guide-pages.py build` 在每次内容更新时自动生成），单次请求即可拿到全部词条的 `slug`、标题、章节层级、摘要、小节标题、正文字数以及 **`status: "ready" | "stub" | "empty"`** 状态。
- **自动回退**：若所连站点尚未部署 `kb-index.json`，SDK 自动回退解析 `/industry-frame/guide/kb-index.js` + `/sitemap.xml` + `/industry-frame/guide/SOURCE.json`，并在按需读取正文时同样计算 `status`。
- **本地缓存**：索引（SQLite 倒排/中文二元组 + 英文词项）与已抓取正文缓存在 `~/.quafu-sdk/kb-cache/`（受 `QUAFU_CONFIG_DIR` 控制），依据 `SOURCE.json` 的 `commit` / `ETag` / `Last-Modified` 增量刷新；断网时自动使用本地缓存并返回 `stale: true`。

## 2. 常用命令与 MCP 工具

```bash
# 查看知识库缓存状态、词条总数与 ready/stub/empty 统计
quafu --json kb status

# 强制刷新站点索引
quafu --json kb refresh

# 关键词搜索（默认优先展示已写正文词条；加 --include-empty 可同时查看尚未补写的词条）
quafu --json kb search "表面码" --section quantumpedia --limit 8
quafu --json kb search "compiler none" --section docs --limit 5

# 读取单篇词条或文档全文
quafu --json kb get qubit
quafu --json kb get /docs/sdk/ising

# 面向问答的一键取证（返回排名靠前的多篇证据段落、规范链接、新鲜度与空词条状态）
quafu --json kb qa "超导量子比特的 T1 和 T2 分别受什么影响？" --limit 5
```

对应 MCP 工具：`quafu_kb_status`、`quafu_kb_refresh`、`quafu_kb_search`、`quafu_kb_get`、`quafu_kb_qa`；资源：`quafu://docs/index`、`quafu://kb/{id}`。

## 3. 回答规范与空词条处理原则

1. **先查后答、附规范外链**：引用知识库词条时使用面向用户的外层网址 `https://quafu.com.cn/quantumpedia/<slug>`（不要直接给内部 iframe 链接 `/industry-frame/guide/...`）。
2. **如实标注空词条 / 简短词条**：
   - 当命中词条的 `status == "empty"` 时，明确告诉用户：「QUAFU 知识库里的《词条名》（链接）目前正文尚未补写（仅有简短定位句）。以下先基于已发布的相关词条与通用量子计算知识为你解答……」
   - 当 `status == "stub"` 时，如实引用已有简述并说明正文仍在扩充中。
3. **离线缓存提示**：若返回 `stale: true`，简要提醒当前答案基于本地缓存、联网后可 `quafu kb refresh` 更新。
