"""Cross-platform command surface; Makefile delegates here."""
import argparse
import os
import shutil
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NODE = ROOT / "tools/node"
NPM = NODE / "npm.cmd" if (NODE / "npm.cmd").is_file() else shutil.which("npm.cmd") or "npm"


def run(*args: str, cwd: Path = ROOT):
    env = os.environ.copy()
    if NODE.is_dir():
        env["PATH"] = str(NODE) + os.pathsep + env.get("PATH", "")
    subprocess.run(args, cwd=cwd, check=True, env=env)


def free_local_port() -> int:
    for port in (8000, 8001, 8002):
        with socket.socket() as listener:
            try:
                listener.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("Ports 8000-8002 are in use. Close another local server and retry.")


def start_local(open_browser: bool) -> None:
    if not (ROOT / "frontend/dist/index.html").is_file():
        raise RuntimeError("The site is not built. Run manage.py build first.")
    port = free_local_port()
    url = f"http://127.0.0.1:{port}"
    print(f"Starting Kemet at {url}. Close this window or press Ctrl+C to stop.", flush=True)
    with subprocess.Popen((sys.executable, "-m", "uvicorn", "backend.main:app",
                           "--host", "127.0.0.1", "--port", str(port)), cwd=ROOT) as server:
        for _ in range(50):
            if server.poll() is not None:
                break
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    if open_browser:
                        webbrowser.open(url)
                    break
            except OSError:
                time.sleep(0.2)
        interrupted = False
        try:
            result = server.wait()
        except KeyboardInterrupt:
            interrupted = True
            if server.poll() is None:
                server.terminate()
            result = server.wait()
        if result and not interrupted:
            raise SystemExit(result)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=[
        "setup", "test", "lint", "gen", "build", "serve", "start", "validate",
        "package-training",
    ])
    parser.add_argument("--no-browser", action="store_true",
                        help="Do not open a browser with start")
    args = parser.parse_args()
    py = sys.executable
    if args.command == "setup":
        run(py, "-m", "pip", "install", "-e", ".[dev]")
        run(NPM, "ci", cwd=ROOT / "frontend")
    elif args.command == "test":
        run(py, "-m", "pytest", "-q")
        run(NPM, "test", cwd=ROOT / "frontend")
    elif args.command == "lint":
        run(py, "-m", "ruff", "check", "heritage_ai", "backend", "tests", "knowledge",
            "contracts", "scripts", "manage.py")
        run(py, "contracts/action-schema/generate.py", "--check")
        run(NPM, "run", "lint", cwd=ROOT / "frontend")
    elif args.command == "gen":
        run(py, "contracts/action-schema/generate.py")
    elif args.command == "validate":
        run(py, "-m", "knowledge.validate")
    elif args.command == "build":
        run(NPM, "run", "build", cwd=ROOT / "frontend")
    elif args.command == "serve":
        run(py, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000")
    elif args.command == "start":
        start_local(not args.no_browser)
    else:
        run(py, "scripts/package_training.py")


if __name__ == "__main__":
    main()
