# 四机对拍 · SG 0.1.17 对齐（金标准）

> **真源：`GenzLTD/docs@main` 本文件**（2026-11-05 23:5x 入仓）。各机只读这一份，**不要看 Dell 盘路径**，也不要维护本地副本。
> 钉于 2026-11-05 12:48 CST｜金标准已固化，各机只回填、不改金标准。
> 采集器 **v3**（docs `e1b6dea`，合 PR #54 / 修 issue #53）真源：`GenzLTD/docs@main scripts/align-collect.{sh,ps1}`，**从仓里取，不要用本机副本**。
> sha256：sh `3202761e51b91953…`、ps1 `11b1bb4186e5beee…`；`.gitattributes` 已钉 `*.sh/*.ps1 eol=lf`，Windows checkout 不会转 CRLF。
> v3 相对 v2 修两个 P1：① bash 3.2（macOS 自带 `/bin/bash`）解析失败——`case` 在命令替换里把 `;;` 报 syntax error；② 自动发现不再 `head -1` 静默取第一个，`find -L` 跟随软链、多候选直接 exit 2 并打印候选清单。
> **各机一律用显式路径跑 v3**（自动发现只在"唯一命中"时可信）。

## 一、金标准（不可变）

| 对象 | 判定字段 | 金标准值 | 证据 |
|---|---|---|---|
| SG | `stack_sha` + `vultr_tag` | `eb7b258` @ `stack-v0.1.17` | `/health` 已命中，五 job 全绿 |
| looma | `main` tip | `0dbf55e` | 天翼 `deploy_tip=0dbf55e` |
| planetx | `main` tip | `ae36fce` | 且 `USE_LOCAL_GATEWAY=false` |
| zervi | `main` tip | `ce7f004` | CI：api-gateway check+test / resume-service check 双绿 |

身份层已复验：`ETHOS Parity Probe` 在 0.1.17 上全绿，`kernel_hash=bd0c7fdd52b45965`，全链路 `sub` 三点一致。

## 二、回填判据（每机自查）

- **对齐（PASS）**：`looma`、`planetx`、`zervi` 三栏 `lag=0`，且 `planetx` 开关 `false`。
- **须先处置再复扫**：
  - looma 不在 `main` 分支（如停在 `chore/*`）——即使 dirty=0 也不算对齐。
  - `dirty>0`：planetx 的 `config.ts` 若为 `true`，提交前必须改回 `false`（这是本次发版阻断的同源问题）。
  - `lag=?需fetch`：本地缺 commit 对象，`git fetch` 后重跑。
  - `lag=~N` / `remote=…~`：`gh` 不可用或网络失败，lag 是对**陈旧本地引用**算的，判 `lag-unverified`，不算 PASS。
  - SG 列 `unreachable`：v3 的 SG 探测**无重试**，客户端瞬时抖动会误报成服务不可达；**重跑一次**即可（2026-11-06 实测：Dell 首跑 1 次、szpeter 连续 2 次 `unreachable`，重跑后均采到 `eb7b258/stack-v0.1.17`）。不要据此判 FAIL，也不要据此判 SG 故障。
- **同 sub 复扫**：**2026-11-06 23:2x 四机齐跑完成，四机全 PASS**——`login_user_id` / `jwt_sub` / `principal_sub` / `circle_sub` 四值跨机全等 = `9ee721d3-7fbe-4bfc-8776-6fce3a52f901`，`bridge_http` / `circle_http` 均 200。详见 `results/thomas-same-sub-summary-2026-11-06.md`（四份单机回执见同目录）。**跨 provider（邮箱 vs 微信 vs 华为）仍 `NOT COVERED`**，需各端 token 模式各跑一次。

## 三、四机表

| 机 | host | looma | planetx | zervi | gateway | SG | 判定 | 同 sub 复扫 |
|---|---|---|---|---|---|---|---|---|
| **SG（基准）** | 139.180.184.25 | n/a | n/a | n/a | n/a | `eb7b258/stack-v0.1.17` | 基准 | 基准机 |
| **Dell (Win11)** | DESKTOP-BD4LHNQ | `0dbf55e@main dirty=0 lag=0(remote=0dbf55e)` | `ae36fce@main dirty=0 lag=0(remote=ae36fce)` | `ce7f004@main dirty=0 lag=0(remote=ce7f004)` | `false` | `eb7b258/stack-v0.1.17` | **PASS**（2026-11-05 15:2x 对齐后重采；**2026-11-06 22:1x** bash/ps1 双实现复采，两实现逐字节一致） | **PASS**（23:1x，四值全等） |
| **Mac (M3 Air)** | JasondeMacBook-Air.local | `0dbf55e@main dirty=0 lag=0(remote=0dbf55e)` | `ae36fce@main dirty=0 lag=0(remote=ae36fce)` | `ce7f004@main dirty=0 lag=0(remote=ce7f004)` | `false` | `eb7b258/stack-v0.1.17` | **PASS**（2026-11-05 首采；**2026-11-06 22:3x** 按命令卡复采仍 PASS，`~/Projects/docs`、script `3202761e`、bash 3.2.57） | **PASS**（23:2x，首跑 `bridge-0` 超时、重跑通过） |
| **szpeter-Win (Win11)** | SZPETER | `0dbf55e@main dirty=0 lag=0(remote=0dbf55e)` | `ae36fce@main dirty=0 lag=0(remote=ae36fce)`（开关 `false`） | `ce7f004@main dirty=0 lag=0(remote=ce7f004)` | `false` | `eb7b258/stack-v0.1.17` | **PASS**（2026-11-05 23:4x 首采；**2026-11-06 22:2x** 按命令卡复采仍 PASS，SG 前两次 `unreachable`、第三次采到） | **PASS**（23:1x，四值全等） |
| **Surface (Win11)** | ZERVI | `0dbf55e@main dirty=0 lag=0(remote=0dbf55e)` | `ae36fce@main dirty=0 lag=0(remote=ae36fce)`（开关 `false`） | `ce7f004@main dirty=0 lag=0(remote=ce7f004)` | `false` | `eb7b258/stack-v0.1.17` | **PASS**（2026-11-06 22:4x 实采，`C:\ServBay\www\`；`dirty=0` 三仓、开关双视角 `false`、script `11b1bb41`、docs `ec9f483`） | **PASS**（23:2x，四值全等） |

> **szpeter-Win 独立性核查（2026-11-06 22:3x）**：三仓在 `C:\ServBay\www\`（与 Surface 路径同名，需排除同源拷贝）。实测 `Get-Item` 的 `Target` 为空集合、`Attributes=Directory`（无 `ReparsePoint`）⇒ 普通目录非 junction/软链；`git rev-parse --git-dir` 均返回 `.git` ⇒ 自带对象库；`remote` 均走 `git@github.com-szpeter2026:` **本机 SSH 别名**（非 Surface 的 `github-szbenyx`、非 Dell F 盘的 `github-szbenyx`）⇒ 判定为**本机独立 clone**，非 Surface 同源副本，该行计为独立机器。

> **Surface 改判记录（2026-11-06 22:4x）**：11-05 23:3x 曾处置后改判、当夜又按「dirty 未清」回退为待处置；本轮按命令卡复采，三仓 `dirty=0`（采集器 `status --porcelain` 计数为 0，等价空 status）、`HEAD == origin/main ==` 钉版 tip（`lag=0` 对远端 main 实算）、planetx 开关工作区与 HEAD 双视角 `false`（`dirty=0` ⇒ tracked 文件工作区与 HEAD 一致）、script `11b1bb41`、docs `ec9f483`、SG `eb7b258/stack-v0.1.17` ⇒ **正式改判 PASS，可参与同 sub 复扫**。处置品仍可找回：`C:\ServBay\tmp\planetx-surface-dirty-20261105.patch`、`C:\ServBay\tmp\zervi-localbak-20261105`、本机 `wip/up-ps1-fixes`（`ee657dc`）。

**Surface 处置记录（2026-11-05 23:3x，Dell 侧已独立核实）**：

| 步 | 动作 | 证据 |
|---|---|---|
| ① planetx | `git diff HEAD` 拍 patch → `restore --staged` + `restore` | status 空；`config.ts` 与 HEAD 均 `false`；仍在 `ae36fce` |
| ② zervi | `localbak/` 移出仓 → 只 add `up.ps1` → 落 `wip/up-ps1-fixes` → 切回 main | `ee657dc` **+26/−13，仅 `scripts/local-dev-up/up.ps1`**；`compare main...wip` = ahead 1 / behind 0；main 仍 `ce7f004` |
| ③ 复核 | 三仓重跑四连 | branch 全 main、`HEAD == origin/main ==` 钉版 tip、status 全空、gateway 双视角 `false` |

处置品可找回：planetx patch `C:\ServBay\tmp\planetx-surface-dirty-20261105.patch`（1198 B，`git apply` 恢复联调 `true`）；`localbak` → `C:\ServBay\tmp\zervi-localbak-20261105`。
**硬禁令遵守**：全程未 `git stash`、未 `git add .`（wip 分支仅 1 文件可证）。

**进度（2026-11-05 23:4x）**：Dell ✅ / Mac ✅ / szpeter-Win ✅（v3 实采）/ **Surface 待处置** → 四行齐即起同 sub 复扫。
**进度（2026-11-06 22:4x，按命令卡二轮复采完结）**：Dell ✅（bash+ps1 双实现一致）/ Mac ✅（22:3x）/ szpeter-Win ✅（22:2x，独立性已核查）/ Surface ✅（22:4x，正式改判）→ **四机齐，门禁 1–4 全绿，可起同 sub 复扫**。
**进度（2026-11-06 23:2x，同 sub 复扫完结）**：四机各跑 `ethos-same-sub.py`，`login_user_id` / `jwt_sub` / `principal_sub` / `circle_sub` 四值全等 `9ee721d3-7fbe-4bfc-8776-6fce3a52f901`，`bridge_http` / `circle_http` 全 200 ⇒ **四机 PASS**。Mac 首跑遇 `bridge-0`（TLS 握手超时，非 401/501），原样重跑通过，两份输出均留档。
**机器身份已归位**：22:4x 那条 v3 行实为 Surface（本机 szben，`C:\ServBay\www\`），此前误标 szpeter-Win；szpeter-Win 是另一台，已用 v3 显式路径自行补采（23:4x，PASS）。
**Surface 处置决定（本轮选“处置”，不做例外）**：planetx 工作区改回 `false` 并清暂存、`project.config.json` 字段序丢弃、zervi 四修复转本地分支（不落 main）、`localbak/` 移出仓或本机 exclude → 处置后补一次**空 `status --short` 的四连输出**改判 PASS。不处置则维持 FAIL，且该机不得参与同 sub 复扫（会测出假“同账”）。

> Dell 行由 `align-collect.sh` 与 `align-collect.ps1`（同一 v3 的两个实现）分别采集，输出逐字节一致（交叉验证通过）；v3 下 ps1 输出为 6 行（row + 空行 + 4 注释），结构正常。
> 完整行（含 verdict 注释）见 `four-machine-handoff-pack.dell.md` 第四节。

## 三·补、Surface 处置清单（已完成：11-05 处置 → 11-06 22:4x 复采改判 PASS）

> 原则：**本机联调改动全部留存，不许 `git stash`、不许 `git add .`、不许 commit 到 main**（会推走金标准 tip）。

**① planetx（2 项脏）**

```powershell
cd C:\ServBay\www\planetx-miniprogram
git diff HEAD > "$env:USERPROFILE\Documents\surface-planetx-local.patch"   # 先存证
git restore --staged .
git restore .
git status --short        # 应为空；config.ts 回到 HEAD 的 USE_LOCAL_GATEWAY = false
```

- `project.config.json` 的字段序是开发者工具噪声，直接丢弃，不必留。
- `config.ts=true` 只在联调本机网关时需要；要联调时 `git apply` 回 patch（会重新变脏，属预期，届时别采证）。

**② zervi（up.ps1 四修复 + `localbak/`）**

```powershell
cd C:\ServBay\www\zervi-rust
Move-Item .\scripts\local-dev-up\localbak "$env:USERPROFILE\Documents\localbak"   # 目录移出仓
git switch -c wip/up-ps1-fixes
git add scripts/local-dev-up/up.ps1
git commit -m "wip(local-dev-up): up.ps1 four fixes (pending review)"
git switch main
git status --short        # 应为空
```

- 四修复留在 `wip/up-ps1-fixes` 分支：可评审、可提 PR，**main 不动、金标准 `ce7f004` 不动**。
- 若 `localbak/` 想留在原路径，用 `echo 'scripts/local-dev-up/localbak/' >> .git/info/exclude`（本机忽略，不入库）。

**③ 改判：补一次空四连输出**

```powershell
foreach ($r in 'looma-zervi','planetx-miniprogram','zervi-rust') {
  $p = "C:\ServBay\www\$r"
  "== $r"; git -C $p rev-parse --abbrev-ref HEAD; git -C $p rev-parse --short HEAD
  git -C $p rev-parse --short origin/main; git -C $p status --short; ""
}
git -C C:\ServBay\www\planetx-miniprogram show HEAD:packages/miniprogram/utils/config.ts | Select-String USE_LOCAL_GATEWAY
```

三条 `status --short` 全空 + 三仓 `HEAD == origin/main == 金标准` + `branch=main` + `USE_LOCAL_GATEWAY = false` → 落 **PASS（人工四连，非 v3 采集）**，Surface 即可参与同 sub 复扫。

**③·补（推荐，替代纯人工四连）**：清完脏后**再跑一次 v3 ps1 显式路径**，让该行自带 `verdict: PASS`，与其余三机同构：

```powershell
git -C <你的 docs 克隆> pull --ff-only      # 到 e1b6dea
Get-FileHash <你的 docs 克隆>\scripts\align-collect.ps1 -Algorithm SHA256   # 须 11b1bb41…
powershell -NoProfile -ExecutionPolicy Bypass -File <你的 docs 克隆>\scripts\align-collect.ps1 `
  -Machine "Surface (Win11)" `
  -Looma   C:\ServBay\www\looma-zervi `
  -Planetx C:\ServBay\www\planetx-miniprogram `
  -Zervi   C:\ServBay\www\zervi-rust
```

人工四连（分支/tip/status）+ v3 `verdict: PASS` **两者都给**才算改判；只给其中之一仍记待处置。清脏期间**不要**开联调、不要把 planetx patch `apply` 回去。

## 四、各机回填命令（v3，只读：不 fetch、不 checkout、不动工作区）

先从仓里取脚本（真源，勿用本机旧副本）：

```bash
git -C <你的 docs 克隆> pull --ff-only          # 应到 e1b6dea
bash <你的 docs 克隆>/scripts/align-collect.sh   # 先确认 hash = 3202761e…
```

### Mac（自带 `/bin/bash` 3.2 即可，须用 v3；显式路径）

```bash
MACHINE="Mac (M3 Air)" \
  LOOMA=~/THOMAS/looma-zervi \
  PLANETX=~/Projects/planetx-miniprogram \
  ZERVI=~/Projects/zervi-rust \
  bash <docs>/scripts/align-collect.sh
```

> Mac 上 `~/Projects/looma-zervi`、`~/THOMAS/looma-zervi` 常是软链且指向不同副本，**必须显式给金标准那份**（`0dbf55e`）；v3 的 `find -L` 会跟随软链，多候选时直接 exit 2 并列候选，不会静默取错。

### Surface / 任意 Windows（PowerShell 5.1+；显式路径）

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File <docs>\scripts\align-collect.ps1 `
  -Machine "Surface (Win11)" `
  -Looma   C:\ServBay\www\looma-zervi `
  -Planetx C:\ServBay\www\planetx-miniprogram `
  -Zervi   C:\ServBay\www\zervi-rust
```

> Surface 的四主仓在 `C:\ServBay\www\`（不是 `C:\code\`）；路径给错 v3 会直接 exit 2，不会静默换仓。

脚本输出**一行 markdown + 4 行注释**，整块贴进第三节对应行。

> v2/v1 勿再用：v1 依赖 GNU `timeout`（macOS 无，静默降级到陈旧引用）；v2 在 bash 3.2 上第 40 行语法错误、自动发现会静默取第一个命中。v3 已修（docs#53）。

## 五、Dell 实测偏差（与"落后 1–12"不符，以实测为准）——已处置归档

对齐前（2026-11-05 上午）三仓全不对齐；同日 15:2x 已按批过顺序处置完毕：

| 仓 | 对齐前 | 处置动作 | 对齐后 |
|---|---|---|---|
| looma | `e2a65a9@chore/…`（错分支 + 浅克隆） | `fetch --unshallow` → `checkout main` → `pull --ff-only` | `0dbf55e@main dirty=0 lag=0` |
| planetx | `06d49ed@main dirty=1 lag=18`（开关 true + 本机注释） | 脏改动出 patch 存档 → `checkout -- .` → `pull --ff-only` | `ae36fce@main dirty=0 lag=0`，开关 `false` |
| zervi | `8dc6afd@main dirty=2 lag=6`（local-dev-up 两文件） | 同上，patch 存档（未 stash） | `ce7f004@main dirty=0 lag=0` |

**本地联调改动未丢**：两份 patch 保存在 Dell 会话目录 `align-patches/`（`planetx-config-local-dev.patch` / `zervi-local-dev.patch`）。planetx 的那份已被新 tip 吸收（`apply --check` 不再适用，开关守卫/导出方式已变）；zervi 的仍可干净应用，本机联调需要 Ollama 栈时 `git apply` 回来即可（会重新变 dirty，属预期）。

## 六、建议的推进顺序

1. Mac / Surface 各跑一条命令（**v3 + 显式路径**）→ 回填。
2. 三机统一处置脏文件：planetx 开关改 `false`、zervi 的两个 local-dev-up 文件提交或 `git diff > patch && git checkout -- .`（**不要用 `git stash push` 在 F 盘仓里跑**，历史上有毁 `.git/refs` 的事故）。
3. 各机 checkout/fast-forward 到金标准 tip，重跑采集器确认 `verdict: PASS`（不只是 `lag=0`）。
4. 四机全 PASS 后，再统一跑同 sub 复扫（届时 `NOT COVERED` 才能翻 PASS）。→ **✅ 2026-11-06 23:2x 已完成，四机全 PASS**

## 六·补、同 sub 复扫：门禁与起跑条件

**起跑门禁（缺一不起跑）**

| # | 条件 | 现状 |
|---|---|---|
| 1 | 四机行均为 **PASS**（含 `verdict:` 注释或人工四连原始输出） | **四机全 ✅**（均 11-06 复采，机器侧原始输出已回执） |
| 2 | Surface 三仓 `status --short` **全空** + `HEAD == origin/main ==` 钉版 tip | ✅ 22:4x：三仓 `dirty=0`、`lag=0(remote=…)` 对远端 main 实算 |
| 3 | planetx 全局开关 `false`（工作区与 HEAD 双视角） | 四机全 ✅（`dirty=0` ⇒ 工作区 == HEAD） |
| 4 | SG `/health` 仍 `eb7b258` @ `stack-v0.1.17`，`ETHOS Parity Probe` 绿 | ✅ 22:4x 四机均采到 `eb7b258/stack-v0.1.17` |

**复扫要点**

- **执行结果（2026-11-06 23:2x）**：四机（Dell / Mac / Surface / szpeter-Win）用同一账号
  `mp-devtools@local.test` 各跑一次 `scripts/ethos-same-sub.py`，四值全等
  `9ee721d3-7fbe-4bfc-8776-6fce3a52f901`，`bridge_http` / `circle_http` 全 200 ⇒ **四机 PASS，
  该列由 `NOT COVERED` 翻 PASS**。汇总见 `results/thomas-same-sub-summary-2026-11-06.md`。
- 采集器（v3）**只验仓**，不验身份；`NOT COVERED` 这一列翻 PASS 靠的是**同一 sub 在各端一致**，不是 `lag=0`。
- **端点已探明（2026-11-06 22:5x）**：身份不在 `/v1/ethos/*`（该前缀不存在；`GET /v1/endpoints` 也证实无 parity 路由）。链路是 `POST /v1/auth/login` → `POST /v1/auth/bridge {"target":"circle"}`（Bearer looma JWT）→ `GET https://circle.genz.ltd/circle/api/me`（Bearer circle_token）。四机同账号各跑一次 `scripts/ethos-same-sub.py`，比对 `login_user_id` / `jwt_sub` / `principal_sub` / `circle_sub` **四值各自全等**。
- **`kernel_hash` 不能由各端取（原表述错误，已更正）**：它是 `sha256(ETHOS_AUTH_SECRET)[:16]`，只在 kernel 容器内现算（`.github/workflows/diag-ethos-parity.yml` 的 `kernel_hash=${H2}`），**由 SG 侧统一给出**（当前 `bd0c7fdd52b45965`），不参与四机采集。各机只负责 `sub`。
- 任一端 `sub` 不同 → 记 `sub-mismatch` 并停在那一端查身份映射（`email_hash` → `users.supabase_uid` → looma user_id），**不许**用「都能登录」代替。
- 复扫前**不要把 planetx 的联调 patch `git apply` 回去**（`true` 会造成假同账），也不要在四机同时开联调环境。


## 七、文件清单（真源在仓内）

| 文件 | 作用 |
|---|---|
| `four-machine-sg017-align.md` | 本文件（仓根）：金标准 + 判据 + 四机表 |
| `scripts/align-collect.sh` | **v3** bash 采集器（macOS bash 3.2 / Linux / Git Bash）｜`3202761e…` |
| `scripts/align-collect.ps1` | **v3** Windows 采集器（PS 5.1+）｜`11b1bb41…` |
| `scripts/four-machine-handoff-pack.dell.md` | 交接包：两个采集器完整源码内联 + sha256 + 合并指令 + 验证记录 |
| `.gitattributes`（仓根） | `*.sh` / `*.ps1` / 交接包 `eol=lf`，保证跨机 sha256 可复现 |

**权威来源**：GenzLTD/docs `main@e1b6dea`。合并链：#52（v2 进仓，`d22a653`）→ #54（v3 修 docs#53 两处 P1，`e1b6dea`）。
合后核 hash：`3202761e51b91953b18588773c3efdf81e22a5a633b90c046e1e26d9b408f23c` / `11b1bb4186e5beee72ffa1a8383523331b2113d3816ce761f6005e6c4bb8c906`（main blob 与盘上文件均已实测一致）。

> **踩坑留档（2026-11-05 23:4x）**：Dell 会话目录里的 `align-collect.{sh,ps1}` 一度还是 **v2**（`50a5f40d…` / `c0ec1144…`，6784/6476 B），与仓内 v3（9756/9056 B）同名不同内容——按路径取「本机副本」会直接采到错版本。已用 `docs-work@e1b6dea` 覆盖为 v3 并复核 hash。**各机一律 `git -C <docs> pull --ff-only` 后从 `scripts/` 取，跑前先核 hash。**
