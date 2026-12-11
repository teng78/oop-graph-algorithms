"""Exercise the public CLI as an external grader would; compare parsed JSON."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((ROOT / "examples/expected.json").read_text(encoding="utf8"))
    for name, expectation in manifest.items():
        path = ROOT / "examples" / (name + ".json")
        command = [sys.executable, "-m", "graphkit", "run", str(path)]
        proc = subprocess.run(command, cwd=ROOT, capture_output=True, encoding="utf8")
        if "error" in expectation:
            ok = (proc.returncode == 2 and not proc.stdout and
                  json.loads(proc.stderr).get("error") == expectation["error"])
        else:
            ok = proc.returncode == 0 and json.loads(proc.stdout) == expectation
        if not ok:
            print(f"FAIL {name}: exit {proc.returncode}, stdout={proc.stdout!r}, "
                  f"stderr={proc.stderr!r}, expected={expectation}", file=sys.stderr)
            return 1
        print(f"PASS {name}")
    print(f"{len(manifest)} CLI cases passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
