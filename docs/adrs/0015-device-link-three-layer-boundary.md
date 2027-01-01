# ADR 0015: device-link 三层角色边界、协议真源与跨仓对拍门禁

- **Status**: **Accepted**
- **Accepted**: 2027-01-01
- **Accept evidence**: [ImartOS run 53120829786](https://github.com/GenzLTD/ImartOS/actions/runs/53120829786)，三个 job 全部 success，`Cross-repo contract (--require-all)` 已在 ImartOS CI 运行通过
- **Date**: 2026-12-24
- **Deciders**: 组织 Admin（`szpeter2026` / `zervi-genz` / `szjason72`）
- **Drafted-by**: AI 辅助起草（据 `GenzLTD/YeDall3.0.1` PR #1，分支 `docs/productization-guidance`，`dcd7138`）
- **Consulted**: [ADR 0001](0001-lab-wukong-canonical.md)（真源/消费双仓模型）· [ADR 0013](0013-cross-system-isolation-boundary.md)（取证纪律）· [ADR 0014](0014-uuid-identifier-alignment.md)（D6 设备侧标识符）· `YeDall3.0.1/docs/PRODUCTIZATION_GUIDANCE.md` · `YeDall3.0.1/docs/LOCAL_SIMULATION_ENV.md` · `ImartOS/docs/device-link-v1.md`（v1.1）· `ImartOS/tools/check_device_link_contract.py`
- **Tags**: device-link, ble, imartos, ai-passport, m5stack, planetx, yedall, single-source, conformance, ci-gate
- **最近核实现网日期**: 2026-12-24（各仓 HEAD 见「Context · 2026-12-24 取证」表）
- **附件**: device-link 隔离现状快照见 [`isolation-boundary-notes.md`](isolation-boundary-notes.md) §五

---

## Context

### 为什么需要本 ADR

`GenzLTD/YeDall3.0.1` PR #1 的 `docs/PRODUCTIZATION_GUIDANCE.md`（下称 PG）+ `docs/LOCAL_SIMULATION_ENV.md`（下称 LSE）是 device-link 线（AI Passport / M5StickS3 / ImartOS / YeDall）第一份跨五仓产品化评审材料，含角色边界（PG §2）、P0 差距（§4）、Phase 0–4（§5）、10 项待拍板（§9）、三层 go/no-go（§10）、首个冲刺（§11）。

但它**没有治理载体**：全文 0 处引用 ADR / 统一对账表；而本仓根 `README.md` 规定「决策一律走 ADR，代码仓 `docs/` 只放该组件自身的设计产物」。不落 ADR，这批结论只会停在「一份评审稿」层并随五仓漂移 —— `tatha-frontend` 被归档的直接原因正是「组织契约链之外的平行版本」。

### 2026-12-24 取证（本 ADR 的立论依据）

| # | 断言 | 证据 |
|---|---|---|
| 1 | 协议真源已存在，且**已按 ADR 0014 声明标识符** | `ImartOS/docs/device-link-v1.md` v1.1：第 4 行自称唯一真源；§1.1（第 41–51 行）引 ADR 0014 定 `short_id` = C 类、BLE UUID = D 类；第 51 行写明「如需设备稳定身份，须另立 ADR」 |
| 2 | 跨仓检查已存在，但**没有任何 CI 在跑** | `ImartOS/tools/check_device_link_contract.py`（12899 B，`--repo NAME=PATH`、`--require-all`）；`ImartOS` / `m5stack-cores3-lite` / `PlanetX-harmony` 三仓无 `.github`（`gh api repos/GenzLTD/<r>/contents/.github` → 404）；`ai-passport-pilot` 4 个 workflow 中 `check_device_link_contract` 命中 **0** |
| 3 | 权威测试向量已存在 | `ImartOS/docs/device-link-v1.vectors.json`（4189 B）；检查器以 **sha256 逐字节**比对 `ai-passport-pilot/tests/vectors/device-link-v1.vectors.json` |
| 4 | PG §7 的「当前目标 HEAD」已过期 | 2026-12-24 实测：`YeDall3.0.1=f684d55`（PG 写 `76b3440`；其后已有 `c67954a` 部署方案、`ffc74e7` prod compose、`f684d55` 结果接口 JWT+归属校验）· `ImartOS=9971097`（PG 写 `fa8550d`）· `ai-passport-pilot=a741196` · `m5stack-cores3-lite=210d76e` · `PlanetX-harmony=064c56e` |
| 5 | PG §7 两处链接指向个人账号 | `m5stack-cores3-lite`、`ai-passport-pilot` 的链接写 `github.com/szpeter2026/...`；gh API `full_name` 均为 `GenzLTD/...` |
| 6 | 「97 checks 绿」只是常量一致，不是产品就绪 | PG §3.2 自述 NFC 是 MOCK、设备身份演示级、无设备密钥/安全绑定；§4.4 后端 `build_result()` 仍是演示实现 |

---

## Decision Proposal（请逐条审阅）

- **D1（三层角色边界）**：采纳 PG §2 的四节边界（AI Passport / M5StickS3 / ImartOS / YeDall）为组织口径；其中三条**禁令**升格为硬约束：
  1. ImartOS 不得成为设备端协议常量的第二套真源；
  2. 任何一层不得把 `short_id` 当认证凭据（ADR 0014 D2/D6：C 类句柄，可回绕、无认证语义）；
  3. AI Passport 不持有云端登录态/token，不直接调业务 API。
- **D2（协议真源单一）**：真源 = `GenzLTD/ImartOS/docs/device-link-v1.md`（当前 v1.1）；其它仓以**原样拷贝**引用。常量/字段/错误码的改动只能先在真源仓 PR，再同步消费仓；版次升级（v1.2+）必须在本 ADR 追加一行 Amendment（版本号 + sha + 日期）。
- **D3（权威测试向量）**：`ImartOS/docs/device-link-v1.vectors.json` 是**唯一权威 fixture**；`ai-passport-pilot/tests/vectors/device-link-v1.vectors.json` 必须与之逐字节相同（检查器已按 sha256 比对）。新增用例先改真源向量，再改三端实现；消费仓不得自建「私有向量」当验收依据（即 PG §4.2 P1「与 AI Passport 使用同一测试向量」）。
- **D4（Assets 仓 / Runtime 消费仓）**：沿用 [ADR 0001](0001-lab-wukong-canonical.md) 的双仓模型：

  | 仓 | 角色 | 允许 | 禁止 |
  |---|---|---|---|
  | `ImartOS` | 协议 **Assets / 验收** 仓 | 持有真源、权威向量、检查脚本、CI 门禁 | 以「顺手」名义私改消费仓 |
  | `ai-passport-pilot` · `m5stack-cores3-lite` · `PlanetX-harmony` · `YeDall3.0.1` | **Runtime 消费** 仓 | 原样拷贝常量、实现、消费向量 | 另立常量/向量的第二真源 |

  PG §9.9「哪些仓本期构建、哪些只做契约检查」按此表回答：四仓**全部**纳入对拍；本轮是否进入产品构建由各仓 owner 另定。
- **D5（CI 对拍门禁 —— 本 ADR 的核心可执行项）**：`python3 tools/check_device_link_contract.py --require-all --repo imartos=. --repo ai-passport=<path> --repo m5=<path> --repo planetx=<path>` 必须在 **ImartOS 的 CI** 上运行且 **0 failed**。
  - `--require-all` 的语义：任一仓缺席（skip）= 返回 1 → 红。这是 ADR 0013 附件 §四的纪律在代码上的落地——「文件就位」不等于「约束生效」，门禁必须能红。
  - 2026-12-24 基线：四仓合计 **97 checks**。基线数字不是验收标准，**CI 绿才是**。
- **D6（Phase 门禁与首个冲刺）**：采纳 PG §5 的 Phase 0–4 与 §10 的三层 go/no-go 作建议基线；Phase 0 的完成标志固定为「CI 对拍 0 failed + 五仓 HEAD 台账可复现（D7）」。首个冲刺按 PG §11：一条闭环（YeDall 真实结果 → ImartOS 登录/绑定 → BLE → M5StickS3 展示 → `result_ack` → 断连/重连 ×20），不扩展高资源功能。**「完成」写在各仓验收文档里，本 ADR 不改状态**（ADR 0010 的教训：ADR 合进 docs ≠ 功能可上线）。
- **D7（目标 HEAD 台账纪律）**：引用他仓必须写「仓库 + SHA + 最近核实日期」；链接一律 `github.com/GenzLTD/<repo>`（真相源只在 GenzLTD）；禁写无日期的「当前目标 HEAD」，超 30 日未核标 ⚠️。据此 PG §7 的两处 `szpeter2026/...` 链接与过期 SHA 须在 PR #1 内修正（本 ADR 同批已修）。
- **D8（边界）**：标识符口径以 ADR 0014 D6 为准，本 ADR 不重开；设备密钥/凭证/绑定见 [ADR 0017](0017-device-identity-and-credentials.md)；生产部署/域名/端口见 [ADR 0016](0016-yedall-production-deployment.md)；隔离等级与取证以 ADR 0013 为准（本线快照见附件 §五）。

---

## Amendment A1：device-link v1.2（设备凭证增量，2026-12-25）

按 D2「版次升级（v1.2+）必须在本 ADR 追加 Amendment（版本号 + sha + 日期）」追加：

- **版本**：device-link **v1.2**（wire `v` 仍 = `1`）
- **日期**：2026-12-25
- **真源基线**：`GenzLTD/ImartOS@3e9b3b66aa10ae397d0fac049109f49148ad514f`（PR #2 merge commit，2026-12-25；候选 head `d63b8ed`）；权威向量 `docs/device-link-v1.vectors.json` sha256(LF) = `88496b6f04a0e86258222126b130b4ed0c1f815527d24a5fd1f085c3d7f434c4`（5949 B，已回填核实）；消费仓 `ai-passport-pilot@9f12e15` 已同步同 sha。
- **变更摘要**（设备凭证增量，承接 ADR 0017 D3/D4 裁定 P-256）：
  - `hello_ack.d` 增 `pubkey`（未压缩 P-256，`04‖X‖Y` 65B hex）、`pubkey_algo`（`ecdsa-p256-sha256`）、`device_id`（可选，指纹）。
  - 新增 `challenge` / `challenge_ack`（challenge/nonce 在场证明）。
  - `device-link-v1.vectors.json` 增 `identity_vectors`（RFC 6979 A.2.5 P-256 测试私钥、确定性 DER）与 `challenge_bind` 帧。
  - 详见 `ImartOS/docs/device-link-device-auth.md`。
- **兼容规则**：
  - wire `v` 保持 `1`；能力由 `hello.d.proto` 携带 `2` 协商（`proto:[1,2]`），`hello_ack.d.proto` 回显。
  - **仅当双方 `proto` 均含 `2`** 才交换身份消息；旧端（无 `2`）行为与 v1.1 **逐字节不变**、**不发送 `challenge`**。
  - 未协商时收到未知类型按既有 `err`（§3.6）处理；身份消息不改变 `LinkState`。
- **发布与同步（路线2）**：v1.2 合入前**先**开 `ai-passport-pilot` 消费仓同步 PR（逐字节覆盖 `tests/vectors/device-link-v1.vectors.json` + 更新 `SOURCE.txt` 的 sha 与来源提交），使其 CI 绿；再合真源 ImartOS；随后 `m5stack-cores3-lite`、`PlanetX-harmony` 同步。合入避开每日 `02:17 UTC` 漂移巡检窗口。
- **前置**：ADR 0017 的 OQ2/D3 已裁定 P-256（见 0017「OQ2/D3 算法裁定（2026-12-25）」）。

---

## 冻结口径表（Accept 后生效）

| 项 | 口径 |
|---|---|
| 协议真源 | `GenzLTD/ImartOS/docs/device-link-v1.md` |
| 权威测试向量 | `GenzLTD/ImartOS/docs/device-link-v1.vectors.json`（sha256 逐字节） |
| 检查器 | `GenzLTD/ImartOS/tools/check_device_link_contract.py --require-all` |
| 门禁 | ImartOS CI 上 0 failed；skip 任一仓 = 红 |
| `short_id` | C 类业务句柄，**非凭证**（ADR 0014 D6） |
| 角色 | AI Passport = 可穿戴终端；M5StickS3 = 高资源实验板；ImartOS = 鸿蒙伴侣/真源仓；YeDall = 业务后端 |

---

## Accept 记录 / Amendment 触发点

**Accept 记录（2027-01-01）**

- 门禁 1 已满足：ImartOS run [53120829786](https://github.com/GenzLTD/ImartOS/actions/runs/53120829786) 的 `Cross-repo contract (--require-all)` job 为 success。
- 门禁 2 已承接：评审结论与裁定记录在 ADR 0017 的「OQ2/D3 算法裁定（2026-12-25）」和「ADR 0012 owner 裁定签字」；本 ADR 不存在未回写异议。
- 门禁 3 已满足：ADR 0016 / 0017 已进入 Proposed（落地 PR #84 同批）。
- 本 ADR 的协议真源、权威向量与跨仓 CI 门禁已冻结为 Accepted。
- Phase 0 的链路可用性、五仓真机交付和各仓验收状态仍按本文 D6 与各仓验收文档单独判定，本 ADR 的 Accepted 不替代实现门禁。

**Amendment / Superseded 触发点**

- 若实施证据不再成立或门禁失效，本 ADR 走 Amendment / Superseded，不静默维持失效口径。
- 若消费仓出现第二个常量真源，立即触发本 ADR 的 Amendment（不静默改口径）。

---

## Consequences

- **正面**：一条能红的门禁取代「人肉跑 97 checks」；PG 的评审结论第一次有了唯一落点，不再随 YeDall 仓漂移。
- **代价**：ImartOS 需新增跨仓 CI 与一个**只读**跨仓凭据；任一消费仓改常量会立刻红 —— 这是特性，不是缺陷。
- **措辞纪律**：只给「97 checks 绿」不得表述为「链路可用 / 可上线」；PG §3.2、§10 与本 ADR D6 共同约束该表述。

## Risks

| # | 风险 | 缓解 |
|---|---|---|
| R1 | 把「97 checks 绿」读成「产品可交付」（与 ADR 0010「ADR 已合进 docs ≠ 微信已能收款」同型） | D6 写死：完成状态只记在验收文档；本 ADR 不改状态 |
| R2 | 门禁挂在 ImartOS，但改动常发生在消费仓（ai-passport / m5），「红在别处、发现得晚」 | 消费仓 PR 模板引用本 ADR；可选加每日定时对拍（OQ2） |
| R3 | 跨仓凭据用个人全域 PAT → 违反 ADR 0013 密钥维（per-repo token；禁个人 PAT 全域授权） | 只用只读 fine-grained token 或 GitHub App（OQ1） |
| R4 | 门禁装上后仍可能因**平台侧未分配 runner** 或断言漂移而红（与 ADR 0013 B4 同型）：2026-12-24 实测 `ImartOS#1` / `YeDall#1` 的 job `runner_name=""`、`steps=[]` | 已由 schedule [52938621916](https://github.com/GenzLTD/ImartOS/actions/runs/52938621916) 验证门禁能红：`Boundary registry evidence` 因已删除 softap 分支退出 1；随后 ImartOS#7 修正断言，schedule [53120829786](https://github.com/GenzLTD/ImartOS/actions/runs/53120829786) 的三个 job 均分配 runner 并 success |

## Open Questions（请审阅人逐项回复）

1. **跨仓只读凭据**：fine-grained PAT（仅 `contents:read`：ImartOS / ai-passport-pilot / m5stack-cores3-lite / PlanetX-harmony）存为 `CONTRACT_READ_TOKEN`，还是 GitHub App installation token？（ADR 0013 密钥维不允许个人全域 PAT）
2. **触发面**：已按每日定时对拍落地；workflow cron 配置为 `17 2 * * *`（每天 02:17 UTC），GitHub 派发可能延迟，当前证据 run [53120829786](https://github.com/GenzLTD/ImartOS/actions/runs/53120829786) 于 09:42Z 起跑（同类 2026-12-31 schedule run 52938621916 于 09:20Z 起跑）。
3. **真源升版**：v1.2+ 是否必须要求本 ADR 的 Amendment？*建议*：必须，一行即可（版本号 + sha + 日期）。
4. **范围选择权**：PG §9.2（NFC vs 二维码）与 §9.5（高资源实验板场景）由谁定？*建议*：产品/架构负责人提案、owner 拍板；本 ADR 不预设。

## PG §9 十问的归属（避免在实现 PR 里重议）

| PG §9 待拍板 | 归属 |
|---|---|
| 1 三层角色是否按 PG §2 定义 | 本 ADR D1 |
| 2 本期真实 NFC 还是二维码为主 | Phase 2 门禁（PG §5），不在此定 |
| 3 设备身份：短 ID + 设备密钥，还是先配号绑定 | [ADR 0017](0017-device-identity-and-credentials.md) |
| 4 是否需要强认证、挑战响应、防重放 | [ADR 0017](0017-device-identity-and-credentials.md) D4 |
| 5 高资源实验板本期验证场景 | Phase 4，不在此定 |
| 6 OTA 是否进 M0/M1 | PG §5 Phase 2/3，不在此定 |
| 7 生产后端是否直接对接现有 jobfair 接口 | [ADR 0016](0016-yedall-production-deployment.md) / 后续后端 ADR |
| 8 ImartOS 是否先登录/绑定再扫码 | PG §5 Phase 1/2 |
| 9 哪些仓本期构建、哪些只做契约检查 | 本 ADR D4 |
| 10 真机验收谁执行、设备矩阵 | 各仓验收文档（Phase 0 交付），不在此定 |

## 参考

- `GenzLTD/YeDall3.0.1` PR #1：`docs/PRODUCTIZATION_GUIDANCE.md`、`docs/LOCAL_SIMULATION_ENV.md`（@ `dcd7138`）
- `GenzLTD/ImartOS`：`docs/device-link-v1.md`（v1.1）、`docs/device-link-v1.vectors.json`、`tools/check_device_link_contract.py`（@ `9971097`）
- [ADR 0001](0001-lab-wukong-canonical.md)、[ADR 0012](0012-thomas-identity-unification.md)、[ADR 0013](0013-cross-system-isolation-boundary.md)、[ADR 0014](0014-uuid-identifier-alignment.md)
- [`isolation-boundary-notes.md`](isolation-boundary-notes.md) §五（2026-12-24 device-link 快照）
- 落地 PR：`GenzLTD/docs` #84（本 ADR 及 0016/0017、隔离快照 §五）· `GenzLTD/ImartOS` #1（CI 对拍门禁 + 权威向量）· `GenzLTD/YeDall3.0.1` #1（评审材料 + ADR 引用与 HEAD 台账修正）

## 审阅方式

评审已于 2026-12-24/25 完成：D1–D8 的裁定、D3 算法及 D6 (a)/(b) 归属见本 ADR、[ADR 0017](0017-device-identity-and-credentials.md) 与 [ADR 0012](0012-thomas-identity-unification.md) 的相关裁定。2027-01-01 由组织成员按已满足的 Accept 门禁将 Status 记录为 Accepted（docs PR 合并人：`8bt8rcrg95-coder`）；本文保留后续 Amendment / Superseded 触发纪律。

