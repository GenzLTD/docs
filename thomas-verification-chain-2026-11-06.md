# THOMAS 三层验证全链路记录（2026-11-06）

> 一条主线：**四机对拍（验仓）→ 本地仿真（验能跑）→ 同 sub 复扫（验身份）**。
> 三层是三个独立命题，任何一层通过都不能替代另一层。本文按发生顺序记录，含失败与返工，不做粉饰。

## 0. 结论先行

| 层 | 命题 | 结论 | 判据强度 |
|---|---|---|---|
| 一·四机对拍 | 四台机器的三个仓是否**处在同一套金标准**上 | **四机全 PASS**，tip / 开关 / SG / 脚本 hash 逐字段相同 | 机器侧原始输出，非口头转述 |
| 二·本地仿真 | 各机**能否本地把 THOMAS v3.4 跑起来** | **四机全 PASS**（10/10），含真 LLM 调用 | `verdict:` 行 + `tokens>0` + `answer_len>0` |
| 三·同 sub 复扫 | 同一账号从四机登录是否落到**同一个 principal** | **四机全 PASS**，四值全等 `9ee721d3-…f901` | 四机回执逐字段比对 |

**一句话**：仓对齐了、能跑起来了、身份是同一套了 —— 但「跨 provider（邮箱 / 微信 / 华为）是否合并到同一 principal」仍未覆盖，见 §4.5。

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

---

**记录口径**：本文所有结论均来自机器侧原始输出（`verdict:` 行、表格行、注释块），未使用「某机口头反馈」。失败与返工一并保留：Mac 仿真的 `PARTIAL:B-only`、Mac 同 sub 的 `PARTIAL:bridge-0`、szpeter 仿真的首跑 402、Surface 对拍的 11-05 回退 —— 四处都在各自回执里留了原文。
