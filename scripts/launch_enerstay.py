"""Safe localhost launcher for EnerStay AI production single-server mode."""

import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8000
URL = f"http://{HOST}:{PORT}"


def _is_port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def _check_health(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url}/api/health", timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return resp.status == 200 and data.get("status") == "ok"
    except Exception:
        return False


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    py_exe = root / ".venv" / "Scripts" / "python.exe"
    dist_index = root / "frontend" / "dist" / "index.html"
    pid_file = root / ".enerstay.pid"

    if not py_exe.is_file():
        print(f"[ERROR] Python virtual environment not found at: {py_exe}")
        print("Run: uv venv --python 3.12 .venv && uv pip install -r requirements-lock.txt")
        return 1

    if not dist_index.is_file():
        print(f"[ERROR] Built frontend not found at: {dist_index}")
        print("Run: cd frontend && npm install && npm run build")
        return 1

    if _is_port_open(HOST, PORT):
        if _check_health(URL):
            print(f"[INFO] EnerStay AI is already running at {URL}. Opening browser...")
            webbrowser.open(URL)
            return 0
        print(f"[ERROR] Port {PORT} is already occupied by another process.")
        return 1

    creationflags = 0
    if sys.platform == "win32":
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS

    proc = subprocess.Popen(
        [
            str(py_exe),
            "-m",
            "uvicorn",
            "smart_hotel_energy.api.main:app",
            "--host",
            HOST,
            "--port",
            str(PORT),
        ],
        cwd=str(root),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
    )
    pid_file.write_text(str(proc.pid), encoding="utf-8")

    for _ in range(30):
        if _check_health(URL):
            print(f"[OK] EnerStay AI started (PID {proc.pid}) at {URL}")
            webbrowser.open(URL)
            return 0
        time.sleep(0.5)

    print("[ERROR] Server did not respond to /api/health within 15 seconds.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
