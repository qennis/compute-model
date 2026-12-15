"""`make check`, in parallel: the independent checks run at the same time and the tests across all cores; each step's output is
printed whole, in a fixed order, with its time; the exit status is non-zero if any step fails.

Steps (the same commands as the Makefile's single targets): lint, types, secrets, raw, params, plan, forecasts, test. The tests
start once `params` has finished (both write build/params). Tests run under pytest-xdist (`-n auto --dist loadgroup`); the test
modules that build files in build/ or evidence/ are pinned to one worker by an xdist_group mark.

Usage: python -m pipeline.checks [--serial] [--only STEP ...]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
STEPS: dict[str, list[str]] = {
    "lint": [PY, "-m", "ruff", "check", "model", "pipeline", "tests", "library", "draws", "grid"],
    "types": [PY, "-m", "mypy", "model", "pipeline", "library", "draws", "grid"],
    "secrets": [PY, "-m", "pipeline.audit.secret_scan", "--history"],
    "raw": [PY, "-m", "pipeline.raw.verify"],
    "params": [PY, "-m", "pipeline.derivations.generate", "--check"],
    "plan": [PY, "-m", "pipeline.plan", "check"],
    "internal": [PY, "-m", "pipeline.evidence.visibility", "check"],  # D-HC-E1-04: no internal-use rows in the Parquet exports
    "forecasts": [PY, "-m", "pipeline.validation.forecasts", "--check"],
    "test": [PY, "-m", "pytest", "-q", "-n", "auto", "--dist", "loadgroup"],
}
AFTER = {"test": "params"}


def run(name: str) -> tuple[str, int, float, str]:
    """Run one named check step; return (name, exit code, seconds, output)."""
    t0 = time.time()
    r = subprocess.run(STEPS[name], cwd=ROOT, capture_output=True, text=True)
    return name, r.returncode, time.time() - t0, (r.stdout + r.stderr).rstrip()


def main() -> None:
    """Run the check steps (in parallel unless --serial) and exit non-zero if any fails."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial", action="store_true", help="one step at a time (the tests still use every core)")
    ap.add_argument("--only", nargs="*", default=list(STEPS))
    a = ap.parse_args()
    names = [n for n in STEPS if n in a.only]
    t0 = time.time()
    futures: dict[str, Future[tuple[str, int, float, str]]] = {}

    def after(name: str, dep: str) -> tuple[str, int, float, str]:
        futures[dep].result()  # starts as soon as the step it needs has finished
        return run(name)

    with ThreadPoolExecutor(1 if a.serial else len(names)) as ex:
        for n in names:
            dep = AFTER.get(n)
            futures[n] = ex.submit(after, n, dep) if dep in names else ex.submit(run, n)
        results = {n: f.result() for n, f in futures.items()}
    failed = []
    for n in names:
        name, code, secs, out = results[n]
        skipped = code == 0 and out.startswith("SKIPPED")  # D-RS-RELCLEAN-02a: a step that did not run is not shown as ok
        print(f"=== {name}: {'SKIPPED' if skipped else 'ok' if code == 0 else f'FAILED ({code})'} in {secs:.0f} s")
        if out:
            print(out if code else "\n".join(out.splitlines()[-3:]))
        if code:
            failed.append(name)
    print(f"=== check: {'all passed' if not failed else 'FAILED: ' + ', '.join(failed)} in {time.time() - t0:.0f} s")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
