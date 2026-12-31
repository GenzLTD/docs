# 本地跨仓验证基线台账（ADR 0018 OQ4）

> 依据 [ADR 0018](adrs/0018-local-verification-baseline-and-port-allocation.md) D1/OQ4：每次跨仓对拍/验收前先 `git fetch`，记录本台账；每次追加，不覆盖历史条目。
> 台账最少包含：仓库 / 分支 / HEAD / 工作区状态 / 契约门禁或验证结果。

## 2026-12-31 · 牌机玩法 106 联调轮（Mac + 华为机）

### 1. 仓库基线（先 fetch，后对齐）

| 仓 | 分支 | HEAD | 工作区 | 与远端默认分支 |
|---|---|---|---|---|
| `GenzLTD/PlanetX-harmony` | `main` | `064c56e` | 2 项未跟踪（`dfx-reports/`、`local-gateway.env.off`） | `lag=0` |
| `GenzLTD/looma-zervi` | `main` | `eb82229` | 8 项未跟踪；本地领先 1 个未推送提交（schema/PG 迁移） | 领先 1（本地提交） |
| `GenzLTD/zervi-rust` | `main` | `e714789` | 干净 | `lag=0` |
| `GenzLTD/ImartOS` | `main` | `f61f1b3` | Mac 干净（华为机侧另有未提交改动，待各自提 PR） | `lag=0` |
| `GenzLTD/ai-passport-pilot` | `master` | `188e9f8` | 干净 | `lag=0` |
| `GenzLTD/m5stack-cores3-lite` | `main` | `16c4054` | 干净 | `lag=0` |
| `GenzLTD/six-gates` | `main` | `8fff722` | 干净 | `lag=0` |
| `GenzLTD/docs` | `main` | `97a1205` | 干净（ADR 0018 已 Accepted；本轮新增本台账） | `lag=0` |

### 2. 契约门禁

- `check_device_link_contract.py --require-all`：**97 checks, 0 failed, 0 skipped**（四仓：ImartOS / ai-passport-pilot / m5stack-cores3-lite / PlanetX-harmony）。
- 权威向量 sha256：`88496b6f04a0e86258222126b130b4ed0c1f815527d24a5fd1f085c3d7f434c4`。
- `--require-vectors`：待 `m5stack-cores3-lite/tests/vectors/device-link-v1.vectors.json` 与 `PlanetX-harmony/docs/device-link-v1.vectors.json` 补齐后开启，目标 **99 checks, 0 failed**。
- `looma-zervi/backend/scripts/validate_schema_gate.py`：**PASS（82 表 / 3 view）**。

### 3. 106 生产测试数据（Mac 写入）

| 项 | 值 |
|---|---|
| 场次 | `AI Passport 牌机联调专场` |
| `event_id` | `86f2ddf4-19e6-48f2-924b-795b489b9c8e` |
| 状态 | `open`（`2026-12-30` ~ `2027-01-31`） |
| `BP01A7K2` checkin | `48ac7f1d-1c0c-45df-8d9d-0df71d3cd770` |
| `BP02C9M4` checkin | `816dab24-23b9-4859-aa65-44e3f972fecc` |
| `BP03F6P8` checkin | `7727b262-f71d-4e6a-ab17-9d5b2ae7ddc1` |
| `defc`（历史） | `059bac4b-4731-4eba-bac8-373d19869fad`（设备已重刷为 `BP03F6P8`，记录保留作审计） |
| `entry_url` 模板 | `https://api.szbolent.com/j/86f2ddf4-19e6-48f2-924b-795b489b9c8e?short_id=<short_id>` |

验证证据（Mac，`curl --resolve api.szbolent.com:443:106.52.73.17`）：

- `GET /v1/jobfair/passport/view?short_id=BP01A7K2|BP02C9M4|BP03F6P8` → 200，返回 `已入场·未绑定` 的非空摘要（13:50 / 13:52），`ttl_s=120`；
- `GET /v1/jobfair/passport/view?short_id=ZZZZ9999` → 200，`status="empty"`；
- `GET /j/<event_id>?short_id=<id>` → 200，页面含“确认入场签到”；
- `POST /v1/jobfair/check-in/visitor` 路由存在（空 body → 400，非 404）；
- `/v1/device-link/result` 仍 404（legacy 回退路径，不作为验收主路径）。

### 4. 华为机真机证据（由华为机回传，Mac 登记）

- 牌机身份与端口：COM5 `BP01A7K2`、COM6 `BP02C9M4`、COM7 `BP03F6P8`（`defc` 仅历史）；COM7 已刷 `ai-passport-pilot@188e9f8` 并 `setid`。
- 固件核验：仅确认 COM7=`188e9f8`；**COM5 / COM6 与 M5 板固件版本未逐台核验**，归档前建议补查或统一刷到当前 `main`（`ai-passport-pilot@188e9f8` / `m5stack-cores3-lite@16c4054`）。
- 鸿蒙真机：Mate 60 Pro `23E0224625013901`；ImartOS 自检 12/12；连 `Passport-HUB1` → `BOUND`；`GET https://api.szbolent.com/v1/jobfair/passport/view?short_id=HUB1` → 200 `empty`；`tx result_show / rx result_ack`（`shown:true`）；UI 验证 ID `a2101bdd-6c19-49d2-aa55-f217708273b0`。
- 排障记录：重启 App 后首次连接曾停在 `IDLE`（疑似旧连接槽未释放），等待约 20 秒重试即成功，需写入验收排障说明。
- M5 hub：`peers=3/3`；三牌 `info` 均为“已入场·未绑定”非空摘要；`base=http://106.52.73.17`；现场 WiFi `szpeter` 上 `api.szbolent.com` DNS 解析失败（切 HTTPS 后三牌 degraded），已回退 IP 直连并恢复。

### 5. Mac 侧口径裁决（本轮）

1. **路径 A / 路径 B 验收判据**：分开验收。
   - 路径 B（hub 回灌）：手机连 `Passport-HUB1`，`hello_ack.short_id=HUB1`，`passport/view?short_id=HUB1` 返回 `empty` 属预期；手机侧只验证 BLE `hello / result_show / result_ack`，三牌真实摘要（`BP03F6P8` 13:52、`BP01A7K2`/`BP02C9M4` 13:50）以 hub 回灌为准。
   - 路径 A（单牌直连）：如需手机直连某张牌取真实摘要，须单独验收（该牌不得被 hub 占用连接），取该牌 `short_id` 的非空摘要。
2. **`entry_url` 方案**：本轮采用 **方案 A（允许空串）**，ImartOS / PlanetX-harmony 对 `entry_url=""` 提示但不硬失败；若产品要求 `hello_ack.entry_url` 非空，再走方案 B（华为侧固件增加 `seturl` 并重刷三牌）。
3. **M5 `base` 域名**：本轮接受 `http://106.52.73.17` 临时 IP 口径（现场 WiFi DNS 失败已实测）；后续切回 `https://api.szbolent.com` 前须先确认现场 DNS 可解析（或固件做 DNS/网关回退）。固件 NVS 的 `base` 覆盖值需纳入交付记录。
4. **`entry_url` 示例域冲突**：ADR 0017 checklist #9 的 `https://api.yedall.com:8101` 示例与当前场景域/边界表/106 的 `https://api.szbolent.com` 不一致；本轮按 v1.1 不阻塞，**v1.2 开工前需 Owners 明确裁定**，暂列 Open Question。
5. **ImartOS 华为侧未提交改动**：同意华为侧按仓提交 PR（`DeviceLinkPage.ets` + 边界/阻塞文档）；合并前需过自检/构建与 `check_device_link_contract.py` 门禁；Mac 侧仅审阅，不代提。
6. **106 收尾**：验收证据（三牌屏幕实拍/日志）收齐后由 Mac 关闭场次（`POST /v1/jobfair/events/86f2ddf4-.../close`）；`defc` 旧签到记录暂保留（无删除接口，作历史审计）。

## 2026-12-31 · 华为侧收尾回填

### 1. 固件统一（华为机执行，Mac 登记）

| 设备 | 固件 | 身份 / 验证 |
|---|---|---|
| COM5 | `ai-passport-pilot@188e9f8`（`Compile time: Dec 31 2026 21:07:43`） | `BP01A7K2` / `Passport-A7K2`（只写 app 分区，NVS 身份保留） |
| COM6 | `ai-passport-pilot@188e9f8` | `BP02C9M4` / `Passport-C9M4`（只写 app 分区，NVS 身份保留） |
| COM7 | `ai-passport-pilot@188e9f8` | `BP03F6P8` / `Passport-F6P8`（全量擦除烧录 + `setid`） |
| COM4 | `m5stack-cores3-lite@main@16c4054`（重新构建并上传） | 重启后 `peers=3/3`、三牌 `state=3`、`info` 非空（已入场·未绑定）；`wifi=WL_CONNECTED`，`base = http://106.52.73.17`（临时 IP 口径） |

### 2. 契约门禁与证据（华为侧实跑，Mac 登记）

- 干净 LF 工作树 `--require-all --require-vectors`：**99 checks, 0 failed, 0 skipped**；真源/消费仓向量 sha256 `88496b6f04a0` 一致。
- `ImartOS tools/check_boundary_doc_evidence.py --scope doc`：**99/99 assertions passed**。
- Windows CRLF 风险：已由 Mac 在 `PlanetX-harmony@feat/device-link-cloud-view-and-vectors` 补 `.gitattributes`（`docs/device-link-v1.vectors.json text eol=lf`，提交 `6677797`）并推送。
- 验收证据文档：`ImartOS/docs/device-link-v1-acceptance-evidence-2026-12-31.md`。
- ImartOS PR：分支 `fix/device-link-passport-view-host` @ `2f56974`（`DeviceLinkPage.ets` 优先走 106 `passport/view`、边界表 §12、blocked-items §2.4、验收证据文档）；PR 创建链接：`https://github.com/GenzLTD/ImartOS/pull/new/fix/device-link-passport-view-host`。

### 3. 场次与剩余待办

- 106 场次已由 Mac 关闭：`POST /v1/jobfair/events/86f2ddf4-19e6-48f2-924b-795b489b9c8e/close` → 200，`status=closed`。
- 待办：三张牌物理屏幕显示“AI Passport 牌机联调专场 · 入场 / 13:50 或 13:52 入场”的实拍照片需现场补入证据（串口日志已确认渲染）；补拍若需重新取数，需评估重开场次（注意关闭场次会撤销 active 会话）。
- 待办：四个 Mac PR（PlanetX-harmony / m5stack-cores3-lite / zervi-rust / docs）与 ImartOS PR 合并后，在默认分支复核一次 `--require-vectors` 门禁（目标 99/99 绿）。

