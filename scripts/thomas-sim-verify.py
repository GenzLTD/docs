#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""THOMAS v3.4 本地仿真复跑校验器（四机通用，仅 stdlib）

校验内容（对应蓝图 Slice B 前置 + Slice D 验收线）：
  1. GET  /health                  -> 200 且 deploy_track=looma / git_commit=<pin> / llm_configured=true
  2. 本地 HS256 代签 token          -> 不依赖 Supabase 云、不依赖外网
  3. GET  /v1/auth/profile         -> 200（身份落库、supabase_uid/email_hash 绑定）
  4. POST /v1/compliance/consent/grant -> 授权 ask_rag（不可跳过，403 consent_required 是设计）
  5. POST /v1/ask                  -> 200 且 intent=rag 且 tokens_used>0 且 answer 非空（模板意图不算通）
  6. SQLite                        -> users.id == principal_sub

用法：
  python thomas-sim-verify.py --backend /path/to/looma-main/backend [--base-url http://127.0.0.1:5200]
                             [--pin 0dbf55e] [--db <sqlite>] [--email sim@sim.local]

退出码：0 PASS / 1 断言 FAIL / 2 环境问题（后端没起 / backend 目录不对 / 库不存在）
输出：逐项表格 + 末行 `verdict: PASS` 或 `verdict: FAIL:<原因>`
"""
import argparse
import json
import os
import socket
import sqlite3
import sys
import time
import urllib.error
import urllib.request

try:  # Windows 控制台中文
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROWS = []


def add(step, ok, detail):
    ROWS.append((step, "PASS" if ok else "FAIL", detail))
    print("%-26s %-4s %s" % (step, "PASS" if ok else "FAIL", detail))


def http(url, method="GET", payload=None, token=None, timeout=240):
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            try:
                return r.status, json.loads(raw or "{}")
            except Exception:
                return r.status, {"raw": raw[:200]}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw or "{}")
        except Exception:
            return e.code, {"raw": raw[:200]}
    except Exception as e:  # 连接失败
        return 0, {"error": "%s: %s" % (type(e).__name__, e)}


def die_env(msg):
    print("ENV  %s" % msg)
    print("verdict: FAIL:env")
    sys.exit(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", required=True, help="looma-main/backend 目录")
    ap.add_argument("--base-url", default="http://127.0.0.1:5200")
    ap.add_argument("--pin", default="0dbf55e", help="金标准 looma main sha（7 位）")
    ap.add_argument("--db", default="", help="sqlite 路径，默认 <backend>/data/looma.db")
    ap.add_argument("--email", default="", help="仿真身份邮箱，默认 sim.<host>@sim.local")
    ap.add_argument("--query", default="介绍一下 THOMAS 架构的底座",
                    help="须命中 rag 意图的 query（模板意图不烧 token，验不出 LLM）")
    ap.add_argument("--no-nonce", action="store_true",
                    help="不追加随机后缀；默认追加，避免命中答案缓存导致 tokens_used=None")
    ap.add_argument("--no-llm", action="store_true",
                    help="没有 DeepSeek key 时跳过 consent/ask：只验 Slice B，结果记 PARTIAL（不算 PASS）")
    args = ap.parse_args()

    backend = os.path.abspath(args.backend)
    if not os.path.isdir(os.path.join(backend, "src")):
        die_env("backend 目录不对（缺 src/）：%s" % backend)
    base = args.base_url.rstrip("/")
    db_path = args.db or os.path.join(backend, "data", "looma.db")
    email = args.email or ("sim.%s@sim.local" % socket.gethostname().split(".")[0].lower())

    # 0) 后端存活
    st, health = http(base + "/health", timeout=10)
    if st != 200:
        die_env("后端不可达 %s/health（先起 run.py）status=%s %s"
                % (base, st, str(health)[:120]))
    add("health.status", True, "200")

    ok = health.get("deploy_track") == "looma"
    add("health.deploy_track", ok, str(health.get("deploy_track")))
    sha = str(health.get("git_commit") or "")
    ok = sha.startswith(args.pin)
    add("health.git_commit", ok, "%s（期望 %s…）" % (sha, args.pin))
    ok = bool(health.get("llm_configured")) and health.get("llm_provider") == "deepseek"
    add("health.llm", ok, "%s configured=%s"
        % (health.get("llm_provider"), health.get("llm_configured")))

    # 1) 本地代签（需 app 上下文）
    os.chdir(backend)
    sys.path.insert(0, backend)
    try:
        from src.app import create_app
        from src.api.auth.jwt_handler import sign_supabase_custom_token
        app = create_app("development")
        with app.app_context():
            sub = "sim-" + uuid_hex()
            token = sign_supabase_custom_token(sub, email=email, provider="wechat")
    except Exception as e:
        die_env("本地代签失败（venv 是否装了依赖？）：%s: %s" % (type(e).__name__, e))
    add("token.sign", bool(token), "len=%d email=%s" % (len(token), email))

    # 2) 身份落库
    st, prof = http(base + "/v1/auth/profile", token=token, timeout=30)
    add("auth.profile", st == 200, "status=%s %s" % (st, str(prof)[:80]))

    # 3) 合规授权 + 4) 端到端 /ask（真打 LLM）
    if args.no_llm:
        print("%-26s %-4s %s" % ("consent.grant", "SKIP", "--no-llm"))
        print("%-26s %-4s %s" % ("ask.rag", "SKIP", "--no-llm"))
    else:
        st, cons = http(base + "/v1/compliance/consent/grant", "POST",
                        {"scopes": ["ask_rag"]}, token=token, timeout=30)
        add("consent.grant", st in (200, 201), "status=%s %s" % (st, str(cons)[:80]))

        # query 带 nonce 以绕开答案缓存（缓存命中时 tokens_used=None）
        q = args.query if args.no_nonce else "%s（校验 %s）" % (args.query, uuid_hex()[:8])
        t0 = time.time()
        st, ask = http(base + "/v1/ask", "POST", {"query": q}, token=token, timeout=240)
        dt = time.time() - t0
        intent = ask.get("intent")
        tokens = ask.get("tokens_used") or 0
        answer = ask.get("answer") or ""
        ok = st == 200 and intent == "rag" and tokens > 0 and len(answer) > 20
        add("ask.rag", ok, "status=%s intent=%s tokens=%s answer_len=%d %.1fs"
            % (st, intent, tokens, len(answer), dt))
        if st == 200 and tokens == 0 and len(answer) > 20:
            print("      提示：tokens=0 多为答案缓存命中（tokens_used=None）；用默认 nonce 或换 query 重跑")
        if st == 403:
            print("      提示：403 consent_required 说明合规闸生效；上面的 consent.grant 若 FAIL，先修它")
        if st == 200 and intent != "rag":
            print("      提示：intent=%s 是模板应答（tokens=0），换 --query 命中 rag 才算验到 LLM" % intent)

    # 5) 账本主键
    if not os.path.exists(db_path):
        die_env("sqlite 不存在：%s（先跑一次一次性建库）" % db_path)
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "select id, principal_sub, supabase_uid, email_hash from users where email=?",
            (email,)).fetchone()
        conn.close()
    except Exception as e:
        die_env("读库失败：%s: %s" % (type(e).__name__, e))
    if not row:
        add("ledger.row", False, "users 表无 %s" % email)
    else:
        add("ledger.id==principal_sub", row["id"] == row["principal_sub"],
            "id=%s principal_sub=%s" % (row["id"], row["principal_sub"]))
        add("ledger.binding",
            bool(row["supabase_uid"]) and bool(row["email_hash"]),
            "supabase_uid=%s email_hash=%s"
            % (str(row["supabase_uid"])[:8] + "…", str(row["email_hash"])[:8] + "…"))

    bad = [r for r in ROWS if r[1] == "FAIL"]
    if bad:
        print("verdict: FAIL:%s" % ", ".join(r[0] for r in bad))
        sys.exit(1)
    if args.no_llm:
        print("verdict: PARTIAL:B-only（Slice B 通过；Slice D 未验，**不算 PASS**）")
        sys.exit(0)
    print("verdict: PASS")
    sys.exit(0)


def uuid_hex():
    import uuid
    return uuid.uuid4().hex


if __name__ == "__main__":
    main()
