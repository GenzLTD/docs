# ADR 0016: YeDall 生产部署形态 —— 方案 A 三 TLS 端口、`api.yedall.com` 与 M0 阻断项

- **Status**: **Proposed（门禁化）** —— 见「Accept 门禁 / 复核触发点」；本 PR 只提请审阅，不请求 Accept
- **Date**: 2026-12-24
- **Deciders**: 组织 Admin（`szpeter2026` / `zervi-genz` / `szjason72`）
- **Drafted-by**: AI 辅助起草（据 `YeDall3.0.1/docs/PRODUCTION_DEPLOY_PLAN.md`，`c67954a`，以及 PR #1 `LOCAL_SIMULATION_ENV.md`，`dcd7138`）
- **Consulted**: [ADR 0013](0013-cross-system-isolation-boundary.md)（隔离边界与取证）· [ADR 0015](0015-device-link-three-layer-boundary.md)（device-link 角色与真源）· `YeDall3.0.1/docs/PRODUCTION_DEPLOY_PLAN.md` @ `f684d55` · `YeDall3.0.1/docs/LOCAL_SIMULATION_ENV.md` @ `dcd7138`
- **Tags**: yedall, deployment, tls, ports, cors, secrets, fail-closed, m0
- **最近核实现网日期**: 2026-12-24（快照见 [`isolation-boundary-notes.md`](isolation-boundary-notes.md) §五）
- **最近现网核对**: 2026-12-30（`api.szbolent.com` 生产接口可达、443 通、`/j/` 已交付）

---

## Context

`YeDall3.0.1/docs/PRODUCTION_DEPLOY_PLAN.md`（main，`c67954a`）已自列 **5 个决策项（D1–D5）** 与 **M0 上线阻断项**，但全部是「推荐 / 待团队评审」——没有治理载体；PR #1 的 `LOCAL_SIMULATION_ENV.md`（LSE）进一步给出了本机仿真取证。同时三处口径已经在打架：

1. **域名**：部署方案 / 客户端 `CLOUD_HOSTS` 是 `api.yedall.com`；`ImartOS/docs/device-link-v1.md:110` 与 `device-link-v1.vectors.json` 的 `entry_url` 示例仍是 `https://api.szbolent.com/...`（106 上跑的是 `looma-zervi`，`/v1/device-link/result` 实测 404）。
2. **隔离**：按 ADR 0013「最弱一维」评级，这条线当前 **L1** —— LSE §7 复现 `Access-Control-Allow-Origin: *`；§4.3 与 §7 记录 8883 用 EMQX 默认自签证书；`infra/docker/docker-compose.yml:132,168,209` 明文 `JWT_SECRET: yedall-dev-jwt-secret-change-in-prod` → **不得对外表述为「已隔离」**。
3. **数据库形态**：LSE §7 复现「无 migration 的库快速登录 500」；`PRODUCTION_DEPLOY_PLAN.md` §1.1 记录 init SQL 与 migrations 双源漂移。

---

## Decision Proposal（请逐条审阅）

- **D1（对外端口形态）**：M0 = **方案 A**：`8101/8102/8103` 三 TLS 端口（8101→auth:3001、8102→device:3002、8103→ai-brain:3003），Caddy 反代 HTTP，Nginx `stream{}` 透传 8883。方案 B（`auth./device./ai.` 三子域走 443）**不早于 M2**，届时保留 A 端口做过渡。
- **D2（域名）**：生产域名锁定 **`api.yedall.com`**；**`api.szbolent.com` 归 106 的 `looma-zervi`**，不得指向 YeDall。客户端覆盖值必须写全 `https://api.yedall.com:8101`（带 scheme，否则 `GatewayConfig.parseUserInput()` 默认 `http://`，TLS 白做）。
- **D3（数据形态）**：M0 容器化 + 持久卷 + 每日备份；M2 迁托管。
- **D4（镜像仓库）**：`ghcr.io/GenzLTD/...`（与代码仓同处）；106 在腾讯云，拉取需测速，实测不可接受则切 ACR —— 切换点记录在验收文档。
- **D5（证书方案）**：Caddy 自动 ACME（前置：80 端口可达、DNS 指向生产机可达）。
- **D6（网络边界）**：`ufw` 仅放行 `22 / 80 / 443 / 8101:8103 / 8883`；5432/6379/27017 与 18083 一律不发布宿主机端口（LSE §6 已取证「PostgreSQL、Redis、Mongo 无宿主机端口映射」）。
- **D7（M0 阻断项，零容忍）**：以下四项必须先修复合入 main，才允许任何生产形态部署：
  - **B1 auth 子路由全部 404**：`iot-auth-service/src/lib.rs:63-102` 用 axum 0.8 的 `/{id}` 语法，而 `backend/Cargo.toml:33` 锁 `axum = 0.7`（只认 `:id`）→ 路由被注册成字面量；LSE §7 复现 `/api/devices/dev1/detail` → 404。修法二选一：统一改 `:xxx`（推荐，与 `iot-device-service/src/main.rs:118` 一致），或整体升 axum 0.8（不建议在上线前做）。
  - **B2 schema 双源漂移**：`infra/postgres/init/001-002` 与 `auth/migrations/001-004` 两套平行表定义（如 `idx_sms_codes_phone` 的 `DESC` 不一致）；LSE §7 复现「无 migration 的库快速登录 500」。须二选一收敛为唯一真源，并用 `sqlx migrate base` 登记基线。
  - **B3 密钥明文 / fail-open**：`infra/docker/docker-compose.yml:132,168,209` 的三处 `JWT_SECRET: yedall-dev-jwt-secret-change-in-prod`（`PRODUCTION_DEPLOY_PLAN.md:36` 已列）→ **按 ADR 0017 D6=(a) 联动改写**：收编后验签密钥为 **`JWKS_URL`（Supabase JWKS / ES256）与过渡 HS256 密钥**，二者均环境变量注入、fail-closed（`${...:?required}` 式），禁用任何 `change-in-prod` 明文；LSE §4.2 的 `sim-*` 值仅限仿真。
  - **B4 客户端覆盖值必须带 `https://`**：见 D2；`USE_LOCAL_HOSTS` 口径按部署方案 §1.1-3 执行（保持 `true` + 运行时覆盖，或出专用包）。
- **D8（CORS 收口）**：现状 `allow_origin(Any)` / `CorsLayer::permissive()`（`PRODUCTION_DEPLOY_PLAN.md:40`，LSE §7 复现 `*`）→ 必须改为显式来源白名单。属 ADR 0013 的「网络出口」维。
- **D9（隔离等级与取证）**：本线现状 **L1**（最弱一维 = 密钥：明文 JWT + 设备无密钥）。任何「已隔离 / 可对外试用」的结论必须附 ADR 0013 要求的取证；快照落在 [`isolation-boundary-notes.md`](isolation-boundary-notes.md) §五。
- **D10（回滚纪律）**：仅当数据库兼容旧应用时才允许回滚；部署前用 `docker compose --env-file .env.prod -f docker-compose.prod.yml config` 校验。

---

## Amendment A1：现网域名与密钥状态核对（2026-12-30）

本 Amendment 只补充现网事实，不改写上文的 D1–D10 决策；后续代码或部署变更仍须另行执行相应 gate。

- **现网域名事实**：截至 2026-12-30，106 生产机的 `api.szbolent.com` 接口已交付，HTTPS 443 可达；`/j/` 页面文件随 deploy-106 交付（本轮未在本机取得 HTTP 200 证据）。该接口由现网 looma-zervi 提供，非 YeDall 8101–8103；该域名对应现网 looma-zervi 生产接口，不作为本文已冻结的 YeDall 生产域名裁定。
- **域名裁定状态**：D2 原文的 `api.yedall.com` 仍为本文 Proposed 决策，不因现网 `api.szbolent.com` 事实自动转为 Accepted。是否将 YeDall 生产域名改为现网接口或保留方案 A 须进入新的 Open Question 裁定。
- **M0 阻断项现状（待修）**：`infra/docker/docker-compose.yml` 中仍有三处 `yedall-dev-jwt-secret-change-in-prod` 明文；`embed-dev-kit/.env.example:21` 另有一处。因此 Accept 门禁第 2 条仍未满足，`grep -rn 'change-in-prod'` 在 compose 中仍不为零，本文不得进入 Accepted。
- **证据边界**：本记录以域名可达性、备案交付和 `/j/` 站点文件交付为现网事实；未取得 `/j/` 的 HTTP 200 证据，不替代 YeDall 正式证书、DNS、Caddy/ACME 和真机验收。

---

## Accept 门禁 / 复核触发点

**Accept 门禁（须全部满足）**

1. B1–B4 修复合入 main，各附 commit 与「复现命令不再复现」的记录。
2. CORS 非 `*`；8883 非自签（ACME 或导入证书）；`grep -rn 'change-in-prod'` 在 compose 里 0 命中。
3. 至少一次「备份 → 恢复」演练记录写入 YeDall 验收文档（ADR 0013：L1 不得声明已隔离）。
4. device-link-v1 真源的 `entry_url` 示例与 D2 对齐（走 ADR 0015 D2 的真源 PR 流程）。

**复核触发点**

- M0 部署完成后 30 日内，或 **2027-01-31**（先到先复）；届时门禁仍未满足 → 转 Superseded / 修订，不静默悬置。

## Consequences

- 正面：5 个部署决策 + 4 个阻断项从「评审稿推荐」变为「有编号、有门禁、有复核日」的决策记录；`api.yedall.com` 与 `api.szbolent.com` 的口径冲突一次性定案。
- 代价：ImartOS 需确认 `CLOUD_HOSTS`/覆盖值口径；后端需在 M0-1 处理四件阻断项。
- 纪律：LSE 验证的是「本机仿真形态」（Compose 解析、三端口 /health 200、8883 可握手），**不能**替代生产 DNS/ACME、正式证书、真机链路（LSE §8 自述）。

## Risks

| # | 风险 | 缓解 |
|---|---|---|
| R1 | 不在 M0 清阻断项，PG §10.3「CORS / 8883 / 数据库隔离通过」就是假通过 | D7 + D9：按 ADR 0013 最弱一维，未清即 L1，不得声明已隔离 |
| R2 | 「方案 A 零客户端改动」依赖 ImartOS 自动 `+1/+2` 推导端口；客户端换基准端口即破 | 可选：在 ADR 0015 的契约检查里加一条覆盖值字面量检查 |
| R3 | 8101-8103 非标端口被企业网络拦截（`PRODUCTION_DEPLOY_PLAN.md` 风险表已列） | 运行时覆盖可临时切 443 标准入口；M2 切方案 B |

## Open Questions

1. 生产机是哪台：106 还是新机？（`PRODUCTION_DEPLOY_PLAN.md` D4 遗留）
2. M0-1 四个阻断项由谁修、何时合入 main？（阻断前端详情/控制页，不能拖）
3. 是否接受 8101-8103 被企业网络拦的残余风险（即接受「方案 B 留到 M2」）？
4. `device-link-v1.md:110` 与 `vectors.json` 的 `entry_url` 示例：改为 `api.yedall.com` 还是保留占位？*建议*：改（A 类措辞修正，不改协议语义），须按 ADR 0015 D2 同步四仓拷贝。

## 参考

- `GenzLTD/YeDall3.0.1`：`docs/PRODUCTION_DEPLOY_PLAN.md`（`c67954a`，main 最新 `f684d55`）、`docs/LOCAL_SIMULATION_ENV.md`（`dcd7138`）§4.2/§4.3/§6/§7
- `infra/docker/docker-compose.yml`、`infra/postgres/init/`、`backend/services/iot-auth-service/src/lib.rs`、`backend/Cargo.toml`
- [ADR 0013](0013-cross-system-isolation-boundary.md)、[ADR 0015](0015-device-link-three-layer-boundary.md)、[ADR 0017](0017-device-identity-and-credentials.md)

## 审阅方式

请在本 PR 中按格式回复：D1–D10 `同意 / 不同意（理由）/ 修改为 …`；Open Questions 1–4 逐项给选择。
