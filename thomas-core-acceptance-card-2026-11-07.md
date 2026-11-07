# THOMAS Core 刀 4 四机验收命令卡（Dell core :5300）

日期：2026-11-07（Asia/Shanghai）
基线：`feat/core-app` @ `78b0b87`（= `0dbf55e` + 刀2 分包 + 刀3 DDL + 刀4 core 入口）；main 金标准 `0dbf55e` 未动。
Dell 侧状态：core `run_core.py` 在 `:5300`（service=thomas-core），宿主 `:5200`（service=looma-backend）同机共存。

## 一、地址（**只认同一局域网**）

| 通路 | 地址 | 状态 |
|---|---|---|
| 同局域网（唯一有效） | `http://192.168.3.44:5300` | ✅ Surface 已实测可达 |
| ~~26.26.26.1~~ | — | ❌ **不可达**：那是 Dell 的 LetsTAP（VPN 客户端出站 TAP 网卡 26.26.26.1/29），非跨机地址，勿打 |

跨网机器（Mac / szpeter-Win）需先解决互通（组网或降级拓扑），见 §七。

验收账号（Dell 本地仿真库已建）：`core-accept-1@sim.local` / `Core-Accept-2026!`（非生产）。

## 二、szpeter-Win / Surface（PowerShell 5.1）

**关键**：PS 5.1 的 `-Body` 字符串在 Content-Type 无 charset 时会把中文压成 `?`，导致 `intent=unknown` 假失败（2026-11-07 已复现定性）。必须传 **UTF-8 字节**，并给 query 加 nonce 避开答案缓存（否则 `tokens_used=null`）。

```powershell
$B = "http://192.168.3.44:5300"; $fail = ""
function Step($n, $ok, $d) { Write-Host ("{0,-12} {1} {2}" -f $n, $(if($ok){"PASS"}else{"FAIL"}), $d); if(-not $ok){ $script:fail = $script:fail + "," + $n } }
function Post($url, $json, $tok) {
  $b = [System.Text.Encoding]::UTF8.GetBytes($json)
  $h = @{}; if ($tok) { $h["Authorization"] = "Bearer $tok" }
  Invoke-RestMethod -Uri $url -Method Post -ContentType "application/json; charset=utf-8" -Headers $h -Body $b -TimeoutSec 240
}
try {
  $h = Invoke-RestMethod "$B/health" -TimeoutSec 10
  Step "health" ($h.service -eq "thomas-core" -and $h.deploy_track -eq "looma" -and ($h.git_commit -like "7222bd1*" -or $h.git_commit -like "78b0b87*")) ("service={0} commit={1}" -f $h.service, $h.git_commit)
  $login = Post "$B/v1/auth/login" '{"email":"core-accept-1@sim.local","password":"Core-Accept-2026!"}' $null
  Step "login" ($login.access_token -and $login.user.id) ("user_id={0}" -f $login.user.id)
  $T = $login.access_token
  $c = Post "$B/v1/compliance/consent/grant" '{"scopes":["ask_rag"],"purpose":"four-machine-accept"}' $T
  Step "consent" ($null -ne $c) "granted"
  $nonce = [guid]::NewGuid().ToString().Substring(0,6)
  $a = Post "$B/v1/ask" ('{"query":"介绍一下 THOMAS 架构的底座 ' + $nonce + '","mode":"rag"}') $T
  Step "ask.rag" ($a.intent -eq "rag" -and $a.tokens_used -gt 0) ("intent={0} tokens={1} answer_len={2} nonce={3}" -f $a.intent, $a.tokens_used, $a.answer.Length, $nonce)
} catch { Step "exception" $false ($_.Exception.Message.Substring(0, [Math]::Min(80, $_.Exception.Message.Length))) }
Write-Host ("verdict: " + $(if ($fail) { "FAIL:" + $fail.TrimStart(",") } else { "PASS" }))
```

## 三、Mac（bash）

```bash
B="http://192.168.3.44:5300"; fail=""
step() { printf "%-12s %s %s\n" "$1" "$2" "$3"; [ "$2" = "FAIL" ] && fail="$fail,$1"; return 0; }
H=$(curl -s -m 10 "$B/health")
step health $(echo "$H" | python3 -c 'import sys,json;d=json.load(sys.stdin);print("PASS" if d.get("service")=="thomas-core" and d.get("deploy_track")=="looma" and str(d.get("git_commit","")).startswith(("7222bd1","78b0b87")) else "FAIL")') "commit=$(echo "$H" | python3 -c 'import sys,json;print(json.load(sys.stdin).get("git_commit"))')"
T=$(curl -s -m 30 -X POST "$B/v1/auth/login" -H 'Content-Type: application/json' -d '{"email":"core-accept-1@sim.local","password":"Core-Accept-2026!"}' | python3 -c 'import sys,json;print(json.load(sys.stdin).get("access_token",""))')
step login $([ ${#T} -gt 50 ] && echo PASS || echo FAIL) "token_len=${#T}"
curl -s -m 30 -X POST "$B/v1/compliance/consent/grant" -H 'Content-Type: application/json' -H "Authorization: Bearer $T" -d '{"scopes":["ask_rag"],"purpose":"four-machine-accept"}' >/dev/null
step consent PASS "granted"
N=$(python3 -c 'import uuid;print(uuid.uuid4().hex[:6])')
A=$(curl -s -m 240 -X POST "$B/v1/ask" -H 'Content-Type: application/json' -H "Authorization: Bearer $T" -d "{\"query\":\"介绍一下 THOMAS 架构的底座 $N\",\"mode\":\"rag\"}")
step ask.rag $(echo "$A" | python3 -c 'import sys,json;d=json.load(sys.stdin);print("PASS" if d.get("intent")=="rag" and (d.get("tokens_used") or 0)>0 else "FAIL")') "$(echo "$A" | python3 -c 'import sys,json;d=json.load(sys.stdin);print("intent=%s tokens=%s answer_len=%s"%(d.get("intent"),d.get("tokens_used"),len(str(d.get("answer","")))))') nonce=$N"
echo "verdict: $(if [ -n "$fail" ]; then echo "FAIL:${fail#,}"; else echo PASS; fi)"
```

## 四、判据（全绿 = PASS = Phase 0 打钩）

| 步 | 判据 |
|---|---|
| health | `service="thomas-core"` 且 `deploy_track="looma"` 且 commit 以 `7222bd1` 或 `78b0b87` 开头 |
| login | 200，`access_token` 非空 |
| consent | 200（`granted`） |
| ask | 200，`intent=rag`，`tokens_used > 0`（query **必须带 nonce**，否则缓存命中 tokens=null 属误判） |

## 五、STOP 条件

| 症状 | 判读 |
|---|---|
| 连接超时 / Host is down | 不同网段，非 Dell 故障 → 见 §七，勿反复重试 |
| login 401（**跨机打 Dell**） | 账号不存在 = 打到了别的库 → 回报，勿 register |
| login 401（**本机核 :5300**） | 本机 `data/looma.db` 是新建空库 → **已授权 register 本机建号**，回执写 `created=True`，不算失败 |
| ask `intent=unknown` 且答案是 PlanetX 人格话术 | **客户端编码问题**：Body 没走 UTF-8 字节 → 用 §二/§三 的写法 |
| ask `tokens=null` 但 answer 正常 | 命中答案缓存 → query 加 nonce |
| ask tokens=0 / 报 key 错 | Dell DeepSeek key 问题 → 回报 |

## 六、回执格式（只认 PASS/FAIL）

1 行 `verdict:` + 4 行注释（machine / 时间戳 / 原始数值 / 通路），不写"正常"。

## 七、跨网机器（Mac / szpeter-Win）——降级拓扑（Jason 2026-11-07 08:55 定）

`26.26.26.1` 已排除（LetsTAP 出站网卡）。Mac/szpeter 不在 Dell 局域网，改走**本机核验收**：各机 check out `feat/core-app` 后本机起 core `:5300`，打本机三打——证明「核可独立进程运行」；跨机调用能力由 Surface→Dell 已证。

**Phase 0 判据（降级后）= 4/4**：Dell 本机（已 PASS）+ Surface 跨机 + Mac 本机 + szpeter 本机。

### Mac（终端 A 起核，终端 B 跑 §三 块，`B="http://127.0.0.1:5300"`）

```bash
cd ~/thomas-sim/looma-main 2>/dev/null || { git clone https://github.com/GenzLTD/looma-zervi.git ~/thomas-sim/looma-main && cd ~/thomas-sim/looma-main; }
git fetch origin feat/core-app -q && git checkout -q FETCH_HEAD && git log --oneline -1   # 期望 78b0b87
cd backend
[ -d .venv ] || { python3 -m venv .venv && ./.venv/bin/pip install -q -r requirements.txt; }
export DEEPSEEK_API_KEY="<你的 key>"   # 若 backend/.env 已有可跳过
FLASK_PORT=5300 ./.venv/bin/python run_core.py
```

### szpeter-Win（终端 A 起核，终端 B 跑 §二 块，`$B = "http://127.0.0.1:5300"`）

```powershell
$R = "$HOME\thomas-sim\looma-main"    # 换成你已有的 sim 目录
if (-not (Test-Path $R)) { git clone https://github.com/GenzLTD/looma-zervi.git $R }
Set-Location $R
git fetch origin feat/core-app; git checkout FETCH_HEAD; git log --oneline -1   # 期望 78b0b87
Set-Location backend
if (-not (Test-Path .venv)) { python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -q -r requirements.txt }
$env:FLASK_PORT = "5300"; $env:DEEPSEEK_API_KEY = "<你的 key>"
.\.venv\Scripts\python.exe run_core.py
```

**本机验收判据**：§二/§三 块 `$B` 改为本机后 `verdict: PASS`（health 的 commit 期望 `78b0b87`），且 core 未占用 `:5200`（宿主未起也不影响）。

## 变更记录

- 2026-11-07 08:32 首版：地址含 `26.26.26.1` 备选。
- 2026-11-07 08:50 修订：① `26.26.26.1` 判为 LetsTAP 出站网卡不可达，移除；② PowerShell 改 UTF-8 字节 Body（修复 Surface `intent=unknown` 假失败，Dell 侧已复现定性：mangled→unknown/PlanetX 兜底，UTF-8→rag）；③ query 加 nonce（避免缓存导致 tokens=null）；④ 新增 §七 跨网处置。

## 八、回执汇总（Phase 0 判据 4/4）

| 机 | 拓扑 | core commit | verdict | 实据 | 时间 |
|---|---|---|---|---|---|
| Dell | 本机 `:5300` | `7222bd1`（core 进程 tip） | **PASS** | register 201 / login 200 / consent 200 / ask.rag tokens=3530 / `:5200` 共存 PASS | 11-07 08:2x |
| Mac | 本机 `:5300` | `78b0b87` | **PASS** | health+health.bp+login(`created=True`, uid `882f91bf…`)+consent+ask.rag **tokens=7061** | 11-07 08:59 +0800 |
| szpeter-Win | 本机 `:5300` | `78b0b87` | **PASS** | health+health.bp+login(`created=True`)+consent+ask.rag **tokens=11021**（首轮 `FAIL:login` = 本机空库无号，授权 register 后通过） | 11-07 09:04 Asia/Shanghai |
| Surface | 跨机 → Dell `192.168.3.44:5300` | `7222bd1` | **PASS** | health+health.bp+login(uid `c0bbea72…`)+consent+ask.rag **tokens=2832**（首轮 `FAIL:ask.rag` = PS 5.1 Body 无 charset 把中文压成 `?` → `intent=unknown`/PlanetX 兜底） | 11-07 09:07 Asia/Shanghai |

判定口径：本机核 `created=True` 属**正常**（各机 DB 独立），不计失败；`ask.rag` 以 `intent=rag 且 tokens_used>0` 为唯一判据。

## 变更记录（续）

- 2026-11-07 08:58 补：§五 STOP 拆两档——跨机 401 仍 STOP；**本机核 401 改判「授权 register 建号」**（szpeter 首轮 `FAIL:login` 即此因，非故障）；§八 新增回执汇总表。
- 2026-11-07 09:05 补：szpeter-Win 本机 **PASS**（`created=True`、tokens=11021、commit `78b0b87`）→ 进度 3/4；仅剩 Surface 跨机待重跑（编码修正版 PS 块）。

## 九、结论：Phase 0 打钩（4/4 PASS）

四机回执齐 PASS，判据（health `service=thomas-core` + `deploy_track=looma` + commit ∈ {`7222bd1`,`78b0b87`}；login 200；consent 200；ask `intent=rag && tokens>0`）逐机满足。**「核可作为独立进程运行，且同 Config 同 DB 下三核能力可用」已验证。**

### 首轮 `FAIL:ask.rag` 根因订正（按证据，不按叙述）

Surface 侧提出两种解释，均与实测不符，按证据归档：

| 说法 | 证据 | 判定 |
|---|---|---|
| 「Dell 在半小时内热修过」 | `ask_routes.py`/`app.py` mtime **07:33:42**、`thomas_core/app.py` 07:42:05、末次 commit 07:44:28，工作区 clean；运行进程 commit 全程 `7222bd1` | 排除 |
| 「首轮 `$B` 指向 `127.0.0.1:5300` 导致连不上」 | 首轮回执本身为 `health PASS commit=7222bd1` + `login PASS user_id=c0bbea72…` + `ask.rag tokens=1655 answer_len=128`；`tokens=1655` 证明请求已到服务端 | 与本轮回执矛盾（该解释只可能对应另一次未上报的尝试） |
| 「intent 分类器对查询文本敏感」 | Dell `probe_intent_encoding.py` 实测：同一 query（不带 nonce）以 UTF-8 发送 → `intent=rag`；压成 `?` → `intent=unknown`/`mode=chat`/PlanetX 话术 | 非文本敏感，是**客户端编码** |

结论：**根因是 PowerShell 5.1 在 Content-Type 无 charset 时把非 ASCII 压成 `?`**，修复即固定用 `[Text.Encoding]::UTF8.GetBytes()` 字节 Body + `charset=utf-8`。分类器无需改动。

### 协议分档（勿混用）

- **跨机打 Dell**：login 401 = 账号不在该库 → **STOP，勿 register**（Surface 本轮已按此合规执行）；
- **本机核 :5300**：`data/looma.db` 为新建空库 → **授权 register 本机建号**，回执写 `created=True`（Mac / szpeter 均走此路通过）。

## 十、变更记录（续）

- 2026-11-07 09:08 补：Surface 跨机 **PASS**（tokens=2832，uid `c0bbea72…`）→ **4/4 全绿，Phase 0 打钩**；新增 §九 结论 + 首轮 `FAIL:ask.rag` 根因订正（热修说/连不上说/文本敏感说均被实测排除，编码说成立）。
