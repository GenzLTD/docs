# THOMAS 同 sub 复扫 · 四机汇总（2026-11-06）

> 结论只认 `verdict:`。本文件汇总四台机器的**身份层**一致性，不含密码、完整 token、密钥。

## 一、结论

```text
verdict=PASS
四机（Dell / Mac / Surface / szpeter-Win）用同一账号 mp-devtools@local.test 登录，
login_user_id = jwt_sub = principal_sub = circle_sub = 9ee721d3-7fbe-4bfc-8776-6fce3a52f901
```

`同 sub 复扫` 列此前为 `NOT COVERED`，本轮**齐四机后翻 PASS**。

## 二、四机明细

| 机器 | host | 跑的时间 | `login_user_id` | `jwt_sub` | `principal_sub` | `circle_sub` | bridge / circle | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dell | DESKTOP-BD4LHNQ | 23:1x | `9ee721d3-…f901` | 同 | 同 | 同 | 200 / 200 | PASS |
| szpeter-Win | SZPETER | 23:1x | `9ee721d3-…f901` | 同 | 同 | 同 | 200 / 200 | PASS |
| Surface | ZERVI | 23:2x | `9ee721d3-…f901` | 同 | 同 | 同 | 200 / 200 | PASS |
| Mac | JasondeMacBook-Air.local | 23:2x | `9ee721d3-…f901` | 同 | 同 | 同 | 200 / 200 | PASS（首跑 `PARTIAL:bridge-0` 网络超时，重跑通过） |

Dell 额外跑了二次（`entry=Dell/web-run2`），`users.id` 不变 ⇒ 与坑 17（随机 `supabase_uid`
覆盖面 `users.id`）不同，本次是稳定主键。

## 三、链路判读

| 环节 | 四机结果 | 含义 |
| --- | --- | --- |
| `POST /v1/auth/login` | 全 200，`iss=looma`，`exp_in≈86400s` | 邮箱密码路径通，JWT `sub` = `users.id` |
| `POST /v1/auth/bridge {target:circle}` | 全 200（**无 501、无 401**） | 后端已配 `ETHOS_AUTH_SECRET`，跨面代签可用；四机均验签通过 |
| `GET circle.genz.ltd/circle/api/me` | 全 200 | `circle_token` 被 kernel 接受，回显 `sub` 与 `principal_sub` 一致 |
| 四值跨机比对 | 全等 | 同一账号从四个入口进来，身份层给出同一主键 |

## 四、这轮证明了什么 / 没证明什么

| 已证明 | 未证明 |
| --- | --- |
| 同一邮箱账号，从四台不同机器 → 同一个 `users.id` / `principal_sub` / `circle_sub` | 微信 / 华为入口登录是否合并到同一 principal（**跨 provider**） |
| 跨面桥（looma JWT → circle JWT）在四机的网络路径上都可用 | `kernel_hash` 各端一致性（该值只在 kernel 容器内可得，由 SG 侧给出 `bd0c7fdd52b45965`） |

跨 provider 的做法：各端用 token 模式（`ETHOS_TOKEN`）各跑一次，再比 `principal_sub`。
**这是下一个独立考点，不在本轮范围。**

## 五、账号说明

- 账号：`mp-devtools@local.test`（`tier=free`），密码不入仓
- 来源：首次 login 返 401，`POST /v1/auth/register` 返 **201** ⇒ 生产库原本无此用户；
  `.test` 为保留测试域，该号只存在于本地 devtools 侧
- 用途：仅用于身份层比对，不承载业务数据。如需清理，当前**没有**删号 / 改密 API，只能走 DB

## 六、回执索引

| 机器 | 文件 |
| --- | --- |
| Dell | `results/thomas-same-sub-dell-2026-11-06.md` |
| szpeter-Win | `results/thomas-same-sub-szpeter-2026-11-06.md` |
| Surface | `results/thomas-same-sub-surface-2026-11-06.md` |
| Mac | `results/thomas-same-sub-mac-2026-11-06.md` |

## 七、本轮踩到的坑

| 现象 | 真因 / 处置 |
| --- | --- |
| `mp-devtools@local.test` 登录 401 | 账号在生产不存在（register 201 证实）；`login()` 对「不存在 / 无密码 / 密码错」统一 401，接口层不可区分 |
| Dell `python` 报 `Python executable not found for version 'current'` | ServBay shim 指向空的 `packages\python\current`；改用 `packages\python\3.12\python.exe`（3.12.10） |
| Mac 首跑 `bridge_http=0` handshake timeout | 瞬时 TLS 抖动，非 401/501；原样重跑即通 |
| PowerShell 不认 `export` / `read -rsp` | bash 语法；脚本已内建 `getpass` 交互，四机同一条命令 |
