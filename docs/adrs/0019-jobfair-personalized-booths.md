# ADR 0019: jobfair 展位牌个性化推荐 —— 身份绑定、求职意愿与 hub 侧选择

- **Status**: **Accepted**（2027-01-01，Owners：`szpeter2026` / `zervi-genz`；D2 / D3 以文末「Owner 裁决」修订为准）
- **Date**: 2027-01-01
- **Deciders**: 组织 Admin（`szpeter2026` / `zervi-genz` / `szjason72` / `xiajason`）
- **Drafted-by**: 华为机侧（`szjason72`，真机联调方）
- **Consulted**: [ADR 0015](0015-device-link-three-layer-boundary.md)（三层角色/协议真源）· [ADR 0017](0017-device-identity-and-credentials.md)（设备身份与凭证，v1.2 draft）· [ADR 0018](0018-local-verification-baseline-and-port-allocation.md)（本地基线/双机分工）· `ImartOS/docs/device-link-v1.md`（v1.1）· `ai-passport-pilot/feature/passport-pilot/docs/three-layer-role-contract.zh_CN.md`（v0.2.3 §2.2）· `looma-zervi@53f273e`（PR #76 `/booths`）· 华为机本地 M5/三牌联调实测
- **Tags**: jobfair, booth, personalization, device-link, m5-hub, looma, privacy, consent, adr-0015, adr-0017
- **取证日期**: 2027-01-01（华为机本地仿真 + 106 展位验收场 `e24d0ccc-9f17-4aed-869e-45cc7bf71fd5`）

---

## Context

### 为什么需要本 ADR

PR #76 已合并（`looma-zervi@53f273e`），106 公开端点 `GET /v1/jobfair/events/<event_id>/booths` 已上线并验收：验收场 `e24d0ccc-9f17-4aed-869e-45cc7bf71fd5` 返回 12 个展位（9 家有 `short_name`、3 家空串），全部 `booth_no + 空格 + short_name ≤ 20` 字符。M5 hub 已在本地原型中消费该端点，按 §2.2 选出 3 行并下发三张牌：

- hub 实测：`booth-select served_by=hub input_bytes=2145 input_booths=12 output_lines=3 cache=miss`；
- 三张牌均 `result_ack {"shown":true}`，但**三张牌显示完全相同的三行**（`A01 温氏食品集团` / `A02 康方赛诺医药` / `A03 莱恩医药研究院`）。

这证明“106 展位数据 → M5 选行 → 牌机渲染”链路已通，但**不满足实地场景**：三张牌对应三位不同求职者，求职意愿/简历/目标岗位/城市不同，不可能展示同一组展位。当前实现只能算“现场统一展位提示”，不是可投入实地场景的个性化玩法。

同时当前存在两个结构性缺口：

1. **身份链未接上**：`/booths` 是公开场次级接口，不接收 `short_id`；三张牌当前也未在验收场建立 active bind（`short_id → user_id`），106 无法知道“这块牌是谁”。
2. **M5 当前为全局缓存**：本地原型把 `/booths` 结果缓存为一份全局 `g_boothCache`，所有 peer 复用，没有按 `short_id` 分流；需改为按 peer 取候选并记录参与度。

### 现状取证（2027-01-01）

| # | 断言 | 证据 |
|---|---|---|
| 1 | PR #76 已合并，`/booths` 已上线且无鉴权/无外呼/无 PII | `looma-zervi` `origin/main=53f273e`；106 实测 200/count=12；端点代码 `jobfair_event_routes.py` 的 `event_booths()` |
| 2 | 绑定链已具备基础实现 | `POST /v1/jobfair/check-in`（需登录+`jobseeker_core` 同意）、`/check-in/visitor`（无鉴权访客）、`/passport/bind`（`@require_auth`；`jobfair_checkins.bind_status='active'`、`user_id`）；`passport/view` 已按 active bind 给出“已绑定会话/已入场·未绑定” |
| 3 | 星途/匹配底座已有可用事实 | `match_reports` / `match_report_items`（`user_id`、company、job、rank、score 等）、在线简历、求职窗口（seeking session）、收藏/投递/预约、`/v1/jobs/match` 等；无需新造 LLM |
| 4 | M5 当前只消费 `/passport/view`；本地原型已加 `/booths` | `m5stack-cores3-lite@16c4054` 仅 `fetchViewFrom106`；本地未提交原型新增 `parseBoothsView` + `event`/`booths` + 全局缓存 |
| 5 | 三牌为不同用户的差异化展示尚不存在 | 本地原型三牌同 `result_show`；验收场三牌未绑定不同用户 |
| 6 | 三层契约 §2.2 要求 M5 参与可测 | `three-layer-role-contract v0.2.3` §2.2：上下文组装/选择/降级措辞至少一项在实验板完成并逐次记录“由哪一层服务、输入长度、输出长度、缓存是否命中”；只转发 JSON 不算参与 |

---

## Decision Proposal（供团队研讨逐条回复）

### D1（目标与边界）

jobfair 展位牌的实地玩法 = **按牌机背后的用户身份与求职意愿做差异化展位推荐**，但必须维持三层边界：

1. **106 仍是唯一权威**：身份、绑定会话、同意、简历/求职意愿/MBTI/匹配结果/收藏/投递全部留在 106；106 只输出“候选展位事实”；
2. **M5 hub 做个性化选择与组装**：按 peer 的 `short_id` 取候选、选 2–3 行、压到 20 字符内，并记录参与度日志（§2.2）；
3. **牌机是哑终端**：只渲染 `booth_no + short_name`，不持有简历/学校/MBTI/分数/token；不新增 BLE 协议字段、不改牌机固件、不升 `device-link-v1`（本期仍 v1.1）；
4. **`short_id` 非凭证**（ADR 0014 D6 / ADR 0017 D2）：不得把 `short_id` 当登录态或授权依据，个性化端点须额外处理身份/同意/访问控制。

### D2（身份与同意前置链）

个性化必须满足全部条件：

```
牌机 short_id
  → 本场 jobfair_checkins（访客签到/登录求职者签到）
  → POST /v1/jobfair/passport/bind 建立 active 会话（user_id）
  → 用户同意 jobseeker_core（缺失即拒绝个性化，仅通用回退）
  → 求职意愿/在线简历/求职窗口/匹配报告（至少一项可用）
  → 按当前 event_id 过滤本场已登记企业（有 booth_no/short_name）
```

- `short_id`、`user_id`、`event_id` 三者必须属于同一场次且 `bind_status='active'`；会话失效/被 supersede/revoke → 不返回个性化候选。
- **未绑定、未同意、无求职意愿、无匹配数据**：回退到通用场次展位（现有 `/booths`）或提示“绑定后获取个性推荐”；不得用通用数据伪装个性化。
- 不同牌必须对应不同 `user_id`；同一 `short_id` 同一时刻只允许一个 active bind（沿用现有部分唯一索引）。

### D3（106 只读派生端点，建议新增）

建议在 `looma-zervi`（场景域）新增只读端点（名字待评审，不改变现有公开 `/booths`）：

```
GET /v1/jobfair/passport/booths?short_id=<short_id>&event_id=<event_id>
```

- **响应只含事实候选**，建议最多返回 5–6 个（给 M5 选择空间，不替 M5 排版）：

```json
{
  "event_id": "...",
  "event_name": "2027 春季招聘会·展位验收专场",
  "event_status": "open",
  "personalized": true,
  "candidates": [
    {"booth_no": "B02", "short_name": "海洋农业投资集团"},
    {"booth_no": "A01", "short_name": "温氏食品集团"}
  ]
}
```

- **禁止进入响应的内容**：简历文本、学校/专业/性别/年级/头像、MBTI 原文、匹配分数数字、匹配理由/技能明细、token、`user_id` 原值、`checkin_id` 等。仅返回 `booth_no` 与公众可见 `short_name`（必要时加稳定的 `reason_code` 供 M5 选行，但不得下发到 BLE）。
- **排序来源（确定性、只读、热路径零 LLM/零外呼）**：复用星途/匹配现有数据，按优先级投影到本场企业：
  1. 本场 `active` 绑定用户的 `match_reports` / `match_report_items` 中命中本场企业/岗位的结果；
  2. 求职窗口（target role/city/type）与在线简历（目标岗位/技能/城市/行业）和本场企业 `industry/city`、岗位标题的交集；
  3. 本场收藏/投递/预约等显式行为（可选）；
  4. 仍不足时用场次登记顺序补齐，打 `personalized` 标记需真实（无任何用户侧依据时返回 `personalized:false` 走通用列表）。
- **回退**：`short_id` 不合法/未绑定/无同意/无候选 → 返回通用展位（可复用 `/booths` 结果）并 `personalized:false`；响应不得泄露失败原因细节（只给通用状态）。
- **隐私/访问控制**：该响应比通用展位更贴近个人偏好；当前 `/booths` 是无鉴权公开接口，不能直接把个人化结果塞进 `/booths`。本 ADR 要求：
  - 走独立路径 + rate limit + 审计日志（who/when/short_id/event_id，不记录简历内容）；
  - 短 ID 仅作查询句柄，不能扩展成认证；**服务端访问凭据方案见 OQ1**（在 v1.2 hub/device 凭证落地前，建议至少限制为同场次 active 会话 + 只返回 booth_no/short_name 这类低敏公共事实；若评审认为仍不够，则本端点暂只在受控内网/带 hub token 下开放）。
- `/booths` 保持现状（公开、通用、无 PII），供 M5 未绑定回退/无个性化场景使用。

### D4（M5 hub 改造）

1. **按 peer 拉取/缓存**：cache key = `event_id + short_id`（TTL 60s），移除当前全局单一 `g_boothCache`；三牌各自请求候选，刷新仍串行（一次只服务一个 peer 的阻塞 HTTP，避免 BLE keepalive 断档）。
2. **选择与校验仍在 hub**：从 `candidates` 中按顺序跳过空 `short_name`、`booth_no` 为空、`booth_no + 空格 + short_name > 20 UTF-8 字符` 的行，取最多 3 行；headline 用 `event_name`（≤24 字符截断），TTL 120；不截断全称、不编造简称。
3. **回退**：
   - `personalized:false` 或个性化端点失败 → 使用通用 `/booths` 结果（或已有 event 展位缓存）；
   - 通用也失败 → `degraded` 视图（沿用现有 backoff/降级）。
4. **参与度日志（§2.2 必测）**：每次下发记录
   `booth-select served_by=hub peer=<short_id> event=<event_id> personalized=<true|false> input_bytes=<body len> input_booths=<候选数> output_lines=<选中行数> cache=<hit|miss> lines=<selected>`
   并保留 hub 的 select/降级措辞职责；不得只透传 106 的 `lines`。
5. **不变量**：牌机端零改动；`result_show` 仍 v1.1 形状；`kind` 建议继续用 `jobfair.nearby`（展位/现场导览，避免挪用 `device.status`），若评审要求改用 `jobfair.checkin` 则统一口径并更新测试向量/文档（仅文档说明，不改枚举）。

### D5（验收与测试数据）

**本地仿真先行（不碰 106）**：
1. 在仿真库为 `BP01A7K2` / `BP02C9M4` / `BP03F6P8` 绑定 3 个不同测试用户（不同目标岗位/城市/行业、不同同意/求职窗口/简历/匹配报告）；
2. looma 派生端点返回 3 组不同候选（至少两组不同）；
3. M5 按 peer 拉取并下发；三牌 `result_ack shown=true`，且至少两组 `lines` 不同；未绑定牌走通用列表；
4. 日志含 `personalized` / `input_bytes` / `output_bytes` / `cache`；BLE 帧和响应中无简历/学校/MBTI/分数/token。

**106 真机验收前置（由 owner/运营执行）**：
- 在验收场/真实场为三块牌建立三套 `check-in + /passport/bind`（三个不同账号、同意 + 求职窗口 + 简历/意愿/匹配数据）；或明确改用受控测试场；
- 验证 `GET /v1/jobfair/passport/booths` 三牌返回不同候选，公网验收后再记录台账；
- 未绑定访客牌不得展示个性化内容（只能通用展位/提示）。

### D6（范围与发布）

- 本期只做 **场景域只读派生 + M5 选择/下发 + 数据/测试**；**不做**：牌机固件新功能、BLE 协议变更、`device-link/bind` v1.2、牌机直连 106、展示匹配分数/理由/简历、LLM 实时生成展位。
- `looma-zervi` 改动独立 PR（端点 + 排序 + 测试 + 可选迁移）；`m5stack-cores3-lite` 改动独立 PR（per-peer 取数/选择/日志 + host tests）；`ImartOS`/`PlanetX-harmony` 不在本期改（手机仍走既有路径）；`GenzLTD/docs` 台账记录三牌身份/场次/验收证据。
- 106 生产写入（测试账号/绑定/场次）必须走 owner 审批与备份；不得把测试数据混入真实场次。

---

## 开放问题（请逐项回复）

| # | 问题 | 建议 |
|---|---|---|
| OQ1 | 个性化端点访问控制：沿用 `short_id` 作为查询句柄（只返回 booth_no+short_name）还是要求 hub 服务凭据/网关 token（待 v1.2）？ | 本地/内测先限定同场次 active bind+同意+审计+只返回公共展位事实；公网正式放量前补服务侧凭据（ADR 0017 域） |
| OQ2 | 排序主数据源：直接读 `match_reports` / `match_report_items`，还是调用现有星途匹配接口实时计算？ | 优先复用已有 `match_reports`（无外呼、可复现）；无报告时降级到简历/求职窗口规则投影 |
| OQ3 | 端点命名/形态：新增 `/v1/jobfair/passport/booths`，还是扩展 `/booths?short_id=`？ | 新增独立路径避免污染公开通用接口；旧 `/booths` 不变 |
| OQ4 | 匿名访客是否也允许个性化（若有浏览意愿但无账号）？ | 本期不做；未绑定一律通用/提示，避免无 consent 的个人化推断 |
| OQ5 | `kind` 用 `jobfair.nearby` 还是 `jobfair.checkin`？ | 建议 `jobfair.nearby`（现场展位导览）；需 M5/牌机/文档统一 |
| OQ6 | 三块测试牌在 106 的测试账号/场次由谁建、能否用生产测试场？ | owner 审批；本地仿真先验证；生产数据写入走备份/报备，不污染真实场次 |
| OQ7 | 个性化数据的隔离分级（ADR 0013/0002）：展位候选列表是否属个人偏好数据、留存/审计期限？ | 只返回公共展位事实；不落 BLE、不返回分数/理由；日志不记录简历内容；评审定级 |
| OQ8 | 106 事件已关闭/会话过期/短 ID 被 supersede 的行为 | 一律 `personalized:false` 回退通用/degraded；不泄露历史偏好 |

---

## Consequences

- **正面**：把“统一展位提示”升级为“每位求职者自己的展位推荐”；不改 BLE/牌机即可落地；106 事实 + M5 选择符合三层契约；可复现、可审计、无实时 LLM 成本。
- **代价**：需要运营侧为测试/真实用户建立 bind + 同意 + 意愿数据；M5 需 per-peer 缓存与更复杂日志；106 新增排序投影与隐私/审计处理；三牌不再共享一份视图，缓存与刷新复杂度上升。
- **纪律**：无 active bind/同意数据不得输出个性化；不为了展示效果编造匹配/分数；“三牌显示不同”是验收判据，不是可选项。

## Risks

| # | 风险 | 缓解 |
|---|---|---|
| R1 | 匿名 `short_id` 端点暴露个性化偏好 | active bind + 同意 + 同场次校验；只返回 booth_no/short_name；限流/审计；OQ1 决定是否要求 hub 凭据；敏感字段绝不返 BLE |
| R2 | 用户无简历/无匹配报告 → 看起来“没个性化” | 明确降级规则（简历/求职窗规则投影或通用列表）；`personalized:false` 显式标记；产品提示“绑定/完善意愿后个性推荐” |
| R3 | M5 三牌分别请求阻塞 BLE 主循环 → keepalive 断档 | 按 peer 串行刷新 + 60s 缓存 + 失败退避；复用现有 backoff；实测每轮只服务一个 peer |
| R4 | `match_reports` 是全局/过期数据，命中本场企业的比例低 | 按本场 `jobfair_event_companies` 过滤；-rank 不足时用企业 `industry/city` + 简历/窗口规则补齐；MVP 可先人工/运营验证样本 |
| R5 | 测试数据混入真实场次/需写 106 | 本地仿真先行；生产只建专用测试场或经 owner 审批并备份；结束关闭场次 |
| R6 | 直接复用星途模块内部接口导致耦合/副作用 | 只做只读投影，不调用写接口/不触 LLM 外呼；与星途 owner 确认数据源口径（OQ2） |

## 落地步骤（建议执行顺序）

1. **本地仿真（looma PR worktree + M5 本地）**：仿真库造 3 个不同用户/意愿/绑定 → 新增派生端点+测试 → M5 改 per-peer 取数/选择/日志 → 三牌显示不同 `lines`；
2. **团队评审本 ADR**：逐项回复 D1–D6 与 OQ1–OQ8；owner 定访问控制与测试数据路径；
3. **106 测试数据**：owner 审批后建 3 个测试账号/意愿/绑定（或专用测试场）并备份报备；
4. **双机对拍**：华为机三牌真机 + Mac 侧复核端点/台账，记录 `result_ack shown=true`、三牌差异、无 PII；
5. **放量前**：补齐 ADR 0017 相关 hub/服务凭据（如审查要求）与隐私/限流审计；不在未满足前宣称“可实地放量”。

## 参考

- `looma-zervi@53f273e`：PR #76 展位端点/简称回填/QCC 状态前缀修复；`backend/src/api/routes/jobfair_event_routes.py`（`/booths`、`/passport/bind`、`/check-in`）
- `ai-passport-pilot`：`feature/passport-pilot/docs/three-layer-role-contract.zh_CN.md` v0.2.3 §2.2
- `m5stack-cores3-lite@16c4054` + 本地未提交 `/booths` 原型；`ImartOS/docs/device-link-v1.md` v1.1
- `ImartOS/docs/device-domain-scenario-boundary.md` v0.2（边界登记表）
- [ADR 0013](0013-cross-system-isolation-boundary.md) · [ADR 0014](0014-uuid-identifier-alignment.md) · [ADR 0015](0015-device-link-three-layer-boundary.md) · [ADR 0017](0017-device-identity-and-credentials.md) · [ADR 0018](0018-local-verification-baseline-and-port-allocation.md)

---

## Owner 裁决（2027-01-01，Owners：`szpeter2026` / `zervi-genz`）

**Status → Accepted（按本节修订 D2 / D3 后生效；其余 D 项按原文采纳，OQ1–OQ8 逐项裁定）。** 复核依据：106 现网（验收场 `e24d0ccc-9f17-4aed-869e-45cc7bf71fd5` 的 `/booths` 200、返回 12 展位）与 `looma-zervi@da1531c` 实码。本节与原文冲突处，以本节为准。

### 一、对原文的修订（实施以此为准）

| 项 | 原文与实码不符之处 | Owner 修订 |
|---|---|---|
| D2 身份链 | `passport/view` 当前逻辑是「按 `checked_in_at DESC` 取该 `short_id` 最新一条签到」，**不过滤 `bind_status='active'`**（`jobfair_event_routes.py:838-845`）；直接照搬会把 superseded / revoked 的旧绑定当成有效身份 | 个性化端点只能认 `jobfair_checkins` 中 `bind_status='active'` 的绑定行，且 `short_id + event_id + user_id` 三者同场一致；`user_id` 取自该 active bind 行，不取「最新 check-in」 |
| D2 同意判定 | 原文只说「用户同意 `jobseeker_core`」，未定判定口径；只查单行 `consents` 会漏掉按父包授权的情况 | 必须走 `ConsentManager.check(user_id, 'jobseeker_core')`（`thomas_core/compliance/consent.py:205`，含父包命中与历史子项聚合判定），不得手写单行查询 |
| D3 排序来源 ① | 「求职窗口 target role / city / type」**无字段支撑**：`seeking_sessions` 只有 `user_id / status / started_at / ended_at / event_id`（`seeking.py:35-41`），没有 target role / city / type | 删除该来源；主源改为**直接复用 `event_fit` 既有投影**：`_resolve_fit_resume` + `_fit_tokens` + `_load_event_jobs`（`jobfair_event_routes.py:59/461/475`，`event_fit` 已带 `@require_auth` + `@require_consent("jobseeker_core")`，见 955-960）——在线简历文本 × 本场岗位 token 重合，纯本地、零外呼、可复现；只把入参从登录用户换成 `short_id → active bind → user_id` |
| D3 排序来源 ② | `match_report_items` **无 `company_id` / `job_id`**，只有 `company_name` / `job_title` 文本（`product_schema.sql:566-586`） | 次源保留 `match_report_items`，但限定为**按 `company_name` 精确命中本场企业**（命中即前置，未命中不硬凑）；删除「收藏/投递/预约」这类未定义口径的来源；`event_id` 必填且必须与 bind 同场；响应加 `Cache-Control: no-store` |
| D3 风险定性 | 原文以「只返回公共展位事实」作为低风险依据；但**候选排序本身即偏好**（谁排在前面就暴露求职意向） | 风险按「偏好派生」处理，不再以「只返回公共事实」消解：限流与凭据不得后置（见 OQ1 / OQ7） |
| D3 枚举面 | `short_id` 仅 4-hex（65,536 空间），且 106 `api.szbolent.com` 443 的 `location /v1/` 块目前**没有任何 `limit_req`**（仅默认站 looma.conf 有 `looma_api 10r/s`） | 新端点上线的同时必须在本站 `/v1/` 补限流；这是 OQ1 内测期的前置条件，不是「以后再说」 |
| D4 M5 原型 | `m5stack-cores3-lite@16c4054` 只有 `fetchViewFrom106`；含 `g_boothCache` 的 `/booths` 原型仅在本地未提交 | 验收前必须先提交进 `m5stack-cores3-lite` 并带 host tests；未入库原型不作验收证据（沿用 ADR 0018 Evidence 纪律） |

### 二、D1–D6 裁决

| 项 | 裁决 |
|---|---|
| D1 目标与边界 | **同意原文**：106 唯一权威、M5 选择与组装、牌机哑终端、`short_id` 非凭证；不改 BLE / 牌机固件 / `device-link-v1`。 |
| D2 身份与同意前置链 | **同意，按上表两条修订执行**（active bind 行 + `ConsentManager.check`）。 |
| D3 106 只读派生端点 | **同意新增独立路径** `GET /v1/jobfair/passport/booths?short_id=&event_id=`；排序按上表修订；`/booths` 保持公开通用不变；`personalized:false` 一律通用回退。 |
| D4 M5 hub 改造 | **同意原文**（per-peer cache key=`event_id + short_id`、60s TTL、选择/校验仍在 hub、§2.2 参与度日志、`kind=jobfair.nearby`、三牌串行刷新），附加：原型先入库带 host tests。 |
| D5 验收与测试数据 | **同意原文**：本地仿真先行（3 个不同用户 → 3 组不同候选，至少两组不同）→ 三牌 `result_ack shown=true` 且至少两组 `lines` 不同 → 106 真机验收并记台账。 |
| D6 范围与发布 | **同意原文**：仅场景域只读派生 + M5 选择/下发 + 测试；`looma-zervi` 与 `m5stack-cores3-lite` 各自独立 PR；不动 `ImartOS` / `PlanetX-harmony`。 |

### 三、Open Questions 逐项裁定

| 项 | 裁定 |
|---|---|
| OQ1 访问控制 | **分阶段**：内测期仅对 event 级开关开启的场次生效 + 本站 `/v1/` 限流（写入 `scripts/nginx/api.szbolent.com.conf` 443 块）+ 审计日志（`event_id / short_id / 结果码`，≤30 天）；**公网正式放量前必须补 hub 服务凭据**——先做 header `X-Jobfair-Hub-Key` + 环境变量注入即可，不必等完整 v1.2 凭据体系。 |
| OQ2 排序主数据源 | **主源 = `event_fit` 现有 token 重合投影**（复用 `_resolve_fit_resume / _fit_tokens / _load_event_jobs`）；**次源 = `match_report_items` 按 `company_name` 精确命中本场企业**；不实时调星途接口、不调 LLM；两者皆无 → `personalized:false`。 |
| OQ3 端点命名 / 形态 | **同意新增独立路径** `/v1/jobfair/passport/booths`；`/booths` 不接收 `short_id`、保持公开不变。 |
| OQ4 匿名访客 | **不做**：匿名 visitor 无 `user_id`、无同意，一律通用列表。 |
| OQ5 `kind` | **`jobfair.nearby`**（固件 `device_link_session.c:166` 已接受，无需改协议/固件）。 |
| OQ6 测试数据 | **Owner 审批 + 独立测试场**，不混真实场次；写入前备份 `looma.db`；三牌三账号 + 同意 + 简历/意愿数据；结束关场并回填记录。 |
| OQ7 隔离分级 | 定级 **偏好派生·低敏**：不落库、不下 BLE；响应仅 `booth_no + short_name`（`reason_code` 若保留只到 M5 为止，不写日志明细、不下发）；日志只记 `event_id / short_id / 结果码`，**留存 ≤30 天**。 |
| OQ8 关闭 / 过期 / 撤销 | **同意原文**：`closed`、无 active bind、revoked、superseded、无同意 → 一律 `personalized:false` 通用回退，不泄露失败细节与历史偏好。 |

### 四、落地门禁（Owner 侧验收口径）

1. **`looma-zervi` PR 必带测试**：active bind 断言（superseded / revoked 不命中）；`ConsentManager.check` 缺同意 → `personalized:false`；跨场 `short_id` / `event_id` 拒绝；`personalized:false` 回退通用列表；响应无 PII 字段断言；`Cache-Control: no-store`；本站 `/v1/` 限流已配置。
2. **`m5stack-cores3-lite` PR 必带**：per-peer cache key、移除 `g_boothCache`、host tests、参与度日志样例（`served_by=hub / peer / personalized / input_bytes / output_bytes / cache`）。
3. **106 写入测试数据前**：备份 `looma.db`；只建独立测试场；台账记录 `event_id`、三个 `short_id`、三个 `user_id`。
4. **放量门禁**：未满足 OQ1「公网放量前 hub 凭据」前，个性化端点仅对内测场开启，**不得宣称可实地放量**。
