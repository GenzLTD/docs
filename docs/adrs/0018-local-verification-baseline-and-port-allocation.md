# ADR 0018: 本地验证基线、跨仓双向分工与端口分配

- **Status**: **Accepted**（2026-12-31，Owners：`szpeter2026` / `zervi-genz`）
- **Date**: 2026-12-30
- **Deciders**: 组织 Admin（`szpeter2026` / `zervi-genz` / `szjason72` / `xiajason`）
- **Drafted-by**: AI 辅助起草（承接 [ADR 0015](0015-device-link-three-layer-boundary.md) D5 跨仓对拍门禁与 D7 台账义务）
- **Consulted**: [ADR 0015](0015-device-link-three-layer-boundary.md)（真源 / 97 checks 门禁 / HEAD 台账）· [ADR 0017](0017-device-identity-and-credentials.md)（device-auth v1.2 现状）· `four-machine-sg017-align.md`（四机三仓对齐金标准）· `thomas-v34-sim-runbook.md`（「华为机 = szpeter-Win」机器命名）· `docs/Nazha归口-ServBay承载方案.md` §3.1（既有端口占用）· `zervi-rust` 源码（`api-gateway/src/main.rs` 路由端口）· `looma-zervi/backend/.env`（PG/FLASK 端口口径）
- **Tags**: local-baseline, cross-repo-alignment, port-allocation, servbay, contract-gate, imartos, adr-0015
- **取证日期**: 2026-12-30（本机 Mac · `JasondeMacBook-Air.local`）

---

## Context

### 为什么需要本 ADR

三件事在 2026-12-29–30 集中暴露：

1. **本地仓状态与远端脱节，且不 fetch 就对拍**。本机 `looma-zervi` 有 **1 个未推送提交**（`1828d62 fix(schema): align gate to 80 tables and add genzltd PG migrations`），`PlanetX-harmony` 与 `zervi-rust` 另有未跟踪文件/改动。若不先 `fetch` 就跑对拍，判定的是**陈旧本地引用**，与 ADR 0015 D7 的台账义务直接冲突。
2. **数据库口径分裂**。ServBay PostgreSQL `127.0.0.1:5432` 上已有 `genzltd` / `looma` / `cortex` / `cortex_editorial` / `ppi_demo` 多个库，而项目里同时残留 Docker `pgvector` 的 5433 端口约定，两套并存的产物是"同一份数据两个去处"。
3. **端口占用靠记忆**。`:5300` 与 `:5200` 撞车已在 `thomas-verification-chain-2026-11-06.md` §12 坑 26 记过一次（`FLASK_PORT=5200` 覆盖 `run_core.py` 的 5300 默认值）；`zervi-rust` 里 `jobfirst-slice` 与 `application-service` 都以 3005 为默认值，是同一类未爆的撞车。

### 2026-12-30 本机取证

| # | 现状 | 证据 |
|---|---|---|
| 1 | 契约门禁**已在 CI 常驻运行且为绿** | `GenzLTD/ImartOS` workflow `device-link contract`：run `52491227027`（2026-12-29 09:28 UTC，schedule）日志两行 —— `ImartOS self-check: 25 checks, 0 failed, 3 repositories skipped` 与 `Cross-repo contract (--require-all): 97 checks, 0 failed, 0 repositories skipped`；PR 触发路径同样绿（run `52135228003`，2026-12-27） |
| 2 | 协议面仍是 **v1.1**，v1.2 未落地 | `ImartOS/docs/device-link-v1.md` 首部：`版本：v1.1 · 2026-12-22 · 状态：已实现（真机握手/下发验收通过）`；ADR 0015 Amendment A1（2026-12-25）仅记录 v1.2 设备凭证增量的**设计**，未改协议文件 |
| 3 | 「华为机」= **szpeter-Win**，工作目录 `C:\Users\HUAWEI\` | `thomas-v34-sim-runbook.md` 机器表头一行原文：「华为机 = szpeter-Win（workdir `C:\Users\HUAWEI\`）」 |
| 4 | 三仓 = **looma / planetx / zervi** | `four-machine-sg017-align.md` §一「金标准」表三栏：`looma` / `planetx` / `zervi`，与四机表逐机三列一一对应 |
| 5 | 本机 ServBay PG 上库已成型 | `psql -h 127.0.0.1 -p 5432 -lqt` → `cortex` / `cortex_editorial` / `genzltd` / `looma` / `ppi_demo` / `postgres`；`looma-zervi/backend/.env` 明写 `PG_PORT=5432` |
| 6 | 5433 已空置 | `lsof -iTCP:5433` 无监听（Docker `pgvector` 容器未运行） |
| 7 | `jobfirst-slice` 默认端口与 `application-service` 相撞 | `zervi-rust/api-gateway/src/main.rs:412` 路由 `application-service → 3005`、`:440`/`:470` 注释记「jobfirst-slice 端口已从 3005 让到 3008（解 D7 冲突）」，但 `zervi-rust/jobfirst-slice-service/src/main.rs:154` 自身默认仍是 `3005` |

---

## Decision Proposal（请逐条审阅）

### D1（基准线台账 —— 对拍前必须先对齐）

**任何跨仓对拍动作开始前，必须先 `git fetch`，再声明本机处于哪种状态，并把台账写进当次记录。台账最少包含五列：**

| 列 | 口径 | 不这么做的后果 |
|---|---|---|
| 仓 | 完整 `owner/repo` | 不知道对的是哪一份拷贝 |
| 分支 | 须为**默认分支**（`main`），或**显式声明特性分支名** | 在特性分支上对拍等于对拍了一个没人会发布的态 |
| HEAD | 完整 SHA（建议短 7 位 + 全称同记） | SHA 对不上无法复现 |
| 工作区状态 | `git status --porcelain` 的行数与逐行内容 | 未跟踪文件里可能藏着 `.env`，也可能藏着半成品 |
| 契约门禁结果 | `97 checks, 0 failed` 的**当日 run 链接与 run id** | 「97 checks 绿」没有出处时不可引用（ADR 0015 R1 措辞纪律） |

**判定规则**：

- `fetch` **在先**，对拍**在后**。用未 fetch 的 `origin/main` 算差距 = 判「陈旧本地引用」，记 `lag-unverified`，**不算 PASS**（沿用 `four-machine-sg017-align.md` §二判据）。
- 本地**领先**远端的提交同样要记，且必须显式标注「未推送」—— 它不在远端，对拍结论对别人不可复现。
- 工作区不干净**不阻塞**对拍，但必须逐行列出；含 `.env` / 密钥类文件的条目必须先处置再记录。
- 台账是**记录义务**，不改变 ADR 0015 D5 的门禁语义：**基线数字不是验收标准，CI 绿才是**。

**本机当前台账（2026-12-30，供评审对照）**：

| 仓 | 分支 | HEAD | 工作区 | 与 `origin/main` 关系 |
|---|---|---|---|---|
| `GenzLTD/looma-zervi` | `main` | `1828d62` | 8 项（3 个 `.env.bak-*` / `backend/tests/fixtures/` 等未跟踪） | **领先 1 个未推送提交** `1828d62 fix(schema): align gate to 80 tables and add genzltd PG migrations` |
| `GenzLTD/PlanetX-harmony` | `main` | `064c56e` | 2 项（`dfx-reports/` / `local-gateway.env.off` 未跟踪） | `lag=0`（fetch 后） |
| `GenzLTD/zervi-rust` | `main` | `7cf5ce8` | 0 项 | `lag=0`（fetch 后） |

> `PlanetX-harmony` 的 `064c56e` 与 ADR 0015 §Context 第 4 项记录的 `PlanetX-harmony=064c56e` 一致 —— 台账格式可直接沿用 ADR 0015 的记录口径。

### D2（双向分工与真源）

- **D2-1 双机分工**：我方（Mac · `JasondeMacBook-Air.local`）与华为机（szpeter-Win · `C:\Users\HUAWEI\`）**各持 looma / planetx / zervi 三仓的独立 clone**，各司其职：同一批仓在两台机器上各跑一遍，构成**双机交叉验证**。任一机单独的结果**不构成**对拍结论。
- **D2-2 真源不可争**：**契约与向量变更一律以 `GenzLTD/ImartOS` 为真源** —— `ImartOS/docs/device-link-v1.md`（协议正文）与 `ImartOS/docs/device-link-v1.vectors.json`（权威向量）。其余仓**以原样拷贝方式引用，不各自改写**（口径与 `device-link-v1.md` 首部声明一致）。消费仓发现协议缺陷 → 回报 ImartOS，不在消费仓就地修协议。
- **D2-3 v1.2 保持 draft**：device-auth v1.2（设备凭证增量，ADR 0015 Amendment A1 / ADR 0017 D3）在**本期不推进实现**，协议面按 **v1.1** 走（`device-link-v1.md` = v1.1 · 2026-12-22 · 已实现）。v1.2 相关字段不进入本期任何仓的实现范围。
- **D2-4 门禁落点不变**：跨仓对拍门禁继续挂在 ImartOS 的 CI（`tools/check_device_link_contract.py --require-all`），四仓 = `ImartOS` / `ai-passport-pilot` / `m5stack-cores3-lite` / `PlanetX-harmony`；任一仓缺席或常量漂移即红。

### D3（数据库合并 —— 本地统一 ServBay PG）

- **D3-1 唯一实例**：本地数据库**统一使用 ServBay PostgreSQL `127.0.0.1:5432`**。`genzltd` / `looma` / `cortex` / `cortex_editorial` / `ppi_demo` 为**同实例不同库**，不再为不同项目各自拉起 PG 容器。
- **D3-2 默认不拉 pgvector 容器**：本地**默认不再额外拉起 Docker `pgvector`**，**释放 5433**。需要 pgvector 能力时走 ServBay 实例内的扩展或按需临时启用容器（启用时须用 5433 并在台账注明）。
- **D3-3 端口口径统一**：应用侧数据库连接一律指向 `127.0.0.1:5432`（`looma-zervi/backend/.env` 现有 `PG_PORT=5432` 已是此口径，其余仓按此对齐）。数据库**迁移文件按库分发**：`looma-zervi` 的 `genzltd` PG 迁移随该仓走（见 D1 台账中未推送提交 `1828d62` 的标题），不集中到第三个仓。
- **D3-4 不删既有库**：`5432` 上现存库一律保留，合并指的是**不再新建实例**，不是清理数据。

### D4（端口分配表）

**本机（Mac · JasondeMacBook-Air）端口分配 —— 下表即约定，占用方须显式登记**：

| 端口 | 用途 | 归属仓 | 依据 | 2026-12-30 实测 |
|---|---|---|---|---|
| 5432 | ServBay PostgreSQL | 平台（ServBay） | D3-1；`looma` `.env` `PG_PORT=5432` | 占用（postgres） |
| 5200 | looma 宿主（Flask） | `looma-zervi` | `run.py` 默认；`thomas-verification-chain` §12 坑 26 | 空闲 |
| 5300 | Thomas Core 独立进程 | `looma-zervi` | `run_core.py` 默认 | 空闲 |
| 8010 | Tatha 主仓 | Tatha | `zervi-rust/.env` `TATHA_BASE_URL=http://127.0.0.1:8010` | 空闲 |
| 8020 | looma 辅助服务 | `looma-zervi` | **本机无既有出处**（新规划，见 OQ3） | 空闲 |
| 11434 | Ollama | 平台 | 通用约定 | 占用（ollama） |
| 3003 | resume-service | `zervi-rust` | `api-gateway/src/main.rs:404` | 空闲 |
| 3004 | job-service | `zervi-rust` | `api-gateway/src/main.rs:408` | 空闲 |
| 3005 | application-service | `zervi-rust` | `api-gateway/src/main.rs:412` | 空闲 |
| 3008 | jobfirst-slice | `zervi-rust` | `api-gateway/src/main.rs:440`/`:470`（自 3005 让出） | 空闲 |
| 3333 | api-gateway | `zervi-rust` | `api-gateway/src/main.rs:362`（`GATEWAY_PORT` 可覆盖） | 空闲 |
| 8800 | variety_wp | `variety` | 本机 compose 编排 | 占用（docker） |

**D4 附带两条硬约束**：

- **D4-1 `FLASK_PORT` 与核端口的互斥**：`looma-zervi/backend/.env` 中 `FLASK_PORT=5200` **必须保持注释态**。`load_dotenv(override=True)` 会让该行覆盖 `run_core.py` 的 5300 默认值，直接把宿主顶到核端口上（`thomas-verification-chain` §12 坑 26）。起核时显式传 `FLASK_PORT=5300`。
- **D4-2 `jobfirst-slice` 必须显式指定 3008**：其自身默认端口（`jobfirst-slice-service/src/main.rs:154`）仍是 **3005**，与 `application-service` 撞车。网关侧已按 D7 让到 3008，但**服务侧默认值未同步** —— 启动 jobfirst-slice 时须显式传 3008，否则服务间抢占。**本 ADR 不改代码**，登记为 R2 风险项 + OQ2。

### D5（资源优化）

- **D5-1 常驻最小化**：本地**常驻仅 ServBay 基础服务**（含 PostgreSQL 5432）。其余一律按需启动，用完即停。
- **D5-2 Docker 按需启用**：Docker 容器**按需启用**，不设"开机自启全量拉起"。启动的容器**端口一律绑定回环**（`127.0.0.1`），不绑 `0.0.0.0` 对外暴露。
- **D5-3 中间件不默认启动**：**MySQL、Redis、MongoDB 不默认启动**。需要时单起，用完即停；与 D3 同向 —— 不为每个项目各留一套常驻数据库。
- **D5-4 资源口径以本表为准**：端口占用与容器数量纳入日常自检项；冲突时**先查本表再起服务**，不在记忆里分配端口。

### D6（发布与 PR 协同）

- **D6-1 协议面**：本期发布**按 v1.1 牌机协议面推进**（`device-link-v1.md` = v1.1 · 2026-12-22 · 已实现，真机握手/下发验收已通过）。v1.2 **待裁定**，不在本期实现范围（承接 D2-3）。
- **D6-2 PR 边界**：**PR 只提交各自负责的仓** —— 协议/向量变更只出现在 `ImartOS`；消费仓 PR 只含消费仓自身改动，不得夹带协议文件副本的改写。
- **D6-3 跨仓联动的必要条件**：任何影响对拍基线的改动（改了协议常量、向量、或消费仓的对应字段），**必须先落真源仓再推消费仓**，并在 PR 正文附 D1 台账与当日门禁 run 链接。
- **D6-4 契约变更的评审要求**：真源 PR 需至少一名 Owner 审阅；变更向量须同时给出**旧值→新值**与**受影响的消费仓清单**。

---

## Consequences

- **正面**：对拍不再有"两个陈旧引用互相证明"的空间；数据库与端口从"每人一套"收敛为一份可查表；本机资源占用下降；协议面范围锁定在已验收的 v1.1。
- **代价**：`looma-zervi` 未推送的 `1828d62` 必须处置（推送或明确丢弃），否则 D1 台账长期带红；`jobfirst-slice` 启动需多传一个端口参数；`8020` 在认领前属于**预留空位**。
- **纪律**：D1 的台账是**记录义务**，不产生新的门禁语义 —— 门禁仍然是 ADR 0015 D5 的 ImartOS CI `97 checks, 0 failed`。

## Risks

| # | 风险 | 缓解 |
|---|---|---|
| R1 | 把「97 checks 绿」读成「链路可交付」 | 沿用 ADR 0015 R1 措辞纪律；D6-1 锁定 v1.1 范围；完成状态只记在验收文档 |
| R2 | `jobfirst-slice` 仍以 3005 默认值启动 → 与 `application-service` 抢端口 | D4-2 要求显式传 3008；建议后续把服务侧默认值改为 3008（**改代码另开 PR，不在本 ADR 范围**） |
| R3 | 台账沦为「填表不看」，或只记 PASS 不记 dirty | D1 把「本地领先远端的提交」列为必记项 —— 领先提交是最易被漏、且对拍不可复现的一类 |
| R4 | 双机分工被理解成「各改各的」→ 同一处缺陷只在一台机被发现 | D2-1 要求两机各跑一遍；D2-4 门禁在 CI 上对四仓统一判定，不依赖单机 |
| R5 | 合并到单 PG 实例后，某库被误操作影响其他项目 | D3-4 明确"合并不等于清理"；各库账号/权限分离由各仓自行收敛（本 ADR 不统一规定账号策略） |
| R6 | 8020 长期占位无人认领，或被随手占用 | 已登记为 OQ3 待认领；占用前须回填本表 |

## Open Questions

1. **双机分工的具体形态**：D2-1 只固定了「两机各持三仓、各跑一遍」的边界。**日常改动分工**（哪台机主改哪个仓、发现缺陷先在哪台机复现）请 Owners 明确 —— 这决定 D6-2「各自负责的仓」的具体清单。
2. **`jobfirst-slice` 默认端口是否改为 3008**：D4-2 目前靠启动参数兜底。是否直接改 `jobfirst-slice-service/src/main.rs:154` 的默认值为 3008？（属代码变更，需另开 PR）
3. **8020 归属**：`looma` 辅助服务预留了 8020，但本机无既有出处（无仓、无配置、无文档引用）。请认领或改派。
4. **D1 台账的落点位置**：台账随每次对拍记录在案外，是否需要在 `GenzLTD/docs` 建立固定台账文件（如 `local-baseline-ledger.md`）以便跨机比对？
5. **v1.2 的裁定时机**：D2-3 把 v1.2 锁在 draft。是否设定与 D6-1 类似的复核触发点（例如 v1.1 协议面验收闭环后）？

## 参考

- [ADR 0015](0015-device-link-three-layer-boundary.md) D5（跨仓对拍门禁）/ D7（HEAD 台账）/ Amendment A1（v1.2 增量设计）/ Context §4（2026-12-24 的 HEAD 基线）
- [ADR 0017](0017-device-identity-and-credentials.md) D3（设备密钥 P-256 裁定）/ OQ2（算法裁定）
- `GenzLTD/ImartOS`：`docs/device-link-v1.md`（v1.1 · 2026-12-22）· `docs/device-link-v1.vectors.json` · `tools/check_device_link_contract.py` · `.github/workflows/device-link-contract.yml`
- `GenzLTD/ImartOS` CI run `52491227027`（2026-12-29 09:28 UTC）日志：`97 checks, 0 failed, 0 repositories skipped`
- `four-machine-sg017-align.md`（四机三仓金标准与对齐判据）· `thomas-v34-sim-runbook.md`（机器命名：华为机 = szpeter-Win）· `thomas-verification-chain-2026-11-06.md` §12 坑 26（`FLASK_PORT` 顶掉核端口）
- `GenzLTD/zervi-rust`：`api-gateway/src/main.rs:362/404/408/412/440/470`（端口与路由）· `jobfirst-slice-service/src/main.rs:154`（默认端口 3005）
- `GenzLTD/looma-zervi`：`backend/.env`（`PG_PORT=5432`；`FLASK_PORT=5200` 注释态）· `backend/tests/fixtures/` · `1828d62`（未推送：genzltd PG 迁移）
- `docs/Nazha归口-ServBay承载方案.md` §3.1（既有端口占用：5200 Looma / 5211 gfcc kernel / 5220 Nazha）

## 审阅方式

请在本 PR 中按格式回复：D1–D6 逐条 `同意 / 不同意（理由）/ 修改为 …`；Open Questions 1–5 逐项给选择。

**特别需要 Owners 拍板的三处**：D2-1/OQ1（双机分工的具体清单）、D4-2/OQ2（`jobfirst-slice` 是否改默认端口）、D3-2（5433 释放后 pgvector 能力的落点是否需要额外方案）。

---

## Owner 裁决（2026-12-31，Owners：`szpeter2026` / `zervi-genz`）

**Status → Accepted**。D1–D6 按原文采纳；Open Questions 逐项裁定如下：

| 项 | 裁定 |
|---|---|
| OQ1 双机分工 | 分工按**任务/PR 归属**，不按机器锁仓：谁起头谁负责推 PR，另一机做对拍复核（D2-1「两机各持三仓、各跑一遍」保留）。当前默认侧重：Mac 侧（`8bt8rcrg95-coder`）主责 docs/ADR 与 ImartOS 契约真源；华为机（`szjason72`）主责固件（`ai-passport-pilot` / `m5stack-cores3-lite`）与真机联调。 |
| OQ2 `jobfirst-slice` 默认端口 | **同意改为 3008**，另开小 PR 修改 `jobfirst-slice-service/src/main.rs:154` 默认值（本 ADR 不含代码改动）。 |
| OQ3 8020 归属 | **撤回预留**：无既有出处，D4 表改为「未分配」；任何服务认领前须先回填 D4 表。 |
| OQ4 D1 台账落点 | **同意**在 `GenzLTD/docs` 建固定台账文件 `docs/local-baseline-ledger.md`，每次对拍追加；建文件另开 PR。 |
| OQ5 v1.2 复核触发点 | 以「v1.1 协议面验收闭环 **且** 跨仓门禁 `--require-vectors` 开启后为绿」为复核触发点。 |
| D3-2 pgvector 落点 | 同意默认不拉 Docker `pgvector`、统一 ServBay `127.0.0.1:5432`；需要 pgvector 时按需临时启用容器（端口绑回环、用 5433、台账注明）。 |
