"""Chạy cả 6 tiến trình (gateway + 5 service) trên máy, Ctrl+C để dừng tất cả.

    python -m scripts.run_all

PORT_BASE (mặc định 8000) đổi dải cổng: gateway ở PORT_BASE, các service ở PORT_BASE+1..5.
"""

import os
import signal
import subprocess
import sys
import threading

from services.common.config import ROOT

SERVICES = ["gateway", "identity", "account", "tuition", "payment", "notification"]
COLORS = ["31", "36", "33", "35", "32", "34"]


def service_env(base: int) -> dict:
    env = dict(os.environ)
    for offset, name in enumerate(SERVICES):
        if name != "gateway":
            env.setdefault(f"{name.upper()}_URL", f"http://127.0.0.1:{base + offset}")
    return env


def start(base: int, host: str = "127.0.0.1", quiet: bool = False) -> list[subprocess.Popen]:
    env = service_env(base)
    procs = []
    for offset, (name, color) in enumerate(zip(SERVICES, COLORS)):
        proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", f"services.{name}.main:app",
             "--host", host, "--port", str(base + offset), "--log-level", "warning" if quiet else "info"],
            cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        procs.append(proc)
        threading.Thread(target=_pipe, args=(proc, name, color), daemon=True).start()
    return procs


def _pipe(proc: subprocess.Popen, name: str, color: str) -> None:
    for line in proc.stdout:
        sys.stdout.write(f"\033[{color}m{name:>12}\033[0m | {line}")
        sys.stdout.flush()


def stop(procs: list[subprocess.Popen]) -> None:
    for p in procs:
        p.terminate()
    for p in procs:
        p.wait()


def main() -> None:
    base = int(os.environ.get("PORT_BASE", "8000"))
    host = os.environ.get("HOST", "127.0.0.1")
    procs = start(base, host)
    print(f"Gateway: http://{host}:{base}  (Swagger: http://{host}:{base}/docs)", flush=True)

    def on_signal(*_):
        stop(procs)
        sys.exit(0)

    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)
    # Một tiến trình chết thì dừng cả hệ thống để dễ nhận ra lỗi.
    while True:
        for name, p in zip(SERVICES, procs):
            if p.poll() is not None:
                print(f"{name} đã dừng (mã {p.returncode}), dừng toàn bộ.", flush=True)
                on_signal()
        threading.Event().wait(1)


if __name__ == "__main__":
    main()
