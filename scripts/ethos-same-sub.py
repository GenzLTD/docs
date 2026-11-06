#!/usr/bin/env python3
"""ethos-same-sub.py — 四机「同 sub」复扫采集器（只读）

用途
  四机（Dell / Mac / Surface / szpeter）用**同一账号**各跑一次，比对身份层是否同账。
  验证身份五键中的前三个：
    users.id            ← login 响应里的 user.id（= looma 轨 JWT 的 sub）
    principal_sub       ← /v1/auth/bridge 返回的 sub（账本主键）
    circle 侧 sub       ← kernel /circle/api/me 回显的身份

不做什么
  - 不打印密码、完整 token、任何密钥；token 只显示长度与前缀 6 位
  - 不写库、不改账号状态（login / bridge 均为只读语义）
  - **不计算 kernel_hash**：它是 sha256(ETHOS_AUTH_SECRET)[:16]，只在 kernel 容器内可得，
    由 SG 侧统一给出（当前 bd0c7fdd52b45965）。各端无法也不应本地复算——这是原判据的表述错误。

两种取 token 的方式
  1) 账号模式（四机同账号，最省事）
     a. 交互（推荐，密码不回显、不进 shell 历史，Windows/macOS 同一条命令）
          python3 ethos-same-sub.py --entry "Dell/web"
          # 依次提示：ETHOS email / password
     b. 环境变量（无人值守/CI 用）
          ETHOS_EMAIL=you@example.com ETHOS_PASSWORD='***' python3 ethos-same-sub.py --entry "Dell/web"
  2) 现成 token 模式（各端真实入口登录后，从浏览器 localStorage / 小程序 storage 复制）
       ETHOS_TOKEN='eyJ...' python3 ethos-same-sub.py --entry "Surface/wechat"
       # 或: python3 ethos-same-sub.py --token 'eyJ...'

可选参数
  --base   后端地址，默认 https://api.genz.ltd
  --circle circle/kernel 地址，默认 https://circle.genz.ltd
  --timeout 秒，默认 20

输出（每行 key=value，整段贴回，勿改写）
  entry=... base=...
  login_http=200 login_user_id=...
  jwt_sub=... jwt_iss=... jwt_aud=... exp_in=...
  bridge_http=200 principal_sub=... bridge_user_id=...
  circle_http=200 circle_sub=...
  verdict=PASS|PARTIAL:原因|FAIL:原因

退出码：0 = PASS；1 = FAIL；2 = PARTIAL
"""

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

UA = "ethos-same-sub/1.0 (+four-machine-align)"


def _req(url, payload=None, token=None, timeout=20):
    """返回 (http_status, body_dict, err_text)。不抛异常。"""
    data = None
    headers = {"Accept": "application/json", "User-Agent": UA}
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            try:
                return r.status, json.loads(raw), ""
            except Exception:
                return r.status, {"_raw": raw[:400]}, ""
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            body = json.loads(raw)
        except Exception:
            body = {"_raw": raw[:400]}
        return e.code, body, raw[:200]
    except Exception as e:  # 网络/DNS/超时
        return 0, {}, f"{type(e).__name__}: {e}"


def decode_jwt(token):
    """只解 payload（不验签），返回 (claims, err)。"""
    try:
        part = token.split(".")[1]
        part += "=" * (-len(part) % 4)
        claims = json.loads(base64.urlsafe_b64decode(part.encode()))
        return claims, ""
    except Exception as e:
        return {}, f"decode_fail: {type(e).__name__}"


def mask(tok):
    return f"len={len(tok)} head={tok[:6]}…" if tok else "len=0"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entry", default=os.uname().nodename if hasattr(os, "uname") else os.environ.get("COMPUTERNAME", "unknown"))
    ap.add_argument("--base", default=os.environ.get("ETHOS_BASE", "https://api.genz.ltd"))
    ap.add_argument("--circle", default=os.environ.get("ETHOS_CIRCLE", "https://circle.genz.ltd"))
    ap.add_argument("--token", default="")
    ap.add_argument("--timeout", type=int, default=20)
    a = ap.parse_args()

    base = a.base.rstrip("/")
    circle = a.circle.rstrip("/")
    token = (a.token or os.environ.get("ETHOS_TOKEN", "")).strip()
    email = os.environ.get("ETHOS_EMAIL", "").strip()
    password = os.environ.get("ETHOS_PASSWORD", "")

    # 交互回退：没有 token 且 stdin 是终端时，就地询问（密码不回显、不进 shell 历史）。
    # 这样 Windows PowerShell / macOS bash 用同一条命令，不必写 export / read -rsp。
    if not token and sys.stdin.isatty():
        if not email:
            try:
                email = input("ETHOS email: ").strip()
            except (EOFError, KeyboardInterrupt):
                email = ""
        if email and not password:
            import getpass
            try:
                password = getpass.getpass("password (不回显): ")
            except (EOFError, KeyboardInterrupt):
                password = ""

    out = []
    def emit(k, v):
        out.append(f"{k}={v}")

    emit("entry", a.entry)
    emit("base", base)

    reasons = []

    # ---- 1. token 来源 ----
    login_uid = ""
    if not token:
        if not email or not password:
            emit("login_http", "SKIP")
            emit("verdict", "FAIL:no-credentials（设 ETHOS_EMAIL/ETHOS_PASSWORD 或用 --token）")
            print("\n".join(out))
            return 1
        code, body, err = _req(f"{base}/v1/auth/login",
                               {"email": email, "password": password}, timeout=a.timeout)
        emit("login_http", code)
        if code != 200:
            emit("login_err", (body.get("error") or err or "?")[:120])
            emit("verdict", f"FAIL:login-{code}")
            print("\n".join(out))
            return 1
        token = body.get("access_token", "")
        login_uid = (body.get("user") or {}).get("id", "")
        emit("login_user_id", login_uid)
    else:
        emit("login_http", "SKIP(token-mode)")
        emit("token", mask(token))

    if not token:
        emit("verdict", "FAIL:no-token")
        print("\n".join(out))
        return 1

    # ---- 2. JWT 自述 ----
    claims, derr = decode_jwt(token)
    if derr:
        reasons.append(derr)
        emit("jwt_sub", "?")
    else:
        sub = claims.get("sub", "")
        exp = claims.get("exp")
        emit("jwt_sub", sub)
        emit("jwt_iss", claims.get("iss", "-"))
        emit("jwt_aud", claims.get("aud", "-"))
        emit("exp_in", f"{int(exp - time.time())}s" if isinstance(exp, int) else "-")
        if login_uid and sub and sub != login_uid:
            reasons.append("jwt_sub!=login_user_id")

    # ---- 3. 跨面桥（looma JWT → circle/ethos JWT）----
    code, body, err = _req(f"{base}/v1/auth/bridge", {"target": "circle"},
                           token=token, timeout=a.timeout)
    emit("bridge_http", code)
    principal = ""
    ctoken = ""
    if code == 200:
        principal = body.get("sub", "")
        ctoken = body.get("circle_token", "")
        emit("principal_sub", principal or "?")
        emit("bridge_user_id", body.get("user_id", "?"))
        if login_uid and body.get("user_id") and body["user_id"] != login_uid:
            reasons.append("bridge_user_id!=login_user_id")
    elif code == 501:
        emit("bridge_err", "501_ETHOS_AUTH_SECRET_missing")
        reasons.append("bridge-501(后端未配 ETHOS_AUTH_SECRET，跨面链不通)")
    elif code == 401:
        emit("bridge_err", "401_token_rejected")
        reasons.append("bridge-401")
    else:
        emit("bridge_err", (body.get("message") or err or "?")[:120])
        reasons.append(f"bridge-{code}")

    # ---- 4. kernel 侧回显 ----
    circle_sub = ""
    if principal:
        if ctoken:
            code2, me, err2 = _req(f"{circle}/circle/api/me", token=ctoken, timeout=a.timeout)
            emit("circle_http", code2)
            if code2 == 200:
                circle_sub = me.get("sub") or me.get("user_id") or (me.get("user") or {}).get("id", "")
                emit("circle_sub", circle_sub or "?")
                if circle_sub and principal and circle_sub != principal:
                    reasons.append("circle_sub!=principal_sub")
            else:
                emit("circle_err", (me.get("detail") or me.get("message") or err2 or "?")[:120])
                reasons.append(f"circle-{code2}")
        else:
            emit("circle_http", "SKIP(no circle_token)")
            reasons.append("no-circle-token")
    else:
        emit("circle_http", "SKIP(no principal_sub)")

    # ---- 5. 结论 ----
    hard = [r for r in reasons if r.startswith(("login-", "jwt_sub", "bridge-401", "FAIL"))]
    if hard:
        verdict = "FAIL:" + ";".join(hard)
    elif reasons:
        verdict = "PARTIAL:" + ";".join(reasons)
    else:
        verdict = "PASS"
    emit("verdict", verdict)

    print("\n".join(out))
    return 0 if verdict == "PASS" else (2 if verdict.startswith("PARTIAL") else 1)


if __name__ == "__main__":
    sys.exit(main())
