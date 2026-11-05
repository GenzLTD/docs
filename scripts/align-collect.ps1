<#
align-collect.ps1 v2 - four-machine-sg017-align collector (Windows PowerShell 5.1+)

Read-only: never fetches, never checks out, never touches the worktree.
Usage:
  powershell -ExecutionPolicy Bypass -File .\align-collect.ps1
  .\align-collect.ps1 -Machine "Surface (Win11)" -Looma C:\code\looma-zervi `
      -Planetx C:\code\planetx-miniprogram -Zervi C:\code\zervi-rust

Outputs one markdown table row for four-machine-sg017-align.md, plus 4 HTML comments
(verdict / pass rule / lag hints / gold standard).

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

function Find-Repo([string]$pattern, [string]$cur) {
  if ($cur -and (Test-Path (Join-Path $cur ".git"))) { return $cur }
  $roots = @("$HOME\WorkBuddy", "$HOME\code", "$HOME\Documents", "F:\GenzLTD_org_backup_github")
  foreach ($root in $roots) {
    if (-not (Test-Path $root)) { continue }
    $dirs = Get-ChildItem -Path $root -Directory -Recurse -Depth 3 -Filter ".git" -Force -ErrorAction SilentlyContinue
    foreach ($d in $dirs) {
      $repo = Split-Path $d.FullName -Parent
      $url = (& git -C $repo remote get-url origin 2>$null)
      if ($url -and $url -match $pattern) { return $repo }
    }
  }
  return ""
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

if (-not $Looma)   { $Looma   = Find-Repo "looma-zervi" "" }
if (-not $Planetx) { $Planetx = Find-Repo "planetx-miniprogram" "" }
if (-not $Zervi)   { $Zervi   = Find-Repo "zervi-rust" "" }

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
