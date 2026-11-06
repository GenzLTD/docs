#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""THOMAS v3.4 本地仿真 · 一键准备（四机通用，仅 stdlib）

一条命令做完：钉版克隆 → .env 生成 → venv + 依赖 → 一次性建库 → 打印后续两步。

用法：
  python3 thomas-sim-bootstrap.py                 # 默认装到 ~/thomas-sim（Win: %USERPROFILE%\\thomas-sim）
  python3 thomas-sim-bootstrap.py --dir D:\\sim     # 指定目录
  python3 thomas-sim-bootstrap.py --skip-install  # 只克隆+配 .env（离线/已有 venv）
  python3 thomas-sim-bootstrap.py --no-db         # 不建库

退出码：0 成功 / 1 步骤失败 / 2 环境或钉版问题
"""
import argparse
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

LOOMA = "https://github.com/GenzLTD/looma-zervi.git"
DOCS = "https://github.com/GenzLTD/docs.git"


def say(msg):
    print("[bootstrap] " + msg, flush=True)


def die(msg, code=1):
    print("[bootstrap] FAIL: " + msg, flush=True)
    sys.exit(code)


def run(cmd, cwd=None, quiet=False):
    p = subprocess.run(cmd, cwd=cwd, shell=False,
                       stdout=subprocess.PIPE if quiet else None,
                       stderr=subprocess.STDOUT if quiet else None)
    if p.returncode != 0:
        if quiet and p.stdout:
            print(p.stdout.decode("utf-8", "replace")[-800:])
        die("命令失败(%d)：%s" % (p.returncode, " ".join(map(str, cmd))))
    return p


def venv_py(root):
    if os.name == "nt":
        return root / ".venv" / "Scripts" / "python.exe"
    return root / ".venv" / "bin" / "python"


def git_sha(repo):
    p = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.stdout.decode("utf-8", "replace").strip() if p.returncode == 0 else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="", help="仿真根目录，默认 ~/thomas-sim")
    ap.add_argument("--pin", default="0dbf55e", help="金标准 looma main sha（7 位）")
    ap.add_argument("--skip-install", action="store_true", help="跳过 venv/pip")
    ap.add_argument("--no-db", action="store_true", help="跳过一次性建库")
    ap.add_argument("--skip-docs", action="store_true", help="不克隆 docs 仓")
    args = ap.parse_args()

    if not shutil.which("git"):
        die("找不到 git，请先安装", 2)

    root = pathlib.Path(args.dir).expanduser().resolve() if args.dir else pathlib.Path.home() / "thomas-sim"
    root.mkdir(parents=True, exist_ok=True)
    say("工作目录 %s" % root)

    # 1) 钉版克隆
    looma = root / "looma-main"
    if (looma / ".git").exists():
        say("looma-main 已存在，跳过克隆")
    else:
        say("克隆 looma-zervi（--depth 1）…")
        run(["git", "clone", "--depth", "1", LOOMA, str(looma)])
    sha = git_sha(looma)
    if not sha.startswith(args.pin):
        die("钉版漂移：HEAD=%s 期望 %s…（先报金标准漂移，不要继续）" % (sha, args.pin), 2)
    say("HEAD=%s ✅ 钉版一致" % sha)

    backend = looma / "backend"
    if not (backend / "src").is_dir():
        die("backend/src 不存在，仓库结构异常", 2)

    # 2) .env
    env_path = backend / ".env"
    if env_path.exists():
        say(".env 已存在，保留不动")
    else:
        example = backend / ".env.example"
        if not example.exists():
            die("缺 .env.example", 2)
        src = example.read_text(encoding="utf-8")
        ov = {
            "SECRET_KEY": secrets.token_hex(32),
            "JWT_SECRET": secrets.token_hex(32),
            "SUPABASE_JWT_SECRET": secrets.token_hex(32),
            "WECHAT_DEV_MODE": "true",
            "PAYMENT_STUB_MODE": "true",
            "LLM_PROVIDER_ORDER": "deepseek,ollama",
            "DEEPSEEK_API_KEY": "",
        }
        out = []
        for line in src.splitlines():
            m = re.match(r"^([A-Z0-9_]+)=", line)
            if m and m.group(1) in ov:
                out.append("%s=%s" % (m.group(1), ov.pop(m.group(1))))
            else:
                out.append(line)
        out += ["%s=%s" % (k, v) for k, v in ov.items()]
        env_path.write_text("\n".join(out) + "\n", encoding="utf-8")
        say(".env 已生成（随机密钥本地生成；DeepSeek key 留空待你填）")

    key_line = None
    for i, line in enumerate(env_path.read_text(encoding="utf-8").splitlines(), 1):
        if line.startswith("DEEPSEEK_API_KEY="):
            key_line = i
            key_filled = bool(line.split("=", 1)[1].strip())
            break
    else:
        die(".env 里找不到 DEEPSEEK_API_KEY 行", 2)

    # 3) venv + 依赖
    py = venv_py(backend)
    if args.skip_install:
        say("--skip-install：跳过 venv/pip")
    else:
        if not py.exists():
            say("创建 venv …")
            run([sys.executable, "-m", "venv", str(backend / ".venv")])
        say("安装依赖（requirements.txt，约 3 分钟）…")
        run([str(py), "-m", "pip", "install", "-q", "--upgrade", "pip"])
        run([str(py), "-m", "pip", "install", "-r", "requirements.txt"], cwd=str(backend))

    # 4) 建库
    if args.no_db:
        say("--no-db：跳过建库")
    elif not py.exists():
        say("venv 不存在（--skip-install），跳过建库")
    else:
        say("一次性建库（首请求触发 init_schema）…")
        run([str(py), "-c",
             "from src.app import create_app; a=create_app('development'); "
             "print('health', a.test_client().get('/health').status_code)"],
            cwd=str(backend))
        db = backend / "data" / "looma.db"
        say("data/looma.db %s" % ("已生成 %.0f KB" % (db.stat().st_size / 1024) if db.exists() else "未生成（请检查）"))

    # 5) docs（校验器真源）
    docs = root / "docs"
    if not args.skip_docs:
        if (docs / ".git").exists():
            say("docs 已存在，跳过克隆")
        else:
            say("克隆 docs（校验器真源）…")
            run(["git", "clone", "--depth", "1", DOCS, str(docs)])

    verify = docs / "scripts" / "thomas-sim-verify.py"
    py_cmd = str(py) if py.exists() else "python"
    print("\n" + "=" * 60)
    print("下一步（两条命令）")
    print("=" * 60)
    print("① 填 key：编辑 %s 第 %s 行" % (env_path, key_line))
    if key_line and not key_filled:
        print("   DEEPSEEK_API_KEY=")
        print("   → 等号后贴 sk-…（没有 key 就跳过，用 --no-llm 跑 B-only）")
    print("② 开第二个终端起服务：")
    print("   cd %s && %s run.py" % (backend, py_cmd))
    print("③ 回这个终端跑校验：")
    if verify.exists():
        print("   %s %s --backend %s" % (py_cmd, verify, backend))
    else:
        print("   先取校验器：git clone --depth 1 https://github.com/GenzLTD/docs.git %s" % (root / "docs"))
        print("   %s %s --backend %s" % (py_cmd, verify, backend))
    print("   无 key 时：加 --no-llm（结果记 PARTIAL，不算 PASS）")
    print("=" * 60)


if __name__ == "__main__":
    main()
