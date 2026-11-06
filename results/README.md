# results/ · 仿真回执归档

每台机器跑完 `thomas-v34-sim-runbook.md` 后，把**原始输出**（不是结论摘要）落一份到这里。
目的只有一个：让「PASS」是可复核的，而不是一句口头结论。

## 命名

```
results/thomas-sim-<机器>-<YYYY-MM-DD>.md
```

例：`results/thomas-sim-szpeter-2026-11-06.md`、`results/thomas-sim-mac-2026-11-07.md`

## 必须包含的六项（缺一项就按「未采证」记，不进 §8 表）

| # | 项 | 要求 |
| --- | --- | --- |
| 1 | 机器名 / OS / Python | Python 要标 **venv 里那个**的版本 |
| 2 | 钉版核对 | `looma-main` 的 `git rev-parse --short HEAD`，须 `0dbf55e` |
| 3 | docs 脚本哈希 | `sha256sum scripts/thomas-sim-verify.py` 的**实际值**（CRLF 情况见下） |
| 4 | bootstrap 或手工路径 | 末 5 行原样贴，含是否用了 `--skip-install`、镜像、代理 |
| 5 | verify 完整输出 | 十行 `PASS/FAIL` 全贴，含最后那行 `verdict:` |
| 6 | 服务状态 | 跑完是否已停；若未停，写明端口 |

## 硬禁令

1. **不放任何 key 片段**，包括 `sk-…` 的前几位、指纹、长度以外的信息。回执里只需要说「key 已配置 / 复用某机的 key」。
2. **不写结论代替输出**。只写「PASS」两字 → 记「未采证」。
3. **不改金标准**。钉版值以 runbook 顶部为准；发现漂移就报「需重钉」，不要自行改表。

## CRLF 与哈希（Windows 必读）

`core.autocrlf=true` 会把克隆下来的 `*.py` 转成 CRLF，此时 `sha256sum` 与金标准不符（金标准是 LF 值）。
两种合法处理，任选其一并在回执里**写明用了哪种**：

```bash
# A. 克隆时就不转换（推荐）
git -c core.autocrlf=false clone --depth 1 https://github.com/GenzLTD/docs.git

# B. 已克隆成 CRLF：证明「剥离行尾后 = 金标准值」
tr -d '\r' < scripts/thomas-sim-verify.py | sha256sum      # 须 27ce911c…
git rev-parse --short HEAD                                  # 须与金标准同一 commit
```

只写「内容一样」「已验证」不给哈希值 → **不采信**。

## 怎么交

- 有仓权限：直接开 PR 加 `results/thomas-sim-<机器>-<日期>.md`，标题 `docs(results): <机器> 仿真回执 <日期>`。
- 没有仓权限：把文件给 Dell，由 Dell 代提 PR，并在 PR 描述里注明「代提」。
- **一次只加一个文件**，不夹带其他改动；避免回执 PR 与手册改动互相冲突。

## 归档后

`thomas-v34-sim-runbook.md` §8 表对应的「待补」备注可以去掉，改成指向本目录的具体文件名。
