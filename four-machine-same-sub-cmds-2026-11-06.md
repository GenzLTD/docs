# 四机「同 sub」复扫 · 命令卡（2026-11-06 22:5x）

上一轮四机对拍验的是**仓**（`lag=0` + 开关 `false`），四机已全绿。这一轮验的是**身份**：
同一账号从四台机进来，身份层给的 `sub` 是否同一个。`NOT COVERED` 这一列只有这轮过了才能翻。

## 一、端点已探明（不是猜的）

| 环节 | 端点 | 实测 |
|---|---|---|
| 登录 | `POST /v1/auth/login` `{email,password}` | 返 `access_token`(looma JWT, `iss=looma`, `sub=users.id`) + `user.id` |
| 跨面桥 | `POST /v1/auth/bridge` `{"target":"circle"}` + `Bearer <looma JWT>` | 200 返 `sub`(=principal_sub) / `user_id` / `circle_token`；**假 token 实测 401**，说明确实验签 |
| kernel 回显 | `GET https://circle.genz.ltd/circle/api/me` + `Bearer <circle_token>` | 匿名 401 `unauthorized: missing token` |
| 路由清单 | `GET https://api.genz.ltd/v1/endpoints` | 200，34 组；**无** `/v1/ethos/*`、**无** parity 路由 |

**重要更正**：`kernel_hash` **不是任何 API 字段**。它是 `sha256(ETHOS_AUTH_SECRET)[:16]`，只在 kernel 容器里现算
（见 `vultr-main/.github/workflows/diag-ethos-parity.yml` 的 `kernel_hash=${H2}`）。所以「各机取 sub 与 kernel_hash」
这句在四机上执行不了——**各机只取 `sub`，`kernel_hash` 由 SG 侧统一给出（当前 `bd0c7fdd52b45965`）**。

## 二、采集器

`scripts/ethos-same-sub.py`（零依赖，只用标准库；不打印密码/完整 token/密钥）。

```bash
# 取到脚本（docs 克隆后）
git -C <docs> pull --ff-only
ls <docs>/scripts/ethos-same-sub.py
```

## 三、四机命令（每机一条，同账号）

### 3.0 统一账号（2026-11-06 23:0x 已就绪）

四机必须用**同一个账号**，否则比出来的 `sub` 不同是必然的、无意义。

- 账号：`mp-devtools@local.test`（专用测试号，`tier=free`）
- 来源：本机 `POST /v1/auth/register` 新建。**首次 login 返回 401 说明生产库原本没有这个号**
  （`.test` 是保留测试域，它只存在于本地 devtools）；register 返回 201 即创建成功
- 密码：**不写入仓库**，由负责人在四机侧逐台手工输入（脚本交互提示，不回显）
- Dell 已跑通并二次复核，基线 `users.id = 9ee721d3-7fbe-4bfc-8776-6fce3a52f901`（见
  `results-same-sub-dell-2026-11-06.md`）

### 3.1 命令

**统一姿势：脚本自己问密码**（交互输入不回显、不进 shell 历史）。四机只差 `--entry` 标签和脚本路径。

> ⚠️ **Windows 上不要用 `export` / `read -rsp`** —— 那是 bash 语法，PowerShell 会报
> `无法将"export"项识别为 cmdlet`。Windows 用下面第三条。

**Mac / Linux（bash / zsh）**

```bash
python3 ~/Projects/docs/scripts/ethos-same-sub.py --entry "Mac/web"
# 提示 ETHOS email: → 输入账号；password (不回显): → 输入密码
```

**Windows（Surface / szpeter，PowerShell）**

```powershell
python  C:\Users\<你>\thomas-sim\docs\scripts\ethos-same-sub.py --entry "Surface/wechat"
```

若脚本路径不在 docs 克隆里，就指到你本地实际位置，例如
`C:\Users\szben\thomas-sim-docs\scripts\ethos-same-sub.py`。

**无人值守 / 已有环境变量时（CI 或已 `$env:` 设好）**

```powershell
# PowerShell
$env:ETHOS_EMAIL = 'same-account@example.com'
$env:ETHOS_PASSWORD = '<密码>'      # 注意：明文会留在 PSReadLine 历史，交互模式不必设
python <docs>\scripts\ethos-same-sub.py --entry "Surface/wechat"
```

```bash
# bash
ETHOS_EMAIL='same-account@example.com' ETHOS_PASSWORD='<密码>' \
  python3 <docs>/scripts/ethos-same-sub.py --entry "Dell/web"
```

**Dell（本机，交叉验证）**

Dell 的 `python` / `python3` 走 ServBay shim（`D:\ServBay\bin\python.cmd` → `packages\python\current\python.exe`），
而 `current` 是**空目录**，直接敲 `python` 会报 `Python executable not found for version 'current'`。
用真实解释器绝对路径：

```powershell
python  →  & 'D:\ServBay\packages\python\3.12\python.exe'
& 'D:\ServBay\packages\python\3.12\python.exe' C:\Users\dell\WorkBuddy\2026-10-26-22-39-41\ethos-same-sub.py --entry "Dell/web"
```

（另一个可用解释器：`C:\Users\dell\.workbuddy\binaries\python\versions\3.13.12\python.exe`，3.13.14）

### 各端真实入口（微信 / 华为）怎么跑

微信小程序、华为端拿不到邮箱密码，用 **token 模式**：登录后从客户端取 `access_token`，
粘进 `ETHOS_TOKEN` 即可（脚本自动跳过 login、只走 bridge + kernel）。

```powershell
$env:ETHOS_TOKEN = 'eyJ...'      # 从小程序 storage / 浏览器 localStorage 复制
python <docs>\scripts\ethos-same-sub.py --entry "Surface/wechat"
```

```bash
ETHOS_TOKEN='eyJ...' python3 <docs>/scripts/ethos-same-sub.py --entry "szpeter/huawei"
```

## 四、贴回格式（整段，别改写）

```text
entry=<机器/入口>  base=https://api.genz.ltd
login_http=200  login_user_id=<...>
jwt_sub=<...>  jwt_iss=looma  jwt_aud=<...>  exp_in=<...>
bridge_http=200  principal_sub=<...>  bridge_user_id=<...>
circle_http=200  circle_sub=<...>
verdict=<PASS|PARTIAL:...|FAIL:...>
```

## 五、判据（我这侧汇总用）

**Dell 基线（四机须全部等于此值）**：`9ee721d3-7fbe-4bfc-8776-6fce3a52f901`

| 判定 | 条件 |
|---|---|
| **同 sub** | 四机的 `login_user_id`、`jwt_sub`、`principal_sub`、`circle_sub` **四值各自全等**且都等于上面基线 |
| **sub-mismatch** | 任一值跨机不等 → 停在那台查映射链（`email_hash` → `users.supabase_uid` → `users.id`），不许用「都能登录」代替 |
| **bridge-501** | 后端没配 `ETHOS_AUTH_SECRET` → 跨面链不通，属环境问题不是身份问题，先补齐再复扫 |
| **bridge-401** | token 被拒 → 不是同账号/已过期/密钥漂移，先重登 |

## 六、已知限制

- **Windows 与 bash 命令不能混用**（2026-11-06 实测踩坑）：在 PowerShell 里粘 `export ETHOS_EMAIL=...` 报
  `无法将"export"项识别为 cmdlet`，随后 `read -rsp` 也会失败并把 shell 卡在 `InputObject[0]:` 提示。
  → 已改为脚本内建交互（`getpass`），Windows/macOS 同一条 `python <脚本> --entry "..."`
- **`python` 命令本身可能是坏的**（Dell 实测）：ServBay 的 shim 指向空目录
  `D:\ServBay\packages\python\current\`，敲 `python` 直接报 `Python executable not found for version 'current'`。
  跑前先 `python -V`；不通就换绝对路径（`D:\ServBay\packages\python\3.12\python.exe`）。
  四机都建议先验一次解释器，别把「解释器缺失」误判成「脚本挂了」。
- 同一组校验值只证明「同账号在四机 → 同一 principal」，**不证明**不同 provider（微信 vs 邮箱）会合并到同一 principal。
  后者要各端分别用 token 模式跑，再看 `principal_sub` 是否相同——这才是跨 provider 的真考点。
- 生产账号会写 `login` 审计，属正常；脚本不注册、不改资料、不写业务表。
- 不要在四机同时开本地联调栈再跑，那会连到各自本地库，`sub` 必然不同（假不同账）。
- 假账号实测：`login_http=401 login_err=unauthorized`（说明端点在验密码，不是空壳）；假 token 走 bridge 得 401（在验签）。

## 七、四机进度（滚动更新）

| 机器 | 时间 | `login_user_id` | `principal_sub` | `circle_sub` | verdict | 回执 |
|---|---|---|---|---|---|---|
| Dell | 23:1x | `9ee721d3-…f901` | 同 | 同 | PASS | `results/thomas-same-sub-dell-2026-11-06.md` |
| szpeter-Win | 23:1x | `9ee721d3-…f901` | 同 | 同 | PASS | `results/thomas-same-sub-szpeter-2026-11-06.md` |
| Surface | 23:2x | `9ee721d3-…f901` | 同 | 同 | PASS | `results/thomas-same-sub-surface-2026-11-06.md` |
| Mac | 23:2x | `9ee721d3-…f901` | 同 | 同 | PASS¹ | `results/thomas-same-sub-mac-2026-11-06.md` |

¹ Mac 首跑 `verdict=PARTIAL:bridge-0`（`_ssl.c:1112 handshake timed out`，TLS 握手 20s 未完成），
原样重跑即 `PASS`。两份输出都留档，未删。`bridge_http=0` 是**连不上**，不是 401 / 501。

**四机齐，`同 sub 复扫` 由 `NOT COVERED` 翻 PASS**。四个值（`login_user_id` / `jwt_sub` /
`principal_sub` / `circle_sub`）跨四机全等 = `9ee721d3-7fbe-4bfc-8776-6fce3a52f901`，
`bridge_http` / `circle_http` 均 200。汇总见 `results/thomas-same-sub-summary-2026-11-06.md`。

**各机解释器**：Dell 用 `D:\ServBay\packages\python\3.12\python.exe`（唯一踩到 ServBay shim 空 `current` 的机器）、
szpeter-Win / Surface 的 `python` 直接可用、Mac 用 Homebrew `python3`（系统自带 3.9.6 不可用）。

**仍未覆盖**：跨 provider（邮箱 vs 微信 vs 华为）是否合并到同一 principal。本轮四机都用邮箱密码，只证「同账号跨机同账」。
