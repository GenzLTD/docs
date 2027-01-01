# ADR 0017: device-link 设备身份与凭证 —— `short_id` 非凭证、设备密钥与绑定/撤销

- **Status**: **Proposed（门禁化）** —— 见「Accept 门禁 / 复核触发点」；本 PR 只提请审阅，不请求 Accept
- **Date**: 2026-12-24
- **Deciders**: 组织 Admin（`szpeter2026` / `zervi-genz` / `szjason72` / `xiajason`）
- **Drafted-by**: AI 辅助起草（承接 [ADR 0014](0014-uuid-identifier-alignment.md) D6 与 `device-link-v1.md:51` 的「须另立 ADR」）
- **Consulted**: [ADR 0012](0012-thomas-identity-unification.md)（Supabase 唯一 IdP / 网关唯一验签点）· [ADR 0014](0014-uuid-identifier-alignment.md)（D2 C 类 / D6 设备侧）· [ADR 0015](0015-device-link-three-layer-boundary.md)（真源与门禁）· `ImartOS/docs/device-link-v1.md` v1.1 · `YeDall3.0.1/docs/PRODUCTIZATION_GUIDANCE.md` §4.1 P0 / §4.3 P0 / §9.3–9.4 · `YeDall3.0.1@f684d55` 的 `device_link.rs`
- **Tags**: device-identity, credentials, short-id, device-key, binding, revocation, replay, yedall, adr-0012
- **最近核实现网日期**: 2026-12-24

---

## Context

### 为什么需要本 ADR

- PG §4.1 把两件事列为 P0：**设备身份仍是演示级**、**没有设备安全绑定**；§9.3/§9.4 待拍板「短 ID + 设备密钥，还是先做配号和绑定」「是否需要强认证、挑战响应和防重放」。
- **ADR 0014 D6 已经写死**：在 `device-link-v1.md` 中设备身份 = `short_id` + BLE 广播名（`Passport-XXXX`），二者均**不可当鉴权依据**；「若后续设备需要稳定身份，应另立 ADR 定义设备凭证/公钥机制」。
- `device-link-v1.md:51` 同样写「如需设备稳定身份，须另立 ADR」—— **本 ADR 就是那条 ADR**。

### 2026-12-24 取证

| # | 现状 | 证据 |
|---|---|---|
| 1 | 后端结果接口已加 JWT + 归属校验，但**设备侧仍无密钥** | `YeDall3.0.1@f684d55`：`GET /v1/device-link/result` 在 `DEVICE_LINK_REQUIRE_AUTH=true` 时校验 Bearer token + `device_link_bindings` 归属；`POST /v1/device-link/bind` 记 `short_id → user_id`（他人已绑则 409）；rate limit 30/min；migration `006_device_link_bindings.sql`；源码注释原文「A short_id is still a query handle, never a credential」 |
| 2 | 用户 token 由 YeDall 自签 | `backend/services/iot-auth-service/src/services/jwt.rs` 用 `jsonwebtoken` 签发 access/refresh；`infra/docker/docker-compose.yml:132,168,209` 明文 `JWT_SECRET` |
| 3 | YeDall 后端**无 Supabase 痕迹**，与 ADR 0012 的关系未定义 | `grep -rli supabase backend docs` → 0 命中；ADR 0012 要求 Supabase 为唯一 IdP、网关为唯一验签点（JWKS ES256 + HS256 双轨） |
| 4 | 设备链路当前无任何「设备证明自己」的机制 | `device-link-v1.md` 的 `hello/hello_ack` 只交换 `short_id`/`fw`/`entry_url`；`m` 为 8 hex 连接内句柄（ADR 0014 D2） |

---

## Decision Proposal（请逐条审阅）

- **D1（身份分层）**：**用户身份**沿用 ADR 0012（Supabase IdP、网关验签、`X-User-Id = sha256(supabase_uid)`）；**设备身份**独立（设备密钥对）；两者在 YeDall 侧**只以「绑定关系」关联**（`user_id ↔ short_id/device_id`）。绑定动作必须同时满足：已验签的用户态 + 设备在场证明（设备私钥签名的一次性 challenge）。
- **D2（`short_id` 定位不变）**：维持 ADR 0014 D6 + `f684d55` 源码注释的口径 —— `short_id` 仅作查找/路由/展示句柄，**不得单独作为身份凭证或授权依据**；BLE 广播名 `Passport-XXXX` 同理。任何以 `short_id` 代替鉴权的接口按缺陷处理。
- **D3（设备密钥模型，建议）**（**算法已于 2026-12-25 裁定为 ECDSA P-256，见「OQ2/D3 算法裁定」**）：
  - 算法：**ECDSA P-256（secp256r1）+ SHA-256（RFC 6979 确定性 k），DER 编码**（2026-12-25 裁定，见「OQ2/D3 算法裁定」；不选 Ed25519 / SM2）；
  - 生成/保存：配号时**设备侧生成私钥、永不出设备**；后端只登记公钥（另存 `sha256(pubkey)` 短指纹供人工核对）；
  - 生命周期：配号 → 登记公钥 → 配对批准 → 正常鉴权 → **撤销**（deny list，立即可作废）→ **轮换**（撤销 + 重新登记）；
  - 载体：见 OQ1（嵌入式密钥保护 / 安全元件 / 固件 NVS + 读保护）。
- **D4（防重放）**：每个会话一次 `challenge/nonce`，设备签名覆盖 v1.2 约定的 preimage（`dlink-auth-v1\n` + `nonce_hex_lower` + `\n` + `ctx`，见 `ImartOS/docs/device-link-device-auth.md` §4.2）；消息 `m` 维持 ADR 0014 D2 的边界（**单次 BLE 连接内唯一、可回绕、不持久化**），不得当幂等键或跨连接 nonce。
- **D5（边界）**：设备**不持有云端 token**（PG §2.1）；设备→云的验证在网关/后端完成；手机端（ImartOS）不代持设备私钥，只做转发与展示。
- **D6（与 ADR 0012 的关系 —— 裁定：(a) 收编）**：YeDall 用户身份线收编至 ADR 0012，不设独立身份主权。

  - **D6-1 唯一 IdP**：用户身份由 Supabase（ADR 0012）唯一签发；YeDall `iot-auth-service` 不再自签第二类用户 token，不新建独立 users 身份源。设备身份（D1/D3 的 P-256 设备密钥对）仍为独立域，二者仅以绑定关系关联；本裁定不削弱设备侧安全模型。
  - **D6-2 域内唯一验签边界**：YeDall 域内设**唯一验签边界**——前置独立 **`edge-auth` 反向代理 / 中间件**（或在 Caddy 前挂带 JWT 验签模块的组件），负责 ADR 0012 token 家族验签（Supabase JWKS / ES256 优先 + 过渡 HS256 回落 + fail-closed）、计算并注入 `X-User-Id = sha256(supabase_uid)`；下游服务不自行验签、只信任网关注入头。**stock Caddy OSS 的 `reverse_proxy` 不具备 JWT/JWKS/ES256 验签与 `sha256(sub)` 注入能力，不得直接充当验签点**。推荐拓扑：Caddy（TLS 终止 / ACME，保 ADR 0016 D5）→ `edge-auth`（内网 HTTP，按 8101/8102/8103 分流并验签注入）→ `3001/3002/3003`；本项不要求 YeDall 流量穿过 `zervi-rust/api-gateway`，与 ADR 0016 D1 三 TLS 端口形态兼容。
  - **D6-3 过渡双轨**：既有自签 HS256 仅作 ADR 0012 对存量 looma token 同型的过渡双轨，须在 YeDall 验收文档登记到期日与清理责任人；到期后恢复单轨 fail-closed。
  - **D6-4 配套口径**：(1) 对 ADR 0012 冻结口径表「验签点」一行配**解释性说明（Interpretive Note）**，记于本 ADR 下方，**不动 ADR 0012 正文**（若日后改为正式 Amendment 条文，因 0012 已 Accept + 冻结 + `szjason72` 会签，须 `szjason72` 一同会签）；(2) ADR 0016 D7-B3 联动改写为「JWKS URL 与过渡 HS256 密钥均 fail-closed，禁用 `change-in-prod` 明文」，并同步修正其实码行号 `132,207` → `132,168,209`；(3) 设备绑定主键按 OQ5 采用 0012 用户身份映射（`supabase_uid` / `X-User-Id`），不使用 YeDall 本地 `users.id`。
  - **D6-5 与本 ADR Accept 门禁的关系**：本裁定满足 Accept 门禁第 3 条；gate 1（四类攻击测试）、gate 2（密钥生命周期 + 协议字段走 0015 D2 真源 PR）、gate 4（`short_id` 非凭证三处一致）仍须各自交付，不得以本裁定替代。
  - **不选 (b) 的理由**：YeDall 当前处于 pre-production、dev 明文 secret、无存量用户，是收编成本最低的窗口；(b) 需以 ADR 0012 Amendment 另立身份主权，会重开已冻结口径并直接触发本 ADR R2（重复用户表）。仅当出现「独立售卖白标 / 需不同 IdP / 监管要求身份隔离 / 与 THOMAS 用户图明确不合并」之一时，才重新评估 (b)。

- **D7（本 ADR 不决定）**：设备数据分级（profile tags / 事件账本属 ADR 0002 的哪一级、能否出境）留待 OQ4；OTA 签名放 Phase 2（PG §5）。

### ADR 0012 owner 裁定签字（满足 Accept 门禁第 3 条）

- **Decision**: ADR 0017 D6 = **(a) 收编**
- **Signed-off-by**: `szpeter2026`（ADR 0012 owner / 发起与签署人，2026-12-24）
- **Scope**: 仅裁定用户身份线归属；ADR 0012 其余冻结口径不变；YeDall 设备密钥域（D1/D3）独立。
- **Effective**: 随 ADR 0017 Accept 生效；执行前置见下方「D6=(a) 执行前置」。

### ADR 0012 解释性说明（Interpretive Note，不修改 0012 正文）

> 针对 [ADR 0012](0012-thomas-identity-unification.md) 冻结口径表「验签点：网关唯一；下游不自行验签，只信任网关注入头」一行的解释，不涉及 IdP / JWKS+HS256 双轨 / `X-User-Id = sha256(supabase_uid)` / fail-closed 等冻结实质的修订：
> 「唯一验签点」在 THOMAS 域指 `zervi-rust/api-gateway`；在 YeDall 域指其域内前置 `edge-auth` 边界（见 ADR 0017 D6-2）。**每个域仅有一个可信验签边界，任何域的下游服务均不自行验签，只信任网关注入头。**

---

## OQ2/D3 算法裁定（2026-12-25）

> 关闭 Open Questions 第 2 项与 D3 的算法子项。**本裁定不改变本 ADR 的 `Proposed` 状态**（其余 Accept 门禁仍须独立交付）。

**裁定**：设备签名算法 = **ECDSA P-256（secp256r1）+ SHA-256（RFC 6979 确定性 k），DER 编码**。**不选 Ed25519 / SM2。**

**立论（端侧硬件取证，承接「端侧 P-256 spike」`ai-passport-pilot@4d00a8f`）**：

| 能力 | ESP32-C3（ai-passport，量产目标） | ESP32-S3（M5StickS3） |
|---|---|---|
| Ed25519 签名硬件 | ❌ 无 | ❌ 无 |
| ECDSA P-256 | ✅ 已启用（`SECP256R1` / `ECDSA_C` / `ECDSA_DETERMINISTIC`） | ✅ |
| 大数硬件加速 | ✅ `MBEDTLS_HARDWARE_MPI` | ✅ |
| DS 数字签名外设 | ✅ `SOC_DS_SIGNATURE_MAX_BIT_LEN=3072` | ✅（4096） |
| Flash 加密 / SecureBoot V2 | ✅ | ✅ |
| 真机实测（C3，软件 P-256） | 生成/持久化/签名/自验 OK；指纹稳定 `4f2eaa2c1793f5ff`；单次签名 ~156ms | 待测 |

- C3/S3 **均无 Ed25519 硬件**；坚持 Ed25519 只能纯软件（慢、占体积），不符合「私钥永不出硅 + 量产可用」。SM2 无硬件支持且非国际通用，暂不选。
- 两芯片均有 **DS 外设 + efuse**，P-256 可做到私钥非导出；MVP 先用加密 NVS 过渡（已证），量产切 DS + efuse。

**签名口径（与契约增量一致，禁止跑偏）**：
- `digest = SHA-256("dlink-auth-v1\n" + nonce_lower + "\n" + ctx)`，**直接以该 32B digest 作为 ECDSA 消息摘要（禁止二次哈希）**。
- 验签**接受任意有效 DER（含 high-s，不强制 low-s）**；固定 DER 向量只约束软件参考实现，DS 外设真机以验签/互验为准。
- 详见 `ImartOS/docs/device-link-device-auth.md` §4.2 与 `device-link-v1.vectors.json#identity_vectors`。

**签字**：`szpeter2026`（组织 Admin，2026-12-25）。

## Accept 门禁 / 复核触发点

**Accept 门禁（须全部满足）**

1. 「伪造设备 / 重放 / 旧密钥 / 越权绑定」四类测试可复现，脚本与记录写入 YeDall 与 ImartOS 的验收文档（不得只写在本 ADR）。
2. D3 的密钥生命周期落地文档入仓；协议层新增字段（若有）按 ADR 0015 D2 走真源 PR + 权威向量。
3. D6 的 (a)/(b) 由 ADR 0012 owner 给出裁定 —— **已裁定 (a) 收编**，签字见 D6 下方「ADR 0012 owner 裁定签字」（不请求本 ADR Accept，其余门禁仍须独立交付）。
4. `short_id` 非凭证的红线在 `device-link-v1.md` 与 PG 中的表述一致（不得一边写「非凭证」一边以 `short_id` 鉴权）。

## D6=(a) 执行前置：YeDall 改动 checklist（按 `f684d55` 实码逐项核对）

| # | 文件 / 接口 | `f684d55` 现状 | 目标（(a) 收编） | 关联门禁 |
|---|---|---|---|---|
| 1 | `infra/docker/Caddyfile`（8101–8103） | 纯 `reverse_proxy → 3001/3002/3003`，无验签 | **Caddy 仅做 TLS 终止 / ACME 与反代**；前置独立 `edge-auth`（D6-2）承担验签与 `X-User-Id` 注入，Caddy 的 `reverse_proxy` 目标改为 `edge-auth`；stock Caddy 不得直接充当验签点 | 0017 D6-2、0016 D1/D5 |
| 2 | `backend/services/iot-auth-service/src/services/jwt.rs` | `generate_token_pair()` 用 `EncodingKey::from_secret`（HS256）自签，`sub = user_id.to_string()`；`verify_token()` 用 `Validation::default()` | 用户 token 签发收敛到 Supabase；本文件退化为过渡 HS256 双轨或仅设备鉴权；显式指定算法，禁用 `Validation::default()` | 0017 D6-1/3、0012 D1 |
| 3 | `backend/services/iot-device-service/src/handlers/device_link.rs`：`verify_bearer()` | 直接读 `JWT_SECRET` + `jsonwebtoken::decode` + `Validation::default()`，不经边缘；`bind` **无条件**调用，`get_result` 仅 `require_auth` 时调用；`auth_required()` 默认 **`false`**（fail-open） | 删除服务内自验签，改读边缘注入 `X-User-Id`，缺失即 401（fail-closed）；`auth_required()` 默认 `true` | 0017 D6-2、gate 1 |
| 4 | `GET /v1/device-link/result`、`POST /v1/device-link/bind` | 归属比较 `owner_id == user_id`（YeDall 本地 UUID）；插 `(short_id, user_id)`；`short_id` 仅查询句柄 | 改用 `X-User-Id` 做归属；`bind` 增加设备在场挑战签名（D1/D4）；保持 `short_id` 非凭证（D2） | 0017 D1/D2/D4、gate 1/4 |
| 5 | `backend/services/iot-auth-service/migrations/006_device_link_bindings.sql` | `user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE`，外键到 YeDall 本地 users | 主键语义切到 0012 用户身份映射（OQ5）；与 users 映射列同步迁移；预留撤销 / deny list 字段 | 0017 D3、OQ5、gate 2 |
| 6 | `infra/docker/docker-compose.yml:132,168,209` | 三处明文 `JWT_SECRET: yedall-dev-jwt-secret-change-in-prod`（0016 D7-B3 误记 `132,207`） | 按改写后的 0016 D7-B3：`JWKS_URL` + 过渡 HS256 密钥环境变量注入、fail-closed；`grep 'change-in-prod'` 0 命中 | 0016 D7-B3、0017 D6-4(2) |
| 7 | `backend/services/iot-auth-service/src/lib.rs:63-102` + `backend/Cargo.toml:33` | `axum = "0.7"` 与 `/{orgId}`、`/{deviceId}`（0.8 语法）不匹配 → 子路由 404 | 统一改 `:id`；顺带核对登录/刷新入口 | 0016 D7-B1 |
| 8 | CORS 配置（`allow_origin(Any)` / `CorsLayer::permissive()`） | 返回 `*` | 显式来源白名单 | 0016 D8、ADR 0013 L1→升级 |
| 9 | `ImartOS/docs/device-link-v1.md:110` + `device-link-v1.vectors.json` | `entry_url` 示例仍是 `https://api.szbolent.com/...` | 按 0016 D2 对齐 `https://api.yedall.com:8101`，走 0015 D2 真源 PR 同步四仓 | 0016 Accept gate 4、0015 D2 |

完成 1–8 后，0017 gate 1（伪造设备 / 重放 / 旧密钥 / 越权绑定四类攻击脚本，写入 YeDall 与 ImartOS 验收文档）、gate 2（P-256 密钥生命周期文档 + 真源 PR）、gate 4（`short_id` 非凭证在真源、PG、0017 三处一致）方可逐条勾销；0015 D5 的 `CONTRACT_READ_TOKEN` 与 runner 配额属独立平台前置，不因 D6=(a) 自动解决。

**复核触发点**

- Phase 3（PG §5「安全与生产化」）启动时，或 **2027-03-31**（先到先复）。届时若 Phase 3 未启动，由 owner 复核本 ADR 状态，**不得默认悬置**。

## Consequences

- 正面：PG 两个 P0 缺口（身份演示级 / 无安全绑定）有了唯一裁决出口；ADR 0014 D6 的「另立 ADR」承诺被兑现；YeDall 自签 JWT 与 0012 的关系被摆上台面。
- 代价：固件（ai-passport-pilot）需引入密钥存储与签名；后端需公钥登记 + deny list；ImartOS 绑定流程增加一次在场证明。
- 纪律：完成「`short_id → user_id` 绑定」（`f684d55`）只是**归属**，不等于**设备身份认证**。

## Risks

| # | 风险 | 缓解 |
|---|---|---|
| R1 | 继续以 `short_id` 当凭证，实质推翻 ADR 0014 D6 与 `device-link-v1.md:51` | 需在 PR 里显式否决；评审意见按 D2 记 |
| R2 | 自签 JWT + 明文 secret 不收编 → 出现第二套 Identity（重演 ADR 0012 之前的重复用户表） | D6=(a) 收编；与 ADR 0016 D7-B3 联动（含行号 `132,168,209` 修正） |
| R3 | 密钥载体选型（NVS/安全元件）影响 BOM 与固件体积 | OQ1 先定；Phase 2 前可先用固件读保护过渡，但须记录为临时口径 |

## Open Questions

1. **私钥载体**：MCU 内建密钥保护（Flash 读保护）、外置安全元件（如 ATECC608A 类），还是先固件 NVS + 读保护过渡？
2. **算法**：~~Ed25519 还是 SM2？~~ **已裁定：ECDSA P-256（secp256r1）+ SHA-256（RFC 6979 确定性 k）** —— 见本 ADR「OQ2/D3 算法裁定（2026-12-25）」。
3. **配号签发路径**：BLE provisioning、USB，还是厂家预置？
4. **设备本地数据分级**：profile tags、事件账本属 ADR 0002 的 `L0_PII` / L1 / 公开哪一级？能否落盘、能否出境？（判定依据可引 `lab-genz-brain-m2` 的 64 矩阵 —— 引用，不搬代码）
5. **绑定主键**：`users.id`（A 类 UUIDv4）还是 ADR 0012 的 `external_id` / principal 映射？*按 D6-4(3) 已收口*：采用 0012 用户身份映射（`supabase_uid` / `X-User-Id`），不用 YeDall 本地 `users.id`；迁移细节见「D6=(a) 执行前置」#5。

## 参考

- `GenzLTD/YeDall3.0.1@f684d55`：`backend/services/iot-device-service/src/handlers/device_link.rs`、`backend/services/iot-auth-service/migrations/006_device_link_bindings.sql`、`backend/services/iot-auth-service/src/services/jwt.rs`、`backend/services/iot-auth-service/src/lib.rs`、`infra/docker/Caddyfile`、`infra/docker/docker-compose.yml`
- `GenzLTD/ImartOS/docs/device-link-v1.md`（v1.1，第 51 行「须另立 ADR」）
- `GenzLTD/YeDall3.0.1/docs/PRODUCTIZATION_GUIDANCE.md` §4.1 P0、§4.3 P0、§9.3–9.4
- [ADR 0012](0012-thomas-identity-unification.md)、[ADR 0013](0013-cross-system-isolation-boundary.md)、[ADR 0014](0014-uuid-identifier-alignment.md)、[ADR 0015](0015-device-link-three-layer-boundary.md)、[ADR 0016](0016-yedall-production-deployment.md)

## 审阅方式

请在本 PR 中按格式回复：D1–D7 `同意 / 不同意（理由）/ 修改为 …`；Open Questions 1–5 逐项给选择。
