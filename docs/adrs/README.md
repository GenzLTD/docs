# Architecture Decision Records (ADR)

GenzLTD 架构决策记录。格式参考 [Michael Nygard ADR](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)。

## 规则

- 文件名：`NNNN-短标题.md`（四位序号，单调递增）
- 状态：`Proposed` → `Accepted` → `Superseded`（被新 ADR 取代时 **不可改原文**，只链到新 ADR）
- 存放：`GenzLTD/docs/adrs/`
- Owner：组织 Admin（`szpeter2026`、`zervi-genz`、`szjason72`、`xiajason`）Accept；Member 可提 Proposed

## 索引

| ADR                                                | 标题                                                                   | 状态     |
| -------------------------------------------------- | ---------------------------------------------------------------------- | -------- |
| [0001](0001-lab-wukong-canonical.md)               | lab-genz-brain-m2 与 wukong-core  canonical 关系                       | Accepted |
| [0002](0002-l0-pii-sg-deny-policy.md)              | L0_PII ↔ SG 四向 deny 业务口径                                         | Accepted |
| [0003](0003-cortex-policy-bundle-pin.md)           | cortex-mcp 策略包加载与 pin                                            | Accepted |
| [0004](0004-tatha-frontend-deployment-pipeline.md) | tatha-frontend 部署流水线（私有主仓 + Vercel REST API）                | Accepted |
| [0005](0005-remote-codespace-development.md)       | 远程开发模式（GitHub Codespaces + devcontainer）                       | Accepted |
| [0006](0006-docs-governance-codespace.md)          | docs 仓启用 Codespace（治理协同）                                      | Accepted |
| [0007](0007-tatha-frontend-deploy-governance.md)   | tatha-frontend 部署链治理（真源、Vercel 组织归属、成员边界、追溯义务） | Accepted |
| [0008](0008-docs-single-source-site.md)            | docs 仓文档单真源化（根 ↔ `docs/` 双份收敛到 `docs/`）                 | Accepted |
| [0009](0009-trust-layer-over-world-model.md)       | 近期目标收敛为「人与虚拟世界交互的信任层」（不承诺世界模型大脑）       | Accepted |
| [0010](0010-cn-wechat-pay-three-client-ops.md)     | 90 天技术欠债收敛为「国内 Looma 微信支付 + 三端可运营」                 | Proposed |
| [0011](0011-dsh-bridle-freeze-career-cosmos.md)    | 冻结 dsh-bridle 产品化争论，注意力回到 Career Cosmos 90 天             | Accepted |
| [0012](0012-thomas-identity-unification.md)        | THOMAS 生态身份统一（Supabase 唯一 IdP / 稳定主键注入 / 网关唯一验签点） | Accepted |
| [0013](0013-cross-system-isolation-boundary.md)    | 跨系统隔离边界（L0–L4 评级 / 四类边界 × 六维矩阵 / 密钥优先）            | Accepted |
| [0014](0014-uuid-identifier-alignment.md)         | 标识符与 UUID 口径（对照 GB/T 17969.8-2024 的现状盘点与分阶段对齐）      | Accepted |
| [0015](0015-device-link-three-layer-boundary.md)   | device-link 三层角色边界、协议真源与跨仓对拍门禁（真源/权威向量/CI）      | Proposed（门禁化） |
| [0016](0016-yedall-production-deployment.md)      | YeDall 生产部署形态（方案 A 三 TLS 端口、`api.yedall.com`、M0 阻断项）     | Proposed（门禁化） |
| [0017](0017-device-identity-and-credentials.md)   | device-link 设备身份与凭证（`short_id` 非凭证、设备密钥、绑定/撤销）       | Proposed（门禁化） |
| [0018](0018-local-verification-baseline-and-port-allocation.md) | 本地验证基线、跨仓双向分工与端口分配 | Accepted（2026-12-31） |
| [0019](0019-jobfair-personalized-booths.md)       | jobfair 展位牌个性化推荐（身份绑定、求职意愿与 hub 侧选择）          | Accepted（2027-01-01） |
| [治理清单](free-plan-governance-notes.md)          | GenzLTD GitHub Free 计划：治理能力清单（免费 vs 付费增强）             | 参考     |
| [隔离清单](isolation-boundary-notes.md)            | 隔离边界：现状快照与待办（**会过期，非决策记录**）                       | 参考     |

> **编号说明**：原 PR #1（`ai-draft/adr-0004`）与 main 已有的 ADR-0004 部署流水线冲突，本修复版将 PR 提交内容**重编号为 ADR 0007**（治理层），与 ADR 0004（实现层）形成 What/How 互补。

## 与 M 路线图

- **M2 门控真源**：以 ADR 0001 + lab 64 矩阵 fixture 为准
- **M3 记忆合规**：以 ADR 0003 + cortex `compliance.py` 为准
- **近期承诺范围**：以 ADR 0009（Accepted）为准——信任层，而非世界模型大脑
- **90 天变现 / 可运营（Proposed）**：ADR 0010 提议把 Career Cosmos 第 4 条读成国内微信支付 + 三端可运营；**Accept 前仍以聚焦决策原文为准**。Stripe 沙盒不是深创赛交付
  - ⚠️ 注（2026-10-11）：《聚焦决策-Career-Cosmos-90天.md》已于 PR #42 关闭（融资 / 创赛导向放弃），上述「聚焦决策原文」引用转为历史背景；ADR 0010 技术目标仍可独立作为产品打磨推进。
  - ⚖️ 裁定（2026-10-16）：owner 裁定本 ADR **不 Accept、不弃用，改为门禁化** —— Status 维持 `Proposed`，Accept 门禁 1–5 与复核触发点写在该 ADR 文首裁定块。**有到期日的 Proposed，不再无限悬置**；门禁 1–2 满足后 30 日内复核，届时若仍无交易证据则转 Superseded / 撤回。
- **dsh-bridle / 内部 RAG 插件**：以 ADR 0011（Accepted）为准——冻结产品化；本机工作记忆探针（门控 pin SHA + 落地点名）；裸 hybrid 不当证据；记忆写入仍走 cortex（ADR-0003），不复活 ADR-0009 的 Agent loop 承诺
- **身份认证统一**：以 ADR 0012（**Accepted**，2026-10-10 签署生效）为准——Supabase 为唯一 IdP；网关唯一验签点（JWKS/ES256 + HS256 双轨）；`X-User-Id` 用稳定主键 `sha256(supabase_uid)`；跨端关联键 `email_hash` 无真实邮箱时为 `None`（**不造假值**）；口径争议走该 ADR 的 Amendment，不在实现 PR 辩论
- **隔离边界**：以 ADR 0013（**Accepted**，2026-10-16 由组织 owner Accept 生效）为准——采用 L0–L4 评级；一条边界的等级以其**最弱一维**计（非平均值）；修复优先级 **密钥 > 日志 > 数据 > 网络**；任何"已隔离"结论必须附取证。自 Accept 起，据此改动实现须附该 ADR 要求的取证
- **device-link 线**：以 ADR 0015（Proposed，门禁化）为准——`ImartOS/docs/device-link-v1.md` 为唯一真源、`device-link-v1.vectors.json` 为权威向量、`check_device_link_contract.py --require-all` 为 CI 门禁；部署形态见 ADR 0016、设备身份见 ADR 0017。评审材料源头为 `YeDall3.0.1` PR #1（`docs/PRODUCTIZATION_GUIDANCE.md` + `LOCAL_SIMULATION_ENV.md`）
- **本地验证基线与端口**：以 ADR 0018（**Accepted**，2026-12-31）为准——对拍前先 `fetch`、声明分支、记五列台账（仓/分支/HEAD/工作区/门禁结果）；本地数据库统一 ServBay PG `127.0.0.1:5432`（同实例不同库，释放 Docker pgvector 的 5433）；端口按 0018 D4 表分配，本地常驻仅 ServBay 基础服务、Docker 按需启用且端口绑回环。协议面本期锁 v1.1，v1.2 保持 draft
- **展位牌个性化**：以 ADR 0019（**Accepted**，2027-01-01，D2/D3 按 Owner 裁决修订）为准——通用 `/booths` 仅证明云到牌链路；实地玩法必须按 `short_id → active bind（bind_status='active'）→ ConsentManager.check('jobseeker_core') → event_fit 投影（主）/ match_report_items 公司名精确命中（次）` 做差异化候选，106 出事实候选、M5 按 peer 选择并记录参与度、牌机仍只渲染；内测期限开关+限流+审计，公网放量前须补 hub 服务凭据（`X-Jobfair-Hub-Key`）；未满足前不得宣称可实地放量
- **Evidence**：`lab-genz-brain-m2` 测试、`genz-gate` CI 日志；支付以 `looma-zervi` `origin/main` 为准，未入库工作区不作 ADR 证据

## Links

- tatha-frontend 部署流水线：[ADR-0004](0004-tatha-frontend-deployment-pipeline.md) → workflow 模板位于 `GenzLTD/tatha-frontend/.github/workflows/deploy.yml`
- tatha-frontend 部署链治理：[ADR-0007](0007-tatha-frontend-deploy-governance.md) → 真源单一化、Vercel 组织归属、成员发布边界
- 远程 Codespace：[ADR-0005](0005-remote-codespace-development.md) → devcontainer 模板位于 `GenzLTD/Tatha/.devcontainer/`
- docs 仓 Codespace：[ADR-0006](0006-docs-governance-codespace.md) → devcontainer 模板位于 `GenzLTD/docs/.devcontainer/`
- 隔离边界：[ADR-0013](0013-cross-system-isolation-boundary.md) → 四类边界（用户级 / 环境 / 主体与云 / 仓）× 六维矩阵；现状取证与待办见 [`isolation-boundary-notes.md`](isolation-boundary-notes.md)
- device-link 线：[ADR-0015](0015-device-link-three-layer-boundary.md)（角色边界 + 真源 + 对拍门禁）· [ADR-0016](0016-yedall-production-deployment.md)（YeDall 生产部署形态）· [ADR-0017](0017-device-identity-and-credentials.md)（设备身份与凭证）
- 本地基线与端口：[ADR-0018](0018-local-verification-baseline-and-port-allocation.md)（对拍前台账 + 双机分工 + ServBay PG 合并 + 端口分配表）
