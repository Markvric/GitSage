import os
import shutil
import subprocess
import sys
from pathlib import Path


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent

BACKEND_REQUIREMENTS = PROJECT_ROOT / "backend" / "requirements.txt"
FRONTEND_DIR = PROJECT_ROOT / "frontend"

VENV_DIR = PROJECT_ROOT / ".venv"

if os.name == "nt":
    VENV_PYTHON = VENV_DIR / "Scripts" / "python.exe"
else:
    VENV_PYTHON = VENV_DIR / "bin" / "python"


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def print_header(message):
    print("\n" + "=" * 60)
    print(message)
    print("=" * 60)


def run_command(command, cwd=None, shell=False):
    """Execute a command and stop if it fails."""

    subprocess.run(
        command,
        cwd=cwd,
        check=True,
        shell=shell
    )


# --------------------------------------------------
# ENVIRONMENT CHECKS
# --------------------------------------------------

def check_project_files():

    print_header("Checking GitSage project files")

    if not BACKEND_REQUIREMENTS.exists():
        raise FileNotFoundError(
            "backend/requirements.txt was not found."
        )

    if not FRONTEND_DIR.exists():
        raise FileNotFoundError(
            "frontend directory was not found."
        )

    if not (FRONTEND_DIR / "package.json").exists():
        raise FileNotFoundError(
            "frontend/package.json was not found."
        )

    if not (FRONTEND_DIR / "package-lock.json").exists():
        raise FileNotFoundError(
            "frontend/package-lock.json was not found."
        )

    print("Project structure verified.")


def check_node():

    print_header("Checking Node.js and npm")

    if shutil.which("node") is None:
        raise RuntimeError(
            "Node.js is not installed or not available in PATH."
        )

    npm_command = "npm.cmd" if os.name == "nt" else "npm"

    if shutil.which(npm_command) is None:
        raise RuntimeError(
            "npm was not found. Install Node.js first."
        )

    run_command(["node", "--version"])

    if os.name == "nt":
        run_command("npm.cmd --version", shell=True)
    else:
        run_command(["npm", "--version"])

    return npm_command


# --------------------------------------------------
# PYTHON ENVIRONMENT
# --------------------------------------------------

def setup_python_environment():

    print_header("Setting up Python environment")

    if not VENV_DIR.exists():

        print("Creating virtual environment...")

        run_command([
            sys.executable,
            "-m",
            "venv",
            str(VENV_DIR)
        ])

        print("Virtual environment created.")

    else:
        print("Existing virtual environment detected.")

    if not VENV_PYTHON.exists():
        raise RuntimeError(
            "Virtual environment Python executable was not found."
        )

    print("\nInstalling backend dependencies...")

    run_command([
        str(VENV_PYTHON),
        "-m",
        "pip",
        "install",
        "-r",
        str(BACKEND_REQUIREMENTS)
    ])

    print("\nChecking Python dependencies...")

    run_command([
        str(VENV_PYTHON),
        "-m",
        "pip",
        "check"
    ])

    print("Python environment ready.")


# --------------------------------------------------
# FRONTEND ENVIRONMENT
# --------------------------------------------------

def setup_frontend_environment(npm_command):

    print_header("Installing frontend dependencies")

    print("Running npm ci...")

    if os.name == "nt":

        run_command(
            "npm.cmd ci",
            cwd=FRONTEND_DIR,
            shell=True
        )

    else:

        run_command(
            [npm_command, "ci"],
            cwd=FRONTEND_DIR
        )

    print("Frontend dependencies installed.")


# --------------------------------------------------
# MAIN INSTALLER
# --------------------------------------------------

def main():

    print_header("GitSage Environment Setup")

    print(f"Project directory: {PROJECT_ROOT}")

    try:

        check_project_files()

        npm_command = check_node()

        setup_python_environment()

        setup_frontend_environment(npm_command)

        print_header("INSTALLATION COMPLETED")

        print("GitSage dependencies are ready.")

        print("\nTo start the backend:")

        print(
            f'"{VENV_PYTHON}" -m uvicorn '
            'app.main:app --reload --app-dir backend'
        )

        print("\nTo start the frontend:")

        print("cd frontend")
        print("npm.cmd run dev")

    except subprocess.CalledProcessError as error:

        print_header("INSTALLATION FAILED")

        print(f"Command failed with exit code: {error.returncode}")

        sys.exit(error.returncode)

    except (FileNotFoundError, RuntimeError) as error:

        print_header("INSTALLATION FAILED")

        print(error)

        sys.exit(1)

    except KeyboardInterrupt:

        print("\nInstallation interrupted by user.")

        sys.exit(1)


if __name__ == "__main__":
    main()