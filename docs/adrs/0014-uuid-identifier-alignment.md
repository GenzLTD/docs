# ADR 0014: 标识符与 UUID 口径 —— 对照 GB/T 17969.8-2024 的现状盘点与分阶段对齐

- **Status**: **Accepted**（2026-12-22 组织 Admin 审阅通过：`szpeter2026` APPROVE 并合入 main；按 `adrs/README.md`，Admin 单人 Accept 即生效）
- **Date**: 2026-12-22
- **Deciders**: 组织 Admin（`szpeter2026` / `zervi-genz` / `szjason72` / `xiajason`）
- **Drafted-by**: `zervi-genz`
- **Consulted**: [ADR 0012](0012-thomas-identity-unification.md)（身份统一）· [ADR 0013](0013-cross-system-isolation-boundary.md)（跨系统隔离边界）· GB/T 17969.8-2024 · 五仓与 12 月三个新仓的源码/契约现状（取证日期 2026-12-22）
- **Tags**: uuid, identifier, gb-t-17969.8-2024, iso-iec-9834-8, contracts, interoperability, conformance
- **附件**: 无（证据路径直接列在正文）

---

## Context

### 为什么需要本 ADR

组织各仓目前都在用 UUID 或类 UUID 的标识符，但**没有一份跨仓统一的口径**：

- 主业务主键多用服务端生成的 UUIDv4 字符串，但存储类型有 SQLite/PG 的 `TEXT`，也有 PG 原生 `UUID`；
- 同一套系统里同时存在 36 位带连字符、32 位无连字符、带业务前缀（`tle_`、`att_`、`resume-`、`app-`）、8 位大写邀请码、8 位十六进制消息 id，以及非 UUID 的 `short_id`；
- 三端与固件侧对 UUID 的使用不一致：鸿蒙只用 `generateRandomUUID()` 做登录 state，小程序完全不用 UUID，护照用 `short_id`，ImartOS 只在 BLE GATT 里有标准 128-bit UUID；
- 2026-12-19 至 12-22 新增的三个私有项目仓（`ai-passport-pilot`、`m5stack-cores3-lite`、`ImartOS`）没有继承任何 UUID 规则。

本 ADR 用国家标准 **GB/T 17969.8-2024** 作为外部基线做一次现状对比，冻结「哪些叫 UUID、哪些不叫」「谁生成、怎么存、怎么传、能不能当凭证」的口径，并给出**分阶段、不改存量、不破坏对外契约**的落地步骤，供组织成员逐项审阅对齐。

### 外部基线：GB/T 17969.8-2024 是什么

| 项 | 内容 |
|---|---|
| 标准号 | GB/T 17969.8-2024（推荐性国家标准，非强制 GB） |
| 中文名称 | 信息技术 对象标识符登记机构操作规程 第8部分：通用唯一标识符(UUIDs)的生成及其在对象标识符中的使用 |
| 发布/实施 | 2024-05-28 发布、2024-05-28 实施；代替 GB/T 17969.8-2010 |
| 采标关系 | **等同采用 ISO/IEC 9834-8:2014**（ITU-T X.667 同源） |
| 归口 | 全国信息技术标准化技术委员会（TC 28） |
| 规定内容 | 128 位 UUID 的格式与生成规则；三种生成机制（基于时间、基于名称、基于随机数）；UUID 的记法、结构和表示；在 OID / URN 中的用法；保留位、变体比特、字段、排序关系 |
| 不规定 | 业务主键选型、数据库列类型、业务前缀、短 ID、客户端 nonce 策略、认证授权、跨后端 ID 域划分 |

> 版本边界：GB/T 17969.8-2024 承接的是 2014 年的 ISO/IEC 9834-8，覆盖的是 v1（时间）/ v3（名称-MD5）/ v4（随机）/ v5（名称-SHA-1）这一代 UUID 体系；**不包含**后来 RFC 9562 提出的 v6 / v7 / v8。若未来想用时间有序的 UUIDv7，需要单独立项决策，不能宣称「符合 GB/T 17969.8-2024」。

### 目标与非目标

**目标**：在不修改任何既有数据与已发布契约语义的前提下，形成一套可审阅、可测试、与国标不冲突的组织口径，并分阶段落到契约、代码与 CI。

**非目标**：
1. 不重写任何存量 ID，不做数据迁移；
2. 不把 `documents.id`（i64）或 `short_id` 改成 UUID；
3. 不把 UUID / `short_id` 变成认证凭证；
4. 不强制小程序、固件、BLE 引入业务 UUID；
5. 不在本 ADR 内引入 UUIDv7 或更换国家标准基线。

---

## 标准要点与本组织相关维度

| 维度 | GB/T 17969.8-2024 的定位 | 对本组织的含义 |
|---|---|---|
| 位宽与结构 | 128 bit；含版本、变体比特与保留位 | 任何称「UUID」的值都必须是 128 bit 标准 UUID，不能拿 8 位码/自增号冒充 |
| 生成机制 | 时间、名称、随机三类 | 我们已有代码全部是随机（v4）或 PG `gen_random_uuid()`，属标准允许机制 |
| 记法/表示 | 规定标准记法、结构、表示，及 OID/URN 用法 | 对外统一使用标准字符串表示；`urn:uuid:` 仅用于需要 URN 的场景 |
| 唯一性 | 全球唯一或大概率全球唯一，无需集中登记 | 服务端/随机生成即可，不引入发号器或登记机构 |
| 对象标识符 | 可作为 OID 弧 / URN 的组成部分 | 当前组织不使用 OID；无强制要求 |
| 业务语义 | 不涉及 | 业务类型、前缀、表归属、生命周期均由本 ADR 与各仓契约定义 |

**结论**：GB/T 17969.8-2024 只解决「UUID 这个 128 位数字怎么写、怎么生成」。它不能替代组织自己的 ID 规范；本 ADR 的「Decision Proposal」部分就是补这层缺失。

---

## 现状盘点（2026-12-22 取证）

> 取证方法：逐仓 grep 与抽查源码/契约/schema；只记录可复现的事实路径。

### 1. looma-zervi（Python + SQLite/PostgreSQL 迁移）

| 项 | 现状 | 证据 |
|---|---|---|
| 主键生成 | `str(uuid.uuid4())`，Python 标准库 UUIDv4 | 各 routes / `backend/src/db/manager.py` |
| 主键存储 | SQLite `TEXT PRIMARY KEY`，schema 注释写明 `looma uuid4` | `backend/src/db/core_schema.sql:6`、`backend/src/db/manager.py:40` |
| 对外契约 | `users.id` = UUID；契约字段直接标注 `"id": "uuid"`、`persistent_id = users.id (UUID)` | `backend/contracts/identity.v1.json:8,206`、`harmony.v1.json:31`、`payment.v1.json` |
| 派生短 ID | `tle_{uuid_short}`（timeline）、`att_{uuid_short}`（trust） | `backend/contracts/timeline.v1.json:84`、`trust.v1.json:35`、`docs/TIMELINE_EVENT_MODEL.md:49,53` |
| 文件路径 | `uuid.uuid4().hex`（32 位无连字符） | `jobs_routes.py:686,729`、`resume_routes.py:293,437` |
| 邀请码 | `str(uuid.uuid4())[:8].upper()`（8 位大写） | `backend/src/api/routes/referral_routes.py:105` |
| 幂等键 | payment 通知用 `notification_uuid` 去重（Apple JWS 字段，非自造 UUID） | `backend/contracts/payment.v1.json:73,109` |

### 2. zervi-rust（Rust 网关 + 多 service）

| 项 | 现状 | 证据 |
|---|---|---|
| 业务主键 | 各 service `Uuid::new_v4().to_string()`；表多为 `text PRIMARY KEY` | `job-service/src/seeking_window.rs:697-698`、`jobfair.rs`、`checkin.rs`、`application-service/src/routes.rs:150`、`company-service/src/routes.rs:80,97`、`api-gateway/src/{consent,game_profile,referral,local_auth}.rs`、`auth-service/src/services/auth_service.rs:83,208` |
| schema | journal/fair/checkin 等表 `id text PRIMARY KEY` | `shared/jobfair_v1.sql`、`shared/jobfair_checkin_v1.sql` |
| 派生前缀 ID | `resume-{Uuid}`、`app-{Uuid}` | `jobfirst-slice-service/src/store.rs:46,115` |
| 文件路径 | `format!("jd-match/{}/{}", user_id, Uuid::new_v4().simple())`（32 位 hex） | `job-service/src/routes.rs:418,743` |
| 邀请码 | `Uuid::new_v4().simple().to_string()[..8].to_uppercase()` | `api-gateway/src/referral.rs:260` |
| PG 原生 UUID | IAP 两表 `id UUID PRIMARY KEY DEFAULT gen_random_uuid()`、`app_account_token UUID`；但 `user_id TEXT` | `payment-service/schema_v0.1.sql:28,34,64,67`、`shared/genzltd_schema_v0.3.sql` |
| 非 UUID 主键 | `documents.id BIGSERIAL`（i64） | `contracts/jobs/MATRIX.md:17`、`contracts/jobs/jd_match.v1.json` |
| 跨后端稳定引用 | `external_id = sha256_hex(owner_id + "\n" + markdown)`（64 位 hex） | `contracts/jobs/resume_identity.v1.json` |

### 3. 契约与治理

| 项 | 现状 | 证据 |
|---|---|---|
| ID 域隔离 | 明确 looma `documents.id`=UUID 与 zervi-rust `documents.id`=i64「域不同不可互传」 | `zervi-rust/contracts/jobs/MATRIX.md:17`、`jd_match.v1.json` |
| 客户端 nonce | `gfcc/signal.envelope.v1.json` 规定 nonce 为客户端生成 uuid4 hex，作幂等键组件 | `zervi-rust/contracts/gfcc/signal.envelope.v1.json:30-35` |
| UUID 不作凭证 | 客户端/user/device UUID 不是认证依据，只是 lookup hint；外域身份按 issuer 映射到 `principal.sub`；URL 不放原始 user/device UUID | `gfcc-contract-review/contracts/invitation.v1.json:17,158,231,245,275` |
| 身份映射 | Supabase `sub`（UUID）→ `users.supabase_uid` → looma user；`email_hash(sub)=sha256(uuid)` 与 looma `sha256(email)` 不同域 | `GenzLTD/docs/docs/adrs/0012-thomas-identity-unification.md` |
| 组织级规范 | 无 `.github` 规范仓、无 UUID 专章；本 ADR 是首份 | `GenzLTD/docs` 现状 |

### 4. 客户端、固件与新项目仓

| 仓 | 现状 | 性质 |
|---|---|---|
| `PlanetX-harmony` | `LoginPage.ets:281` 用 `util.generateRandomUUID()` 生成 `loginRequest.state` | 仅作一次性 state/防重放，不是业务主键 |
| `planetx-miniprogram` | 全仓无 UUID；分析 session 用 `sess_${Date.now()}_${random}`；本地草稿用 `b${Date.now()}...` | 非 UUID 的本地句柄 |
| `ai-passport-pilot` | 采用 `short_id`：`^[A-Za-z0-9]{4,32}$`（4 位 hex 兼容）；明确为 look-up key，不是认证凭证 | 非 UUID |
| `ImartOS` | 无业务 UUID；`docs/device-link-v1.md` 定义 BLE GATT 固定 128-bit Service/Characteristic UUID 与 8 位十六进制消息 id `m`；`hello_ack.entry_url` 形如 `…/j/{event_id}?short_id=defc`，URL 携带 look-up key `short_id` | BLE UUID 是协议常量（D 类）：**形态必须为随机生成的完整 128-bit 值，不得套用蓝牙基础 UUID 后缀 `0000xxxx-0000-1000-8000-00805f9b34fb`**；v1.0 真源中的 `0000d1e0-…`/`0000d1e1-…`/`0000d1e2-…` 为占位符且形态错误，已于 ImartOS `9a349e5`（`device-link-v1.md` v1.1）替换为随机值（Service `f037f70b-31a1-4734-864f-bf17913f39bc`、RX `0c289b39-d3e3-46e2-99e0-a8f1f5a0d555`、TX `02536e6f-96a2-4efb-91ae-d133d27a084e`，见 D1/D2/D6）。`m` 非 UUID；`entry_url` 有意携带 `short_id`，因 `short_id` 非 UUID 且属公开入口，不触发 `invitation.v1` 的 URL 禁令 |
| `m5stack-cores3-lite` | 无 UUID | 不适用（固件骨架） |

---

## 对比矩阵（Gap Analysis）

| # | 维度 | 标准 / 应有口径 | 现状 | 结论 |
|---|---|---|---|---|
| G1 | 128 位 UUID 主键 | 随机/名称/时间机制均被标准允许 | 全部用 v4 / PG `gen_random_uuid()` | **符合**，无需改 |
| G2 | 标准表示 | 标准记法；对外可互操作 | 主路径为 36 位小写带连字符；另有 32 hex、前缀形式 | 需**分类**：36 位是 UUID，其余是派生句柄，不叫 UUID |
| G3 | 存储类型 | 标准不规定 | `TEXT`（looma/zervi 大部）与 PG 原生 `UUID`（IAP 两表）混用 | **可接受差异**，但需写清边界：对外一律字符串，同表/引用列类型一致 |
| G4 | 生成位置 | 标准只规定算法 | 绝大多数服务端生成；少量 PG 默认值；客户端 UUID 仅用于非业务 state/nonce | 需统一文字规则（见 D3） |
| G5 | 非 UUID 句柄 | 标准不覆盖 | `short_id`、8 位邀请码、8 hex 消息 id、`sess_*`、`resume-*`/`app-*`、`tle_*`/`att_*` | **显式登记为非 UUID**，禁止当凭证或冒充 UUID |
| G6 | 客户端 UUID | RFC/契约：不能作认证依据 | 目前只用于 state/nonce；invitation 契约已明确禁止当认证 | **符合**，写入口径保持 |
| G7 | 跨后端传递 | 标准不覆盖 | UUID 域 vs i64 域已隔离，靠 `external_id` 稳定引用 | **符合**，保持现状 |
| G8 | 新仓（ImartOS / 护照 / CoreS3） | 不强制引入 UUID | 护照用 `short_id`，ImartOS 仅 BLE 常量 UUID | **无需改造**：业务上先不引入设备 UUID |
| G9 | 版本演进 | GB/T 17969.8-2024 只到 v5 一代 | 未使用 v6/v7/v8 | 保持 v4；引入 v7 需另立 ADR |
| G10 | 组织级规范文档 | — | 缺失（本次补） | 本 ADR + 阶段 1 契约补位 |

### 主要风险

- **风险 R1（误宣称合规）**：把「用了 UUIDv4」说成「整个 ID 体系符合国标」。国标不覆盖业务前缀、存储、认证与跨系统映射，对外表述需限定为「UUID 生成与格式符合 GB/T 17969.8-2024」。
- **风险 R2（过度统一导致破坏）**：把存量的 `tle_*`、`resume-*`、`short_id` 或 `documents.id` 强行改成规范 UUID，会破坏既有数据与客户端兼容；本 ADR 明确不动存量。
- **风险 R3（跨存储类型 JOIN）**：PG 内 `TEXT` 与原生 `UUID` 列比较/关联需显式 cast，新表随意选型会制造隐式性能与报错问题；由 D3 约束「同表及引用列类型一致」。
- **风险 R4（版本漂移）**：RFC 9562 已定义 v7 等新版本，但国标仍基于 ISO/IEC 9834-8:2014；未经新 ADR 不得以「国标」名义引入。

---

## Decision Proposal（请组织成员审阅）

> 以下 D1–D7 为本 ADR 拟冻结的口径，Accept 后作为各仓契约与实现依据；如不同意请按编号提出修改。

- **D1（唯一合法的「UUID」）**：组织内称「UUID」时，仅指 **128 位 UUIDv4（随机生成）**，对外表示统一为 **36 位小写带连字符的 8-4-4-4-12 规范字符串**。需要 URN 形式时使用 `urn:uuid:` 前缀。其他任何 8 位码、短 ID、32 位 hex、带前缀字符串都不得称为 UUID。
  - **例外：蓝牙 GATT 的 128 位 Service/Characteristic UUID 属协议常量（D 类），只要求为随机生成的完整 128 位值、不得套用蓝牙基础 UUID 后缀 `0000xxxx-0000-1000-8000-00805f9b34fb`，不适用 v4 版本位要求。** 它是 128 位值但不是 UUIDv4，故不在本条「UUID = v4」的称谓范围内，统一按 D 类协议常量登记。
- **D2（四类标识符分类）**：
  - **A 类 · 业务 UUID**：实体主键/外键（如 `users.id`、`jobfair_events.id`、`applications.id`），服务端生成 v4，稳定不复用；
  - **B 类 · 派生标识**：带前缀或变换形态的字符串（`tle_{uuid_short}`、`att_{uuid_short}`、`resume-{uuid}`、`app-{uuid}`、32 hex 路径段），保留现状，不称 UUID，格式与唯一性由各自契约/表约束；
  - **C 类 · 业务句柄/短码/随机串**：`short_id`（4–32 位字母数字）、8 位邀请码、8 hex 消息 id（`m`）、`sess_*` 分析会话 id。此类值有生命周期、可回绕、可变更。**C 类不是 UUID，也不具备认证语义**；任何系统不得以 C 类单独作为身份或授权依据。其中 `m` 的唯一性边界：**仅在单次 BLE 连接内唯一，允许回绕，不跨连接、不持久化**，不得当作全局唯一 ID 或幂等键使用。
  - **D 类 · 协议常量**：编译期固定、永不变化的值——BLE GATT 128-bit Service/Characteristic UUID、`device-link-v1.md` 的 `\n` 分帧终止符、`err.code` 枚举等。D 类与 C 类同属「非 UUID」，但语义不同：C 类是运行时业务句柄，D 类是协议级固定常量；两者不得混列。D 类不是 UUID，也不具备认证语义。
- **D3（生成与存储）**：
  - 持久化业务对象的主键由**服务端生成** UUIDv4；与用户输入无关；不得由客户端指定主键；
  - 客户端生成的 UUID 仅允许用于 nonce、请求 `state`、幂等键组件等临时用途，**不得**作为用户/设备身份或授权依据；
  - 存储实现允许因库而异：SQLite / `TEXT` 列为标准字符串；PostgreSQL 新表可使用 `TEXT` 或原生 `UUID`，但**同一表及其引用列必须类型一致**；已使用 `DEFAULT gen_random_uuid()` 的表保持现状；
  - 对外 API、日志、事件、跨服务传输一律使用规范字符串；跨后端不互传内部 ID 作权威引用（沿用 ADR 0012 与 `resume_identity.v1.json` 的 `external_id` / principal 映射）。
- **D4（前缀与派生 ID 登记）**：现有前缀白名单为 `tle_`、`att_`、`resume-`、`app-` 以及 32 hex 路径段；新增业务前缀须在各仓契约或本 ADR 的 Amendment 中登记后才能上线。带前缀字符串不是 UUID 的标准表示，禁止拿前缀做跨系统类型解析的唯一依据。
- **D5（版本策略）**：组织继续使用 UUIDv4；不引入 UUIDv6/v7/v8，除非国家标准更新或另立 ADR 评估并完成跨仓兼容设计。
- **D6（设备与护照侧）**：`ai-passport-pilot`、`ImartOS`、`m5stack-cores3-lite` 当前不引入设备业务 UUID；`short_id`（C 类）与 BLE GATT 常量 UUID（D 类）维持原定位。在 `device-link-v1.md` 中，设备身份 = `short_id` + BLE 广播名（`Passport-XXXX`），二者均**不可当鉴权依据**；若后续设备需要稳定身份，应另立 ADR 定义设备凭证/公钥机制，不能复用 `short_id` 或 BLE UUID 充当认证。
- **D7（表述边界）**：任何对外说明只能声称「UUID 生成与格式符合 GB/T 17969.8-2024（等同 ISO/IEC 9834-8:2014）」，不得扩大为「全部标识体系符合国标」。

---

## 分阶段落地路线（Step-by-step）

> 原则：先审阅冻结口径，再改文档/契约，最后才动代码与 CI；存量数据零迁移。每阶段产出独立 PR，可回退。

### 阶段 0 · 审阅与 Accept（已完成：2026-12-22）

1. 提交本 ADR 为 **Proposed** PR（`GenzLTD/docs`），组织成员逐条审阅 D1–D7 与 Open Questions。
2. 由组织 Admin（`szpeter2026` / `zervi-genz` / `szjason72` / `xiajason`）决定是否 Accept；有分歧先改 ADR 文稿，不在实现 PR 里争论。
3. **完成标志**：ADR Status 改为 Accepted（或记录否决/修订意见）。

### 阶段 1 · 契约定稿（Accept 后第 1 周）

1. 在 `zervi-rust/contracts/` 新增机器可读的 `ids/uuid.v1.json`（或等价路径，由 zervi-rust owner 定），内容仅包含：`canonical` 正则、版本约束 v4、`urn:uuid:` 形式、三类标识分类与非凭证声明；**不重复**标准全文，只引用 GB/T 17969.8-2024。
2. `looma-zervi/backend/contracts/` 以同内容拷贝或引用同一契约，保持两后端一致。
3. 在各相关契约补格式/语义注记：
   - `zervi-rust/contracts/jobs/{fair_match,jd_match,resume_identity}.v1.json`；
   - `looma-zervi/backend/contracts/{identity,timeline,trust,payment}.v1.json`；
   - `gfcc/signal.envelope.v1.json`（nonce 已是 uuid4 hex）、`invitation.v1.json`（客户端 UUID 非权威）；
   - `ai-passport-pilot/contracts/jobfair-checkin-v1.json`（`short_id` 非 UUID、非凭证）；
   - **`ImartOS/docs/device-link-v1.md`**：新引入 C 类/D 类标识最多的一份——`m`（8 hex）、`short_id`（回传）、`err.code` 枚举、三处 BLE GATT UUID。须显式声明「本文件引入哪些标识符、各属哪一类」，并按 D1 例外与 D2/D6 把 BLE UUID 改为随机完整 128-bit 值、补 `m` 的连接内唯一边界。
4. 更新 `contracts/jobs/MATRIX.md` 的标识列，链到本 ADR。
5. **完成标志**：契约 PR 通过各自 CI，无对外响应字段/语义变更。

### 阶段 2 · 代码与校验（Accept 后第 2–3 周）

1. **zervi-rust**：新增/复用统一 UUID 校验工具，所有**新增**输入边界按规范串校验并归一化；新实体主键继续 `Uuid::new_v4()`；给 `resume-`/`app-` 等前缀 ID 补注释说明其非 UUID。
2. **looma-zervi**：统一 `str(uuid.uuid4())` 生成路径；检查返回体均为规范小写串；在 schema 注释续写 `looma uuid4` 口径；给 `tle_`/`att_` 前缀增加非 UUID 注释。
3. **payment-service / genzltd_schema_v0.3.sql**：确认 IAP 两表原生 `UUID` 列在 API 输出时序列化为规范字符串、`user_id` 维持 `TEXT`，不新增跨类型外键。
4. **客户端/固件**：鸿蒙 `state` 与非业务 nonce 维持现状；小程序不引入业务 UUID；ImartOS/护照/CoreS3 无改动。
5. **完成标志**：改动仅限新增校验/注释/测试，既有接口 200/201 响应不变；各仓测试绿。

### 阶段 3 · CI 与防回归（Accept 后第 3–4 周）

1. 各仓在测试中加入 UUID 格式断言（v4 版本位、变体位、8-4-4-4-12 小写）；新增主键/响应字段若输出 UUID 必须命中契约正则。
2. 契约 JSON 内加入 `pattern`（标准字符串）与说明，CI 校验契约 schema。
3. 代码评审清单补三条：客户端 UUID 是否被误当身份、前缀 ID 是否被误称 UUID、PG `TEXT`/`UUID` 引用列是否一致。
4. 跨仓一致性验收器（`GenzLTD/conformance` 若适用）补 UUID 格式检查项。
5. **完成标志**：CI 新增检查生效且不产生存量用例噪声；文档站点构建通过。

### 阶段 4 · 存量例外登记与收尾（持续）

1. 登记并保持不动的例外：`documents.id`（BIGSERIAL）、`short_id`、8 位邀请码、8 hex 消息 id（`m`）、`sess_*` 分析 ID、`resume-*`/`app-*`、`tle_*`/`att_*`、32 hex 路径段、BLE GATT 固定 UUID（D 类协议常量；形态要求见 D1 例外，v1.0 占位符须先按 v1.1 更正为随机完整 128-bit 值）。
2. 不进行存量数据回填、不把 `user_id` 从 `TEXT` 迁到 `UUID`。
3. 未来若确需时间有序 UUID（v7）或设备身份 UUID，另开 ADR，不修改本 ADR 原文。
4. **完成标志**：例外清单在本 ADR 或附件中有唯一记录；后续新增标识可追溯到口径。

---

## Open Questions（请审阅人逐项回复）

1. **输入宽容度**：对外 API 收到大写或带 `{}`/`urn:uuid:` 的 UUID 时，是「解析归一化为小写规范串」还是「直接 400」？  
   *建议默认*：新接口解析后归一化、非法格式 400；存量接口不改行为，仅在契约注明。
2. **PG 新表选型**：是否约定「新表默认 `TEXT`，只有纯 PG 域（如支付/账本）才用原生 `UUID`」？  
   *建议默认*：按此约定，但允许 owner 在 schema 注释中说明例外。
3. **前缀登记 owner**：B 类前缀是「仅现有四个 + 32hex」冻结，还是给一个申请入口？  
   *建议默认*：冻结现有；新增走本 ADR Amendment，由组织 Admin 批。
4. **`short_id` 长度/字符集**：是否需要在本 ADR 统一成 `^[A-Za-z0-9]{4,32}$`，并与护照契约逐字一致？  
   *结论（已有现成答案，无需再讨论）*：`device-link-v1.md` §3.2 已用 `^[A-Za-z0-9]{4,32}$` 校验 `hello_ack.short_id`，与 `jobfair-checkin-v1.json` 逐字一致。本 OQ 按「以 `jobfair-checkin-v1.json` 为准」冻结，不扩到其他场景。
5. **设备 UUID**：ImartOS 后续要不要给设备发业务 UUID？  
   *建议默认*：暂不；先由后续设备凭证 ADR 决定。
6. **是否评估 UUIDv7**：是否要在国标更新前保持 v4？  
   *建议默认*：保持 v4，除非出现明确的时序索引性能诉求并单独立项。

---

## 参考

- GB/T 17969.8-2024《信息技术 对象标识符登记机构操作规程 第8部分：通用唯一标识符(UUIDs)的生成及其在对象标识符中的使用》（等同 ISO/IEC 9834-8:2014，代替 GB/T 17969.8-2010，2024-05-28 实施）。
- ISO/IEC 9834-8:2014；RFC 4122（UUID 的 IETF 传统定义，与 ISO 口径同源；RFC 9562 为后续扩展，不在本 ADR 采纳范围）。
- [ADR 0012](0012-thomas-identity-unification.md)、[ADR 0013](0013-cross-system-isolation-boundary.md)。
- 代码/契约证据路径见「现状盘点」各表。

## 审阅方式

请在本 PR 中按以下格式回复（或行内评论）：

- D1–D7：`同意 / 不同意（理由） / 修改为 …`
- Open Questions 1–6：逐项给出选择或新选项
- 阶段 0–4：是否有遗漏仓、遗漏契约或顺序调整

无异议后由组织 Admin 在本 PR 之外按流程将 Status 记为 Accepted。
