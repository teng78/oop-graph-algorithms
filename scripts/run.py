"""Offline environment, reproducible tests and the JSON CLI. See README.md."""
import argparse
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def setup():
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10 or later is required")
    if not PYTHON.is_file():
        print("Creating project virtual environment", file=sys.stderr, flush=True)
        venv.EnvBuilder(with_pip=True).create(ENV)
    probe = subprocess.run([str(PYTHON), "-c",
                            "from importlib.metadata import version; assert version('networkx')=='3.4.2'"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if probe.returncode:
        subprocess.run([str(PYTHON), "-m", "pip", "--disable-pip-version-check", "install",
                        "--no-index", "--no-deps", "--require-hashes", "--find-links",
                        str(ROOT / "vendor"), "-r", str(ROOT / "requirements.txt")],
                       check=True, stdout=sys.stderr)


def invoke(*args):
    return subprocess.run([str(PYTHON), *args], cwd=ROOT).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command, help_text in {
        "setup": "create the offline environment",
        "check": "run the unit suite and the golden CLI cases",
        "cases": "run executable examples and compare with expected JSON",
        "list": "print the machine-readable algorithm catalog",
    }.items():
        sub.add_parser(command, help=help_text)
    test = sub.add_parser("test", help="run unittest discovery or selected dotted test names")
    test.add_argument("names", nargs="*")
    run = sub.add_parser("run", help="execute one JSON case")
    run.add_argument("case", help="absolute/relative file path, or - for stdin")
    args = parser.parse_args()
    setup()
    if args.command == "setup":
        return 0
    if args.command == "list":
        return invoke("-m", "graphkit", "list")
    if args.command == "run":
        path = "-" if args.case == "-" else str(Path(args.case).resolve())
        return invoke("-m", "graphkit", "run", path)
    if args.command in ("check", "test"):
        names = getattr(args, "names", [])
        code = invoke("-m", "unittest", "-v", *names) if names else invoke(
            "-m", "unittest", "discover", "-s", "tests", "-v")
        if code or args.command == "test":
            return code
    return invoke(str(ROOT / "scripts" / "check_cases.py"))


if __name__ == "__main__":
    raise SystemExit(main())
