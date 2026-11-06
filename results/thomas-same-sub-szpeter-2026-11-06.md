# THOMAS 同 sub 复扫 · szpeter-Win 回执（2026-11-06）

> 只记录身份层四值比对，不含密码、完整 token、密钥。结论只认 `verdict:`。

## ① 机器 / OS / 解释器

- 机器：szpeter-Win（host `SZPETER`，用户会话 `C:\Users\HUAWEI`）
- OS：Windows 11（10.0.26300）
- 解释器：`python`（本机可用，未触发 ServBay shim 故障）
- docs：`C:\Users\HUAWEI\thomas-sim\docs`

## ② 账号

- `ETHOS_EMAIL = mp-devtools@local.test`（与 Dell 同一个测试号）
- 密码交互输入，未落盘

## ③ 脚本

- `C:\Users\HUAWEI\thomas-sim\docs\scripts\ethos-same-sub.py`
- 版本判据：运行中出现 `ETHOS email:` / `password (不回显):` 两级交互提示 ⇒ 为含 `getpass` 的新版（旧版无交互）

## ④ 完整输出（原样）

```text
entry=szpeter/huawei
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

| 字段 | Dell | szpeter | 结论 |
| --- | --- | --- | --- |
| `login_user_id` | `9ee721d3-…f901` | `9ee721d3-…f901` | 相同 |
| `jwt_sub` | 同 | 同 | 相同 |
| `principal_sub` | 同 | 同 | 相同 |
| `circle_sub` | 同 | 同 | 相同 |
| `bridge_http` / `circle_http` | 200 / 200 | 200 / 200 | 三层全通 |

除 `entry` 标签外，与 `results/thomas-same-sub-dell-2026-11-06.md` 的记录逐字段一致。

## ⑥ 结论

```text
verdict=PASS   # szpeter 单机自证：四值全等，且等于 Dell 基线
```

## ⑦ 坑

无。本机 `python` 可用，未触发 Dell 那台的 ServBay shim 故障（`packages\python\current` 空目录）。
