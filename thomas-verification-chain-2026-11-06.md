# THOMAS 三层验证全链路记录（2026-11-06）

> 一条主线：**四机对拍（验仓）→ 本地仿真（验能跑）→ 同 sub 复扫（验身份）**。
> 三层是三个独立命题，任何一层通过都不能替代另一层。本文按发生顺序记录，含失败与返工，不做粉饰。

## 0. 结论先行

| 层 | 命题 | 结论 | 判据强度 |
|---|---|---|---|
| 一·四机对拍 | 四台机器的三个仓是否**处在同一套金标准**上 | **四机全 PASS**，tip / 开关 / SG / 脚本 hash 逐字段相同 | 机器侧原始输出，非口头转述 |
| 二·本地仿真 | 各机**能否本地把 THOMAS v3.4 跑起来** | **四机全 PASS**（10/10），含真 LLM 调用 | `verdict:` 行 + `tokens>0` + `answer_len>0` |
| 三·同 sub 复扫 | 同一账号从四机登录是否落到**同一个 principal** | **四机全 PASS**，四值全等 `9ee721d3-…f901` | 四机回执逐字段比对 |
| 四·抽核刀 4 | 核能否**独立进程**运行（`:5300`），三核能力是否可用 | **四机全 PASS（4/4）**，Phase 0 打钩 | `verdict: PASS` + `tokens>0`，见 §12 |
| 五·Phase 1 接线 | 宿主能否**跨进程**调核、两份 schema 是否分权进启动、键位是否双模同判 | **本机 PASS 且已合入 main**：锚 10/10 ×3 模式 + 键位 4/4 ×2 模式；后端全量 391 passed；PR #50 按堆叠合（`main` `d8d5365`），合后 main 复跑同判 | 单机单库实据，四机未复跑，见 §13 |
| 六·NFR 基线 | 延迟 / 并发上限 / ask token 成本是否成了**可复测基线** | **本机基线成型**：health p50 5–13 ms、profile 15–36 ms、consent 31–52 ms；只读 c=32 700–850 QPS、写 ≈100 QPS；ask ≈2.5k tokens / ≈2.5–3.5 s（10/10） | 单机 dev server + 单客户端进程，**非生产容量**，见 §14 |
| 七·核自足化与独立发版 dry-run | 核能否**脱离宿主代码**独立跑；`filter-repo` 能否保历史切出干净子树 | **本机 dry-run 全绿**：9 条宿主依赖边清零（刀 5，PR #53 门禁锚 10/10 + 锚 C 8/8 + 键位 4/4×2 + 402 passed + CI 5/5）；切出 26 提交 / 40 文件，历史越界 0、敏感串 0，独立仓自检 **9/9** | 远端仓已于 16:0x 正式发布（私有，`main` `b65b9d9`，见 §16）；**文档已由 #82 合入 `a8799a2` 闭环**，钉版 / 密钥待办、镜像已裁决放弃，见 §16.4 |

**一句话**：仓对齐了、能跑起来了、身份是同一套了、核也切出来独立跑了、宿主已跨进程调核 —— 但「跨 provider（邮箱 / 微信 / 华为）是否合并到同一 principal」仍未覆盖，见 §4.5；核与宿主仍是**同机同库同 Config**，见 §13.5；NFR 基线已成型（§14）但只是**开发态观测值**，不是生产容量。

## 1. 时间线

| 时点 | 事件 | 产物 |
|---|---|---|
| 上午 | 仿真手册 v2/v3 接收方版定稿，合并 PR #56–#58、#60–#62 | `thomas-v34-sim-runbook.md` + `scripts/thomas-sim-*.py` + `results/` |
| 22:0x | Dell 本机对拍采证（bash + PowerShell 双实现） | `four-machine-align-cmds-2026-11-06.md` |
| 22:2x | szpeter-Win 按命令卡复采 PASS；独立性核查定性 | align 表 + PR #55 |
| 22:3x | Mac 复采 PASS | PR #63 |
| 22:4x | Surface 执行，**门禁 1–4 全绿**，改判 PASS | PR #64 |
| 22:5x | 探明身份端点链；更正 `kernel_hash` 不可各端取 | `scripts/ethos-same-sub.py`，PR #65 |
| 23:0x | 修 Windows 两坑（bash 语法 / ServBay python shim） | PR #66、#67 |
| 23:1x | Dell 基线 PASS → szpeter PASS → Surface PASS | PR #68、#69、#70 |
| 23:2x | Mac 首跑网络超时、重跑 PASS，四机 4/4 | PR #71（main `4456ac9`） |
| 11-07 07:1x | 刀 0 契约锚 + 刀 1 逐文件清单（实核 21 文件/2,987 行） | PR #74（main `748984c`） |
| 11-07 07:2x | 刀 2 dry-run：分包 21 模块 + 34 文件 import + 4 shim，锚 10/10 + 8/8 | 分支 `core-extract-dryrun` @`719f95d` |
| 11-07 07:4x | 刀 3：两份 DDL + 门禁 5 项全绿 | 分支 `feat/core-schema` @`7222bd1` |
| 11-07 07:4x | 刀 4：`create_core_app()` + `run_core.py`，Dell 本机 PASS | 分支 `feat/core-app` @`78b0b87` |
| 11-07 08:3x–09:0x | 四机验收：Surface 首轮编码假失败、Mac/szpeter 改本机核（降级拓扑）后全 PASS | 验收卡 + PR #75/#76（main `8e536d3`） |
| 11-07 09:1x | Phase 1 接线：schema 分权进启动 + product→core HTTP + 键位共用守卫 | 分支 `feat/phase1-wire` @`117bfde`（只推不合） |
| 11-07 09:3x–09:4x | Phase 1 现场复跑：锚 10/10 ×3 模式、键位 4/4 ×2 模式、烟测 8/8 | 本文 §13（PR #78） |
| 11-07 10:0x–10:2x | looma PR #50 首轮 CI 红（189 failed / 68 errors）→ 空库冷启动修复 + 静态守卫改模块定位；CI 全绿 | `ad6c52c`；坑 30–31（§13.4），PR #79 |
| 11-07 11:2x–11:3x | #50 按堆叠合入 main（不拆刀）；合后 main 复跑锚 10/10 + 键位 4/4 ×2；抓到 schema 版本 CRLF 误报 → LF 归一修复 | `main` `d8d5365`；`db0901b`；坑 32（§13.4） |
| 11-07 11:3x–12:0x | NFR 基线采集：三进程×三端点×六并发档 + ask 10 轮；抓到写路径并发首轮 READONLY，用七种 PRAGMA 配置对照排除写法问题 | `feat/nfr-baseline` @`cf21622`（测量 + 诊断脚本，PR #52）；本文 §14 |
| 11-07 14:2x–15:1x | 刀 5 核自足化：6 commit 递进 5a→5f 断 9 条宿主依赖边，门禁全绿 | `feat/core-selfcontained` @`6e3d329`；looma PR #53（CI 5/5） |
| 11-07 15:2x | ⑤ 独立发版 split **本地 dry-run**：全量克隆 → filter-repo 切出 26 提交 / 40 文件 → 历史纯净度 + 敏感串扫描 → 骨架 → 独立仓自检 9/9 | `tmp-archv3/publish-thomas-core.sh`（默认 dry-run）；本文 §15；**当时**远端仓未创建，16:0x 已发布，见 §16 |
| 11-07 15:55–16:0x | looma PR **#53 合入**（`main` `7f112dc`，分支保留）；合后门禁复跑全绿；`publish-thomas-core.sh --execute` 正式发布 | `GenzLTD/thomas-core` 私有仓，`main` **29 提交** / tip `b65b9d9`；本文 §16 |
| 11-07 16:0x | 用户裁决：**放弃 gitee-sync-bot 接线**（其定位与新仓方向不匹配，无需理会） | 坑 37/38 归档，Gitee 侧配置不建、不配 |

## 2. 第一层：四机对拍（验仓）

### 2.1 金标准

| 仓 | 钉版 commit | 附加条件 |
|---|---|---|
| looma-zervi | `0dbf55e` @ `main` | `dirty=0`、`lag=0`、非游离分支 |
| planetx-miniprogram | `ae36fce` @ `main` | 同上，且本地网关开关 `USE_LOCAL_GATEWAY=false` |
| zervi-rust | `ce7f004` @ `main` | 同上 |
| SG 线上 | tag `eb7b258` @ `stack-v0.1.17` | `/health` 返回的 `stack_sha` 前 7 位 |

### 2.2 结果（四机一致）

| 机器 | host | looma / planetx / zervi | gateway | SG | 判定 |
|---|---|---|---|---|---|
| Dell | DESKTOP-BD4LHNQ | `0dbf55e` / `ae36fce` / `ce7f004`，全 `dirty=0 lag=0` | `false` | `eb7b258/0.1.17` | PASS（双实现交叉验证） |
| Mac | JasondeMacBook-Air.local | 同 | `false` | 同 | PASS |
| szpeter-Win | SZPETER | 同 | `false` | 同 | PASS（独立性已证） |
| Surface | ZERVI | 同 | `false` | 同 | PASS（11-05 曾「待处置」，本轮改判） |

脚本版本：bash `3202761e`、PowerShell `11b1bb41`，四机一致。**Dell 用 bash 与 PowerShell 两种实现各跑一次，表格行逐字节相同**——这排除了「某一实现写法特殊导致碰巧通过」。

### 2.3 起跑门禁（改判 PASS 的四个前置）

1. 四机行均为 PASS（含 `verdict:` 注释行或四连原始输出）；
2. Surface 三仓 `status --short` 全空 + `HEAD == origin/main ==` 钉版 tip；
3. planetx 开关 `false`，**工作区与 HEAD 双视角**；
4. SG `/health` 仍 `eb7b258` @ `stack-v0.1.17`。

条件 2/3 本轮由 `dirty=0` + `lag=0(remote=…)` 推导：`dirty=0` 意味着工作区内容与 HEAD 一致，而 `lag=0` 是按远端 main 实算的，不是陈旧本地引用 —— 两个不等式串起来即等价于「空 status + 与远端相等」。

### 2.4 一个真实故障与一个真坑

- **SG 采集无重试**：Dell 首跑 `unreachable`、szpeter 连续 2 次 `unreachable`，同一段代码单独复现又成功 ⇒ 瞬时连接抖动，不是服务故障。**遇到先重跑一次**，别当线上挂了。属脚本系统性缺陷（未修，见 §6）。
- **路径重名虚惊**：szpeter 的三仓在 `C:\ServBay\www\`，与 Surface 路径完全同名，一度怀疑是 Surface 的拷贝（那样「四机」就退化成三机）。三项证据定案为独立 clone：`Get-Item.Target` 为空集合、`Attributes=Directory` 无 `ReparsePoint`（非 junction）；`git-dir` 均为自身 `.git`；`remote` 走 `git@github.com-szpeter2026:` 本机 SSH 别名，与 Surface 的 `github-szbenyx` 不同 —— 拷贝会把 `.git/config` 原样带过来，别名不会自己变。

## 3. 第二层：本地仿真（验能跑）

### 3.1 做法

`scripts/thomas-sim-bootstrap.py`（钉版克隆 → `.env` → venv+pip → 建库）→ `scripts/thomas-sim-verify.py`（六项一次跑，输出 `verdict:`）。判据只有一条：`verdict: PASS`，且 `ask.rag` 的 `tokens_used > 0`、`answer_len` 正常。

### 3.2 结果

| 机器 | Python | 判定 | `ask.rag` | 备注 |
|---|---|---|---|---|
| Dell | 3.13.14 | PASS 10/10 | `rag` / 1812–45912 tokens / 1.9–46s | 连跑两次均 PASS |
| Mac | 3.12.13（Homebrew） | PASS 10/10 | 6882 tokens / 6.9s | 系统 `python3`=3.9.6 不可用 |
| Surface | 3.13.14 | PASS 10/10 | 35873 tokens / 36.6s | pip 走镜像 + `--skip-install` 补完 |
| szpeter-Win | 3.13.13 | PASS 10/10 | 6451 tokens / 6.5s | **首跑 402 余额不足，换 key 后 PASS** |

三种合法结论：`PASS` / `PARTIAL:B-only`（无 key，`--no-llm`）/ `FAIL:原因`。**只说 PASS 不贴 `verdict:` 行，不采信。**

### 3.3 三个「看起来像故障」的设计行为

- `greeting` / `job_match` 等意图是**模板应答**（`tokens_used=0`、~60ms）。用「你好」验 LLM 必然误判 —— 必须命中 `rag`。
- 同一 query 二次跑会命中**答案缓存**，`tokens_used=None`，看着像 FAIL。校验器已加随机 nonce 破缓存。
- `.env` 里 key 为空但 `health.llm` 报 `configured=True`：`has_deepseek` 先读 `app.config` 再读 `os.getenv`，shell 环境里有 key 也算。别只看 health 就判断 key 没生效。

## 4. 第三层：同 sub 复扫（验身份）

### 4.1 端点链（本轮探明）

| 环节 | 端点 | 说明 |
|---|---|---|
| 登录 | `POST /v1/auth/login` | 返回 `access_token`（`iss=looma`、`sub=users.id`） |
| 跨面桥 | `POST /v1/auth/bridge {"target":"circle"}` | Bearer looma JWT → 返回 `sub`(=principal_sub)、`user_id`、`circle_token` |
| kernel 回显 | `GET circle.genz.ltd/circle/api/me` | Bearer circle_token，返回 kernel 侧 `sub` |

`api.genz.ltd/v1/endpoints` 列 34 组路由：**没有** `/v1/ethos/*`、**没有** parity。所谓「ETHOS 端点」实际就是上面这条链。

### 4.2 重要更正：`kernel_hash` 不是 API 字段

原方案要求「各机取 sub 与 `kernel_hash`」，**在四机上无法执行**。`kernel_hash` = `sha256(ETHOS_AUTH_SECRET)[:16]`，只在 kernel 容器内现算（见 `diag-ethos-parity.yml` 的 `kernel_hash=${H2}`）。故改为：各机只采 `sub`（四值比对），`kernel_hash` 由 SG 侧统一给出（`bd0c7fdd52b45965`）。

### 4.3 采集器与判据

`scripts/ethos-same-sub.py`：零依赖（只用标准库）、不打印密码 / 完整 token / 密钥。两种模式：
- 账号模式（四机同账号）：交互式问 email + 密码（`getpass`，不回显、不进 shell 历史）；
- token 模式（`ETHOS_TOKEN`）：供微信 / 华为等无密码入口。

判据：`login_user_id`、`jwt_sub`、`principal_sub`、`circle_sub` **四值各自跨机全等**，且 `jwt_sub == login_user_id`、`principal_sub == circle_sub`。任一不等 → `sub-mismatch`，停在那台查映射链，不许用「都能登录」代替。

### 4.4 结果（四机 4/4）

| 机器 | `login_user_id` | `jwt_sub` | `principal_sub` | `circle_sub` | bridge / circle | verdict |
|---|---|---|---|---|---|---|
| Dell | `9ee721d3-…f901` | 同 | 同 | 同 | 200 / 200 | PASS |
| szpeter-Win | 同 | 同 | 同 | 同 | 200 / 200 | PASS |
| Surface | 同 | 同 | 同 | 同 | 200 / 200 | PASS |
| Mac | 同 | 同 | 同 | 同 | 200 / 200 | **PASS¹** |

¹ 首跑 `PARTIAL:bridge-0`（`_ssl.c:1112` TLS 握手 20s 超时），原样重跑通过。**两份原始输出都留在回执里**，未删、未改写。

`bridge_http=200`（非 501）⇒ 后端已配 `ETHOS_AUTH_SECRET`；`circle_http=200` ⇒ circle_token 确被 kernel 接受。这比「四个值相等」更能说明跨面代签在四条网络路径上都真的通。

### 4.5 这一层**没有**证的事

四台走的都是**邮箱密码**一条路，证明的是「同一账号跨机同账」。真正难的是：**微信登录、华为登录会不会落到同一个 principal** —— 那是跨 provider 的身份合并，必须各端用 token 模式各跑一次，比较 `principal_sub`。当前状态：`NOT COVERED`。

## 5. 三层各自能证什么、不能证什么

| 层 | 能证 | 不能证 | 常见误用 |
|---|---|---|---|
| 四机对拍 | 四机工作区在同一 commit、开关一致、线上 tag 未漂移 | 代码**能否跑**（仓对了可能依赖缺、库没建） | 拿 `lag=0` 当「系统可用」 |
| 本地仿真 | 单机能跑通：建库、代签、真 LLM、账本一致 | 四机**是否同一账**（各机连各自本地库，`sub` 必然不同） | 拿 PASS 当「线上也是这套」 |
| 同 sub | 同一账号跨机 → 同一 principal，跨面代签真通 | 跨 provider 合并；也不证明配额/权限一致 | 拿「都能登录」当「同一身份」 |

**顺序不能颠倒**：仓没对齐就仿真，测的是各自的分叉版本；没仿真就比 sub，可能四台都连本地库，比出来是「四个不同的自己」。本轮严格按 对拍 → 仿真 → 同 sub 推进。

## 6. 今日新增坑（接 runbook 坑 1–18）

| # | 现象 | 真因 / 处理 |
|---|---|---|
| 19 | `align-collect` 的 SG 列返回 `unreachable` | 探测无重试，瞬时抖动（Dell 1 次、szpeter 2 次）。**先重跑一次**，别当服务故障。脚本未改，改则 hash 变、四机需重采 |
| 20 | PowerShell 里粘 `export ETHOS_EMAIL=...` → `不是 cmdlet`，随后 `read` 也失败并把 shell 卡在 `InputObject[0]:` | bash 语法不能进 PowerShell。已改为脚本内建交互，三平台同一条命令 |
| 21 | `python` 报 `Python executable not found for version 'current'` | Dell 的 ServBay shim 指向空的 `packages\python\current`；真解释器在 `packages\python\3.12\python.exe`（3.12.10）。**影响该机所有 python 脚本**，仅 Dell 出现 |
| 22 | `login` 返 401，无法判断是账号不存在 / 无密码 / 密码错 | 三者返回同一 `unauthorized`（安全上正确）。判定法：拿该邮箱调 `POST /v1/auth/register`，`201`=原本不存在、`409`=已存在 |
| 23 | `gh pr merge` 返 **502**，但 main 已前移；PR 仍 `open/merged=false`，再合报 405 / `Merge already in progress` | 合并请求 502 的副作用（GitHub 侧索引未回写），**代码与文档已入 main**。核 `main` 上的文件 hash 即可，无需后续动作 |

另有一条不算坑但需记住：`GenzLTD/docs` 是**私有仓**，`raw.githubusercontent.com` 直取返回 404，各机取脚本只能靠 docs 克隆或 `gh` 认证。

## 7. 今日 PR 轨迹

| 链路 | PR | 内容 | 结果 |
|---|---|---|---|
| 仿真 | #56 / #57 / #58 | 接收方版手册、LF 规则 | MERGED |
| 仿真 | #59 → 关闭 | szpeter 单行（已被 #60 覆盖） | CLOSED |
| 仿真 | #60 / #61 / #62 | 三机回填 + 坑 12–18、`results/` 目录、szpeter 回执 | MERGED |
| 对拍 | #55 / #63 / #64 | align 入仓、Mac 复采 + szpeter 独立性、Surface 改判（四机齐） | MERGED |
| 同 sub | #65 | 端点探明 + 采集器 + `kernel_hash` 更正 | MERGED |
| 同 sub | #66 | 脚本内建交互取密码 | **内容已在 main**（`5de89a3`），PR 状态机卡 `open`（坑 23） |
| 同 sub | #67 | 补 Win 两坑 + Dell 段改绝对路径 | MERGED |
| 同 sub | #68 / #69 / #70 / #71 | Dell / szpeter / Surface 回执、Mac + 四机汇总 | MERGED |

main 轨迹：`de334c0` → `5f81aa8`(#55) → `ec9f483`(#63) → `858d16a`(#64) → `9d1a402`(#65) → `0e85209`(#67) → `870b4aa`(#68) → `70a6418`(#69) → `3ba82d0`(#70) → **`4456ac9`** (#71)。

## 8. 未结项

| # | 事项 | 状态 |
|---|---|---|
| 1 | **跨 provider 同 principal**（邮箱 vs 微信 vs 华为） | `NOT COVERED` —— 下一个独立考点，需各端 token 模式各跑一次 |
| 2 | `align-collect` SG 探测加重试（v4） | 未修。改脚本 → hash 变 → 四机需重采，属**需批准**的变更 |
| 3 | szpeter 仿真回执之外的仿真原始输出 | 已归档 `results/thomas-sim-szpeter-2026-11-06.md`；其余三机仿真回执未逐份归档 |
| 4 | 测试账号 `mp-devtools@local.test`（`tier=free`） | 无删用户 / 改密码 API，清理需走 DB；保留可复现 |
| 5 | docs 仓 Dependabot 2 条（`pymdown-extensions`） | 未处置 |
| 6 | #66 的 PR 状态机 | 内容已在 main，仅状态未回写，可忽略 |

## 9. 复现入口

| 目的 | 文件 |
|---|---|
| 四机对拍（含判据与门禁） | `four-machine-sg017-align.md`；采集器 `scripts/align-collect.sh` / `.ps1` |
| 对拍命令卡（分机可粘贴） | `four-machine-align-cmds-2026-11-06.md` |
| 本地仿真（接收方视角） | `thomas-v34-sim-runbook.md`；脚本 `scripts/thomas-sim-bootstrap.py`、`thomas-sim-verify.py` |
| 同 sub 复扫 | `four-machine-same-sub-cmds-2026-11-06.md`；采集器 `scripts/ethos-same-sub.py` |
| 各机回执 | `results/`（`thomas-sim-*` 与 `thomas-same-sub-*`，含四机汇总） |
| 抽核刀 4 验收卡 | `thomas-core-acceptance-card-2026-11-07.md`（§八 回执汇总、§九 根因订正） |
| Phase 1 自测（schema 三分路 / 键位四项） | looma `backend/scripts/verify_schema_split.py`、`verify_user_id_key.py`，命令见 §13.6 |

## 10. 可行性验证状态（诚实边界，防"已验收"误读）

**本文前九章记录的是"做了什么、验了什么"；本节回答"离『架构工程可行性已验证』还差什么"。** 三层链路通过 ≠ 架构可行，两者之间是一张明确的缺口表：

| 命题 | 状态 | 证据 / 缺口 |
|---|---|---|
| 单机全链路跑得起来（建库→代签→账本→真 LLM） | ✅ 已验证 | 四机 10/10、跨 Win/macOS、跨 Py3.12/3.13 |
| 多环境收敛到同一版本谱 | ✅ 已验证 | 四机同 tip / 同开关 / 同 SG tag / 同脚本 hash |
| 身份跨端收敛到同一 principal | ⚠️ **只验一半** | 同 provider（邮箱）跨四机四值全等；**跨 provider 完全没验** |
| 多服务编排（五服务 compose） | ❌ 未跑 | 只起过 backend 单服务 + SQLite |
| 容量 / 并发 / 故障恢复 / 迁移 | ❌ 完全没有 | 无一次压测、无一次 kill 依赖 |
| 成本可行性 | ❌ 没有 | 单次 `/ask` 46s / 45912 tokens，单位经济学未算 |
| R3 依赖 pin 纪律 | 🟡 部分 | requirements 在双 Py 版本装通；跨轨版本窗（天翼 litellm 1.98 vs SG 1.108）未钉 |
| R4 SG 安全姿态 | ❌ 未验 | 只探过 `/health`；「直连源站应超时」未实测 |

**两个关键缺口，必须点名**：

1. **R1 的缝没有被触碰**：R1 问「无邮箱微信用户（`email_hash` 空）在配额键 `sha256(sub)` 与账本键 `principal_sub` 之间如何互认」。本轮验的是邮箱账号（`email_hash` 有值、`sub == users.id`），这道缝原样留着。
2. **R2 是"改判据后关闭"，不是"按原判据关闭"**：原判据要「`sub` 与 `kernel_hash` 五点比对」，后查明 `kernel_hash` 不是 API 字段才改四值。变更正确，记账须写明。
3. **坑 17 是跨 provider 的前车之鉴**：`sub` 为随机串时 `supabase_uid` 绑定被覆盖（`sim-23e6…` → `sim-c8e9…`）。邮箱登录稳定是因为 `sub == users.id`；微信轨 `sub` 来自 openid，稳定性取决于签发端是否用稳定 openid —— 这条直接决定 R1 那道缝漏不漏。

**若要变成"经验证的答复"，按性价比**：① 微信 / 华为各跑一次 token 模式（关跨 provider + 真 R1，各 ~10 分钟）→ ② 五服务 compose 全链路（关编排）→ ③ 并发 10 × 5 分钟 + kill 一个依赖（关 NFR）→ ④ 单次 `/ask` 成本折算（关经济学）→ ⑤ R3 跨轨版本窗 + R4 直连源站实测（关部署纪律）。

## 11. v4-revised 评估与「四机四切片」仿真方案（2026-11-07 00:1x）

### 11.1 先改 PDF，再仿真——v4 有三处与实测/现网不符

| 位置 | v4 写法 | 实测事实 | 处理 |
|---|---|---|---|
| §3 稳定主键 | 「X-User-Id = sha256(supabase_uid)」 | R1 已证：这只对 Vultr/tatha 轨成立且是**配额键**；账本主键是 `principal_sub = users.id`（实测 `id == principal_sub`）。键位表五键并存未进 v4 | **补 R1 键位表**，否则四机仿真的是一个已知有错的身份主张 |
| §2 实证行 | 「同 sub 复扫仍是 NOT COVERED」 | 11-06 23:2x 邮箱路径四机 4/4 **PASS**（跨 provider 仍未覆盖） | 更新口径；跨 provider 单列不删 |
| §1/§4 域名状态 | 「szbolent.com.cn 空壳待决」 | 公共 DNS（223.5.5.5）实测**仍解析到 `1.14.202.161`**；`szbolent.com`/`.net` 无 A 记录 ✅、`szbolent.cn` 注销 ✅ | 「待决」却仍在线——先定复活或摘解析，再谈往不往这域上放身份 |

v4 已吸收且**应予肯定**的：闭环改回已通信号环（不拿信号桥冒充就业回流）、ChromaDB 只检索、`api.genz.ltd` 留 SG 不改指、Phase 0 完成线「内网可调用、公网三域不上」——最后这条本身就是**可证伪主张**，好设计。

### 11.2 对「四机各仿真一个站点」的修正

方向对，但要改一处：**四个"站点"里，聘 / 伴 / 书店没有实现代码**（Phase 2 / Phase 3 / 平行线）。四机仿真的是**同一核的四个角色切片**，不是四个产品。四机跑同一份仿真证明的是可复现性（已证毕）；v4 的新主张需要**差异化切片**才验得到。

### 11.3 修正后的矩阵：每机一切片，每切片至少一条负向断言

| 机器 | 切片 | 正向验证 | 负向断言（**应当失败**的操作） |
|---|---|---|---|
| Dell | 途 `szbolent.com` | 同 core + 订阅 + `/ask` + consent scope | 未授权 `/ask` → 403 `consent_required` |
| szpeter-Win | 聘 `.com.cn` | 简历解析 stub + AI 初面 + HMAC 信号回传（脱敏事件） | 回传不得写入伴域数据、不得含明文画像 |
| Surface | 伴 `.net` | 六域事件按 schema 入库（同一 Supabase） | 聘侧查询健康/社交/生活 → **必须 0 行**（隔离） |
| Mac | 书店 `genz.ltd` | 多租户子域 + 橱窗引用式 | 橱窗库查不到租户正文（不共享 DB）；`api.genz.ltd` 仍 `eb7b258` 不改指 |

- **身份面贯穿**：四切片用同一账号登录 → `principal_sub` 跨切片全等（把已验的"跨机"扩成"跨角色"）。至少一个切片用微信 dev openid 登录，把 R1 那道缝带进仿真。
- **Phase 0 完成线的负向断言**：`szbolent.com`/`.net` 无 A 记录 ✅（已实测）；`106.52.73.17` 无服务 —— **Dell 沙箱内不可测**（透明代理污染：对照端口 8443 也假 OPEN），须各机非代理路径或走 Actions 测，正好落实 R4「诊断走 Actions」。

### 11.4 这套仿真回答什么、不回答什么

| 能回答（机制主张，可行可信） | 不能回答（产品与商业命题） |
|---|---|
| 身份统一、角色隔离、引用式集成、信号环、部署纪律 | 聘 / 伴的产品形态、订阅转化、300 万融资叙事、商标风险 |

「可信」二字来自**负向断言全绿**：隔离类主张（伴不进企业画像、橱窗不持有正文）只有用"应当失败"的测试证过，才算数；正向跑通只说明功能在，不说明边界在。

---

**记录口径**：本文所有结论均来自机器侧原始输出（`verdict:` 行、表格行、注释块），未使用「某机口头反馈」。失败与返工一并保留：Mac 仿真的 `PARTIAL:B-only`、Mac 同 sub 的 `PARTIAL:bridge-0`、szpeter 仿真的首跑 402、Surface 对拍的 11-05 回退 —— 四处都在各自回执里留了原文。

---

## 12. 抽核三刀与 Phase 0 打钩（2026-11-07 07:15–09:08）

前三层（对拍 / 仿真 / 同 sub）验的是"**现状能跑、身份统一**"；本节验的是"**核能否从 28.6k 行单体里切出来独立跑**"。刀 0/1 见 `thomas-core-extract-rfc-2026-11-07.md`（PR #74，main `748984c`）。

### 12.1 三刀与留档分支

| 刀 | 内容 | 分支 / tip | 判据结果 |
|---|---|---|---|
| 0 | 契约锚三脚本 hash 钉死 | bootstrap `dd608354…` / verify `27ce911c…` / smoke `5b47a5c3…` @looma `0dbf55e` | 锚可复用 |
| 1 | 逐文件进/不进清单 | 21 文件 / 2,987 行（原估 1,600 漏 auth_routes 577 + compliance 包 443 + quota 249） | 清单 + 依赖方向图入 RFC |
| 2 | 物理分包 dry-run | `core-extract-dryrun` @`719f95d`（已推，**不合**） | verify **10/10** + smoke **8/8 exit 0**；移动 21 模块 / 改写 import 34 文件 / 逻辑改动 0 |
| 3 | 两份 DDL 同库拆分 + R1 门禁 | `feat/core-schema` @`7222bd1`（已推，**不合**） | `core_schema.sql` 7 表 / `product_schema.sql` 50 表 + 3 只读视图；门禁 5 项全绿（见 12.3） |
| 4 | 核独立进程 `:5300` | `feat/core-app` @`78b0b87`（已推，**不合**） | 四机 4/4 PASS（见 12.2） |

`main` 金标准 `0dbf55e` 全程未动：三刀均在分支上，回滚 = 弃分支。

### 12.2 刀 4 四机回执（Phase 0 判据 = 4/4）

判据：`health.service=thomas-core` + `health.deploy_track=looma` + commit ∈ {`7222bd1`,`78b0b87`} + `core_blueprints=[auth,ask,compliance]`；`login` 200；`consent` 200；`ask` `intent=rag && tokens_used>0`。

| 机 | 拓扑 | commit | login | ask.rag | 时间 |
|---|---|---|---|---|---|
| Dell | 本机 `:5300` | `7222bd1` | 200（预建号） | **tokens=3530** | 11-07 08:2x |
| Mac | 本机 `:5300` | `78b0b87` | 200，`created=True` | **tokens=7061** | 08:59 +0800 |
| szpeter-Win | 本机 `:5300` | `78b0b87` | 200，`created=True` | **tokens=11021** | 09:04 Asia/Shanghai |
| Surface | 跨机 → Dell `192.168.3.44:5300` | `7222bd1` | 200（uid `c0bbea72…`） | **tokens=2832** | 09:07 Asia/Shanghai |

同时验证：`:5200` 宿主与 `:5300` 核**并存**（Dell 侧 `service=looma-backend` 与 `service=thomas-core` 同机双进程、同 Config 同 DB）。明细表与逐机实据见 `thomas-core-acceptance-card-2026-11-07.md` §八/§九（PR #76，main `8e536d3`）。

### 12.3 刀 3 门禁五项（`scripts/validate_schema_gate.py`）

① core schema 空库独立建库成功；② core + product 同库依次建库（57 表 + 3 视图）；③ **FK 方向**：product 侧外键只许指向 `users.id`，违规 0 条；④ `PRAGMA foreign_key_check` 零违规；⑤ 与运行期实库 `sqlite_master` 同扫描，无漂移。

### 12.4 本节新增的坑（接 §6 编号 24–27）

| # | 坑 | 处置 |
|---|---|---|
| 24 | **冻结锚脚本自身引用旧路径**（verify L116 `src.api.auth.jwt_handler`、smoke L44 `src.identity.ledger_subject`），直接搬家会改锚 sha | 追加 4 个薄 re-export shim 保旧路径；锚脚本零改动，smoke sha 复核不变。shim 删除时点 = 锚 v2 发布 |
| 25 | `health.git_commit` 来自 `git rev-parse`，分支上跑锚会显示分支 tip 而非金标准 | verify 传 `--pin <分支 tip>`，如实入账，不伪造成 `0dbf55e` |
| 26 | 环境预置 `FLASK_PORT=5200`，起 `run_core.py` 会顶掉宿主端口 | 显式 `FLASK_PORT=5300` 启动 |
| 27 | **PS 5.1 把非 ASCII Body 压成 `?`**（Content-Type 无 charset）→ `intent=unknown` + PlanetX 人格兜底，形似服务端故障 | 固定 `[Text.Encoding]::UTF8.GetBytes()` 字节 Body + `charset=utf-8`；三说（热修/连不上/文本敏感）均被实测排除，详见验收卡 §九 |

另：本机核的 `data/looma.db` 是新建空库 → 本机 `register` **授权建号**（回执写 `created=True`，不算失败）；仅**跨机**打 Dell 时 401 才是 STOP。

### 12.5 能证 / 不能证（防误读）

| 已证（有原始回执） | 未证（不得表述为已验证） |
|---|---|
| 核可作独立进程运行（`:5300` 只装 3 核蓝图），同 Config 同 DB 下 auth/ask/compliance 可用 | 薄客户端拆分后的**跨进程调用**（core 被 product 通过 HTTP 调用）尚未实现 |
| 21 文件/2,987 行是真核，R1 键位分包后 `ledger.id == principal_sub` 仍成立 | `core_schema`/`product_schema` **尚未接入运行期 init**（现仍由 `manager.py` 全量建表），两 schema 只是可独立建库的 DDL 产物 |
| 物理分包不改行为（锚 10/10 + 8/8） | product→core 只读视图的**运行期强制**（无 DB 账号隔离，仅命名与门禁约束） |
| FK 方向合规（product → users.id） | NFR（并发/延迟/容量）、成本、跨 provider 同 principal |

> 本表记录的是 **Phase 0 时点**。其中「product→core 跨进程调用」「两份 schema 接入运行期 init」两项已由 §13 关闭；「只读视图运行期强制」「NFR / 成本 / 跨 provider」仍未证。

### 12.6 Phase 1 入口清单（薄客户端）——待裁决事项

1. **接 schema**：把 `core_schema.sql` / `product_schema.sql` 接进启动流程（core 进程只建 core schema，宿主只建 product schema），并加「启动期 schema 版本校验」防漂移；
2. **改调用方式**：product 侧对 `ask`/`compliance`/`auth` 的调用从进程内 import 改为 `:5300` HTTP（保留 in-process 开关以便回退）；
3. **R1 键位表落地**：`X-User-Id` 等键位在 core 侧强制校验（跨 provider 场景才真正被测）；
4. **NFR 基线**：core 单进程 p50/p95 延迟、并发上限、`ask` 端到端 token 成本，形成可复测基线；
5. **独立发版触发条件**：core 需要独立 CI / 独立容器镜像时，才 `git filter-repo` split 出 `thomas-core` 私有仓（RFC §8 已写，本轮不建仓）。

> 第 1/2/3 项已于 §13 收口；第 4 项已于 §14 收口（基线成型）；第 5 项（独立发版）**已正式发布**（§15 为 dry-run 时点留档、§16 为发布实据）；但未闭环项见 §16.4。

---

## 13. Phase 1 收口：schema 进启动 + product→core HTTP + 键位强制（2026-11-07 09:1x–09:4x）

§12 证的是"核能独立进程跑"；本节证的是"**核被宿主真正调用、schema 分权进了启动流程、键位在两种模式下同一判定**"。对应 §12.6 入口清单第 1/2/3 项。交付在分支 `feat/phase1-wire` @`117bfde`，CI 修复后 tip 为 **`ad6c52c`**；PR [#50](https://github.com/GenzLTD/looma-zervi/pull/50) **按堆叠合入**（不拆刀），merge commit **`d8d5365`**，四刀提交 `719f95d / 7222bd1 / 78b0b87 / 117bfde / ad6c52c` 均为 main 祖先，且合后 `main` 树 == `ad6c52c` 树 —— 本节实据在 main 上原样成立。

### 13.1 交付物

| 文件 | 作用 |
|---|---|
| `backend/src/db/schema_loader.py` | scope 感知建库：`core`→`core_schema.sql`（7 表）、`product`→`product_schema.sql`（50 表 + 3 只读视图）；`schema_meta(scope,version,applied_at)` 记 `sha256(文件)[:12]`，漂移默认告警、`THOMAS_SCHEMA_STRICT=1` 抛 `SchemaDriftError` |
| `backend/src/thomas_core/client.py` | product→core HTTP 客户端：`mode()` / `http_mode()` / `base_url()` / `forward()`；`/v1/ask` 240s、其余 60s |
| `backend/src/api/routes/core_proxy_routes.py` | 反代蓝图：`/v1/auth/*`、`/v1/ask`、`/v1/compliance/*` 原样转发（方法/query/`Content-Type`/`Authorization`/`X-User-Id`/状态码/响应体），核不可达 → 502 `core_unreachable` |
| `backend/src/thomas_core/keys.py` | R1 键位共用守卫：核进程与 in-process 宿主**同一份实现** |
| `backend/src/app.py` | `THOMAS_CORE_MODE=http` 时不注册三核蓝图改挂反代；`split` 时先验 core 再建 product scope；in-process 模式注册键位守卫 |
| `backend/scripts/verify_schema_split.py` / `verify_user_id_key.py` | 两组可复现自测（本节实据即由它们产出） |

### 13.2 实据（2026-11-07 09:34–09:42 现场复跑，同一台 Dell、同一 `data/looma.db`）

| # | 断言 | 入口 | 实据 |
|---|---|---|---|
| 1 | core 单独起库只建 core | `verify_schema_split.py` A | `health=200 service=thomas-core tables=8 views=0`（7 表 + `schema_meta`） |
| 2 | 宿主后起补 product | 同上 B | `health=200 service=looma-backend tables=58 views=3` |
| 3 | 空库冷启动（宿主先起、库是空的）→ 允许，自建两 scope | 同上 C / C2 | `health=200 service=looma-backend tables=58 views=3`（与 legacy 逐表相同） |
| 3b | 库**非空**但缺 core → fail-fast | 同上 C2（先塞一张 `stray_product_table`） | `health=500`，异常文案含"库非空但缺 core 的 users 等 7 表…或临时设 `THOMAS_SCHEMA_SPLIT=0`" |
| 4 | 版本入账 | 同上 D | `core=95428b16229d` / `product=562f087e931e`（按 **LF 归一后**的 DDL 字节算，见坑 32） |
| 5 | 漂移两档 | 手工把库里版本置为 `deadbeef0000` | 非严格：`drift=True` + WARNING，照常 `applied=True`；`strict=True`：抛 `SchemaDriftError` |
| 6 | 宿主 http 模式确实转发 | 停核后打宿主 `/v1/ask` | 核在线：403 `consent_required`（体与状态码来自核）；核离线：**502** `{"error":"core_unreachable","core_url":"http://127.0.0.1:5300",…}`，不是 500 |
| 7 | 锚 B 打宿主（**跨进程全链路**） | `thomas-sim-verify.py --base-url :5200 --pin 117bfde` | **10/10 PASS**，`ask.rag PASS intent=rag tokens=3133 answer_len=232 3.2s` |
| 8 | 锚 B 直打核 | 同上 `--base-url :5300` | **10/10 PASS**，`tokens=1862 answer_len=270 1.9s` |
| 9 | 锚 B 回退 in-process | `THOMAS_CORE_MODE=inprocess THOMAS_SCHEMA_SPLIT=0` | **10/10 PASS**，`tokens=2871 answer_len=240 2.9s` |
| 10 | 烟测 C 回退不变 | `smoke_servbay_money_identity.py` | **PASS 8/8，exit 0** |
| 11 | 键位四项·http 模式（校验在核） | `verify_user_id_key.py http://127.0.0.1:5200` | 4/4 PASS：match→200 / mismatch→**403 `user_id_mismatch`** / 无 token→401 / 不带键位→200 |
| 12 | 键位四项·legacy 模式（校验在宿主） | 同脚本、宿主 in-process | 4/4 PASS，逐项状态码与 `error` 值同第 11 行 |
| 13 | 双进程并存 | 两端口 `/health` | `:5200 service=looma-backend`、`:5300 service=thomas-core`，`git_commit` 均 `117bfde` |

两处口径说明（避免误读）：

- 锚 B 每轮**现场造 token**（`sub = sim-<随机>`），服务端按 `email_hash` 绑同一 user 并回写 `supabase_uid`，所以三次的 `supabase_uid` 分别是 `sim-e99b…` / `sim-49ad…` / `sim-fc2b…`；`ledger.id == principal_sub` 与 `email_hash=13b8b183…` 三轮不变 —— **不是漂移**。
- `tokens` 每轮不同（3133 / 1862 / 2871）是 LLM 非确定性 + 答案长度差异，只作"真调用"证据，不作成本基线；耗时 3.2s / 1.9s / 2.9s 同为单样本，见 13.5。

### 13.3 开关表（默认值即回滚路径）

| 变量 | 默认 | 取值 | 行为 | 回滚 |
|---|---|---|---|---|
| `THOMAS_CORE_MODE` | `inprocess` | `inprocess` \| `http` | `http`：宿主不注册 auth/ask/compliance 三核蓝图，改由 `core_proxy` 转发；键位校验随蓝图落到核 | 设回 `inprocess`（或删变量）= 单进程，行为与刀 4 前一致 |
| `THOMAS_CORE_URL` | `http://127.0.0.1:5300` | URL | 核地址；`/v1/ask` 超时 240s、其余 60s；不可达 → 502 `core_unreachable` | 指回本机核端口 |
| `THOMAS_SCHEMA_SPLIT` | `1` | `1` \| `0` | `1`：核只建 core scope、宿主只建 product scope，产出与 legacy 逐表相同（58 表 + 3 视图）。**空库冷启动**由宿主按 core→product 补建；**库非空但缺 core** 才 fail-fast（防指错库）。`0`：`DatabaseManager.init_schema()` 全量建表 | 设 `0` = legacy 建表 |
| `THOMAS_SCHEMA_STRICT` | `0` | `0` \| `1` | `1`：`schema_meta` 记录版本 ≠ 文件版本时抛 `SchemaDriftError` | 设 `0` = 只 WARNING |
| `FLASK_PORT` | `.env` 写死 `5200` | 5200 \| 5300 | 宿主 5200、核 5300；**起核必须显式传**（承 §12 坑 26） | — |

### 13.4 本节五坑（接 §6 编号 28–32）

> 28–29 是收口时自测抓到的；30–31 是 PR #78 合入后 **CI 首轮**抓到的（首轮 189 failed / 68 errors）；32 是 #50 合入后、在 Windows 检出环境上重跑实据时抓到的。一并记在本节，不另开节。

| # | 坑 | 处置 |
|---|---|---|
| 28 | **键位守卫首版只装在核进程** → 双模安全边界不一致：同一错配请求，`:5300` 判 403、in-process 宿主 `:5200` 判 200（自测当场暴露，不是推演） | 抽出 `thomas_core/keys.py`，`create_core_app()` 与 `create_app()` 共用 `register_user_id_key_guard()`；收口判据 = 对两模式各跑一遍 `verify_user_id_key.py` |
| 29 | **shell 的 `HTTP_PROXY` 会被 `urllib` 继承**：宿主→`127.0.0.1:5300` 的回环调用也可能走代理，核离线时拿到的响应体是代理的纯文本 502，而非设计的 `core_unreachable` JSON —— 两者状态码都是 502，极易误判"降级已生效" | 复测统一 `NO_PROXY=127.0.0.1,localhost`；两版响应体都留在 13.2 第 6 行，按 `Content-Type` 区分（`text/plain` = 代理，`application/json` = 本服务） |
| 30 | **`THOMAS_SCHEMA_SPLIT` 默认 1 后，空库上直接 fail-fast**：CI 首轮 Backend Tests **189 failed / 68 errors**（`tests/conftest.py` 每个 app 都用新的空 temp db → `core_ready()` 假 → init_db 抛错 → `app._db` 从不建立，`KeyError: 'access_token'`、`'Flask' object has no attribute '_db'` 全是下游症状）。本质是把"空库冷启动"和"指错库"当成了同一件事 | 新增 `schema_loader.is_empty()`：空库（无业务表，`schema_meta` / `sqlite_*` 不算）由宿主按 core→product 顺序补建，产出与 legacy 逐表相同；**只有"非空但缺 core"才 fail-fast**。修复 `ad6c52c`：本地 **391 passed**、CI 全绿 |
| 31 | 搬迁后的**静态守卫测试写死旧路径**：`test_harmony_timeline_instrumentation.py` 直接读 `src/api/routes/auth_routes.py` → 刀 2 移动后 `FileNotFoundError`（首轮被上面 189 个失败掩盖，转绿后才显形） | 改用 `importlib.util.find_spec("src.thomas_core.routes.auth_routes").origin` 按模块定位，以后再搬不炸 |
| 32 | **`schema_meta.version` 对文件行尾敏感**：`file_version()` 直接 `sha256(read_bytes())`。仓库 blob 是 LF（`95428b16229d`），Windows `core.autocrlf=true` 检出后工作树变 CRLF（6201B / 123 个 CR，blob 6078B）→ 同一份 DDL 算出 **`6bfe251cf886`** → Linux/CI 建的库拿到 Windows 跑**一律误报 drift**，`THOMAS_SCHEMA_STRICT=1` 时直接 `SchemaDriftError` 起不来。与 docs 侧"冻结锚脚本 CRLF 导致 sha 不符"同一类根因 | `file_version()` 先 `bytes.replace(b"\r\n", b"\n")` 再 hash（`db0901b`）：归一后两端同值、且与既有库记录一致，**不需要重基线**；自测补 E 例（LF 副本与 CRLF 副本必须同版本号）。**已在 Windows 上跑过的库**会留一行 CRLF 版本记录 → 非严格模式启动一次即自愈（写回 LF 值，本机实测 `drift=True` 只出现一次，之后两 scope 均 `drift=False`）；严格模式需先 `UPDATE schema_meta SET version='95428b16229d' WHERE scope='core'` |

另：两份 DDL 是从实库 `sqlite_master.sql` 抽的，**导出会丢 `IF NOT EXISTS`**，在已建库上执行必报 `table ... already exists`。`schema_loader.sql_text()` 执行前用正则补回；`schema_meta.version` 按 **LF 归一后的原文件字节**算 sha（行尾归一见坑 32；运行时的 `IF NOT EXISTS` 补丁不参与版本号，否则"改一行补丁就报漂移"）。

### 13.5 能证 / 不能证（防误读）

| 已证（有原始输出） | 未证（不得表述为已验证） |
|---|---|
| 宿主 http 模式**不再自持**核蓝图，`auth/ask/compliance` 全链路走 `:5300`（锚 B 10/10 打通，非 mock） | 核与宿主**分离部署**（异机 / 异库 / 异 Config）：本轮同机同库同 Config |
| schema 两 scope 分权建表、空库冷启动与「非空缺 core」fail-fast、版本入账、漂移两档 | 存量库**在线迁移**到"core/product 分权"的路径：本轮只验空库新建 + 已建库幂等 |
| 键位错配/缺 token 在 http 与 in-process 两模式**判定一致** | `X-User-Id` 在**跨机**服务间传递；跨 provider（邮箱 / 微信 / 华为）同 principal |
| 回退路径未破：`inprocess` + `split=0` 下锚 10/10、烟测 8/8 | NFR 的**生产级**结论（PG / 多副本 / 真实网络 RTT）——本机基线见 §14，不得外推为容量承诺 |

### 13.6 复测命令（Dell，`backend/` 下，bash）

```bash
# 0) 前置：main 已含 #50（merge `d8d5365`）与 LF 版本修复（`db0901b`）；分支留档 `feat/phase1-wire@ad6c52c`
cd <looma>/backend

# 1) 核（split 模式，端口必须显式给）
FLASK_PORT=5300 THOMAS_SCHEMA_SPLIT=1 ./.venv/Scripts/python.exe run_core.py

# 2) 宿主（http 模式：三核走代理；NO_PROXY 见坑 29）
NO_PROXY=127.0.0.1,localhost FLASK_PORT=5200 \
  THOMAS_CORE_MODE=http THOMAS_SCHEMA_SPLIT=1 ./.venv/Scripts/python.exe run.py

# 3) 跨进程锚 B（10/10 才算通）
NO_PROXY=127.0.0.1,localhost <venv>/python <docs>/scripts/thomas-sim-verify.py \
  --backend <looma>/backend --base-url http://127.0.0.1:5200 \
  --pin d8d5365 --db <looma>/backend/data/looma.db   # 换 main tip 时同步改 pin

# 4) 键位四项：宿主（http 模式）与核各跑一遍，结果须逐项相同
./.venv/Scripts/python.exe scripts/verify_user_id_key.py http://127.0.0.1:5200
./.venv/Scripts/python.exe scripts/verify_user_id_key.py http://127.0.0.1:5300

# 5) 回退路径（宿主改回单进程 + legacy 建表）
NO_PROXY=127.0.0.1,localhost FLASK_PORT=5200 \
  THOMAS_CORE_MODE=inprocess THOMAS_SCHEMA_SPLIT=0 ./.venv/Scripts/python.exe run.py
#    再跑步骤 3 的锚 B（应 10/10）与：
./.venv/Scripts/python.exe scripts/smoke_servbay_money_identity.py   # 期望 PASS 8/8 exit 0

# 6) schema 三分路（离线，不占端口）
./.venv/Scripts/python.exe scripts/verify_schema_split.py
#    期望：A tables=8 / B tables=58 views=3 / C(空库冷启动) tables=58 views=3 health=200
#          C2(非空缺 core) health=500 fail-fast / D 两行 schema_meta / E lf==crlf SAME

# 7) 后端全量测试（CI 同款；本机 .env 里有真 Supabase key 时先清空，否则 7 个支付用例会走真网络）
SUPABASE_URL= SUPABASE_SERVICE_KEY= SUPABASE_ANON_KEY= SUPABASE_JWT_SECRET= \
  ./.venv/Scripts/python.exe -m pytest tests -q          # 期望 391 passed
```

### 13.7 收口状态

- §12.6 第 1/2/3 项（schema 进启动、product→core HTTP、键位强制）**收口**；第 4（NFR 基线）已由 **§14** 收口（脚本 `cf21622`）；第 5（独立发版时才 split 新仓）**已正式发布**（§15 dry-run + §16 发布实据）。
- looma PR [#50](https://github.com/GenzLTD/looma-zervi/pull/50) **已按堆叠合并**（`main` → `d8d5365`），留档分支 `feat/phase1-wire@ad6c52c` 等保留；合后在 main 上复跑：双进程 health `d8d5365`、schema 自测 A/B/C/C2/D/E、锚 B 经宿主 **10/10**（`tokens=3558 3.7s`）、键位 4/4 ×2 模式，全部通过。
- 追加修复 `db0901b`（坑 32 LF 归一）单独走小 PR **#51 已合入 main**；合入后本节实据与版本号口径才完全对齐 Windows/CI 两端。
- 主线 `main`(looma) `0dbf55e`、`main`(docs) 本轮不动；回滚 = 弃分支 / 删变量（13.3）。

---

## 14. NFR 基线（§12.6 第 4 项：延迟 / 并发上限 / ask token 成本）

> 本节填 §13.5 未证清单最后一项。判据是**可复测**：同一条命令重跑，量级应落在同一档。
> 采集脚本随代码走：`backend/scripts/nfr_baseline.py`（测量）、`backend/scripts/probe_sqlite_readonly.py`（写路径异常诊断），
> 钉在 looma **`cf21622`**（`feat/nfr-baseline`，PR #52；两支提交 `f3c929d` 采集 + `cf21622` 诊断），**未改任何业务代码、未改开关默认值**。

### 14.1 口径（先说清这份数字能代表什么）

| 维度 | 本轮取值 | 影响 |
|---|---|---|
| 拓扑 | 同机（Dell Win11）三进程：`core-fast :5301`（`debug=False`）/ `core-debug :5300`（`run_core.py`，`debug=True`）/ `host :5200`（`THOMAS_CORE_MODE=http`） | 不含跨机、不含真实网络 RTT |
| 库 | 同一个 `backend/data/looma.db`（SQLite 单文件 + WAL） | 写端点被库级锁串行化，换 PG 必须重测 |
| 服务端 | Werkzeug dev server（`threaded=True`） | **不是** gunicorn/waitress；数字是"开发态上限观测值"，不是生产容量 |
| 客户端 | Python `http.client` **长连接** + 线程池，同机回环 | 不含每次 TCP 建连成本；高并发档 QPS 里混有客户端 GIL 开销 → 给的是**下界** |
| 采样 | 顺序延迟 health 200 / profile 80 / consent 60；并发每档 300 次；ask 10 轮 | 单轮采样，未做多日复采 |

### 14.2 顺序延迟（单请求，ms）

| 目标 | 端点 | n | p50 | p95 | p99 | 错误 |
|---|---|---|---|---|---|---|
| core-fast `:5301`（debug=False） | `/health` | 200 | **5.0** | 25.0 | 27.9 | 0 |
| | `/v1/auth/profile` | 80 | **14.8** | 44.4 | 47.7 | 0 |
| | `/v1/compliance/consent/grant` | 60 | **31.4** | 60.9 | 63.0 | 0 |
| core-debug `:5300`（debug=True） | `/health` | 200 | **12.7** | 25.9 | 29.2 | 0 |
| | `/v1/auth/profile` | 80 | **24.4** | 44.6 | 47.0 | 0 |
| | `/v1/compliance/consent/grant` | 60 | **37.2** | 59.4 | 70.7 | 0 |
| host `:5200`（product→core 代理） | `/health` | 200 | **6.8** | 26.7 | 29.0 | 0 |
| | `/v1/auth/profile` | 80 | **35.6** | 54.7 | 57.7 | 0 |
| | `/v1/compliance/consent/grant` | 60 | **51.7** | 77.1 | 82.2 | 0 |

三条可直接用的读数：

1. **`debug=True` 的固定税 ≈ +8 ms**：唯一差别就是 dev server 的 debug 中间件 / 逐请求日志（`health` p50 5.0 → 12.7）。生产入口必须 `debug=False`，否则这条税会进每一个请求。
2. **一次 HTTP 跨进程转发 ≈ +20 ms**（profile 14.8 → 35.6、consent 31.4 → 51.7）。里面含两段开销：客户端→宿主、宿主→核的回环请求，以及**核侧重做一次 token 验签**。这是 Phase 1 选 HTTP 而非 RPC/共享内存的明确代价，量级可接受但不是零。
3. **写比读贵一倍**（consent 31.4 vs profile 14.8，core-fast 档）：写要拿库级写锁 + 落 audit_logs（同一请求里两次写）。

### 14.3 并发档位（每档 300 次，QPS / p50 ms / 错误数）

**只读端点（`/health`）——到 32 并发仍未饱和：**

| 目标 | c=1 | c=2 | c=4 | c=8 | c=16 | c=32 |
|---|---|---|---|---|---|---|
| core-fast | 84 / 14.0 | 185 / 6.9 | 514 / 4.5 | 702 / 10.4 | 735 / 21.4 | 737 / 42.5 |
| core-debug | 83 / 14.0 | 215 / 5.5 | 504 / 4.9 | 610 / 10.7 | 689 / 22.3 | 726 / 43.9 |
| host | 107 / 4.9 | 206 / 5.6 | 484 / 4.7 | 778 / 8.2 | **846 / 18.4** | 836 / 37.6 |

- 拐点在 **c=8–16**：QPS 从 500 量级抬到 700–850 后走平，p50 从 4.5 ms 一路涨到 40 ms 量级 —— 是**排队**而不是能力耗尽。
- 三个目标的上限几乎一样（700–850），说明**瓶颈不在核/代理层，而在同一个 Werkzeug 进程模型 + 单客户端进程**。

**写端点（`consent/grant`）——线性变慢，且首轮有 1–4% 的 5xx：**

| 目标 | c=1 | c=2 | c=4 | c=8 | c=16 | c=32 |
|---|---|---|---|---|---|---|
| core-fast | 25.7 / 36.0 / 0 | 43.1 / 41.6 / **10** | 64.1 / 59.4 / **4** | 81.8 / 91.2 / 0 | 100.2 / 155.1 / 0 | 103.0 / 298.9 / 0 |
| core-debug | 30.2 / 26.7 / 0 | 47.0 / 40.4 / **4** | 68.2 / 55.8 / **3** | 91.3 / 86.8 / 0 | 99.6 / 153.7 / 0 | 105.9 / 291.0 / 0 |
| host | 21.4 / 47.0 / 0 | 41.9 / 42.3 / **11** | 55.4 / 66.5 / **3** | 79.5 / 95.6 / 0 | 95.7 / 160.5 / 0 | 97.4 / 314.8 / 0 |

- 吞吐天花板 **≈ 100 QPS**，只有只读端点的 1/8 —— SQLite 单写者串行化的直接结果；p50 从 36 ms 涨到 290–315 ms 是排队时间，不是处理变慢。
- 错误**只出现在 c=2 / c=4**（0.3%–3.7%），c≥8 全 0。这个反直觉的分布引出了 14.5 的坑 33。

### 14.4 ask 端到端 token 成本（经 host `:5200` → 核 `:5300` → DeepSeek，10 轮）

| 指标 | 值 |
|---|---|
| 成功率 | **10/10**（全 200，`intent` 全 `rag`） |
| tokens 均值 / 中位 | **2546 / 2390** |
| tokens 区间 | 2007 – 3403（合计 25,455） |
| 端到端耗时 | p50 **2491 ms**，p95 3396 ms，区间 2081–3531 ms |

- **每次真实 RAG 问答 ≈ 2.5k tokens**、≈ 2.5–3.5 s。同一 query 加 nonce 后 tokens 仍波动 ±35%（2007–3403），说明成本主要由**检索命中片段数 + 生成长度**决定，不能用一个常数估。
- 单价比未配，**本节不给钱，只给 token 量**（配上单价即可换算）。
- **配额护栏实测生效**：全量那轮 ask 打到第 2 轮起连续 429 —— 因为测试账号 `free` 档 `daily_limit=30`，当日已用满。这条既说明配额不是摆设，也说明**复测前必须先清零配额**（见 14.7 第 3 步），否则 NFR 的 ask 部分会被配额挡掉。

### 14.5 坑 33：并发首轮写同一库，`attempt to write a readonly database`

**现象**：写端点（`consent/grant` → `audit_logs` INSERT）在低并发档出现 0.3%–3.7% 的 500，服务端堆栈固定在：

```
src/thomas_core/compliance/audit.py:26  in log
    c.execute('INSERT INTO audit_logs (...) VALUES (...)')
sqlite3.OperationalError: attempt to write a readonly database
```

**排除过程（纯 sqlite3 复刻 `_connect()` 的 PRAGMA，不碰业务代码）**：

| 变体 | 失败/总 |
|---|---|
| 现状：每连接 `PRAGMA journal_mode=WAL` | 7–8 / 320 |
| busy_timeout 提到最前 | 7 / 320 |
| 进程内只设一次 WAL（懒设） | 7 / 320 |
| 初始化时单连接设一次 WAL | 7 / 320 |
| 加 `synchronous=NORMAL` | 7 / 320 |
| **完全不开 WAL**（rollback journal） | 7 / 320 |
| 换目录（`%TEMP%` → 项目目录） | 8 / 320 |

七种配置失败数一致 ⇒ **与 PRAGMA 写法无关，与开不开 WAL 也无关**。继续收窄：

| 变体 | 失败/总 |
|---|---|
| 同一库文件 + 每操作新建连接（服务端真实形态） | **7 / 320** |
| 8 线程写 **8 个不同库文件** | **0 / 320** |
| 单线程写同一库文件 | **0 / 320** |
| 2 线程写同一库（失败数随并发缩放） | **1 / 80** |
| 同一库 + 失败重试最多 3 次 | **0 / 320**（重试触发 7 次） |

**结论（只写证据支持的部分）**：在**同一库文件上多连接并发首次写**时，SQLite 在 Windows 上会出现瞬时打不开 WAL 侧文件并映射成 `SQLITE_READONLY`；首批之后自愈，**有限重试即可消化**（320 请求 0 失败）。业务 SQL、连接参数、WAL 开关都不是原因。本轮**只在 Windows 复现，Linux 未做同样压测** —— 不得表述为"只有 Windows 有"或"Linux 也有"。

**两条待裁决（不是本节能自己定的）**：
1. 是否在 `DatabaseManager` 写路径加**有限重试**（约 15 行，`SQLITE_READONLY`/`SQLITE_BUSY` 各重试 1–2 次，退避 20–50 ms）。倾向加：当前 2%–4% 的合规动作对用户是可见 500。
2. 审计写失败**要不要 fail-closed**（现状：抛异常 → 整个合规动作 500）。倾向保持 fail-closed + 重试，不静默吞 —— 但这条是合规口径，不是性能口径，需产品确认。

### 14.6 能证 / 不能证

| 已证（有原始输出，可复跑） | 未证（不得表述为已验证） |
|---|---|
| 三目标 × 三端点的 p50/p95/p99 量级，`debug=True` 与"跨进程转发"各自的开销 | 生产容量：dev server + 单客户端进程，**未测** gunicorn/waitress、多副本、连接池 |
| 只读端点 c=32 前未饱和（700–850 QPS）；写端点天花板 ≈ 100 QPS（SQLite 单写者） | 换 PG 后的并发上限（必须重测，SQLite 的串行化结论不可外推） |
| ask 单次 ≈ 2.5k tokens / ≈ 2.5–3.5 s（10 轮，全 `intent=rag`） | 成本随语料增长的曲线、缓存命中率、并发下的 ask 吞吐 |
| 写路径首轮 READONLY 的成因边界（同库并发/非 PRAGMA/重试可解） | Linux 上的同构压测；跨机网络 RTT 下的分位 |

### 14.7 复测命令（Dell，`backend/` 下，bash）

```bash
# 0) 前置：main 含 #50/#51；三进程按 14.1 拓扑起（debug=False 参照进程必须单起，不能复用 run_core.py）
FLASK_PORT=5300 THOMAS_SCHEMA_SPLIT=1 ./.venv/Scripts/python.exe run_core.py &   # 核（debug=True 参照）
THOMAS_SCHEMA_SPLIT=1 ./.venv/Scripts/python.exe -c "
from src.thomas_core.app import create_core_app
create_core_app('production').run(host='127.0.0.1', port=5301, debug=False, threaded=True)" &
NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost \
  FLASK_PORT=5200 THOMAS_CORE_MODE=http THOMAS_SCHEMA_SPLIT=1 ./.venv/Scripts/python.exe run.py &  # 宿主（代理模式）

# 1) 清配额（free 档 daily_limit=30，不清则 ask 阶段全 429）
./.venv/Scripts/python.exe -c "
import sqlite3; c=sqlite3.connect('data/looma.db')
c.execute(\"UPDATE quota_records SET used=0 WHERE resource='ask' AND date=date('now','localtime')\"); c.commit()"

# 2) 全量采集（延迟 + 并发档位 + ask 成本）
./.venv/Scripts/python.exe scripts/nfr_baseline.py \
  --url core-fast=http://127.0.0.1:5301 --url core-debug=http://127.0.0.1:5300 --url host=http://127.0.0.1:5200 \
  --health-rounds 200 --auth-rounds 80 --consent-rounds 60 --ask-rounds 10 --ask-target host \
  --levels 1,2,4,8,16,32 --per-level 300 --sweep-path health,consent --out .tmp-nfr/nfr.json
#    期望量级：health p50 5–13 ms / profile 15–36 ms / consent 31–52 ms；
#             只读 c=32 700–850 QPS；写 ≈100 QPS；ask ≈2.5k tokens，10/10 200

# 3) 写路径异常诊断（四组对照，约 10 s）
./.venv/Scripts/python.exe scripts/probe_sqlite_readonly.py
#    期望：A>0（个位数/320）、B=0、C=0、D=0
```

### 14.8 收口状态

- §12.6 第 4 项（NFR 基线）**已收口**：延迟 / 并发 / token 成本三项都有可复跑的四档判据；第 5 项（独立发版 split 新仓）**已正式发布**（§15 dry-run + §16 发布实据）。
- 采集与诊断脚本随代码进 looma（`f3c929d` + `cf21622`，PR #52），业务代码零改动；基线数字的适用边界写在 14.1 / 14.6，**不得当生产容量用**。
- 14.5 的两条待裁决（写路径重试、审计 fail-closed）**未改代码**，等裁决后再动 —— 在此之前，写端点在高并发下的错误率应按 0.3%–3.7% 计。

---

## 15. 独立发版 split：本地 dry-run（§12.6 第 5 项，2026-11-07 15:2x）

> **本节是 15:2x 时点留档**：当时本机 dry-run 全绿、远端仓尚未创建。
> 16:0x 已完成 #53 合入与正式发布（`GenzLTD/thomas-core` 私有仓，`main` `b65b9d9`），
> 实据见 **§16**；本节保留原时点口径，避免把「当时未创建」误读成「至今未创建」。

### 15.1 前置：刀 5 核自足化（PR #53）

⑤ 原排在 #52/#81 合入之后，但开工测量发现**直接 filter-repo 切出来的仓 import 就挂**：
`import src.thomas_core.app` → `ModuleNotFoundError: src.config`（首个断点）。

| 项 | 实测 |
|---|---|
| 核本体 | 26 文件 / **3,218 行**（切仓时为 4,233 行，含刀 5 新增） |
| 对外直接边 | **9 条**：`config`(334) `app`(549) `db`+`schema_loader`(179) `db.manager`(4,711) `textnorm`(61) `timeline.events`(717) `match_report_manager`(399) `central_brain`(754) |
| 朴素闭包 | **83 模块 / 28,700 行** —— 整包拖进产品面，等于没拆 |
| 切仓前 dry-run | 导出 29 文件后 import → `ModuleNotFoundError: src.config` |

刀 5 六个子项（`feat/core-selfcontained`，PR [#53](https://github.com/GenzLTD/looma-zervi/pull/53)，7 提交含 1 fixup）：

| 子项 | 做法 | 提交 |
|---|---|---|
| 5a | `_git_commit`/`_refresh_config` → `thomas_core/runtime.py`，宿主留兼容壳 | `6974d26` |
| 5b | `thomas_core/config.py::CoreConfig`（只读核段，逐键与宿主同值 + 一致性测试） | `0efc805` |
| 5c | 抽 `thomas_core/db/core_db.py::CoreDB`（26 方法 / 412 行），`DatabaseManager(CoreDB)` 继承；**产品 4.3k 行 + 全量 DDL 留宿主**（用户裁决禁整包搬） | `6df366e` |
| 5d | `schema_loader` / `textnorm` 移入核，旧路径留 re-export 壳（`SCOPE_FILES` 同一对象，DDL 双布局解析） | `4d991d9` |
| 5e/5f | `hooks.py`（埋点 + 报告，缺省惰性宿主实现）+ `brain.py`（意图派发注入），`ask_routes` 改走注入点；加核自足性断言 | `cd9e49c` |
| fix | `git_commit` 缓存改按 `GIT_COMMIT` 值记忆（原双层 `lru_cache` 让 monkeypatch 失效，`test_dual_track_health_ids` 抓出） | `6e3d329` |

门禁（tip `6e3d329`）：锚 B **PASS 10/10**、锚 C **PASS 8/8**、键位 **4/4 × (:5200,:5300)**、
`pytest tests` **402 passed**（391 + 11 条新增核测试）、CI **5/5 pass**。

### 15.2 filter-repo 切仓实据

```
git clone -q https://github.com/GenzLTD/looma-zervi.git thomas-core-publish-...
git checkout -B split-main origin/feat/core-selfcontained
# 删掉 60+ 产品分支 / 70 产品 tag，只留一条待切主线
git filter-repo --force \
  --path backend/src/thomas_core/ --path backend/src/__init__.py \
  --path backend/src/db/core_schema.sql --path backend/src/db/product_schema.sql \
  --path backend/run_core.py --path backend/requirements.txt \
  --prune-empty auto --prune-degenerate auto
```

| 指标 | 源仓 | 切出仓 | 骨架后 |
|---|---|---|---|
| 提交 | 449 | **26**（刀 2 → 刀 5 全链 + 早期触及核路径的提交） | 27 |
| 文件 | — | **40**（全部落核白名单） | 45 |
| 分支 / tag | 60+ / 70 | **1 / 0** | 1 / 0 |
| `.git` | 16 MB | **269 KB** | 285 KB |

历史纯净度：`git log --all --name-only` 去重共 **40 条路径**，越界 **0**；
全历史 187 对象 / 58 文本 blob 敏感串扫描（`sk-*` / JWT / 私钥 / Supabase & DeepSeek & JWT_SECRET 字面量）**0 命中**。

### 15.3 独立仓自检（脱离宿主，9/9）

脚本 `scripts/smoke_core.py`，用临时库、清 `SUPABASE_*` / `DEEPSEEK_API_KEY`、显式绕代理：

| # | 判据 | 结果 |
|---|---|---|
| 1 | `src.app` 不可导入（证明脱离宿主） | PASS |
| 2 | `/health` 200 + `service=thomas-core` | PASS |
| 3–5 | register 201 / login 200 / consent 200 | PASS |
| 6 | 8 表 + `schema_meta` 有 `core` 行 | PASS `scopes=['core']` |
| 7 | `/v1/ask` 无 brain 时 **500**（非静默空答案） | PASS |
| 8–9 | `BrainNotConfigured` 可捕获；hooks 缺省 no-op / None 不炸 | PASS |

`verdict: PASS 9/9`，exit 0。

### 15.4 本节三坑（接 §14 编号 34–36）

| # | 坑 | 处置 |
|---|---|---|
| 34 | **本地工作仓是 `shallow` + `blob:none` partial clone**（历史只到 `0dbf55e`，1390 个 blob 缺失）：直接 `git clone --no-local` → `fatal: could not fetch … from promisor remote` / `possible repository corruption`。`git fetch --unshallow` + 摘 promisor + `--refetch` 后仍余 4 个缺失对象 | 建仓源**必须从远端全量 clone**（`--is-shallow-repository=false` + `--missing=print` 为 0 才放行），不能拿本地工作仓切；本地仓已补历史至 400 commits 仅作参阅 |
| 35 | `filter-repo` 默认重写**全部 refs**：60+ 产品分支名 + 70 产品版本 tag 会全带进新仓（tag 指向的提交与核无关） | 切前只留一条 `split-main` 主线并删掉所有其它 refs/tags；脚本内做二次校验（切后 tags=0） |
| 36 | 核内 `brain.py` / `hooks.py` 仍有 3 处指向 `src.agents.central_brain` / `src.timeline.events` / `src.reports.match_report_manager` 的**惰性 import**；`src.db.manager` 只出现在注释里 | 全部包在 `try/except` 内（同仓部署零改动）：brain 缺失抛 `BrainNotConfigured` → 退配额 + 500；hooks 缺省 no-op / None。独立仓实测启动与四端点不受影响，**但不等于这些依赖已被删除** |

另需登记（非坑，属安全边界）：`CoreConfig` 带**开发默认** `SECRET_KEY=dev-secret-change-me` 与固定 `JWT_SECRET` 默认值；
仓内与历史无真密钥，但生产必须经环境变量覆盖，已在 `README.md` 与 `.env.example` 写明。

### 15.5 骨架与行为差异

新仓骨架 5 个文件：`README.md`、`.gitignore`、`.env.example`（键名全空值）、
`backend/requirements-core.txt`（按真实 import 精简，剔除 stripe / markitdown / gunicorn / fastmcp；
chromadb / onnxruntime 标为 RAG 可选惰性依赖）、`scripts/smoke_core.py`。
`backend/requirements.txt`（源仓全量）保留仅作溯源。

行为差异三处（已在刀 5 PR 正文登记）：核 legacy 建表改走 `schema_loader`（不再跑 manager 的 ALTER migration）；
hooks 吞埋点异常（原外层本就 try/except）；brain 缺失时 500 + 退配额。
**独立仓必须保持 `THOMAS_SCHEMA_SPLIT=1`** —— 仓内不含 `DatabaseManager.init_schema()` 全量 DDL。

### 15.6 能证 / 不能证

| 能证 | 不能证 |
|---|---|
| 核子树可经 `filter-repo` 保历史切出，历史路径 100% 落白名单、无敏感串 | **发布后仍未闭环**：R3 依赖 pin 仍是 `>=`、生产 `SECRET_KEY`/`JWT_SECRET` 未配、Gitee 镜像已裁决放弃；独立仓 pytest CI 属**加固 / 后置**，见 §16.4 |
| 切出的 40 文件在**无宿主代码**的本机 venv 里可起 health / 注册 / 登录 / 合规、建 8 表 | 独立 CI、独立容器镜像、Vultr 部署**未做**（RFC §8 触发条件本身尚未落地） |
| 三个注入点缺省降级不静默、不崩启动 | 跨 provider / 生产容量 / Linux 同构压测**仍未覆盖**；§14 数字依旧只是本机 dev server 口径 |
| 核内 9 条宿主依赖边清零（`tests/test_core_selfcontained.py` 断言守着） | 切仓后**两仓后续改动不会自动同步**；本仓是物理副本，不是 submodule |

### 15.7 复测命令（Dell）

```bash
cd /c/Users/dell/WorkBuddy/2026-10-26-22-39-41/tmp-archv3
bash publish-thomas-core.sh            # 默认 dry-run：7 步全自动，不写远端
# 7 步 = 前置校验 / 全量克隆 / filter-repo / 历史纯净度+敏感串 / 骨架 / 自检 / 发布
# 期望：PASS 9/9、0 越界路径、0 敏感串；dry-run 不写远端（正式发布用 --execute，见 §16）
```

`publish-thomas-core.sh --execute` 才会 `gh repo create GenzLTD/thomas-core --private` + `git push -u origin main`；
脚本内置硬门禁：**#53 未 `MERGED` 或 CI 有非 SUCCESS 结论时直接 BLOCK，且基线自动从
`feat/core-selfcontained` 切到 `origin/main`**，保证新仓历史与主线同源。

### 15.8 收口状态与待裁决

- §12.6 第 5 项：**已正式发布**（§15 为 dry-run 时点留档，§16 为发布实据）；但**钉版 / 密钥 / 镜像（已裁决放弃）仍待收口**；文档已由 #82 合入 `a8799a2` 闭环，见 §16.4。
- 三项裁决均已落地：① looma PR **#53 已合**（`--merge`，`main` `7f112dc`，分支保留）；
  ② `--execute` 已执行，`GenzLTD/thomas-core` 私有仓已存在并 push（`main` `b65b9d9`）；
  ③ **gitee-sync-bot 备份链放弃**（16:0x 用户裁决：其定位与新仓方向不匹配，无需理会）。
- 发布后遗留见 §16.4：R3 依赖 pin、生产 `SECRET_KEY`/`JWT_SECRET`、独立仓 pytest CI（加固 / 后置）、Gitee 目标仓 404（已放弃）、新机密钥 / SG / URL 未给。
- 上一轮遗留两项**仍未动代码**：14.5 的写路径重试、审计 fail-closed。
- 留档分支（`core-extract-dryrun` / `feat/core-schema` / `feat/core-app` / `feat/phase1-wire`
  / `fix/sqlite-wal-once`）继续保留，不删。

---

## 16. 正式发布与收口状态（2026-11-07 15:55–16:2x）

### 16.1 发布实据

| 项 | 实据 |
|---|---|
| looma PR #53 | 已 `--merge` 合入，`main` **`7f112dc`**（分支 `feat/core-selfcontained` 保留） |
| 合后门禁 | pin `7f112dc` 复跑：锚 B **10/10**、锚 C **8/8**、键位 **4/4 × (:5200,:5300)**、ask.rag tokens 4181 / 4.3 s；切仓前 `pytest tests` **402 passed** |
| 切仓源 | `origin/main` 全量 clone（450 commits / 0 缺失 blob），非本地 shallow+partial 工作仓（坑 34） |
| 切出结果 | filter-repo → 27 提交 / 40 文件 / 单 `main` / **0 tag**；历史路径越界 **0**、全历史敏感串 **0 命中** |
| 远端仓 | `GenzLTD/thomas-core` **私有**、单 `main`、**29 提交**、tip **`b65b9d9`** |
| 远端 clone 自检 | **PASS 9/9**（`src.app` 不可导入、health 200 service=thomas-core、register/login/consent 200、8 表 + `schema_meta.scopes=['core']`、ask 无 brain 500 + `BrainNotConfigured`、hooks 缺省 no-op） |
| 坑 37 / 38 | bot 方向冲突（Gitee→GitHub、个人号）→ 未改 bot 本体；首次 workflow run 因账号侧计费 failure，加 job 级 opt-in 开关后为 `skipped`。16:0x 裁决**放弃该链路**，坑 37/38 归档不再跟进 |

### 16.2 用户状态快照的独立核实（声明 ≠ 实证）
> 16:3x 订正：`Demo` = GenzLTD 组织 Projects 名称，非本地路径；下表首行按此口径改写，撤回上一版按本机目录做的判定。`gh project list` / GraphQL `projectsV2` 因 token 缺 `read:project` 未取到清单，属权限未覆盖。

| 声明 | 本机复核 | 结论 |
|---|---|---|
| Demo 已挂 @ `b65b9d9`，smoke 9/9 | **口径订正（16:3x 用户澄清）**：`Demo` 是 `GenzLTD` 组织内 **GitHub Projects** 名称，不是本地仓 / 本地路径；`C:\ServBay\www\thomas-core` 属该 Project 条目里的部署记录文本。上一版误按本机目录探测并写「未获实证」，**该结论撤回** | 按用户口径成立；可证的 9/9 仍是发布脚本在远端 clone 上的自检。API 侧因缺 `read:project` 未取到 Projects 清单，属**权限未覆盖**，非声明不实 |
| looma #53 已合 → `main=7f112dc` | 本地 clone `git log` 首行 `7f112dc Merge pull request #53` | 属实 |
| docs #82 仍 OPEN 且写「未建仓」 | `gh pr view 82` = `OPEN` @`46bf599`；§0 / §1 / §12.6 / §13.7 / §14.8 / §15 多处「未创建 / 待裁决」 | 属实（16:2x 时点）；16:3x 已改稿并**合入 `main` `a8799a2`** |
| 独立仓 29 提交 | `git rev-list --count origin/main` = **29**，tip `b65b9d9` | 属实 |
| R3 仍是 `>=` | `backend/requirements-core.txt` 12 项**全为 `>=`**；仓内另有 `backend/requirements.txt`（源仓全量 35 行，含 stripe / markitdown 等核不用的包）亦为 `>=` | 属实。**范围收敛**：只钉生产安装用的 `requirements-core.txt`，源仓全量那份标 `SOURCE-ONLY` 排除出安装路径 |
| 独立仓无 pytest CI | `.github/workflows/` 仅 `mirror-to-gitee.yml`；仓内**无 `tests/`** | 属实，非「加个 yml」即可补 |

### 16.3 抽核主目标：达成度

| 判据 | 结果 | 实据 |
|---|---|---|
| 核自足 import | **过** | 9 条宿主直接依赖边清零；`tests/test_core_selfcontained.py` 模块级禁宿主 import 断言；独立仓 `src.app` 不可导入 |
| CoreDB 表面 | **过** | AST 抽 26 方法 / 412 行至 `thomas_core/db/core_db.py`，`DatabaseManager(CoreDB)` 继承，产品 4.3k 行 + `init_schema` 留宿主 |
| R1 键位 | **过** | 4/4 × (:5200, :5300)，`keys.py` 双模共用守卫 |
| shim | **过** | `schema_loader` / `textnorm` 旧路径 re-export，`SCOPE_FILES` 同一对象、DDL 双布局解析 |
| filter-repo 历史 | **过** | 29 提交 / 单 main / 0 tag / 40 文件全落白名单 / 越界 0 / 敏感串 0 |
| R3 依赖 pin 纪律 | **未过** | 见 16.2；跨轨版本窗（天翼 litellm 1.98 vs SG 1.108）亦仍无钉版口径 |
| Gitee 镜像 | **未闭环（已裁决放弃）** | Gitee 目标仓 404；16:0x 用户裁决放弃 bot，无需理会；仓内 `mirror-to-gitee.yml` 为 opt-in 残留（job 级开关，最新 run `skipped`） |
| 独立仓 pytest CI | **加固 / 后置，不阻塞** | 无 workflow、无 `tests/`；门禁与 `pytest tests` 402 passed 已在 looma #53 过，上新机冒烟（health / auth / compliance / consent）不依赖独立仓 CI |
| 新机部署前置 | **未给** | 密钥 / SG 规则 / 健康检查 URL / 预发域名均缺 |

### 16.4 未闭环三项与上新云前置（按用户 16:3x 重排：R3 → #82 → 密钥）

1. **① R3 硬钉（先做）**：`backend/requirements-core.txt` 的 10 项 `>=` → `==`（本机实测基线：flask 3.1.3 / flask-cors 6.0.5 / PyJWT 2.15.1 / bcrypt 5.0.0 / google-auth 2.62.0 / cryptography 50.0.2 / requests 2.34.2 / python-dotenv 1.2.4 / opencc 0.1.7 / pytest 9.2.0）；本机 `pip --dry-run --no-deps` **10/10 通过**。`backend/requirements.txt` 是 filter-repo 带进来的源仓全量快照（核不使用），标 `SOURCE-ONLY` 排除出安装路径、不做钉版。推送前需确认版本基线与 `pytest` 是否移出生产 requirements。
2. **② 合 docs #82（已完成）**：#82 于 16:3x `--merge` 合入 docs `main` **`a8799a2`**（分支 `docs/core-split-dryrun` 保留），§16 随 PR 进主线；改稿含发布实据、Demo 口径订正与优先级重排。
3. **③ 生产 SECRET/JWT**：`CoreConfig` 带开发默认 `SECRET_KEY=dev-secret-change-me` 与固定 `JWT_SECRET` 默认值；`.env.example` 两项全空。上新云前必须由环境注入两个独立的强随机值（禁止入仓、禁止复用开发默认），`backend/.env` 权限 600 或走 secrets manager。

> **独立仓 pytest CI 后置**：门禁（锚 B 10/10、锚 C 8/8、键位 4/4×2）与 `pytest tests` 402 passed 已在 looma #53 过；上新机冒烟只覆盖 health / auth / compliance / consent，不依赖独立仓 CI，CI 属加固、不进关键路径。

**新机参数清单（待用户提供，给齐前不做任何部署）**：新机 IP / SSH 凭据与端口、SG 安全组放行规则、健康检查 URL、预发域名、目标 Python 版本与 venv 路径、监听端口、是否需 product DDL、密钥注入方式、回滚联系人。旧三 IP（14.29.216.219 / 47.115.168.107 / 1.14.202.161）仍在禁跑清单；账号侧 DNS 三条 A 记录与 secrets 尚未收口。

### 16.5 边界与封存口径

- 独立仓只跑核：`ask` 无 brain 必 **500 + `BrainNotConfigured`**，hooks 缺省 no-op ⇒ 新机部署测试范围**只能 health / auth / compliance / consent**，不测 RAG / ask；该冒烟**不依赖独立仓 pytest CI**（门禁与 402 用例已在 looma #53 过）。
- 14.5 两项（写路径有限重试、审计 fail-closed）本轮**仍不改代码**；§14 数字只是本机 dev server 观测值，不得外推生产。
- 主目标（抽核自足 + 保历史独立发版）**已达成**；文档（#82 已合 `a8799a2`）/ 钉版 / 密钥 / CI 属发布后收口，不构成推翻结论。是否「封存」取决于 **R3 钉版与生产密钥**是否落地；独立仓 pytest CI 为加固项、后置，不计入判据。
