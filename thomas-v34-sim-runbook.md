---
title: THOMAS v3.4 本地仿真 · 四机复跑手册（v1）
date: 2026-11-06
bases: looma `0dbf55e` / Vultr `eb7b258` / gfcc `1474d37`
scope: Slice B（认账认人 + 协议）+ Slice D（内网调用 + principal_sub==id）
verdict_rule: 校验器 `verdict: PASS` 且烟测 exit 0 才算 PASS；口头 PASS 不采信
---

# 0. 这份手册干什么

把 Dell 2026-11-06 的单机实测（`szbolent-thomas-v34-local-sim`）固化成**任意一台机器可复跑**的流程：每台机自建目录、自填自己那行结果。

**不涉及**：SG/天翼线上、Docker 全栈 compose（第二刀）、多租户博客（绿野无代码）。

## 什么算 PASS（6 条，缺一不算）

| # | 判据 | 证据 |
| --- | --- | --- |
| 1 | `/health` 200 且 `deploy_track=looma`、`git_commit` 以钉版 sha 开头 | 校验器 `health.*` 四项 |
| 2 | 本地 HS256 代签成功（不碰 Supabase 云） | `token.sign` |
| 3 | `/v1/auth/profile` 200（身份落库） | `auth.profile` |
| 4 | `/v1/compliance/consent/grant` 200（合规闸放行） | `consent.grant` |
| 5 | `/v1/ask` 200 且 **`intent=rag` 且 `tokens_used>0`** 且 answer 非空 | `ask.rag`（校验器自动加 nonce 破答案缓存） |
| 6 | SQLite `users.id == principal_sub`，且 `supabase_uid`/`email_hash` 非空 | `ledger.*` |

外加 `scripts/smoke_servbay_money_identity.py` **exit 0**（认账认人 8 项）。

# 1. 钉版与前置

```bash
# 三仓钉版（漂了就别跑，先报「金标准已漂移」）
gh api repos/GenzLTD/looma-zervi/git/refs/heads/main --jq .object.sha      # 0dbf55e…
gh api repos/GenzLTD/Vultr-Genzltd/git/refs/heads/main --jq .object.sha    # eb7b258…
gh api repos/GenzLTD/gfcc/git/refs/heads/main --jq .object.sha             # 1474d37…
```

每台机需要：**Python ≥3.10**、**git**（`GenzLTD/*` 是私有仓，需本机已有 GitHub 凭据）、**一个 DeepSeek key**（只验第 5 条需要；烟测不需要）、约 2 GB 磁盘（venv 约 700 MB）。

> 本手册与校验器合并前，`main` 上可能还没有；此时把 `scripts/thomas-sim-verify.py` 的地址换成分支 `docs/thomas-sim-runbook`（`git clone -b docs/thomas-sim-runbook --depth 1 ...`）。

# 2. 工作目录（各机自定，*务必新建*）

| 机 | 建议目录 |
| --- | --- |
| Mac | `~/thomas-sim` |
| Surface / szpeter-Win | `C:\ServBay\tmp\thomas-sim`（或任意非工作树路径） |
| Dell | `C:\Users\dell\WorkBuddy\2026-10-26-22-39-41\tmp-archv3`（已跑） |

**硬禁令**：① 不要在任何现有工作树里跑（`C:\ServBay\www\*`、`~/THOMAS/*` 是联调仓，脏了会污染对拍）；② 不要 `git stash`；③ 不要 `git add .`；④ 不要动 `F:\GenzLTD_org_backup_github\*`。

# 3. 步骤（按序，别跳）

## Step 1 · 取钉版代码

```bash
# bash（macOS / Linux / Git Bash）
mkdir -p ~/thomas-sim && cd ~/thomas-sim
git clone --depth 1 https://github.com/GenzLTD/looma-zervi.git looma-main
git -C looma-main rev-parse --short HEAD        # 须 0dbf55e
```

```powershell
# PowerShell 5.1+（Surface / szpeter-Win）
New-Item -ItemType Directory -Force C:\ServBay\tmp\thomas-sim | Out-Null
Set-Location C:\ServBay\tmp\thomas-sim
git clone --depth 1 https://github.com/GenzLTD/looma-zervi.git looma-main
git -C looma-main rev-parse --short HEAD        # 须 0dbf55e
```

> git_commit 不是 `0dbf55e` → 停，报「钉版漂移」，别继续。

## Step 2 · 生成 `.env`（随机密钥本机生成，DeepSeek 留空自己填）

在 `looma-main/backend` 里跑这段（两端通用，只依赖 Python）：

```bash
cd ~/thomas-sim/looma-main/backend
python3 - <<'PY'
import secrets, pathlib, re
src = pathlib.Path(".env.example").read_text(encoding="utf-8")
ov = {
  "SECRET_KEY": secrets.token_hex(32),
  "JWT_SECRET": secrets.token_hex(32),
  "SUPABASE_JWT_SECRET": secrets.token_hex(32),   # 本地 HS256 闭环，不需要 Supabase 云
  "WECHAT_DEV_MODE": "true",
  "PAYMENT_STUB_MODE": "true",
  "LLM_PROVIDER_ORDER": "deepseek,ollama",
  "DEEPSEEK_API_KEY": "",                          # ← 你自己贴 sk-…
}
out = []
for line in src.splitlines():
    m = re.match(r"^([A-Z0-9_]+)=", line)
    if m and m.group(1) in ov:
        out.append("%s=%s" % (m.group(1), ov.pop(m.group(1))))
    else:
        out.append(line)
out += ["%s=%s" % (k, v) for k, v in ov.items()]
pathlib.Path(".env").write_text("\n".join(out) + "\n", encoding="utf-8")
print("env written, key left empty for you to fill")
PY
git check-ignore -v .env        # 必须命中 .gitignore，否则停
```

然后**自己**编辑 `.env`，把 `DEEPSEEK_API_KEY=` 后面贴上 key（别贴进聊天/别提交）。

## Step 3 · venv + 依赖

```bash
# macOS / Linux
python3 -m venv .venv && .venv/bin/python -m pip install -q -U pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -V
```

```powershell
# Windows
python -m venv .venv
.venv\Scripts\python -m pip install -q -U pip
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -V
```

> 装不上先看 Python 版本：**3.13 缺某个轮子就换 3.12 venv**，别硬怼（Dell 在 3.13.14 上是全绿的，但不保证每台机同理）。

## Step 4 · 一次性建库（**顺序关键**）

```bash
# macOS / Linux
.venv/bin/python -c "from src.app import create_app; a=create_app('development'); print('health', a.test_client().get('/health').status_code)"
# Windows: 换成 .venv\Scripts\python
```

首请求触发 `before_request → init_schema`，产出 `data/looma.db`（约 960 KB）。出现一条 `Pre-migration ALTER TABLE users ... no such table` 是**新库正常噪声**。

## Step 5 · 认账认人烟测（期望 exit 0，PASS 8/8）

```bash
.venv/bin/python scripts/smoke_servbay_money_identity.py; echo "EXIT=$?"    # Windows 用 .venv\Scripts\python
```

> ⚠️ **必须先 Step 4 再跑这步**。库不存在时脚本直接 `exit 2` 并打印「库文件不存在」——这是 Dell 首版文档的顺序错误，已在此纠正。

## Step 6 · 起后端

开**第二个终端**（前台跑，别 nohup）：

```bash
cd ~/thomas-sim/looma-main/backend && .venv/bin/python run.py
```

`FLASK_PORT` 被占就 `FLASK_PORT=5210 .venv/bin/python run.py`（Windows：`$env:FLASK_PORT=5210; .venv\Scripts\python run.py`）。

冒烟确认：`curl -s http://127.0.0.1:5200/health`（Windows 用 `Invoke-RestMethod http://127.0.0.1:5200/health`，**PowerShell 的 curl 是 Invoke-WebRequest 别名**）。

## Step 7 · 跑校验器（一锤定音）

```bash
# 从 docs 仓取脚本（真源，别用别处副本）；注意用 venv 的 python，系统 python3 缺依赖
git clone --depth 1 https://github.com/GenzLTD/docs.git ~/thomas-sim/docs
~/thomas-sim/looma-main/backend/.venv/bin/python \
  ~/thomas-sim/docs/scripts/thomas-sim-verify.py \
  --backend ~/thomas-sim/looma-main/backend \
  --base-url http://127.0.0.1:5200
```

```powershell
git clone --depth 1 https://github.com/GenzLTD/docs.git C:\ServBay\tmp\thomas-sim\docs
Set-Location C:\ServBay\tmp\thomas-sim\looma-main\backend
.venv\Scripts\python C:\ServBay\tmp\thomas-sim\docs\scripts\thomas-sim-verify.py `
  --backend C:\ServBay\tmp\thomas-sim\looma-main\backend `
  --base-url http://127.0.0.1:5200
```

期望末行 `verdict: PASS`（10 项全 PASS）。把**完整输出**贴回来，不要只贴结论。

# 4. 结果回填表

| 机 | 系统 | Python | 依赖 | 烟测 | 校验器 | ask（intent / tokens / 耗时） | 备注 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dell（已完成） | Win11 | 3.13.14 | ✅ 3m11s | ✅ 8/8 | ✅ PASS 10/10 | rag / 2128–45912 / 2.2–46s | 首次建库 983 KB |
| Mac | | | | | | | |
| Surface | | | | | | | |
| szpeter-Win | | | | | | | |

# 5. 已知坑（Dell 实测踩过）

| # | 现象 | 真因 / 处置 |
| --- | --- | --- |
| 1 | 烟测 `exit 2`「库文件不存在」 | 没先建库；按 Step 4 顺序来 |
| 2 | `/ask` 秒回、`tokens_used=0` | 命中 `greeting`/`job_match` **模板意图**，没走 LLM；换 query 命中 `rag` |
| 3 | `/ask` 403 `consent_required` | 合规闸生效（**设计如此**）；先 `POST /v1/compliance/consent/grant {"scopes":["ask_rag"]}` |
| 4 | 找不到 `/v1/consent/grant` | 真实路径是 `/v1/compliance/consent/grant` |
| 5 | 同一 query 耗时 2s vs 46s | 模型与 `top_k` 导致，**不作判据**；只认 `intent` + `tokens>0` |
| 6 | `pip install` 报缺轮子 | Python 3.13 兼容问题，换 3.12 venv |
| 7 | Mac `timeout: command not found` | bash 3.2 无 GNU 工具，本流程不依赖 |
| 8 | PowerShell 用 `&&` 报错 | 5.1 不支持，分步执行或 `;` |
| 9 | 同一 query 第二次跑 `tokens_used=None` | **答案缓存命中**（不是失败）；校验器默认给 query 加随机后缀，别用 `--no-nonce` 复跑 |
| 10 | 校验器报「backend 目录不对」 | 路径要指到 `looma-main/backend`（含 `src/`），不是仓根 |

# 6. 复跑禁令

1. **不许口头 PASS**：只认校验器 `verdict: PASS` + 烟测 `EXIT=0`，缺一即不算。
2. `.env` 永不提交；DeepSeek key 只在本机，不进聊天记录、不进 PR。
3. 仿真目录与联调工作树**物理隔离**；跑完可整目录删，零污染。
4. 不要 apply `planetx` 联调 patch 到仿真目录（开关 `true` 会造出假同账）。
5. 本手册只覆盖 Slice B/D；Docker 五服务（含 `gfcc-kernel` 按 SOURCE.json 构建）是第二刀，另开文档。

# 7. 与四机对拍的关系

对拍（`four-machine-sg017-align.md`）验的是**仓库与 SG 版本同账**；本手册验的是**每台机能否本地把蓝图 Slice B/D 跑实**。两者独立：对拍 PASS 不代表仿真 PASS，反之亦然。仿真结果回填 §4 表即可，不并入对拍矩阵。
