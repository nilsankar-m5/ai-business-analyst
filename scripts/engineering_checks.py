"""Run the same engineering checks locally and in CI."""

import argparse
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
NPM = "npm.cmd" if os.name == "nt" else "npm"
CHECKS = {
    "dependencies": ("backend", [sys.executable, "-m", "pip", "check"]),
    "frontend-dependencies": ("frontend", [NPM, "ls", "--all", "--json"]),
    "backend": ("backend", [sys.executable, "-m", "pytest", "-q"]),
    "lint": ("frontend", [NPM, "run", "lint"]),
    "sse": ("frontend", ["node", "--test", "tests/agent-sse.test.mjs", "tests/sse.test.mjs"]),
    "build": ("frontend", [NPM, "run", "build"]),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checks", nargs="+", choices=[*CHECKS, "all"])
    args = parser.parse_args()
    for name in CHECKS if "all" in args.checks else args.checks:
        location, command = CHECKS[name]
        print(f"Running {name}", flush=True)
        env = {**os.environ, "NEXT_PUBLIC_API_BASE_URL": "http://127.0.0.1:5000/api/v1",
               "NEXT_TELEMETRY_DISABLED": "1"}
        try:
            result = subprocess.run(command, cwd=ROOT / location, env=env, check=False,
                                    stdout=subprocess.DEVNULL if name == "frontend-dependencies" else None)
        except OSError:
            print(f"Could not launch {name}. Check the documented tools and installed dependencies.", file=sys.stderr)
            return 1
        if result.returncode:
            print(f"{name} failed with exit code {result.returncode}.", file=sys.stderr)
            return result.returncode
        print(f"{name} passed", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
