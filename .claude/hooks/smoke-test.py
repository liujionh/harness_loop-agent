#!/usr/bin/env python3
"""
冒烟测试 — 运行时端到端冒烟测试(默认模板)

启动后端开发服务器, 依次调用 health/register/login/CRUD 接口,
验证完整的用户流程能正常工作。退出码 0 = 全部通过, 1 = 失败。

注意: 这是默认模板, 硬编码了 /api/auth/* 与 /api/todos 接口。
真实项目应根据实际 API 路径修改本脚本, 或通过配置覆盖。
此门禁为可选项; 缺失时 SKIP 不会阻塞交付。

用法: python .claude/hooks/smoke-test.py [--port PORT] [--timeout SECONDS]
"""

import json
import sys
import time
import subprocess
import urllib.request
import urllib.error
import os
import signal

DEFAULT_PORT = 4000
DEFAULT_TIMEOUT = 15


def req(method, path, body=None, headers=None, port=DEFAULT_PORT):
    url = f"http://localhost:{port}{path}"
    data = json.dumps(body).encode() if body else None
    hdrs = {"Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    r = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        resp = urllib.request.urlopen(r, timeout=10)
        code = resp.getcode()
        raw = resp.read().decode()
        return code, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        return e.code, json.loads(raw) if raw else {}
    except Exception as e:
        return 0, {"error": str(e)}


def wait_for_server(port, timeout):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            code, _ = req("GET", "/health", port=port)
            if code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def has_npm_script(project_dir, script_name):
    package_json = os.path.join(project_dir, "package.json")
    if not os.path.isfile(package_json):
        return False
    try:
        with open(package_json, "r", encoding="utf-8") as f:
            package = json.load(f)
    except Exception:
        return False
    return script_name in package.get("scripts", {})


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    parser.add_argument("--no-start", action="store_true", help="服务器已在运行")
    args = parser.parse_args()

    port = args.port
    server_proc = None
    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    if not args.no_start:
        if not has_npm_script(project_dir, "dev:api"):
            print("[smoke] SKIP: package.json 没有 dev:api 脚本供默认冒烟模板使用")
            sys.exit(0)

        print(f"[smoke] 正在端口 {port} 上启动服务器...")
        env = os.environ.copy()
        env.setdefault("JWT_SECRET", os.urandom(32).hex())
        env.setdefault("BCRYPT_SALT_ROUNDS", "4")
        env.setdefault("PORT", str(port))
        env.setdefault("DATABASE_URL", ":memory:")

        npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
        server_proc = subprocess.Popen(
            [npm_cmd, "run", "dev:api"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            cwd=project_dir,
        )

        if not wait_for_server(port, args.timeout):
            print("[smoke] FAIL: 服务器未在超时时间内启动")
            if server_proc:
                server_proc.terminate()
            sys.exit(1)
        print("[smoke] 服务器就绪")
    else:
        if not wait_for_server(port, 5):
            print("[smoke] FAIL: 服务器无响应")
            sys.exit(1)

    errors = []

    try:
        # 1. 健康检查
        code, data = req("GET", "/health", port=port)
        if code != 200 or not data.get("success"):
            errors.append(f"健康检查: 期望 200+success, 实际 {code}")
        else:
            print(f"[smoke] PASS: /health -> {code}")

        # 2. 注册
        code, data = req("POST", "/api/auth/register", {
            "email": f"smoke@test.com",
            "password": "SmokeTest123!",
            "name": "Smoke Tester"
        }, port=port)
        if code != 201:
            errors.append(f"注册: 期望 201, 实际 {code} - {data}")
        elif data.get("data", {}).get("password_hash") is not None:
            errors.append("注册: 响应中泄露了 password_hash")
        else:
            print(f"[smoke] PASS: register -> {code}")

        # 3. 登录
        code, data = req("POST", "/api/auth/login", {
            "email": "smoke@test.com",
            "password": "SmokeTest123!"
        }, port=port)
        token = data.get("data", {}).get("token")
        if code != 200 or not token:
            errors.append(f"登录: 期望 200+token, 实际 {code}")
        else:
            print(f"[smoke] PASS: login -> {code}")

        # 4. 创建 TODO
        if token:
            code, data = req("POST", "/api/todos", {
                "title": "Smoke test TODO"
            }, headers={"Authorization": f"Bearer {token}"}, port=port)
            todo_id = data.get("data", {}).get("id")
            if code != 201:
                errors.append(f"创建 TODO: 期望 201, 实际 {code} - {data}")
            else:
                print(f"[smoke] PASS: create todo -> {code}")

            # 5. 列出 TODO
            code, data = req("GET", "/api/todos",
                headers={"Authorization": f"Bearer {token}"}, port=port)
            if code != 200:
                errors.append(f"列出 TODO: 期望 200, 实际 {code}")
            elif not isinstance(data.get("data"), list):
                errors.append(f"列出 TODO: data 不是列表")
            elif data.get("meta", {}).get("total", 0) < 1:
                errors.append("列出 TODO: meta.total < 1")
            else:
                print(f"[smoke] PASS: list todos -> {code}")

            # 6. 鉴权要求
            code, _ = req("GET", "/api/todos", port=port)
            if code != 401:
                errors.append(f"鉴权要求: 期望 401, 实际 {code}")
            else:
                print(f"[smoke] PASS: unauth blocked -> {code}")

    finally:
        if server_proc:
            print("[smoke] 正在停止服务器...")
            if os.name == 'nt':
                # Windows: terminate() 不会杀死子进程树, 使用 taskkill
                try:
                    subprocess.run(['taskkill', '/F', '/T', '/PID', str(server_proc.pid)],
                                   capture_output=True, timeout=5)
                except Exception:
                    server_proc.kill()
            else:
                server_proc.terminate()
            try:
                server_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server_proc.kill()

    if errors:
        print(f"\n[smoke] FAIL: {len(errors)} 个错误:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    else:
        print("\n[smoke] ALL PASSED")
        sys.exit(0)


if __name__ == "__main__":
    main()
