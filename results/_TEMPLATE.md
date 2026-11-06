# THOMAS v3.4 本地仿真 · <机器> 回执

> 复制本文件为 `results/thomas-sim-<机器>-<YYYY-MM-DD>.md` 后逐项填写。
> 结论只认最后一行 `verdict:`，中间项照原样贴，不要润色、不要删 FAIL 行。

## ① 机器名 / OS / Python

- 机器名：
- OS：
- Python（venv 内）：
- 仓路径：

## ② 钉版与脚本哈希

```
$ git -C <looma-main> rev-parse --short HEAD
（须 0dbf55e）

$ sha256sum <docs>/scripts/thomas-sim-verify.py
（须 27ce911c…；若为 CRLF，写清「tr -d '\r' 后 = 27ce911c…，同一 commit」）
```

## ③ bootstrap / 手工路径

- 用的方式：bootstrap / 手工
- 是否 `--skip-install`：
- 是否换镜像 / 关代理：
- 末 5 行原始输出：

```
（原样贴）
```

## ④ verify 完整输出

```
（十行全贴，含最后的 verdict:）
```

## ⑤ 服务状态

- 跑完是否已停：
- 若未停，端口：

## ⑥ 与环境相关的坑（如有）

| 现象 | 真因 / 处置 |
| --- | --- |
|  |  |
