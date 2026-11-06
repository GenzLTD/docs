# THOMAS 同 sub 复扫 · Surface 回执（2026-11-06）

> 只记录身份层四值比对，不含密码、完整 token、密钥。结论只认 `verdict:`。

## ① 机器 / OS / 解释器

- 机器：Surface（host `ZERVI`，用户会话 `C:\Users\szben`）
- OS：Windows 11（10.0.26300）
- 解释器：`python`（本机可用，**未**触发 Dell 那台的 ServBay shim 故障）
- docs：`C:\Users\szben\thomas-sim-docs`

## ② 账号

- `ETHOS_EMAIL = mp-devtools@local.test`（与 Dell / szpeter 同一个测试号）
- 密码交互输入，未落盘

## ③ 完整输出（原样）

```text
entry=Surface/web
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

## ④ 与 Dell 基线比对

| 字段 | Dell | Surface | 结论 |
| --- | --- | --- | --- |
| `login_user_id` | `9ee721d3-…f901` | `9ee721d3-…f901` | 相同 |
| `jwt_sub` | 同 | 同 | 相同 |
| `principal_sub` | 同 | 同 | 相同 |
| `circle_sub` | 同 | 同 | 相同 |
| `bridge_http` / `circle_http` | 200 / 200 | 200 / 200 | 三层全通 |

除 `entry` 标签外，与 Dell、szpeter 两台的回执逐字段一致。

## ⑤ 结论

```text
verdict=PASS   # Surface 单机自证：四值全等，且等于 Dell 基线
```

## ⑥ 坑

无。本机 `python` 可用。

> 备注：Surface 这台在**四机对拍**那轮曾长期处于「未采证」（dirty / 缺四连空 status），
> 11-06 22:4x 已改判 PASS（PR #64）。本轮同 sub 是独立验证，与其历史状态无冲突。
