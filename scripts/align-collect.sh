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
