# THOMAS Core 刀 4 四机验收命令卡（Dell core :5300）

日期：2026-11-07（Asia/Shanghai）
基线：`feat/core-app` @ `78b0b87`（= `0dbf55e` + 刀2 分包 + 刀3 DDL + 刀4 core 入口）；main 金标准 `0dbf55e` 未动。
Dell 侧状态：core `run_core.py` 已在 `:5300` 运行（service=thomas-core），宿主 `:5200`（service=looma-backend）同机共存。

## 一、地址（按网络择一）

| 通路 | 地址 | 适用 |
|---|---|---|
| 同局域网 | `http://192.168.3.44:5300` | 与 Dell 同一路由器（首选） |
| VPN 虚拟网卡 | `http://26.26.26.1:5300` | Dell 的 26.26.26.x 网卡可见时 |

验收账号（已建， Dell 本地库）：`core-accept-1@sim.local` / `Core-Accept-2026!`（仅本地仿真库，非生产）。

## 二、szpeter-Win / Surface（PowerShell）

```powershell
$B = "http://192.168.3.44:5300"   # 打不通换 26.26.26.1
# 1) health：期望 service=thomas-core, deploy_track=looma, git_commit=7222bd1, llm_configured=True
(Invoke-WebRequest "$B/health" -UseBasicParsing).Content
# 2) login：期望 200 且 access_token 非空
$login = Invoke-RestMethod -Uri "$B/v1/auth/login" -Method Post -ContentType "application/json" `
  -Body '{"email":"core-accept-1@sim.local","password":"Core-Accept-2026!"}'
$login | ConvertTo-Json -Depth 4
$T = $login.access_token
# 3) consent：期望 200 granted
Invoke-RestMethod -Uri "$B/v1/compliance/consent/grant" -Method Post -ContentType "application/json" `
  -Headers @{Authorization="Bearer $T"} -Body '{"scopes":["ask_rag"],"purpose":"four-machine-accept"}'
# 4) ask：期望 200 intent=rag tokens>0 answer 非空
$ask = Invoke-RestMethod -Uri "$B/v1/ask" -Method Post -ContentType "application/json" `
  -Headers @{Authorization="Bearer $T"} -Body '{"query":"介绍一下 THOMAS 架构的底座","mode":"rag"}'
$ask | ConvertTo-Json -Depth 4
# 5) 宿主共存探针（可选）：期望 service=looma-backend
(Invoke-WebRequest "http://192.168.3.44:5200/health" -UseBasicParsing).Content
```

## 三、Mac（bash）

```bash
B="http://192.168.3.44:5300"   # 打不通换 26.26.26.1
# 1) health
curl -s -m 10 "$B/health"
# 2) login（200 且 access_token 非空）
T=$(curl -s -m 10 -X POST "$B/v1/auth/login" -H 'Content-Type: application/json' \
  -d '{"email":"core-accept-1@sim.local","password":"Core-Accept-2026!"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
echo "token_len=${#T}"
# 3) consent（200）
curl -s -m 10 -X POST "$B/v1/compliance/consent/grant" -H 'Content-Type: application/json' \
  -H "Authorization: Bearer $T" -d '{"scopes":["ask_rag"],"purpose":"four-machine-accept"}'
# 4) ask（200 intent=rag tokens>0）
curl -s -m 240 -X POST "$B/v1/ask" -H 'Content-Type: application/json' \
  -H "Authorization: Bearer $T" -d '{"query":"介绍一下 THOMAS 架构的底座","mode":"rag"}' | python3 -c 'import sys,json;d=json.load(sys.stdin);print("intent=%s tokens=%s answer_len=%s"%(d.get("intent"),d.get("tokens_used"),len(str(d.get("answer","")))))'
# 5) 宿主共存探针（可选）：service=looma-backend
curl -s -m 10 "http://192.168.3.44:5200/health"
```

## 四、判据（全绿 = 刀 4 验收 PASS = Phase 0 打钩）

| 步 | 判据 |
|---|---|
| health | `service="thomas-core"` 且 `deploy_track="looma"` 且 `git_commit` 以 `7222bd1` 或 `78b0b87` 开头（分支 tip 演进，两值均认） |
| login | HTTP 200，`access_token` 非空 |
| consent | HTTP 200 |
| ask | HTTP 200，`intent=rag`，`tokens_used > 0` |
| 共存探针 | `:5200/health` → `service="looma-backend"` |

## 五、STOP 条件（命中即停、贴回执、勿自行修）

| 症状 | 判读 |
|---|---|
| 连接拒绝 / 超时 | Dell 防火墙未放行 5300 或跨网段不可达 → 回报，Dell 侧处理 |
| login 401 | 账号不存在（库不对）→ 回报，勿 register（避免污染采证库） |
| ask 403 consent_required | consent 步骤没生效 → 贴 consent 原始回执 |
| ask tokens_used=null/0 | Dell DeepSeek key 问题 → 回报 |

## 六、回执格式（沿用四机纪律）

1 行表格 + 4 行注释（machine / verdict / 四值 / 时间戳），tokens 与 answer_len 必报原始值，不写"正常"。
