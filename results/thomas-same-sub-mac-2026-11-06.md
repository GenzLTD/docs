# THOMAS 同 sub 复扫 · Mac 回执（2026-11-06）

> 只记录身份层四值比对，不含密码、完整 token、密钥。结论只认 `verdict:`。
> 本机跑了**两次**：首跑 `PARTIAL:bridge-0`（网络层超时），重跑 `PASS`。两份原始输出都保留，不删。

## ① 机器 / OS / 解释器

- 机器：Mac（M3 Air，host `JasondeMacBook-Air.local`）
- OS：macOS 26.7.2 arm64
- shell：bash 3.2.57
- docs：`~/Projects/docs`（`git pull --ff-only` 后到 `3ba82d0`）

## ② 账号

- `ETHOS_EMAIL = mp-devtools@local.test`（与 Dell / szpeter / Surface 同一个测试号）
- 密码交互输入，未落盘

## ③ 首跑：`PARTIAL:bridge-0`（网络层，不是身份层）

```text
entry=Mac/web
base=https://api.genz.ltd
login_http=200
login_user_id=9ee721d3-7fbe-4bfc-8776-6fce3a52f901
jwt_sub=9ee721d3-7fbe-4bfc-8776-6fce3a52f901
jwt_iss=looma
jwt_aud=-
exp_in=86399s
bridge_http=0
bridge_err=URLError: <urlopen error _ssl.c:1112: The handshake operation timed out>
circle_http=SKIP(no principal_sub)
verdict=PARTIAL:bridge-0
```

判读：`bridge_http=0` 是**客户端连不上**（TLS 握手 20s 未完成），**不是** 401（token 被拒）也**不是** 501
（后端缺 `ETHOS_AUTH_SECRET`）。同一域名上一个请求 `login` 刚返 200，故 DNS / 证书 / 密钥均无问题，
属瞬时抖动。按纪律**不改判 PASS、不删原始输出**。

## ④ 重跑：`PASS`

```text
entry=Mac/web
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

## ⑤ 与 Dell 基线比对

| 字段 | Dell | Mac | 结论 |
| --- | --- | --- | --- |
| `login_user_id` | `9ee721d3-…f901` | `9ee721d3-…f901` | 相同（两次都相同） |
| `jwt_sub` | 同 | 同 | 相同 |
| `principal_sub` | 同 | 同 | 相同 |
| `circle_sub` | 同 | 同 | 相同 |

## ⑥ 结论

```text
verdict=PASS   # 含一次网络重试；首跑 PARTIAL 已存档
```

## ⑦ 坑

| 现象 | 真因 / 处置 |
| --- | --- |
| `bridge_http=0`、`_ssl.c:1112 handshake timed out` | 瞬时 TLS 握手超时（非 401/501）。原样重跑即通；若反复出现，先查 `env \| grep -i proxy` 再考虑 `--timeout 40` |
