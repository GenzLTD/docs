# 四机对拍资料包 · Dell 补交（align-collect v3 源码）

> 补交人：**Dell (Win11) / DESKTOP-BD4LHNQ**｜2026-11-05 13:40 CST（v2）
> **v3 更新：Win (szben) 2026-11-05 22:0x**——修 GenzLTD/docs#53 两个 P1（bash 3.2 解析失败 / 自动发现误采），Mac 侧 M3 Air 实测复现与修法验证；`.gitattributes` 钉死发布物 LF 行尾。见〇节 v3 变更表。
> 缘由：Mac 侧未收到脚本源码，`four-machine-handoff-pack.md` 缺可执行采集器。
> 本文件把**两个采集器的完整源码内联**进包——包主按第一节三条动作合并即可，不用再传附件。
> 金标准不变：SG `eb7b258 / stack-v0.1.17` · looma `0dbf55e` · planetx `ae36fce` + 开关 `false` · zervi `ce7f004`

---

## 〇、版本与校验

| 文件 | 版本 | 行 / 字节 | sha256 |
|---|---|---|---|
| `align-collect.sh` | **v3** | 180 行 / 9756 B | `3202761e51b91953b18588773c3efdf81e22a5a633b90c046e1e26d9b408f23c` |
| `align-collect.ps1` | **v3** | 194 行 / 9056 B | `11b1bb4186e5beee72ffa1a8383523331b2113d3816ce761f6005e6c4bb8c906` |
| （历史）v2 `align-collect.sh` | v2 | 141 行 / 6784 B | `50a5f40dedae6c484b1632bc6485c3b0efe637260601171eb0e0a00ee3089ce5` |
| （历史）v2 `align-collect.ps1` | v2 | 155 行 / 6476 B | `c0ec1144c1d3e1521ddc3a1d673162b03496eddf1a3b8e011fe43152e8a189e0` |

> ⚠️ **行尾口径（v3 起新增 `.gitattributes` 钉死）**：仓内 `*.sh` / `*.ps1` / 本交接包一律 **LF**（`eol=lf`），Windows checkout 不再被 autocrlf 转成 CRLF——上表 sha256 对「git 仓里的文件」「从本包抄写的代码块」都成立。若你从别处拿到 CRLF 版本，`dos2unix` 后再对哈希。

落盘后对一次 sha256。不一致＝抄写被破坏（把 CRLF 改写成 LF、或编辑器重排缩进都会不一致）。

### v3 相对 v2 的变更（修 GenzLTD/docs#53 两个 P1）

| # | 变更 | 为什么 |
|---|---|---|
| 1 | **bash 3.2 解析修复**：`find_repo` 原把 `case` 写进「管道 + head -1」的命令替换里，bash 3.2 扫描命令替换时把 case 模式的 `)` 当成命令替换的右括号 → 第 40 行 `syntax error near unexpected token ';;'`，`bash -n` 同样 exit 2、**全脚本零输出**（macOS 自带 /bin/bash 3.2.57 实测）。改为 `if [ "${u#*$pat}" != "$u" ]`（Mac 侧同机验证通过） | v2 的「兼容 bash 3.2」声明不成立；「Mac 一律用 v2、用 bash 跑」跑不通，只能 zsh 绕过 |
| 2 | **自动发现不再静默取第一**：v2 的 `find -type d` 不跟随符号链接（Mac 上仓副本常是 symlink → 一个都找不到，报 MISSING）；且 `head -1` 首命中即用（Dell 的 WorkBuddy 旧仓副本排在搜索路径第二站 → 误采）。v3 改 `find -L` 跟随符号链接，候选按路径去重后 **≠1 时打印候选清单（含 HEAD/分支/dirty）并 exit 2**，要求显式路径 | 金标准采集不能猜。docs#53 建议：「跟随符号链接，或者在命中数不等于 1 时打印候选路径并退出」——两个都做了 |
| 3 | **显式路径无效（不是 git 仓）时立即 exit 2**，不再静默回落自动发现采到别的仓（ps1：v2 的 `if (-not $Looma)` 门控使显式路径根本不进校验，v3 改无条件调用 `Pick-Repo`；sh 侧对称） | 显式路径是操作者的明确意图，拼错必须当场报错，不能悄悄采错仓 |
| 4 | ps1 补 `$HOME` 搜索根，与 sh 口径对齐（有 2 的多候选保护后加根是安全的） | 两个采集器行为一致，跨机对拍才有可比性 |

**表格行格式一字未改**：v3 只动「仓定位」段，probe / judge / 输出段与 v2 逐字节相同，已回填的机器不用重抄。

### v2 相对 v1 的变更

| # | 变更 | 为什么 |
|---|---|---|
| 1 | 去掉对 GNU `timeout` 的硬依赖（`_to()` 兼容 `timeout`/`gtimeout`/直跑） | **macOS 原生没有 `timeout`**。v1 在 Mac 上该调用 127 失败，会静默退到本地 `origin/main` 陈旧引用，远端 tip 带 `~`、lag 可能失真 |
| 2 | 行尾追加**自动 verdict**（`branch=main` + `dirty=0` + `lag=0` + `planetx gateway=false`） | 把 PASS 判据写进脚本，机械拦住"looma 在 chore 分支但 lag=0 被判 PASS"这类误判 |
| 3 | 修 ps1 的 lag 口径：`HEAD..origin/main` → `HEAD..$tip`（与 sh 对齐） | v1 在浅克隆/未 fetch 的机器上会用陈旧 ref 算 lag，得出假 `0` |
| 4 | `gh api` 两处（取 tip / compare 兜底）各加 1 次重试 | 实测过一次网络抖动：tip 静默降级成本地引用，表格行看起来照旧权威，实际是旧数据 |
| 5 | tip 降级时 lag 前缀 `~`，verdict 判 `lag-unverified(n)` | 陈旧基线算出的 lag **不能算 PASS**。降级必须显形，不能靠人盯 `remote~` 小尾巴 |

**表格行格式一字未改**（正常路径）：v1 已回填的机器不用重抄，v2 输出可与旧行逐字节对齐（Dell 实测已验）。唯一新增的 `lag=~N` 只在 **gh 不可用/网络失败** 时出现，那是"数据不可信"的信号，不是格式变更。

---

## 一、包主合并动作（三条）

1. 把第二、第三节两个代码块分别另存为 `align-collect.sh`、`align-collect.ps1`，放在 `four-machine-handoff-pack.md` 同目录（落盘后对〇节 sha256）。
2. 四机表 **Dell 行**按第四节替换（含 verdict 注释行）；其它机行不动。
3. **各机一律用 v3 且显式传路径**（docs#53-②：自动发现多候选拒绝猜，无显式路径时唯一命中才自动采用）。Mac 侧矩阵命令（M3 Air 实测路径）：

```sh
MACHINE="Mac (M3 Air)" \
  LOOMA=~/THOMAS/looma-zervi \
  PLANETX=~/Projects/planetx-miniprogram \
  ZERVI=~/Projects/zervi-rust \
  bash scripts/align-collect.sh
```

> Mac 早前跑 v1 出现 `lag=?` 或 tip 带 `~`：那是 v1 缺 `timeout` 的降级，重跑 v3 即可。
> Mac 跑 v2 出现 `bash: line 40: syntax error near unexpected token ';;'`：那是 v2 的 bash 3.2 解析缺陷（docs#53-①），v3 已修，`/bin/bash` 直跑即可，不再需要 zsh 绕过。

---

## 二、`align-collect.sh`（v3｜macOS / Linux / Git Bash / WSL）

```bash
#!/usr/bin/env bash
# align-collect.sh v3 — four-machine-sg017-align 采集器（macOS / Linux / Git Bash / WSL）
#
# 只读：不 fetch、不 checkout、不改工作区。
# 用法（推荐显式路径；自动发现只在"唯一命中"时可靠，多候选拒绝猜）：
#   MACHINE="Mac (M3 Air)" LOOMA=~/THOMAS/looma-zervi PLANETX=~/Projects/planetx-miniprogram \
#     ZERVI=~/Projects/zervi-rust bash align-collect.sh
#   bash align-collect.sh                                  # 全自动（唯一命中才采用）
#
# 输出：1 行 markdown 表格行（粘进 four-machine-sg017-align.md 第三节）
#      + 4 行 HTML 注释（自动 verdict / 判读提示 / lag 说明 / 金标准）
# v3 变更（修 docs#53 两个 P1；缺陷由 Mac 侧实测复现，修法在 /bin/bash 3.2.57 上验证通过）：
#   ① bash 3.2 解析修复：原 find_repo 把 case 写进「管道 + head -1」的命令替换里，
#      bash 3.2 扫描命令替换时把 case 模式的 ) 当成命令替换的右括号 → 第 40 行
#      syntax error near unexpected token ';;'，且 bash -n 同样 exit 2、全脚本零输出。
#      改为 if [ "${u#*$pat}" != "$u" ]（参数展开做"包含"判断，无 case 模式括号）。
#   ② 自动发现不再静默取第一：find -L 跟随符号链接（Mac 上仓副本常是 symlink，
#      v2 的 -type d 不跟随 → 一个都找不到，报 MISSING）；候选按路径去重后不等于 1 时，
#      打印候选清单（含 HEAD / 分支 / dirty）并 exit 2，要求显式路径——
#      Dell 那种"WorkBuddy 旧仓副本排在搜索路径前面被误采"的情况不再发生。
#   ③ 显式路径无效（不是 git 仓）时立即 exit 2，不再静默回落自动发现采到别的仓。
# v2 变更：① 去掉对 GNU timeout 的硬依赖（macOS 原生没有 timeout）
#          ② 行尾追加自动 verdict（branch=main + lag=0 + dirty=0 + gw=false 才算 PASS）
#          ③ 表格行格式与 v1 逐字节一致，历史回填不用重抄
#          ④ gh api 加 1 次重试（网络抖动会让 tip 静默降级到本地引用）
#          ⑤ tip 降级到本地陈旧引用时，lag 前缀 ~ 并判 lag-unverified（不拿陈旧基线当真）
# 校验：sha256 见 four-machine-handoff-pack.dell.md
set -u

MACHINE="${MACHINE:-$(hostname)}"
GOLD_LOOMA="0dbf55e"; GOLD_PLANETX="ae36fce"; GOLD_ZERVI="ce7f004"

# macOS 没有 GNU coreutils 的 timeout；有就限时，没有就直跑（gh 自身有超时）
_to() {
  local secs="$1"; shift
  if command -v timeout >/dev/null 2>&1; then timeout "$secs" "$@"
  elif command -v gtimeout >/dev/null 2>&1; then gtimeout "$secs" "$@"
  else "$@"; fi
}

# discover <url片段>：把搜索范围内 origin URL 含该片段的仓路径逐行打印。
# -L 跟随符号链接；不做 head -1（候选全集交给 pick_repo 裁决）。
discover() {
  local pat="$1" d p u
  for d in "$HOME/code" "$HOME/WorkBuddy" "$HOME/Documents" "$HOME" "/f/GenzLTD_org_backup_github"; do
    [ -d "$d" ] || continue
    find -L "$d" -maxdepth 4 -type d -name .git 2>/dev/null | sed 's#/.git$##' \
      | while read -r p; do
          [ -n "$p" ] || continue
          u=$(git -C "$p" remote get-url origin 2>/dev/null || true)
          # bash 3.2 兼容（docs#53-①）：命令替换管道里不用 case 模式，
          # 3.2 的文本扫描会把 case 模式的 ) 误判为命令替换的闭合括号。参数展开等价判断：
          if [ "${u#*$pat}" != "$u" ]; then printf '%s\n' "$p"; fi
        done
  done
}

# pick_repo <ENV名> <url片段> <展示名>：显式环境变量优先；否则自动发现。
# 副作用：设置全局 _REPO。显式路径无效 / 候选不唯一 → 打印诊断并 exit 2（顶层调用，退出有效）。
pick_repo() {
  local envname="$1" pat="$2" label="$3" cur cands n p
  cur=$(printenv "$envname" 2>/dev/null || true)
  if [ -n "$cur" ]; then
    if [ -d "$cur/.git" ]; then _REPO="$cur"; return 0; fi
    printf 'align-collect: %s 显式路径无效（不是 git 仓）：%s\n' "$label" "$cur" >&2
    printf 'align-collect: 修正 %s 后重跑；不要留空让脚本自己猜。\n' "$envname" >&2
    exit 2
  fi
  cands=$(discover "$pat" | awk 'NF && !seen[$0]++')
  n=$(printf '%s\n' "$cands" | grep -c . || true)
  if [ "$n" = "1" ]; then _REPO="$cands"; return 0; fi
  if [ "$n" = "0" ]; then _REPO=""; return 0; fi
  printf 'align-collect: %s 自动发现到 %s 个候选仓，拒绝静默取第一个（docs#53-②）。\n' "$label" "$n" >&2
  printf '%s\n' "$cands" | while read -r p; do
    [ -n "$p" ] || continue
    printf '  %s | HEAD=%s branch=%s dirty=%s\n' "$p" \
      "$(git -C "$p" rev-parse --short HEAD 2>/dev/null || echo '?')" \
      "$(git -C "$p" rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?')" \
      "$(git -C "$p" status --porcelain 2>/dev/null | wc -l | tr -d ' ')" >&2
  done
  printf 'align-collect: 请显式指定后重跑，例如 %s=<路径> bash scripts/align-collect.sh\n' "$envname" >&2
  exit 2
}

remote_tip() { # remote_tip <repo-name> -> sha7（gh 不可用时为空）
  local repo="$1" out="" i
  if command -v gh >/dev/null 2>&1; then
    for i in 1 2; do
      out=$(_to 12 gh api "repos/GenzLTD/$repo/branches/main" --jq '.commit.sha[0:7]' 2>/dev/null)
      [ -n "$out" ] && break
      sleep 0.4
    done
    [ -n "$out" ] && { printf '%s' "$out"; return; }
  fi
  printf '%s' ""
}

# probe 结果落全局：P_SHA P_BR P_DIRTY P_LAG P_ROW
probe() { # probe <path> <repo-name>
  local p="$1" repo="$2"
  P_SHA="?"; P_BR="?"; P_DIRTY="?"; P_LAG="?"; P_ROW="MISSING"
  if [ -z "$p" ] || [ ! -d "$p/.git" ]; then return; fi
  local tip mark=""
  P_SHA=$(git -C "$p" rev-parse --short HEAD 2>/dev/null || echo "?")
  P_BR=$(git -C "$p" rev-parse --abbrev-ref HEAD 2>/dev/null || echo "?")
  P_DIRTY=$(git -C "$p" status --porcelain 2>/dev/null | wc -l | tr -d ' ')
  tip=$(remote_tip "$repo")
  if [ -z "$tip" ]; then
    tip=$(git -C "$p" rev-parse --short origin/main 2>/dev/null || echo "")
    mark="~"
  fi
  if [ -n "$tip" ] && git -C "$p" cat-file -e "$tip" 2>/dev/null; then
    P_LAG=$(git -C "$p" rev-list --count "HEAD..$tip" 2>/dev/null || echo "?")
  else
    # 浅克隆 / 未 fetch 时本地算不了，退到 GitHub compare（不改本地仓库）
    local i
    for i in 1 2; do
      P_LAG=$(_to 15 gh api "repos/GenzLTD/$repo/compare/$P_SHA...main" --jq '.behind_by' 2>/dev/null)
      [ -n "$P_LAG" ] && break
      sleep 0.4
    done
    [ -n "$P_LAG" ] && P_LAG="${P_LAG}(api)" || P_LAG="?需fetch"
  fi
  # tip 来自本地陈旧引用（带 ~）时，lag 也只是"对陈旧基线"的数，标 ~ 让判读者别当真
  [ -n "$mark" ] && P_LAG="~$P_LAG"
  P_ROW="$P_SHA@$P_BR dirty=$P_DIRTY lag=$P_LAG(remote=${tip:-?}$mark)"
}

# judge <key> <row> <br> <dirty> <lag> [gw]：判成 PASS / FAIL:原因
judge() {
  local key="$1" row="$2" br="$3" dirty="$4" lag="$5" gw="${6:-false}" why=""
  [ "$row" = "MISSING" ] && { printf 'FAIL:repo-not-found'; return; }
  [ "$br" != "main" ] && why="${why}off-branch(${br});"
  [ "$dirty" != "0" ] && why="${why}dirty=${dirty};"
  case "$lag" in
    "0")  ;;
    "~"*) why="${why}lag-unverified(${lag#?});";;   # 对陈旧本地引用算出的数，不作数
    *)    why="${why}lag=${lag};";
  esac
  [ "$key" = "planetx" ] && [ "$gw" != "false" ] && why="${why}gateway=${gw};"
  if [ -z "$why" ]; then printf 'PASS'; else printf 'FAIL:%s' "${why%;}"; fi
}

pick_repo LOOMA looma-zervi looma;              LOOMA="$_REPO"
pick_repo PLANETX planetx-miniprogram planetx;  PLANETX="$_REPO"
pick_repo ZERVI zervi-rust zervi;               ZERVI="$_REPO"

probe "$LOOMA" looma-zervi;           L_ROW="$P_ROW"; L_SHA="$P_SHA"; L_BR="$P_BR"; L_DIRTY="$P_DIRTY"; L_LAG="$P_LAG"
probe "$PLANETX" planetx-miniprogram; X_ROW="$P_ROW"; X_SHA="$P_SHA"; X_BR="$P_BR"; X_DIRTY="$P_DIRTY"; X_LAG="$P_LAG"
probe "$ZERVI" zervi-rust;            Z_ROW="$P_ROW"; Z_SHA="$P_SHA"; Z_BR="$P_BR"; Z_DIRTY="$P_DIRTY"; Z_LAG="$P_LAG"

L_VC=$(judge looma "$L_ROW" "$L_BR" "$L_DIRTY" "$L_LAG")
Z_VC=$(judge zervi "$Z_ROW" "$Z_BR" "$Z_DIRTY" "$Z_LAG")

GW="n/a"
if [ -n "$PLANETX" ] && [ -f "$PLANETX/packages/miniprogram/utils/config.ts" ]; then
  GW=$(grep -E "USE_LOCAL_GATEWAY = (true|false)" "$PLANETX/packages/miniprogram/utils/config.ts" \
       | head -1 | sed -E 's/.*= (true|false).*/\1/')
  [ -z "$GW" ] && GW="parse-fail"
fi
X_VC=$(judge planetx "$X_ROW" "$X_BR" "$X_DIRTY" "$X_LAG" "$GW")

SG=$(curl -s -m 12 "https://api.genz.ltd/health?t=$(date +%s)" 2>/dev/null \
     | python3 -c "import sys,json;d=json.load(sys.stdin);print(d.get('stack_sha','?')[:7]+'/'+str(d.get('vultr_tag')))" 2>/dev/null)
[ -z "$SG" ] && SG="unreachable"

# 金标准逐项比对（tip 精确匹配）
case "$L_SHA" in "$GOLD_LOOMA") L_TIP="gold";; *) L_TIP="≠gold";; esac
case "$X_SHA" in "$GOLD_PLANETX") X_TIP="gold";; *) X_TIP="≠gold";; esac
case "$Z_SHA" in "$GOLD_ZERVI") Z_TIP="gold";; *) Z_TIP="≠gold";; esac

ALL="PASS"
for v in "$L_VC" "$X_VC" "$Z_VC"; do case "$v" in PASS) ;; *) ALL="FAIL";; esac; done

echo "| ${MACHINE} | $(hostname) | \`${L_ROW}\` | \`${X_ROW}\` | \`${Z_ROW}\` | \`${GW}\` | \`${SG}\` | NOT COVERED |"
echo
echo "<!-- verdict: ${ALL} | looma=${L_TIP}/${L_VC} | planetx=${X_TIP}/${X_VC} | zervi=${Z_TIP}/${Z_VC} | gateway=${GW} -->"
echo "<!-- 判读：looma/planetx/zervi 三栏 lag=0 且 planetx 开关=false 才算对齐金标准；looma 在非 main 分支或 dirty>0 须先处置 -->"
echo "<!-- lag 显示 ?需fetch = 本地缺该 commit 对象，先 git fetch 再跑；remote 带 ~ = 无 gh，用的是本地陈旧引用 -->"
echo "<!-- 金标准: looma=${GOLD_LOOMA} planetx=${GOLD_PLANETX} zervi=${GOLD_ZERVI} SG=stack-v0.1.17@eb7b258 -->"
```

> 依赖：`git`（必需）、`gh`（可选，缺失则远端 tip 退到本地 `origin/main` 并标 `~`）、`python3`（可选，解析 SG health；缺失则 SG 列显示 `unreachable`）。
> 兼容 bash 3.2（macOS 自带）。**v2 的这条声明是错的**（docs#53-①：命令替换内 case 模式在 3.2 上解析失败，实机 /bin/bash 3.2.57 `bash -n` exit 2）；v3 已修——命令替换内无 case 模式、未用关联数组 / `mapfile` / `${var^^}` 等 bash 4+ 特性，修法已在 3.2.57 上验证；建议 Mac 首跑 v3 时顺手 `/bin/bash -n scripts/align-collect.sh` 复核一遍。
> zsh 仍可跑（v3 全 POSIX 兼容语法）；但金标准口径统一用 bash。

---

## 三、`align-collect.ps1`（v3｜Windows PowerShell 5.1+）

```powershell
<#
align-collect.ps1 v3 - four-machine-sg017-align collector (Windows PowerShell 5.1+)

Read-only: never fetches, never checks out, never touches the worktree.
Usage (explicit paths recommended; auto-discovery is only trustworthy on a unique hit):
  powershell -ExecutionPolicy Bypass -File .\align-collect.ps1 -Machine "Surface (Win11)" `
      -Looma C:\code\looma-zervi -Planetx C:\code\planetx-miniprogram -Zervi C:\code\zervi-rust
  .\align-collect.ps1                                   # full auto (unique hit only)

Outputs one markdown table row for four-machine-sg017-align.md, plus 4 HTML comments
(verdict / pass rule / lag hints / gold standard).

v3 changes (fixes the two P1s in docs#53; .sh twin validated on /bin/bash 3.2.57):
  1) FIX: Find-Repo silently returned the FIRST hit (roots put $HOME\WorkBuddy first),
     so a stale WorkBuddy repo copy could be collected instead of the gold-standard
     clone (same failure mode as Dell). Now ALL candidates are collected; when the
     count is not 1 the candidates (with HEAD / branch / dirty) are printed and the
     script exits 2 instead of guessing.
  2) FIX: an explicit -Looma/-Planetx/-Zervi path that is not a git repo now exits 2
     immediately instead of silently falling back to auto-discovery.
  3) $HOME added as a search root for parity with the .sh collector (safe now that
     ambiguity exits instead of mis-picking).

v2 changes:
  1) FIX: lag was computed against the stale local 'origin/main' ref instead of the
     freshly resolved tip -> wrong lag on shallow/stale clones. Now uses HEAD..$tip.
  2) ADD: automatic verdict (branch=main AND dirty=0 AND lag=0 AND gateway=false = PASS).
  3) Table row format is byte-identical to v1, so earlier backfills stay valid.
  4) ADD: one retry on gh api (a network blip used to silently downgrade the tip to
     the local ref).
  5) ADD: when the tip degrades to the local ref, lag is prefixed with "~" and judged
     as lag-unverified instead of being trusted.
#>
param(
  [string]$Machine = $env:COMPUTERNAME,
  [string]$Looma   = "",
  [string]$Planetx = "",
  [string]$Zervi   = ""
)

$ErrorActionPreference = "SilentlyContinue"
$Gold = @{ looma = "0dbf55e"; planetx = "ae36fce"; zervi = "ce7f004" }

# All repos whose origin URL contains $pattern (deduped, search-root order).
# v3: no first-hit return; the full candidate set goes to Pick-Repo for adjudication.
function Find-RepoCandidates([string]$pattern) {
  $cands = New-Object System.Collections.Generic.List[string]
  $roots = @("$HOME\WorkBuddy", "$HOME\code", "$HOME\Documents", "$HOME", "F:\GenzLTD_org_backup_github")
  foreach ($root in $roots) {
    if (-not (Test-Path $root)) { continue }
    $dirs = Get-ChildItem -Path $root -Directory -Recurse -Depth 4 -Filter ".git" -Force -ErrorAction SilentlyContinue
    foreach ($d in $dirs) {
      $repo = Split-Path $d.FullName -Parent
      if ($cands -contains $repo) { continue }
      $url = (& git -C $repo remote get-url origin 2>$null)
      if ($url -and $url -match $pattern) { $cands.Add($repo) }
    }
  }
  return $cands
}

# v3: explicit path first; auto-discovery only on a unique hit; otherwise diagnostics + exit 2.
function Pick-Repo([string]$paramName, [string]$pattern, [string]$label, [string]$cur) {
  if ($cur) {
    if (Test-Path (Join-Path $cur ".git")) { return $cur }
    [Console]::Error.WriteLine("align-collect: $label explicit path invalid (not a git repo): $cur")
    [Console]::Error.WriteLine("align-collect: fix -$paramName and re-run; do not leave it empty and let the script guess.")
    exit 2
  }
  $cands = @(Find-RepoCandidates $pattern)
  if ($cands.Count -eq 1) { return $cands[0] }
  if ($cands.Count -eq 0) { return "" }
  [Console]::Error.WriteLine("align-collect: $label auto-discovery found $($cands.Count) candidate repos; refusing to silently take the first (docs#53).")
  foreach ($c in $cands) {
    $sha = GitCmd $c @("rev-parse", "--short", "HEAD"); if (-not $sha) { $sha = "?" }
    $br  = GitCmd $c @("rev-parse", "--abbrev-ref", "HEAD"); if (-not $br) { $br = "?" }
    $st  = GitCmd $c @("status", "--porcelain")
    if ($st) { $dirty = ($st -split "`n").Count } else { $dirty = 0 }
    [Console]::Error.WriteLine("  $c | HEAD=$sha branch=$br dirty=$dirty")
  }
  [Console]::Error.WriteLine("align-collect: re-run with an explicit path, e.g. -$paramName <path>")
  exit 2
}

function GitCmd([string]$p, [string[]]$gitArgs) {
  $out = & git -C $p @gitArgs 2>$null
  if ($LASTEXITCODE -ne 0) { return $null }
  return ($out -join "`n").Trim()
}

function Probe([string]$path, [string]$repoName) {
  $r = @{ row = "MISSING"; sha = "?"; br = "?"; dirty = "?"; lag = "?" }
  if (-not $path -or -not (Test-Path (Join-Path $path ".git"))) { return $r }

  $sha = GitCmd $path @("rev-parse", "--short", "HEAD"); if (-not $sha) { $sha = "?" }
  $br  = GitCmd $path @("rev-parse", "--abbrev-ref", "HEAD"); if (-not $br) { $br = "?" }
  $status = GitCmd $path @("status", "--porcelain")
  if ($status) { $dirty = ($status -split "`n").Count } else { $dirty = 0 }

  $tip  = GitCmd $path @("rev-parse", "--short", "origin/main")
  $mark = "~"
  $apiTip = $null
  for ($i = 0; $i -lt 2 -and -not $apiTip; $i++) {
    $apiTip = & gh api "repos/GenzLTD/$repoName/branches/main" --jq ".commit.sha[0:7]" 2>$null
    if ($LASTEXITCODE -ne 0) { $apiTip = $null; Start-Sleep -Milliseconds 400 }
  }
  if ($apiTip) { $tip = "$apiTip".Trim(); $mark = "" }

  $lag = $null
  if ($tip) {
    & git -C $path "cat-file" "-e" $tip 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
      # v2 FIX: compare against the resolved tip, not the possibly stale origin/main
      $n = GitCmd $path @("rev-list", "--count", "HEAD..$tip")
      if ($n) { $lag = $n }
    }
  }
  if (-not $lag) {
    $apiLag = & gh api "repos/GenzLTD/$repoName/compare/$sha...main" --jq ".behind_by" 2>$null
    if ($LASTEXITCODE -eq 0 -and $apiLag) { $lag = "$($apiLag.Trim())(api)" } else { $lag = "?need-fetch" }
  }

  # tip came from the stale local ref (mark "~") => lag is measured against a stale
  # baseline; prefix it so the reader does not trust it as a real lag.
  if ($mark) { $lag = "~$lag" }

  $r.row   = "$sha@$br dirty=$dirty lag=$lag(remote=$tip$mark)"
  $r.sha   = $sha
  $r.br    = $br
  $r.dirty = "$dirty"
  $r.lag   = "$lag"
  return $r
}

function Judge([string]$key, $probe, [string]$gw) {
  if ($probe.row -eq "MISSING") { return "FAIL:repo-not-found" }
  $why = @()
  if ($probe.br    -ne "main") { $why += "off-branch($($probe.br))" }
  if ($probe.dirty -ne "0")    { $why += "dirty=$($probe.dirty)" }
  if ($probe.lag -ne "0") {
    if ($probe.lag -like "~*") { $why += "lag-unverified(" + $probe.lag.Substring(1) + ")" }
    else                       { $why += "lag=$($probe.lag)" }
  }
  if ($key -eq "planetx" -and $gw -ne "false") { $why += "gateway=$gw" }
  if ($why.Count -eq 0) { return "PASS" }
  return "FAIL:" + ($why -join ";")
}

# v3: Pick-Repo runs unconditionally so explicit paths are VALIDATED too
# (an invalid -Looma used to fall through to auto-discovery and report MISSING).
$Looma   = Pick-Repo "Looma"   "looma-zervi"         "looma"   $Looma
$Planetx = Pick-Repo "Planetx" "planetx-miniprogram" "planetx" $Planetx
$Zervi   = Pick-Repo "Zervi"   "zervi-rust"          "zervi"   $Zervi

$pL = Probe $Looma   "looma-zervi"
$pX = Probe $Planetx "planetx-miniprogram"
$pZ = Probe $Zervi   "zervi-rust"

$gw = "n/a"
$cfg = Join-Path $Planetx "packages\miniprogram\utils\config.ts"
if ($Planetx -and (Test-Path $cfg)) {
  $m = Select-String -Path $cfg -Pattern "USE_LOCAL_GATEWAY = (true|false)" | Select-Object -First 1
  if ($m) { $gw = $m.Matches[0].Groups[1].Value } else { $gw = "parse-fail" }
}

$sg = "unreachable"
try {
  $h = Invoke-RestMethod -Uri "https://api.genz.ltd/health" -TimeoutSec 12
  $sg = "$($h.stack_sha.Substring(0,7))/$($h.vultr_tag)"
} catch { }

$row = "| {0} | {1} | ``{2}`` | ``{3}`` | ``{4}`` | ``{5}`` | ``{6}`` | NOT COVERED |" -f `
  $Machine, $env:COMPUTERNAME, $pL.row, $pX.row, $pZ.row, $gw, $sg

$vL = if ($pL.sha -eq $Gold.looma)   { "gold" } else { "!=gold" }
$vX = if ($pX.sha -eq $Gold.planetx) { "gold" } else { "!=gold" }
$vZ = if ($pZ.sha -eq $Gold.zervi)   { "gold" } else { "!=gold" }

$jL = Judge "looma"   $pL $gw
$jX = Judge "planetx" $pX $gw
$jZ = Judge "zervi"   $pZ $gw
$all = if ($jL -eq "PASS" -and $jX -eq "PASS" -and $jZ -eq "PASS") { "PASS" } else { "FAIL" }

# Emit as one joined string: writing "" element-by-element merges the row and the
# first comment onto the same line under PS 5.1 redirection.
$lines = @(
  $row,
  "",
  "<!-- verdict: $all | looma=$vL/$jL | planetx=$vX/$jX | zervi=$vZ/$jZ | gateway=$gw -->",
  "<!-- PASS rule: branch=main AND dirty=0 AND lag=0 for all three AND planetx gateway=false. -->",
  "<!-- lag ?need-fetch = local repo lacks the commit object; run git fetch then re-run. remote~ = no gh, stale local ref. -->",
  "<!-- Gold: looma=$($Gold.looma) planetx=$($Gold.planetx) zervi=$($Gold.zervi) SG=stack-v0.1.17@eb7b258 -->"
)
Write-Output ($lines -join "`n")
```

> 幂等提示：直接 `& .\align-collect.ps1 -Machine "Surface (Win11)" ...` 调用（`&` 调用不会像 `powershell -File` 那样丢掉尾部注释行的换行）。
> 脚本注释与输出注释一律 ASCII，避免 PS 5.1 控制台代码页把中文吐成乱码（机器名参数仍可传中文）。

---

## 四、Dell 行（当前，实测 2026-11-05 13:35）

```markdown
| Dell (Win11) | DESKTOP-BD4LHNQ | `e2a65a9@chore/mirror-shared-core-654026d dirty=0 lag=5(api)(remote=0dbf55e)` | `06d49ed@main dirty=1 lag=18(remote=ae36fce)` | `8dc6afd@main dirty=2 lag=6(remote=ce7f004)` | `true` | `eb7b258/stack-v0.1.17` | NOT COVERED |
<!-- verdict: FAIL | looma=≠gold/FAIL:off-branch(chore/mirror-shared-core-654026d);lag=5(api) | planetx=≠gold/FAIL:dirty=1;lag=18;gateway=true | zervi=≠gold/FAIL:dirty=2;lag=6 | gateway=true -->
```

**Dell 未 PASS**，失败原因逐条：

| 仓 | 问题 | 处置 |
|---|---|---|
| looma | 不在 `main`，停在 `chore/mirror-shared-core-654026d`；且是**浅克隆**（`is-shallow=true`） | `git fetch --unshallow origin main` → `git checkout main` → `git merge --ff-only origin/main`（分支上的本地提交保留在 `chore/*`，不丢） |
| planetx | `lag=18` + `dirty=1`（脏的就是 `utils/config.ts`，值 `true`） | 先改回 `false`，再 `git pull --ff-only` |
| zervi | `lag=6` + `dirty=2`（`scripts/local-dev-up/env.example`、`up.ps1`） | 两个文件提交或 `git diff > patch && git checkout -- .`；**不要 `git stash push`**（F 盘仓有过毁 `.git/refs` 的事故） |
| 开关 | `USE_LOCAL_GATEWAY=true`（本机联调用，不能进远端） | 对齐时保持 `true` 仅用于联调，**回填判定按仓内 `main` 的 `false` 口径**——发版前必须 false |

> ⚠️ 口径澄清：你说"Win 已 4/4 PASS"，但 Dell 这台（`DESKTOP-BD4LHNQ`）实测三仓全不对齐。
> "Win" 若指 **Surface**，则 Dell 是唯一未 PASS 的机器，Dell 自己按上表处置；
> 若 "Win" 本就指 Dell，那这台上的三个工作副本不是你说的那三个（路径见第五节），请指出正确路径，我按新路径重采。

---

## 五、Dell 侧仓库位置（供包主核对，不是金标准）

| 仓 | 路径 | HEAD |
|---|---|---|
| looma | `C:\Users\dell\WorkBuddy\2026-10-29-08-47-16\looma-zervi-contract` | `e2a65a9` @ `chore/mirror-shared-core-654026d`（浅克隆） |
| planetx | `C:\Users\dell\WorkBuddy\2026-10-29-08-47-16\planetx-miniprogram` | `06d49ed` @ `main`，dirty=1 |
| zervi | `C:\Users\dell\WorkBuddy\2026-10-29-08-47-16\zervi-rust` | `8dc6afd` @ `main`，dirty=2 |

另有 `F:\GenzLTD_org_backup_github\{Vultr-GenzLtd,zervi-rust,...}` 备份克隆（远端旧、不要拿来判定对齐）。

---

## 六、验证记录（可复现）

| 验证项 | 方法 | 结果 |
|---|---|---|
| sh 语法 | `bash -n align-collect.sh` | OK |
| **sh 语法（bash 3.2 口径，v3）** | 命令替换跨度内无 case 模式（机械扫描脚本核实）+ `bash --posix -n` | clean；v2 在 /bin/bash 3.2.57 上 exit 2（docs#53-①），v3 待 Mac 首跑 `bash -n` 复核闭环 |
| **sh 仓定位四场景（v3，Git Bash 实测）** | fixtures：显式有效 / 唯一命中自动采 / 双候选 / symlink | 显式命中 ✔；唯一自动采 ✔；双候选打印 HEAD/分支/dirty 并 **exit 2** ✔；`find -L` 穿 symlink 采到实体仓 ✔ |
| **sh 显式路径无效（v3）** | `LOOMA=<不存在路径>` / `<非 git 目录>` | 两种均打印诊断并 **exit 2** ✔ |
| **ps1 三场景（v3，PowerShell 5.1 实测）** | 同上 fixtures 经 `powershell.exe -File` | 显式命中 ✔；双候选 **exit 2** ✔；显式无效 **exit 2** ✔（v2 的 `if (-not $Looma)` 门控曾使显式路径不进校验，v3 修为无条件 `Pick-Repo`） |
| **ps1 已知限制** | PS 5.1 `Get-ChildItem -Recurse` 不递归进符号链接 | 候选里的 symlink 目录不会被枚举（sh 的 `find -L` 会）；Windows 上仓副本几乎总是实体目录，若用 symlink 挂仓请显式传路径 |
| 交叉实现一致 | 同一台机分别跑 sh / ps1，比对首行 | **逐字节一致**（`ROW_IDENTICAL`，v2 实测；v3 输出段未动） |
| 回归（v1→v3 正常路径表格行不变） | 输出段与 v1/v2 逐字节相同（v3 只动仓定位段） | 完全一致 |
| verdict 判定分支 | 抽取真实 `judge()` 单测：全绿 / 错分支 / 脏文件 / 仓缺失 / 开关 true / 开关 false / 陈旧 lag | PASS · FAIL:off-branch · FAIL:dirty=2 · FAIL:repo-not-found · FAIL:gateway=true · PASS · FAIL:lag-unverified |
| 降级不误判（关键） | 造一个 `exit 1` 的假 `gh` 塞进 PATH，模拟 gh 不可用 | 行内 `lag=~5(remote=93a11e5~)`，verdict 判 `lag-unverified(5)` —— **不把陈旧基线当 PASS** |
| 文档自洽 | 从本文件把两个代码块抽出来落盘 → `sha256sum` → 实跑 | sha256 与〇节一致；sh 实跑输出与源文件输出逐字节一致 |
| **行尾口径（v3）** | `.gitattributes`：`*.sh`/`*.ps1`/本包 `eol=lf` | Windows checkout 不再转 CRLF；`git show :scripts/align-collect.sh \| sha256sum` 与工作区文件哈希一致 |
| PS 输出分行 | 落盘后 `(Get-Content).Count` | 6 行（行 + 空行 + 4 注释），行间未被合并 |

已知非问题：

- 本地把 `USE_LOCAL_GATEWAY` 改成 `true` 时，planetx 的 `config.test.ts`（"提审包必须 false"）会红——那是**故意的**发版保护，不是回归。
- ps1 在 `powershell -File` 下调用时，控制台显示可能把空行吞掉；落盘或 `&` 调用均正常，判定不受影响。
- 两个实现的 gold 标记一个是 `≠gold`（sh）、一个是 `!=gold`（ps1，为躲 PS 5.1 编码乱码）——语义相同，只影响 verdict 注释的显示。
