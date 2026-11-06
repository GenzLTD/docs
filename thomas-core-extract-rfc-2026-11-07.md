# THOMAS Core 抽核 RFC（刀 0 契约锚 + 刀 1 逐文件清单）

日期：2026-11-07（Asia/Shanghai）
状态：Proposed（三裁决 + 两新增裁决点待 jun 确认；暂定值已按 thomas-core-extract-plan.md 写定，RFC 可反驳）
授权范围：刀 0 + 刀 1 本 RFC；刀 2 仅 Dell 本机 dry-run（结果见 §7，不提合并 PR）；刀 3/4 等 RFC 合入且刀 2 绿后再开。
基线仓：GenzLTD/looma-zervi @ `0dbf55e`（四机对拍金标准 tip，与 docs 主线 `4603d7d` 同日采证）。

## 0. 结论

- 抽核 = strangler 抽出可独立进程的途核，不是搬山，不是重写 `manager.py`。
- **逐文件枚举后体量修正**：原估"真核 ≈1,600 行"漏了 auth_routes（577）/ compliance 包（443）/ quota（249）。**实际进核 = 2,987 行 / 21 文件 ≈ 单体 10.4%**。诚实记账，不影响 strangler 结论（途专属 agents/ 等 60%+ 仍留宿主）。
- Phase 0 完成线 = 刀 4（Dell 内网 `:5300` 起 core，四机打 `/health` + login + `/ask` 采证）。

## 1. 刀 0：冻结契约锚（hash 钉死）

三个脚本自本 RFC 合入起**冻结**：改锚 = 重新走 PR + 四机重采。

| 锚 | 位置 | sha256 | 判据 |
|---|---|---|---|
| A：环境重建 | docs `scripts/thomas-sim-bootstrap.py` | `dd608354287141b578ae3d4e6b18cf988c2c855d0aec6a96f2a8d1bdb49a96ed` | 钉版克隆 `0dbf55e` 成功 |
| B：回归主锚 | docs `scripts/thomas-sim-verify.py`（195 行） | `27ce911cf3e5c7a7c1a768ff33f519784881275c6eae855e82405811a48ab8f1` | `verdict: PASS`（10/10）；`PARTIAL:B-only` **不算 PASS** |
| C：烟测 | looma `backend/scripts/smoke_servbay_money_identity.py` @`0dbf55e` | `5b47a5c3c2781ab9835f2281017d6087ce6ec9bac56e846cec9d2dd5693acc0b` | 8/8，exit 0 |

每刀完成判据统一为：**锚 B 10/10 + 锚 C 8/8，且两脚本 sha256 与本表一致**（Windows 算哈希先 `tr -d '\r'`，见 runbook 坑 13）。

## 2. 刀 1：逐文件进/不进清单（实测 @`0dbf55e`）

### 2.1 进核 → `src/thomas_core/`（21 文件 / 2,987 行）

| 现路径 | 行数 | 去向 |
|---|---|---|
| `api/auth/__init__.py` | 1 | `thomas_core/auth/` |
| `api/auth/jwt_handler.py` | 165 | `thomas_core/auth/` |
| `api/auth/decorators.py` | 153 | `thomas_core/auth/` |
| `api/auth/google_auth.py` | 172 | `thomas_core/auth/` |
| `api/auth/huawei_auth.py` | 148 | `thomas_core/auth/` |
| `api/auth/supabase_auth.py` | 129 | `thomas_core/auth/` |
| `api/auth/wechat_auth.py` | 37 | `thomas_core/auth/` |
| `api/routes/auth_routes.py` | 577 | `thomas_core/routes/` |
| `api/routes/ask_routes.py` | 329 | `thomas_core/routes/` |
| `api/routes/compliance_routes.py` | 97 | `thomas_core/routes/` |
| `identity/__init__.py` | 13 | `thomas_core/identity/` |
| `identity/ledger_subject.py` | 84 | `thomas_core/identity/`（纯 stdlib，零 src 依赖） |
| `compliance/__init__.py` | 14 | `thomas_core/compliance/` |
| `compliance/consent.py` | 292 | `thomas_core/compliance/` |
| `compliance/audit.py` | 56 | `thomas_core/compliance/` |
| `compliance/redact.py` | 81 | `thomas_core/compliance/` |
| `rag/__init__.py` | 1 | `thomas_core/rag/` |
| `rag/chroma_client.py` | 258 | `thomas_core/rag/` |
| `rag/embeddings.py` | 65 | `thomas_core/rag/` |
| `agents/deepseek_client.py` | 66 | `thomas_core/llm/` |
| `utils/quota.py` | 249 | `thomas_core/quota.py`（**裁决点 4**） |

### 2.2 不进核（留途宿主）

| 项 | 行数 | 处置 |
|---|---|---|
| `agents/` 其余 14 件（central_brain 753、poetry_search 67 等） | ≈4,369 | 途产品面；central_brain 经适配层（裁决点 1） |
| `db/manager.py` | 4,710 | 刀 3 才切 `core_schema`/`product_schema`；刀 2 核仍引用 manager（依赖方向暂允许 core→manager，刀 3 反转） |
| `config.py` | 333 | 混读不搬；刀 4 前抽 `thomas_core/config.py` 只读 core 段（THOMAS_AUTH_SECRET、DB、chroma 路径等） |
| `timeline/events.py` | 716 | 不进核；ask 埋点改注入钩子（裁决点 5） |
| `app.py` | 509 | 留宿主；刀 4 另建 `create_core_app()` |
| 其余 routes/blueprints | — | 产品面 |

## 3. 依赖方向图（刀 2 起强制）

```
┌─ 产品侧（途/聘/伴宿主）────────────────────────┐
│  agents/*  timeline/*  payment/huawei_iap      │
│  jobs/resume/quota_routes  social/*  credit/*  │
└──────┬────────────────┬────────────────────────┘
       │ 读（允许）      │ 读（允许）
┌──────▼────────────────▼────────────────────────┐
│  thomas_core（auth / identity / compliance /   │
│  rag / llm / quota / routes）                  │
│    ├→ ledger_subject（纯 stdlib）              │
│    ├→ rag.chroma_client（leaf）                │
│    ├→ llm.deepseek_client（leaf）              │
│    ├→ brain_bridge（接口在核，实现宿主注入）     │
│    └→ db manager（刀 3 反转为 manager 归核）    │
└────────────────────────────────────────────────┘
```

**规则**：产品→core 只读，允许；core→agents/timeline/social/payment/credit，**禁止**（豁免见裁决点 1/5）；core 内部禁止反向依赖宿主。

## 4. 裁决点（2 项暂定 + 3 项新增）

| # | 点 | 暂定 | 理由 |
|---|---|---|---|
| 1 | `central_brain`（753 行） | **不整包进核**；ask 热路径实测 `ask_routes.py:203` 懒加载 `parse_intent, dispatch` ⇒ 触发例外条款：核内建 `brain_bridge` 接口，实现由宿主注入（默认引 central_brain） | 核 = auth+ledger+compliance+rag+ask/compliance；诗歌/叙事属途 |
| 2 | `signal_*` 三表 | **进核**；产品侧经**只读视图**读、核独占写（本 RFC 写死为视图方案，不用跨 schema 查询） | 跨产品机制；避免产品库私藏身份侧信号环 |
| 3 | `orders` / `subscriptions` | **不进核**，归产品 schema | 核只认人，不认钱表写权 |
| 4 | `utils/quota.py`（249 行） | **进核** | tier 限额被 ask/jobs/quota_routes/resume 四处共用，属跨产品机制；随裁决 1 PR 一并确认 |
| 5 | ask 埋点 `record_interaction_log` | **不进核**，改注入钩子（`thomas_core/hooks.py`，缺省 no-op，宿主注册 timeline 实现） | ask_routes 唯一的产品侧硬依赖，716 行不值得进核 |

## 5. 纪律（继承计划三条 + R1/R3）

1. 每刀行为不变、可独立回滚；刀 2/3 禁止顺手改逻辑。
2. **R1 键位**：`users.id == principal_sub`；core 独占 `users` / `user_identities` 写权；产品表 FK 只许产品→`users.id`。
3. **R3**：core requirements 单独钉版（flask / cryptography / pyjwt / chromadb / requests 一小撮），与产品轨 litellm 漂移解耦。

## 6. 刀 3 预告（本 RFC 只登记不执行）

`core_schema` / `product_schema` 两份 DDL，同库不拆文件；FK 只许产品→`users.id`；完成判据 = 两份 DDL 可独立建库 + 锚 B/锚 C 绿。

## 7. 刀 2 dry-run 结果（Dell 本机，已执行 2026-11-07）

- 环境：`tmp-archv3/looma-main` @`0dbf55e`（venv + .env 齐备），分支 `core-extract-dryrun`（本地 commit `719f95d`，**不推送、不提 PR**；验完已切回 main，分支留档可弃）。
- **diff 统计**：21 模块物理搬入 `src/thomas_core/`（git rename 17 + 4 因旧路径留 shim 记作新增）；34 文件 import 改写；6 新增文件（4 shim + 2 `__init__`）；合计 57 文件，+346/−328（零逻辑删除文件，numstat 0-add 文件数 = 0）。
- **dry-run 发现 #1（重要）**：冻结锚自身引用旧路径——verify 脚本 L116 `from src.api.auth.jwt_handler import …`、smoke 脚本 L44 `from src.identity.ledger_subject import …`。⇒ 追加 **4 个薄 re-export shim**（`src/api/auth/__init__.py`、`src/api/auth/jwt_handler.py`、`src/identity/__init__.py`、`src/identity/ledger_subject.py`），冻结锚 sha 保持不变（smoke 复核 = `5b47a5c3…`）。shim 删除时点 = 锚 v2 发布（RFC §1 三脚本换版时一并清）。
- **verdict**：
  - 锚 B：`verdict: PASS`（10/10），`ask.rag intent=rag tokens=5735 answer_len=215`（真 LLM），`ledger.id==principal_sub PASS`（R1 键位在分包后仍成立）；
  - 锚 C：`PASS 8/8`，exit 0（register 201 → order 201 stub → notify 200 → status `tier=supporter` + `principal_sub` 正确 → 冲突 openid 409 `ambiguous_subject` → purge 清场 0 残留）。
- 结论：刀 2 可执行，判据全绿；刀 3/4 开工前置条件（RFC 合入 + 刀 2 本机绿）已满足后半。

## 8. 新仓触发条款（本轮不建仓）

Phase 0 内全部工作发生在 looma-zervi 仓内（一个仓、两个入口 `:5200`/`:5300`）。仅当 core 需要**独立发版 / 独立 CI / Vultr 独立容器镜像**（Phase 1 薄客户端上线后）再抽：`git filter-repo` subtree split 出 `thomas-core` 私有仓，历史保留，gitee-sync-bot 备份链接入。

## 9. 回滚

- 刀 2：还原 import / 目录（分支 `core-extract-dryrun` 不合即弃）；单体路径不变 `:5200` 仍绿。
- 刀 3：两份 DDL 未切库文件前，回滚 = 停用 product_schema 引用。
- 刀 4：停 `:5300`；客户端改回 `:5200`。
