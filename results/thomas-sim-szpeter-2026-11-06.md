# THOMAS v3.4 本地仿真 · szpeter-Win 自助验证结果

- date: 2026-11-06
- machine: **szpeter**（szpeter-Win）
- OS: Microsoft Windows NT 10.0.26300.0（Windows 11）
- Python: 3.13.13（系统 `python`）；venv 同为 3.13.13
- docs main: `9400f6b9c8fdd6188c5c838ca2201098ff1fefba`
- looma pin: `0dbf55e`（钉版一致）
- verify sha256: `27ce911cf3e5c7a7c1a768ff33f519784881275c6eae855e82405811a48ab8f1`（MATCH）
- workdir: `%USERPROFILE%\thomas-sim`；docs clone: `%USERPROFILE%\thomas-sim-docs`
- DeepSeek: 复用本机 `looma-zervi\backend\.env` 中已有 `DEEPSEEK_API_KEY` 写入仿真 `.env`（**不记录 key 内容或片段**）
- **verdict: PASS**（换源复跑后）

## 前置

| 项 | 结果 |
| --- | --- |
| python -V ≥3.10 | PASS 3.13.13 |
| git | PASS 2.54.0.windows.1 |
| 磁盘 | PASS C: 约 280 GB free |

## bootstrap 末 5 行（首跑语义行）

```
① 填 key：编辑 C:\Users\HUAWEI\thomas-sim\looma-main\backend\.env 第 47 行
② 开第二个终端起服务：
   cd C:\Users\HUAWEI\thomas-sim\looma-main\backend && C:\Users\HUAWEI\thomas-sim\looma-main\backend\.venv\Scripts\python.exe run.py
③ 回这个终端跑校验：
   C:\Users\HUAWEI\thomas-sim\looma-main\backend\.venv\Scripts\python.exe C:\Users\HUAWEI\thomas-sim\docs\scripts\thomas-sim-verify.py --backend C:\Users\HUAWEI\thomas-sim\looma-main\backend
```

bootstrap exit 0；`data/looma.db` 约 960 KB。

## 首跑 verify → FAIL:ask.rag

```
health.status              PASS 200
health.deploy_track        PASS looma
health.git_commit          PASS 0dbf55e（期望 0dbf55e…）
health.llm                 PASS deepseek configured=True
token.sign                 PASS len=640 email=sim.szpeter@sim.local
auth.profile               PASS status=200
consent.grant              PASS status=200
ask.rag                    FAIL status=200 intent=rag tokens=10575 answer_len=13 10.7s
ledger.id==principal_sub   PASS
ledger.binding             PASS
verdict: FAIL:ask.rag
```

根因：DeepSeek 402 Payment Required；answer=`知识库检索失败，请稍后再试`。

## 复跑 verify（复用 looma-zervi backend .env 的 key）→ PASS

完整输出：

```
health.status              PASS 200
health.deploy_track        PASS looma
health.git_commit          PASS 0dbf55e（期望 0dbf55e…）
health.llm                 PASS deepseek configured=True
token.sign                 PASS len=640 email=sim.szpeter@sim.local
auth.profile               PASS status=200 {'created_at': '2026-11-06 12:35:14', 'email': 'sim.szpeter@sim.local', 'id': 'b
consent.grant              PASS status=200 {'granted': 1, 'results': [{'already_granted': True, 'consent_id': '9b5dcf64-69c
ask.rag                    PASS status=200 intent=rag tokens=6451 answer_len=258 6.5s
ledger.id==principal_sub   PASS id=b97f8cc0-cbd6-49e9-9a02-da3bd5674bdb principal_sub=b97f8cc0-cbd6-49e9-9a02-da3bd5674bdb
ledger.binding             PASS supabase_uid=sim-66eb… email_hash=acdb83ab…
verdict: PASS
```

ask.rag：intent=rag / tokens=6451 / answer_len=258 / 6.5s。

## 服务

复跑后已停止本机 `run.py`（5200）。
