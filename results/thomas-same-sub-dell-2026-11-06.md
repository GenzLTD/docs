# THOMAS 同 sub 复扫 · Dell 回执（2026-11-06）

> 本文件只记录**身份层**四值比对，不含任何密码、完整 token、密钥。
> 结论只认最后一行 `verdict:`，中间项照原样贴。

## ① 机器 / OS / 解释器

- 机器：Dell（host `DESKTOP-BD4LHNQ`）
- OS：Windows 11
- 解释器：`D:\ServBay\packages\python\3.12\python.exe` = **Python 3.12.10**
  （注：`python` / `python3` 这两个 shim 已失效，见 ⑥）
- 网络：直连 `https://api.genz.ltd`

## ② 账号

- `ETHOS_EMAIL = mp-devtools@local.test`
- 账号来源：本机用 `POST /v1/auth/register` 新建（首次 login 返回 401 ⇒ 生产库原本**不存在**该账号；
  register 返回 **201** ⇒ 已创建，`tier=free`）
- 不使用现网真实账号；本例为专用测试号

## ③ 脚本与版本

- 脚本：`ethos-same-sub.py`，sha256 前 16 位 `cc7e9933d4d524af`（= docs main，逐字节相同）
- 关键义：脚本内建交互取密码（`getpass`），不打印密码、token 只显示长度与前缀 6 位
- `kernel_hash` 不由本端计算（它是 `sha256(ETHOS_AUTH_SECRET)[:16]`，只在 kernel 容器内可得）

## ④ 完整输出（首跑，原样）

```text
entry=Dell/web
base=https://api.genz.ltd
login_http=200
login_user_id=9ee721d3-7fbe-4bfc-8776-6fce3a52f901
jwt_sub=9ee721d3-7fbe-4bfc-8776-6fce3a52f901
jwt_iss=looma
jwt_aud=-
exp_in=86399s
bridge_http=200
principal_sub=9ee721d3-7fbe-4bfc-8776-6fce3a52f901
bridge_user_id=9ee721d3-7fbe-4bfc-8776-6fce3a52f901
circle_http=200
circle_sub=9ee721d3-7fbe-4bfc-8776-6fce3a52f901
verdict=PASS
```

## ⑤ 二次跑（验证 `users.id` 稳定性）

```text
entry=Dell/web-run2
login_user_id=9ee721d3-7fbe-4bfc-8776-6fce3a52f901
principal_sub=9ee721d3-7fbe-4bfc-8776-6fce3a52f901
circle_sub=9ee721d3-7fbe-4bfc-8776-6fce3a52f901
verdict=PASS
```

两次 `users.id` 相同 ⇒ 与坑 17（随机 `supabase_uid` 覆盖 `users.id`）不同，本次是稳定主键。

## ⑥ 链路判读

| 环节 | 结果 | 含义 |
| --- | --- | --- |
| `POST /v1/auth/login` | 200，`sub=users.id` | 邮箱密码路径通；`iss=looma`、`exp_in≈86400s` |
| `POST /v1/auth/bridge {target:circle}` | 200（**非 501**） | 后端已配 `ETHOS_AUTH_SECRET`，跨面代签可用 |
| `GET circle.genz.ltd/circle/api/me` | 200 | `circle_token` 被 kernel 接受 |
| 四值比对 | 全等 | `login_user_id` = `jwt_sub` = `principal_sub` = `circle_sub` |

## ⑦ 环境坑（本机）

| 现象 | 真因 / 处置 |
| --- | --- |
| `python --version` → `Python executable not found for version 'current'` | ServBay shim `D:\ServBay\bin\python.cmd` 指向 `packages\python\current\`，该目录为空。改用 `packages\python\3.12\python.exe` |
| PowerShell 里 `export ...` / `read -rsp` 报「不是 cmdlet」 | bash 语法，Windows 不适用；已改为脚本内建交互 |
| `mp-devtools@local.test` 首次 login 401 | 该号只存在于本地 devtools，生产库无此用户；register 201 后即通 |

## ⑧ 结论

```text
verdict=PASS   # Dell 单机自证：四值全等
```

四机比对需另三机用同一账号各跑一次后汇总；本文件不代表四机结论。
