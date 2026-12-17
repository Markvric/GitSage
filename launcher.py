import os
import shutil
import signal
import subprocess
import sys
import time
import webbrowser

from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError


# ==================================================
# CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parent

VENV = ROOT / ".venv"

FRONTEND = ROOT / "frontend"

BACKEND_URL = "http://127.0.0.1:8000"
FRONTEND_URL = "http://127.0.0.1:5173"

HEALTH_URL = f"{BACKEND_URL}/health"

VENV_PYTHON = (
    VENV / "Scripts" / "python.exe"
    if os.name == "nt"
    else VENV / "bin" / "python"
)

processes = []


# ==================================================
# DISPLAY
# ==================================================

def header(message):

    print("\n" + "=" * 55)
    print(f" {message}")
    print("=" * 55)


# ==================================================
# ENVIRONMENT CHECK
# ==================================================

def check_environment():

    header("Checking GitSage Environment")

    if not VENV_PYTHON.exists():
        raise RuntimeError(
            "Python virtual environment not found.\n"
            "Run: py -3.13 main.py"
        )

    if not (FRONTEND / "node_modules").exists():
        raise RuntimeError(
            "Frontend dependencies not found.\n"
            "Run: py -3.13 main.py"
        )

    if not (ROOT / "backend" / "app" / "main.py").exists():
        raise RuntimeError("Backend application not found.")

    npm = shutil.which("npm.cmd") if os.name == "nt" else shutil.which("npm")

    if not npm:
        raise RuntimeError("npm was not found. Install Node.js first.")

    print("[OK] Python environment")
    print("[OK] Frontend dependencies")
    print("[OK] Backend application")
    print("[OK] Node.js and npm")

    return npm


# ==================================================
# START BACKEND
# ==================================================

def start_backend():

    header("Starting GitSage Backend")

    command = [
        str(VENV_PYTHON),
        "-m",
        "uvicorn",
        "app.main:app",
        "--app-dir",
        "backend",
        "--host",
        "127.0.0.1",
        "--port",
        "8000"
    ]

    process = subprocess.Popen(
        command,
        cwd=ROOT
    )

    processes.append(process)

    print("[STARTING] FastAPI backend...")
    print(f"[URL] {BACKEND_URL}")


# ==================================================
# START FRONTEND
# ==================================================

def start_frontend(npm):

    header("Starting GitSage Frontend")

    command = (
        f'"{npm}" run dev -- '
        '--host 127.0.0.1 '
        '--port 5173 '
        '--strictPort'
    )

    process = subprocess.Popen(
        command if os.name == "nt" else [
            npm,
            "run",
            "dev",
            "--",
            "--host",
            "127.0.0.1",
            "--port",
            "5173",
            "--strictPort"
        ],
        cwd=FRONTEND,
        shell=(os.name == "nt")
    )

    processes.append(process)

    print("[STARTING] React frontend...")
    print(f"[URL] {FRONTEND_URL}")


# ==================================================
# SERVER READINESS
# ==================================================

def wait_for_server(url, name, timeout=60):

    print(f"\n[WAITING] {name} is starting...")

    start_time = time.time()

    while time.time() - start_time < timeout:

        for process in processes:

            if process.poll() is not None:
                raise RuntimeError(
                    f"{name} process stopped unexpectedly."
                )

        try:

            with urlopen(url, timeout=2):
                print(f"[READY] {name} is online.")
                return

        except (URLError, TimeoutError, OSError):
            time.sleep(1)

    raise RuntimeError(
        f"{name} failed to start within {timeout} seconds."
    )


# ==================================================
# SHUTDOWN
# ==================================================

def stop_processes():

    header("Shutting Down GitSage")

    for process in reversed(processes):

        if process.poll() is not None:
            continue

        try:

            if os.name == "nt":

                subprocess.run(
                    [
                        "taskkill",
                        "/PID",
                        str(process.pid),
                        "/T",
                        "/F"
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False
                )

            else:

                process.terminate()

                try:
                    process.wait(timeout=5)

                except subprocess.TimeoutExpired:
                    process.kill()

        except OSError as error:
            print(f"[WARNING] Could not stop process: {error}")

    print("[STOPPED] GitSage services stopped.")


# ==================================================
# MAIN
# ==================================================

def main():

    header("GitSage Launcher")

    print("Initializing GitSage...")

    try:

        npm = check_environment()

        start_backend()

        start_frontend(npm)

        wait_for_server(HEALTH_URL, "Backend")

        wait_for_server(FRONTEND_URL, "Frontend")

        header("GitSage is Ready")

        print(f"Dashboard: {FRONTEND_URL}")
        print(f"API Docs:  {BACKEND_URL}/docs")

        print("\nOpening GitSage in your browser...")

        webbrowser.open(FRONTEND_URL)

        print("\nGitSage is running.")
        print("Press Ctrl+C to stop all services.")

        while True:

            for process in processes:

                if process.poll() is not None:
                    raise RuntimeError(
                        "A GitSage service stopped unexpectedly."
                    )

            time.sleep(1)

    except KeyboardInterrupt:

        print("\n[INFO] Shutdown requested.")

    except (RuntimeError, OSError) as error:

        print(f"\n[ERROR] {error}")

    finally:

        stop_processes()


if __name__ == "__main__":
    main()