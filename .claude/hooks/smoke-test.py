#!/usr/bin/env python3
"""
Smoke Test — Runtime end-to-end smoke test (default template)

Starts the backend dev server, sequentially calls health/register/login/CRUD endpoints,
verifying the complete user flow works. Exit code 0 = all pass, 1 = failure.

Note: This is a default template with hardcoded /api/auth/* and /api/todos endpoints.
Real projects should modify this script based on actual API paths, or override via configuration.
This gate is optional; SKIP does not block delivery when missing.

Usage: python .claude/hooks/smoke-test.py [--port PORT] [--timeout SECONDS]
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
    parser.add_argument("--no-start", action="store_true", help="Server already running")
    args = parser.parse_args()

    port = args.port
    server_proc = None
    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    if not args.no_start:
        if not has_npm_script(project_dir, "dev:api"):
            print("[smoke] SKIP: package.json has no dev:api script for the default smoke profile")
            sys.exit(0)

        print(f"[smoke] Starting server on port {port}...")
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
            print("[smoke] FAIL: Server did not start within timeout")
            if server_proc:
                server_proc.terminate()
            sys.exit(1)
        print("[smoke] Server ready")
    else:
        if not wait_for_server(port, 5):
            print("[smoke] FAIL: Server not responding")
            sys.exit(1)

    errors = []

    try:
        # 1. Health check
        code, data = req("GET", "/health", port=port)
        if code != 200 or not data.get("success"):
            errors.append(f"Health check: expected 200+success, got {code}")
        else:
            print(f"[smoke] PASS: /health -> {code}")

        # 2. Register
        code, data = req("POST", "/api/auth/register", {
            "email": f"smoke@test.com",
            "password": "SmokeTest123!",
            "name": "Smoke Tester"
        }, port=port)
        if code != 201:
            errors.append(f"Register: expected 201, got {code} - {data}")
        elif data.get("data", {}).get("password_hash") is not None:
            errors.append("Register: password_hash leaked in response")
        else:
            print(f"[smoke] PASS: register -> {code}")

        # 3. Login
        code, data = req("POST", "/api/auth/login", {
            "email": "smoke@test.com",
            "password": "SmokeTest123!"
        }, port=port)
        token = data.get("data", {}).get("token")
        if code != 200 or not token:
            errors.append(f"Login: expected 200+token, got {code}")
        else:
            print(f"[smoke] PASS: login -> {code}")

        # 4. Create TODO
        if token:
            code, data = req("POST", "/api/todos", {
                "title": "Smoke test TODO"
            }, headers={"Authorization": f"Bearer {token}"}, port=port)
            todo_id = data.get("data", {}).get("id")
            if code != 201:
                errors.append(f"Create TODO: expected 201, got {code} - {data}")
            else:
                print(f"[smoke] PASS: create todo -> {code}")

            # 5. List TODOs
            code, data = req("GET", "/api/todos",
                headers={"Authorization": f"Bearer {token}"}, port=port)
            if code != 200:
                errors.append(f"List TODOs: expected 200, got {code}")
            elif not isinstance(data.get("data"), list):
                errors.append(f"List TODOs: data is not a list")
            elif data.get("meta", {}).get("total", 0) < 1:
                errors.append("List TODOs: meta.total < 1")
            else:
                print(f"[smoke] PASS: list todos -> {code}")

            # 6. Auth required
            code, _ = req("GET", "/api/todos", port=port)
            if code != 401:
                errors.append(f"Auth required: expected 401, got {code}")
            else:
                print(f"[smoke] PASS: unauth blocked -> {code}")

    finally:
        if server_proc:
            print("[smoke] Stopping server...")
            if os.name == 'nt':
                # Windows: terminate() does not kill child process tree, use taskkill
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
        print(f"\n[smoke] FAIL: {len(errors)} error(s):")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    else:
        print("\n[smoke] ALL PASSED")
        sys.exit(0)


if __name__ == "__main__":
    main()
