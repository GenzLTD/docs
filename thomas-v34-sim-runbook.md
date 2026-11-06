---
title: THOMAS v3.4 本地仿真 · 四机复跑手册（v2 · 接收方版）
date: 2026-11-06
bases: looma `0dbf55e` / Vultr `eb7b258` / gfcc `1474d37`
scope: Slice B（认账认人 + 协议）+ Slice D（内网调用 + principal_sub==id）
verdict_rule: 校验器 `verdict: PASS` 且烟测 exit 0 才算 PASS；口头 PASS、二手转述不采信
---

# 0. 接收方行动卡（先读这 40 行，别读全文）

**你要做什么**：在你自己的机器上跑两条命令，把输出贴回来。

**前置**（5 分钟自检）：

| 项 | 要求 | 没有会怎样 |
| --- | --- | --- |
| Python | ≥ 3.10（`python3 -V` / `python -V`） | 装不了，先装 |
| git | 任意版本，且本机已登录 `GenzLTD` 私有仓凭据 | 克隆失败 |
| 磁盘 | 约 2 GB | 装到一半失败 |
| DeepSeek key | **可选**。有 key → 能出完整 PASS；没 key → 只能出 `PARTIAL`（Slice B） | 不出完整 PASS |

**两条命令**（完整版，复制即用）：

```bash
# ① 准备（克隆钉版 + 生成 .env + 装依赖 + 建库，约 5 分钟）
python3 <到本文件的 docs 仓>/scripts/thomas-sim-bootstrap.py

# ② 校验（另开一个终端先起服务，再回来跑这个）
python3 <docs>/scripts/thomas-sim-verify.py --backend ~/thomas-sim/looma-main/backend
```

Windows 把 `python3` 换成 `python`，路径换 `C:\...`。**没有 key 就在②末尾加 `--no-llm`**。

**零风险声明**（这是可以不问就直接跑的原因）：不碰 SG / 天翼线上、不碰你现有工作树、不用生产密钥、不推任何分支；所有产物都在 `~/thomas-sim`，删掉即还原。

**三条停止条件**（遇到就停，别硬修）：

1. 克隆后 `git -C looma-main rev-parse --short HEAD` 不是 `0dbf55e` → 报「钉版漂移」；
2. 5200 端口被占 → 换 `FLASK_PORT=5210`，校验器加 `--base-url http://127.0.0.1:5210`；
3. `pip install` 报缺轮子 → 换 Python 3.12 重来，别在 3.13 上硬怼。

**贴回来什么**（只贴这两种，别只贴结论）：

```
机器：<华为 / Mac / Surface / szpeter-Win>   OS：<...>   Python：<...>
--- bootstrap 末 5 行 ---
--- verify 完整输出（含 verdict 行）---
```

> 上一版（v1）就是少了这块：只写了「判据 + 七步」，读的人不知道自己是接收方、不知道没 key 也能跑、也不知道跑完交什么——所以收到文档没动手，是文档的问题。

# 1. 一条命令准备（bootstrap 做什么）

```bash
python3 scripts/thomas-sim-bootstrap.py [--dir D:\sim] [--pin 0dbf55e]
```

它按序做五件事，任一步失败即停并打印 `[bootstrap] FAIL: 原因`（退出码 1/2）：

| 步 | 动作 | 产物 |
| --- | --- | --- |
| 1 | `git clone --depth 1` looma-zervi，核 HEAD == `0dbf55e` | `~/thomas-sim/looma-main` |
| 2 | 从 `.env.example` 生成 `.env`：`SECRET_KEY`/`JWT_SECRET`/`SUPABASE_JWT_SECRET` 随机；`WECHAT_DEV_MODE=true`、`PAYMENT_STUB_MODE=true`、`LLM_PROVIDER_ORDER=deepseek,ollama`；`DEEPSEEK_API_KEY=` 留空 | `backend/.env`（gitignore 内） |
| 3 | `venv` + `pip install -r requirements.txt`（约 3 分钟） | `backend/.venv` |
| 4 | 一次性建库：`test_client().get('/health')` 触发 `init_schema` | `backend/data/looma.db` |
| 5 | `git clone --depth 1` docs 仓（校验器真源） | `~/thomas-sim/docs` |

跑完会打印**你接下来要做的两步**（填 key 的行号、起服务命令、校验命令），照抄即可。

常用开关：`--skip-install`（只克隆+配 .env）、`--no-db`、`--skip-docs`、`--dir <路径>`。

# 2. 一条命令校验

先起服务（**第二个终端**，别 nohup）：

```bash
cd ~/thomas-sim/looma-main/backend && .venv/bin/python run.py      # Windows: .venv\Scripts\python run.py
```

再回第一个终端：

```bash
~/thomas-sim/looma-main/backend/.venv/bin/python ~/thomas-sim/docs/scripts/thomas-sim-verify.py \
  --backend ~/thomas-sim/looma-main/backend \
  --base-url http://127.0.0.1:5200
```

无 key：末尾加 `--no-llm`（跳过 consent/ask，输出 `verdict: PARTIAL:B-only`，**不算 PASS**）。

校验器只用标准库，不依赖 curl/jq，Windows 与 macOS 行为一致。它会打印 10 行表格：

```
health.status              PASS 200
health.deploy_track        PASS looma
health.git_commit          PASS 0dbf55e（期望 0dbf55e…）
health.llm                 PASS deepseek configured=True
token.sign                 PASS len=651 email=sim.<hostname>@sim.local
auth.profile               PASS status=200
consent.grant              PASS status=200
ask.rag                    PASS status=200 intent=rag tokens=2108 answer_len=213 2.2s
ledger.id==principal_sub   PASS id=8871061e-… principal_sub=8871061e-…
ledger.binding             PASS supabase_uid=… email_hash=…
verdict: PASS
```

# 3. 什么算 PASS（6 条，缺一不算）

| # | 判据 | 证据行 |
| --- | --- | --- |
| 1 | `/health` 200，`deploy_track=looma`、`git_commit` 以钉版 sha 开头、`llm_configured=true`、`llm_provider=deepseek` | `health.*` 四行 |
| 2 | 本地 HS256 代签成功（不碰 Supabase 云） | `token.sign` |
| 3 | `/v1/auth/profile` 200 | `auth.profile` |
| 4 | `/v1/compliance/consent/grant` 200 | `consent.grant` |
| 5 | `/v1/ask` 200 且 **`intent=rag`** 且 **`tokens_used>0`** 且 answer 非空 | `ask.rag`（自动加 nonce 破缓存） |
| 6 | `users.id == principal_sub`，`supabase_uid`/`email_hash` 非空 | `ledger.*` 两行 |

外加 `scripts/smoke_servbay_money_identity.py` **exit 0**（认账认人 8 项：register 201 → order 201 stub → notify 200 → tier=supporter → 冲突 openid 409 `ambiguous_subject` → purge 后 users_left=0）。

三种合法结论，**只认这三种**：

| 输出 | 含义 | 能不能算完成 |
| --- | --- | --- |
| `verdict: PASS` + 烟测 exit 0 | Slice B + D 全通 | ✅ 算 |
| `verdict: PARTIAL:B-only` | 只验了 B（无 key / 无外网） | ⚠️ 半程，需注明原因 |
| `verdict: FAIL:<项>` | 具体哪项失败 | ❌ 不算，贴原始输出 |

# 4. 钉版核对（跑前 5 秒）

```bash
gh api repos/GenzLTD/looma-zervi/git/refs/heads/main --jq .object.sha    # 0dbf55e…
gh api repos/GenzLTD/Vultr-Genzltd/git/refs/heads/main --jq .object.sha  # eb7b258…
gh api repos/GenzLTD/gfcc/git/refs/heads/main --jq .object.sha           # 1474d37…
```

任一漂移 → 停，报「金标准已漂移，需重钉」，**不要自行改手册**。

# 5. 附录 A · 手工路径（bootstrap 不可用时）

```bash
mkdir -p ~/thomas-sim && cd ~/thomas-sim
git clone --depth 1 https://github.com/GenzLTD/looma-zervi.git looma-main
git -C looma-main rev-parse --short HEAD        # 须 0dbf55e
cd looma-main/backend

# 生成 .env（同 bootstrap 逻辑；也可手抄 .env.example 后改 6 行）
python3 - <<'PY'
import secrets, pathlib, re
src = pathlib.Path(".env.example").read_text(encoding="utf-8")
ov = {"SECRET_KEY": secrets.token_hex(32), "JWT_SECRET": secrets.token_hex(32),
      "SUPABASE_JWT_SECRET": secrets.token_hex(32), "WECHAT_DEV_MODE": "true",
      "PAYMENT_STUB_MODE": "true", "LLM_PROVIDER_ORDER": "deepseek,ollama",
      "DEEPSEEK_API_KEY": ""}
out = []
for line in src.splitlines():
    m = re.match(r"^([A-Z0-9_]+)=", line)
    out.append("%s=%s" % (m.group(1), ov.pop(m.group(1))) if m and m.group(1) in ov else line)
out += ["%s=%s" % (k, v) for k, v in ov.items()]
pathlib.Path(".env").write_text("\n".join(out) + "\n", encoding="utf-8")
PY
git check-ignore -v .env        # 必须命中，否则停

python3 -m venv .venv && .venv/bin/python -m pip install -q -U pip
.venv/bin/python -m pip install -r requirements.txt

# 建库（必须先建库，再跑烟测）
.venv/bin/python -c "from src.app import create_app; a=create_app('development'); print('health', a.test_client().get('/health').status_code)"
.venv/bin/python scripts/smoke_servbay_money_identity.py; echo "EXIT=$?"
```

Windows：`.venv\Scripts\python`，其余同。

# 6. 已知坑（18 条，都是实测踩过的）

| # | 现象 | 真因 / 处置 |
| --- | --- | --- |
| 1 | 烟测 `exit 2`「库文件不存在」 | 没先建库；先跑一次性建库那条 |
| 2 | `/ask` 秒回、`tokens_used=0` | 命中 `greeting`/`job_match` **模板意图**，没走 LLM；换 query 命中 `rag` |
| 3 | 同一 query 二跑 `tokens_used=None` | **答案缓存命中**（不是失败）；校验器默认给 query 加随机 nonce，别用 `--no-nonce` |
| 4 | `/ask` 403 `consent_required` | 合规闸生效（**设计如此**）；先 `grant {"scopes":["ask_rag"]}` |
| 5 | 找不到 `/v1/consent/grant` | 真实路径 `/v1/compliance/consent/grant` |
| 6 | 同 query 耗时 2s vs 46s | 模型与 `top_k` 差异，**不作判据**；只认 `intent` + `tokens>0` |
| 7 | `pip install` 报缺轮子 | Python 3.13 兼容问题，换 3.12 venv |
| 8 | Mac `timeout: command not found` | bash 3.2 无 GNU 工具；本流程不依赖 |
| 9 | PowerShell 用 `&&` 报错 | 5.1 不支持；分步执行或 `;` |
| 10 | 校验器报「backend 目录不对」 | 路径要指到 `looma-main/backend`（含 `src/`），不是仓根 |
| 11 | 校验器报「本地代签失败」 | 用了系统 python 而非 venv 的解释器 |
| 12 | `pip` 只有 20–50 kB/s、装 140 个依赖要一小时 | shell 里带了本地代理（如 `127.0.0.1:61060`）；`unset` 代理变量后换镜像（`-i https://pypi.tuna.tsinghua.edu.cn/simple`）可到 1.4–6.6 MB/s，全程约 15 分钟 |
| 13 | bootstrap 克隆出的 `docs/` 里脚本 sha256 对不上金标准 | Windows `core.autocrlf=true` 把 `*.py` 转 CRLF；临时用 `git -c core.autocrlf=false clone`，或用 `tr -d '\r'` 剥离行尾后再算哈希，证明「= 金标准值、同一 commit」再跑。回执须报 **clone 后实际 sha256**；只写一句「内容一样」不采信 |
| 14 | macOS 上 `python3 -V` 是 3.9.6，跑不起来 | 系统自带 `python3`（3.9.6）低于 ≥3.10 要求；**用 `python3.12`（Homebrew）跑 bootstrap 并建 venv**，例：`/opt/homebrew/bin/python3.12 scripts/thomas-sim-bootstrap.py`。建完的 venv 里 `python -V` 应为 3.12 |
| 15 | bootstrap 第二次 clone `docs` 失败：`HTTP2 framing layer` / `443` 超时 | 网络抖动，与钉版无关；**不要重跑整个 bootstrap**（会重装依赖）。用 `--skip-docs` 跳过克隆，并把它指向一份已核对过同 commit 的 `docs/` 副本 |
| 16 | `.env` 里 key 那行是空的，但 `health.llm` 报 `configured=True` | `app.py` 的 `has_deepseek` 先读 `app.config` 再读 **`os.getenv("DEEPSEEK_API_KEY")`** ⇒ key 来自 shell 环境变量。此时**不必加 `--no-llm`**：用 `printenv DEEPSEEK_API_KEY` 确认非空后就跑完整校验。反过来说，`configured=True` 只说明「有值」，**不等于 key 可用**——能不能通仍只看 `ask.rag` 是否 `tokens>0`。实测：Mac 首跑按空 `.env` 加了 `--no-llm` → `PARTIAL:B-only`；确认 env 有值后去掉，**10/10 PASS（tokens=6882）** |
| 17 | 同一台机二次跑，`ledger.binding` 里 `supabase_uid` 变了（`sim-23e6…` → `sim-c8e9…`），`users.id` 没变 | **不是故障**：校验器每次随机生成 `sub`，按 email 命中同一行后**覆盖**绑定。所以复跑安全，但也说明 `supabase_uid` **不能当稳定主键**——账本主键是 `principal_sub`（= `users.id`） |
| 18 | `ask.rag` FAIL，但 `tokens` 上万、`answer` 只有十几个字 | 上游**返回了错误正文**（本例 DeepSeek `402 Payment Required`，answer=`知识库检索失败，请稍后再试`）。**是余额/凭证问题，不是代码问题**；换一把有额度的 key 即 PASS。判据别只看 `tokens>0`，`answer_len` 也要看 |

# 7. 复跑禁令

1. **不许口头 PASS / 二手转述**：只认 `verdict:` 行 + 烟测 `EXIT=` 行，缺一不算。
2. `.env` 永不提交；DeepSeek key 只在本机，不进聊天记录、不进 PR。
3. 仿真目录与联调工作树**物理隔离**（别在 `C:\ServBay\www\*`、`~/THOMAS/*` 里跑）；跑完可整目录删。
4. 不要 `git stash`、不要 `git add .`、不要 commit 到 main。
5. 不要把 `planetx` 联调 patch apply 回来（开关 `true` 会造出假同账）。
6. 本手册只覆盖 Slice B/D；Docker 五服务（`gfcc-kernel` 按 SOURCE.json 构建）是第二刀，另开文档。

# 8. 结果回填表

| 机 | 系统 | Python | bootstrap | 烟测 | verify | ask（intent / tokens / 耗时） | 备注 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dell | Win11 | 3.13.14 | ✅ 手工路径 | ✅ 8/8 | ✅ PASS 10/10 | rag / 1812–45912 / 1.9–46s | 连跑两次均 PASS |
| Mac（Jason's MacBook Air） | macOS 26.7.2 / arm64 | 3.12.13（Homebrew；系统 `python3`=3.9.6 不可用） | ✅ 钉版 `0dbf55e`；首次 clone docs 被 GitHub 443 打断 → 用同 commit `9400f6b` 的已有副本补上（`--skip-docs`） | 未报 | ✅ PASS 10/10 | rag / 6882 / 6.9s | 首跑误加 `--no-llm` 得 PARTIAL；按坑 16 去掉后 10/10 升 PASS（key 来自 shell env，未写入 `.env`） |
| Surface（host `szben`，回执自标「zervi」） | Win11 10.0.26300 | 3.13.14 | ✅ 钉版 `0dbf55e`；pip 走镜像 + `--skip-install` 补完 | 未报（待补） | ✅ PASS 10/10 | rag / 35873 / 36.6s | 完整 10 行输出已贴回；docs 副本被转 CRLF → `tr -d '\r'` 还原 `27ce911c` 后跑校验（内容零漂移）；服务仍开在 `:5200` |
| szpeter-Win（路径 `C:\Users\HUAWEI\`，疑与「华为机」同机，待确认） | Win11 10.0.26300 | 3.13.13 | ✅ 钉版 `0dbf55e`；exit 0，db 960 KB | 未做（待补） | ✅ PASS 10/10（**首跑 FAIL:ask.rag**） | rag / 6451 / 6.5s | 首跑自有 key 撞 DeepSeek **402 余额不足**（`tokens=10575` 但 `answer_len=13`）；换 `looma-zervi/backend/.env` 的 key 复跑 PASS。回执已归档 `results/thomas-sim-szpeter-2026-11-06.md`（#62） |
| 华为机（矩阵行待确认） | | | | | | | 若与 szpeter-Win 同机（其回执 workdir 为 `C:\Users\HUAWEI\`），此行应删并把结论并入上一行；待确认 |

# 9. 与四机对拍的关系

对拍（`four-machine-sg017-align.md`）验的是**仓库与 SG 版本同账**；本手册验的是**这台机器能否本地把 Slice B/D 跑实**。两者独立：对拍 PASS ≠ 仿真 PASS。仿真结果只回填 §8，不并入对拍矩阵。
