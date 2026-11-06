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

**Mac / Linux**

```bash
export ETHOS_EMAIL='同一个账号@example.com'
read -rsp 'password: ' ETHOS_PASSWORD; echo; export ETHOS_PASSWORD
python3 <docs>/scripts/ethos-same-sub.py --entry "Mac/web"
```

**Windows（Surface / szpeter）**

```powershell
$env:ETHOS_EMAIL = 'same-account@example.com'
$env:ETHOS_PASSWORD = Read-Host 'password'
python <docs>\scripts\ethos-same-sub.py --entry "Surface/wechat"
```

**Dell（本机，两条都跑，交叉验证 sh 与 ps 无关）**

```bash
export ETHOS_EMAIL='...'; read -rsp 'password: ' ETHOS_PASSWORD; echo; export ETHOS_PASSWORD
python3 <docs>/scripts/ethos-same-sub.py --entry "Dell/web"
```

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

| 判定 | 条件 |
|---|---|
| **同 sub** | 四机的 `login_user_id`、`jwt_sub`、`principal_sub`、`circle_sub` **四值各自全等**，且 `jwt_sub == login_user_id`、`principal_sub == circle_sub` |
| **sub-mismatch** | 任一值跨机不等 → 停在那台查映射链（`email_hash` → `users.supabase_uid` → `users.id`），不许用「都能登录」代替 |
| **bridge-501** | 后端没配 `ETHOS_AUTH_SECRET` → 跨面链不通，属环境问题不是身份问题，先补齐再复扫 |
| **bridge-401** | token 被拒 → 不是同账号/已过期/密钥漂移，先重登 |

## 六、已知限制

- 同一组校验值只证明「同账号在四机 → 同一 principal」，**不证明**不同 provider（微信 vs 邮箱）会合并到同一 principal。
  后者要各端分别用 token 模式跑，再看 `principal_sub` 是否相同——这才是跨 provider 的真考点。
- 生产账号会写 `login` 审计，属正常；脚本不注册、不改资料、不写业务表。
- 不要在四机同时开本地联调栈再跑，那会连到各自本地库，`sub` 必然不同（假不同账）。
