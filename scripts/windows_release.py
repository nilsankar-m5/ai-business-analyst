"""Set up and control a single local Windows release instance."""

from contextlib import contextmanager
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
import json
import msvcrt
import os
from pathlib import Path
import platform
import re
import shutil
import socket
import subprocess
import sys
from time import monotonic, sleep
from uuid import uuid4

from windows_job import listener_owners, own_process_tree, owns_pid


ROOT = Path(__file__).resolve().parents[1]
BACKEND, FRONTEND = ROOT / "backend", ROOT / "frontend"
PYTHON = BACKEND / ".venv" / "Scripts" / "python.exe"
NEXT = FRONTEND / "node_modules" / "next" / "dist" / "bin" / "next"
BUILD_ID = FRONTEND / ".next" / "BUILD_ID"
RUNTIME = ROOT / "storage" / "run"
SETUP = RUNTIME / "setup.json"
STATE = RUNTIME / "instance.json"
STOP = RUNTIME / "stop.json"
SUPERVISOR_LOG = RUNTIME / "supervisor.log"
HOST, BACKEND_PORT, FRONTEND_PORT = "127.0.0.1", 5000, 3000
ENDPOINT = f"http://{HOST}:{FRONTEND_PORT}/"
INPUTS = (
    ROOT / "VERSION", ROOT / "APPLICATION.json", ROOT / "LICENSE", ROOT / "THIRD-PARTY-NOTICES.md",
    BACKEND / "requirements.txt", FRONTEND / "package.json",
    FRONTEND / "package-lock.json", FRONTEND / "next.config.mjs",
)


class ReleaseError(Exception):
    """Actionable local setup or runtime error."""


@contextmanager
def lock(name):
    # Locking a byte beyond EOF is permitted and avoids writing into the lock.
    with (RUNTIME / name).open("a+b") as handle:
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            if error.errno != 13:
                raise
            yield False
        else:
            try:
                yield True
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def running():
    with lock("runtime.lock") as acquired:
        return not acquired


def read_json(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data), encoding="utf-8")
    # A concurrent reader can briefly hold a Windows handle without delete sharing.
    for attempt in range(20):
        try:
            temporary.replace(path)
            return
        except PermissionError:
            if attempt == 19:
                raise
            sleep(0.05)


def check_python():
    if sys.getwindowsversion().build < 22000 or platform.machine().upper() not in {"AMD64", "X86_64"}:
        raise ReleaseError("This release requires Windows 11 on an x64 PC.")
    if sys.maxsize < 2**32 or sys.version_info[:2] != (3, 14) or sys.version_info < (3, 14, 9):
        raise ReleaseError("Install 64-bit Python 3.14.9 or a later 3.14 patch, then run setup.bat.")


def compatible_tool(executable, label, minimum, installation):
    path = shutil.which(executable)
    if path is None:
        raise ReleaseError(f"{label} was not found. {installation}")
    try:
        version = subprocess.check_output([path, "--version"], text=True, timeout=15).strip()
    except (subprocess.SubprocessError, OSError) as error:
        raise ReleaseError(f"{label} could not report its version. {installation}") from error
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", version)
    numbers = tuple(map(int, match.groups())) if match else ()
    if not numbers or numbers[0] != minimum[0] or numbers < minimum:
        raise ReleaseError(f"{label} {version} is outside the release's supported versions. {installation}")
    return path


def node_path():
    return compatible_tool("node.exe", "Node.js", (24, 22, 1), "Install x64 Node.js 24.22.1 or a later 24.x version and reopen Command Prompt.")


def frontend_env():
    return {**os.environ, "NEXT_PUBLIC_API_BASE_URL": f"http://{HOST}:{BACKEND_PORT}/api/v1"}


def run_step(title, command, cwd, *, env=None):
    print(title, flush=True)
    try:
        subprocess.run(command, cwd=cwd, env=env, check=True)
    except subprocess.SubprocessError as error:
        raise ReleaseError(f"{title} failed. Review the output above, correct the problem, then rerun setup.bat.") from error


def installed_build():
    return {
        "inputs": {path.relative_to(ROOT).as_posix(): sha256(path.read_bytes()).hexdigest() for path in INPUTS},
        "build_id": BUILD_ID.read_text(encoding="utf-8").strip(),
    }


def setup():
    if running():
        raise ReleaseError("Stop AI Business Analyst with stop.bat before rerunning setup.")
    check_python()
    node_path()
    npm = compatible_tool("npm.cmd", "npm", (12, 2, 3), "Use npm 12.2.3 or a later 12.x version with the supported Node.js installation.")
    SETUP.unlink(missing_ok=True)
    print("Setting up AI Business Analyst. Existing workspace data will be preserved.", flush=True)
    if not PYTHON.is_file():
        run_step("Creating the backend virtual environment", [sys.executable, "-m", "venv", PYTHON.parent.parent], BACKEND)
    run_step("Checking the backend environment", [
        PYTHON, "-c", "import sys; assert sys.version_info[:2] == (3, 14) and sys.version_info >= (3, 14, 9) and sys.maxsize > 2**32",
    ], BACKEND)
    run_step("Installing pinned backend dependencies", [PYTHON, "-m", "pip", "install", "-r", "requirements.txt"], BACKEND)
    run_step("Installing frontend dependencies from the lockfile", [npm, "ci", "--include=dev", "--no-audit", "--no-fund"], FRONTEND)
    run_step("Building the production frontend", [npm, "run", "build"], FRONTEND, env=frontend_env())
    run_step("Initializing managed storage and SQLite", [
        PYTHON, "-c", "from database.connection import initialize_database; initialize_database()",
    ], BACKEND)
    write_json(SETUP, installed_build())
    print("Setup complete. Run start.bat to open AI Business Analyst.", flush=True)


def port_check():
    for port in (BACKEND_PORT, FRONTEND_PORT):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as candidate:
                candidate.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                candidate.bind((HOST, port))
        except OSError as error:
            raise ReleaseError(f"Port {port} on {HOST} is unavailable. Close the service using it, then run start.bat again.") from error


def read_http(port, path, limit):
    conn = HTTPConnection(HOST, port, timeout=0.75)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        return response.read(limit) if response.status == 200 else b""
    finally:
        conn.close()


def ready(job):
    ports = (BACKEND_PORT, FRONTEND_PORT)
    owners = listener_owners(ports)
    if any(len(owners.get(port, ())) != 1 for port in ports):
        return False
    if any(address != HOST or not owns_pid(job, pid) for port in ports for address, pid in owners[port]):
        return False
    try:
        health = json.loads(read_http(BACKEND_PORT, "/api/v1/health", 4096))
        return (health.get("success") is True and health["data"]["database"] == "connected"
                and health["data"]["version"] == (ROOT / "VERSION").read_text(encoding="utf-8").strip()
                and bool(read_http(FRONTEND_PORT, "/", 256)))
    except (OSError, HTTPException, ValueError, KeyError):
        return False


def launch_service(name, command, cwd, env=None):
    with (RUNTIME / f"{name}.log").open("wb") as log:
        return subprocess.Popen(command, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL)


def supervise(token, node):
    with lock("runtime.lock") as acquired:
        if not acquired:
            return 1
        try:
            job = own_process_tree()
            if read_json(STOP).get("token") == token:
                os._exit(0)
            port_check()
            backend = launch_service("backend", [PYTHON, "production.py"], BACKEND)
            frontend = launch_service("frontend", [node, NEXT, "start", "--hostname", HOST, "--port", str(FRONTEND_PORT)],
                                      FRONTEND, frontend_env())
            deadline = monotonic() + 60
            served = False
            while read_json(STOP).get("token") != token:
                for process, name in ((backend, "backend"), (frontend, "frontend")):
                    if process.poll() is not None:
                        raise ReleaseError(f"The {name} exited. See storage/run/{name}.log.")
                if not served:
                    if ready(job):
                        write_json(STATE, {"token": token, "status": "ready"})
                        served = True
                    elif monotonic() >= deadline:
                        raise ReleaseError("The services did not become ready within 60 seconds. Check storage/run/backend.log and frontend.log.")
                sleep(0.25)
            write_json(STATE, {"token": token, "status": "stopped"})
            os._exit(0)
        except (ReleaseError, OSError) as error:
            message = str(error) if isinstance(error, ReleaseError) else "Windows could not launch the owned service tree. Check storage/run/supervisor.log."
            print(error, file=sys.stderr, flush=True)
            try:
                write_json(STATE, {"token": token, "status": "failed", "message": message})
            finally:
                # Exiting closes the job handle and removes all owned descendants.
                os._exit(1)


def stop_instance(token):
    write_json(STOP, {"token": token})
    deadline = monotonic() + 12
    while running():
        if monotonic() >= deadline:
            raise ReleaseError("The owned instance has not exited. Retry stop.bat and check storage/run/supervisor.log.")
        sleep(0.2)


def start():
    if running():
        raise ReleaseError("AI Business Analyst is already running or starting. Open http://127.0.0.1:3000/ or use stop.bat.")
    try:
        complete = NEXT.is_file() and installed_build() == read_json(SETUP)
    except FileNotFoundError:
        complete = False
    if not complete:
        raise ReleaseError("Setup is incomplete or the build inputs changed. Run setup.bat first.")
    node = node_path()
    port_check()
    token = uuid4().hex
    write_json(STATE, {"token": token, "status": "starting"})
    print("Starting Waitress and Next.js. Waiting for both local services...", flush=True)
    with SUPERVISOR_LOG.open("wb") as log:
        process = subprocess.Popen([PYTHON, __file__, "supervise", token, node], cwd=ROOT,
                                   stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
    started = False
    try:
        deadline = monotonic() + 65
        while monotonic() < deadline:
            status = read_json(STATE)
            if status.get("token") == token:
                if status.get("status") == "ready" and process.poll() is None:
                    started = True
                    break
                if status.get("status") == "failed":
                    raise ReleaseError(status["message"])
            if process.poll() is not None:
                raise ReleaseError("The startup supervisor exited. Check storage/run/supervisor.log.")
            sleep(0.25)
        if not started:
            raise ReleaseError("Startup timed out. Check the service logs under storage/run.")
    finally:
        if not started:
            stop_instance(token)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired as error:
                raise ReleaseError("The startup supervisor did not exit after cancellation. Retry stop.bat.") from error
    print(f"AI Business Analyst is ready at {ENDPOINT}", flush=True)
    try:
        os.startfile(ENDPOINT)
        print("Opened the default browser.", flush=True)
    except OSError:
        print(f"Windows could not open the default browser. Open {ENDPOINT} manually.", flush=True)


def stop():
    if not running():
        print("AI Business Analyst is already stopped.")
        return
    token = read_json(STATE).get("token")
    if not isinstance(token, str) or not re.fullmatch("[0-9a-f]{32}", token):
        raise ReleaseError("The running instance cannot be identified from storage/run/instance.json. Its processes were left alone.")
    stop_instance(token)
    print("AI Business Analyst stopped. Workspace data is preserved.")


def main():
    argv = sys.argv[1:]
    if len(argv) == 3 and argv[0] == "supervise":
        return supervise(*argv[1:])
    actions = {"setup": setup, "start": start, "stop": stop}
    if len(argv) != 1 or argv[0] not in actions:
        raise ReleaseError("Use setup.bat, start.bat or stop.bat.")
    RUNTIME.mkdir(parents=True, exist_ok=True)
    with lock("commands.lock") as acquired:
        if not acquired:
            raise ReleaseError("An application setup, startup or shutdown command is already running. Wait for it to finish.")
        actions[argv[0]]()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ReleaseError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr, flush=True)
        sys.exit(1)
    except KeyboardInterrupt:
        print("Command interrupted.", file=sys.stderr, flush=True)
        sys.exit(1)
