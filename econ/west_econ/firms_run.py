"""The firm engine's runner (D-RS-F1-01 .. 03): waterfall_firms on the pinned states and firm tables.

    python -m econ.west_econ.firms_run batch --table z7_notesla --states S0q_squeezed,S4_policed --root <dir> [--floor 0.02]
                                             [--seeds 1,2,3,4,5] [--jobs 4] [--firm-draws 1] [--cases dummy,lo,hi] [--engine-v2 <file>]
    python -m econ.west_econ.firms_run one   --table ... --state ... --seed ... --case lo|hi|dummy --out <dir> [--floor] [--engine-v2]

It is the Python form of retal_v2's tools/runs/run_d438z7_firms.sh / run_d438m_firms.sh / run_d438_firms.sh (the release firm
runners), with the same engine arguments and read-back gates:
    waterfall_firms states_v2/<state>.yaml --seed s --out <root>/seed<s>/<state> --firms states_v2/inputs/<table>
        --draws 2000 (500 and --dummy for the dummy) --line-sub line_inputs/ENGINE_ALLCES_D435H.csv --line-sigma line_inputs/SIGMA_D435.csv
        --line-sigma-map states_v2/inputs/SIGMA_D435_MAP.csv --unresolved-as sub (lo) | nosub (hi, dummy)
    env D438_FIRM_DRAWS (per-firm per-draw arrays, output only), D438_WINDOW_CAP=0 (the K block clock), D435_STEP_DRAWS unset.
The allocator sigma floor (D-RS-A2-06): waterfall_firms has no flag for it (it calls waterfall_v2's allocator), so this runner sets
waterfall_v2.ALLOC_SIGMA_FLOOR through the engine's own alloc_sigma_floor_from (the same range check), and env D435_ALLOC_SIGMA_FLOOR
for the no-firm path (waterfall_v2.main); at a floor other than 0.05 it adds MANIFEST alloc_sigma_floor {value, source} as
waterfall_v2 does, so the pool compares it like the other run inputs. Default floor: 0.02 (the rebuild; 0.05 = the release engine).
--engine-v2 <file> (the reproduction gate only): run against another waterfall_v2 file (e.g. the release z7 runs' 7adaaac4) placed in
a folder that mirrors this one (its sibling sens_defaults_*.yaml and states_v2/); that engine has no floor, so --floor must be 0.05.
Every pinned file is checked first (PINS.csv); a run is refused on any difference.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
INPUTS = HERE / "states_v2" / "inputs"
# table -> (file, sha256, pool_firms --table name)
TABLES = {
    "k_main": ("FIRMS_D438.csv", "c28b46cdb55828d41856e94dec177db8f5b77345d67813dd2768e912a47b8ed9", "main"),
    "k_notesla": ("FIRMS_D438_NO_TESLA.csv", "04e06ab9837342332db3a3a487708768455aad7eb807087496cb82721e7f31a9", "notesla"),
    "z7_main": ("FIRMS_D438M2_Z7.csv", "c37762f0c295b4aeab865b2e2625e04d41cc4949db61105b9152ea39ed79ea5e", "z7_main"),
    "z7_notesla": ("FIRMS_D438M2_Z7_NO_TESLA.csv", "655c631fc64c9cab23dd622e2ba980b17863fcfadb736dab2f2752e2cc5642d1", "z7_notesla"),
}
CASES = {"dummy": "_DUMMY_LINESUB-nosub", "lo": "_LINESUB-sub", "hi": "_LINESUB-nosub"}
DRAWS, DUMMY_DRAWS = 2000, 500
MIN_FREE_GB = 5.0


def engine_argv(table: str, state: str, seed: int, case: str, out: Path, draws: int = DRAWS, dummy_draws: int = DUMMY_DRAWS) -> list[str]:
    """waterfall_firms' command line for one table, state, seed and case, as the release firm runners called it."""
    from econ.west_econ import LINE_SIGMA, LINE_SIGMA_MAP, LINE_SUB, LINE_SUB_BY_STATE, STATES_DIR

    a = [str(STATES_DIR / f"{state}.yaml"), "--seed", str(seed), "--out", str(out), "--firms", str(INPUTS / TABLES[table][0])]
    a += ["--draws", str(dummy_draws), "--dummy"] if case == "dummy" else ["--draws", str(draws)]
    a += ["--line-sub", str(LINE_SUB_BY_STATE.get(state, LINE_SUB)), "--line-sigma", str(LINE_SIGMA), "--line-sigma-map", str(LINE_SIGMA_MAP)]
    a += ["--unresolved-as", "sub" if case == "lo" else "nosub"]
    return a


def load_engine_v2(path: str | None):
    """The waterfall_v2 module waterfall_firms will import: the pinned econ copy, or (gate only) another file under the same name."""
    import econ.west_econ as pkg

    if path:
        spec = importlib.util.spec_from_file_location("econ.west_econ.waterfall_v2", path)
        m = importlib.util.module_from_spec(spec)
        sys.modules["econ.west_econ.waterfall_v2"] = m
        spec.loader.exec_module(m)
        pkg.waterfall_v2 = m
        return m
    from econ.west_econ import waterfall_v2

    return waterfall_v2


def run_one(a) -> int:
    """One firm-engine run (subcommand one): pin and table checks, the run at the set floor, then the read-back gates."""
    from econ.west_econ import check_pins, sha256

    bad = check_pins()
    if bad:
        print("refused: inputs differ from PINS.csv:\n  " + "\n  ".join(bad), file=sys.stderr)
        return 2
    fname, fsha, _ = TABLES[a.table]
    if sha256(INPUTS / fname) != fsha:
        print(f"refused: {fname} is not the frozen table {fsha}", file=sys.stderr)
        return 2
    os.environ.pop("D435_STEP_DRAWS", None)
    os.environ.pop("D435_CLASS_DRAWS", None)
    os.environ["D438_WINDOW_CAP"] = "0"
    os.environ["D438_FIRM_DRAWS"] = str(a.firm_draws)
    V = load_engine_v2(a.engine_v2)
    if hasattr(V, "alloc_sigma_floor_from"):
        V.ALLOC_SIGMA_FLOOR, _src = V.alloc_sigma_floor_from(repr(a.floor))
        if a.floor != V.ALLOC_SIGMA_FLOOR_DEFAULT:
            os.environ["D435_ALLOC_SIGMA_FLOOR"] = repr(a.floor)  # the no-firm path (waterfall_v2.main) reads it
        else:
            os.environ.pop("D435_ALLOC_SIGMA_FLOOR", None)
    elif a.floor != 0.05:
        print(f"refused: {a.engine_v2} has no allocator sigma floor (it is 0.05 there); --floor {a.floor}", file=sys.stderr)
        return 2
    from econ.west_econ import waterfall_firms as WF

    out = Path(a.out)
    argv = engine_argv(a.table, a.state, a.seed, a.case, out, a.draws, a.dummy_draws)
    rc = WF.main(argv)
    if rc:
        return rc
    tag = CASES[a.case]
    mp = out / f"MANIFEST{tag}.json"
    m = json.loads(mp.read_text())
    if a.floor != 0.05 and "alloc_sigma_floor" not in m:  # waterfall_v2's own key (the firm path writes none)
        m["alloc_sigma_floor"] = dict(value=a.floor, source="--alloc-sigma-floor (econ.west_econ.firms_run; waterfall_v2.ALLOC_SIGMA_FLOOR)")
        mp.write_text(json.dumps(m, indent=1))
    why = read_back(out, tag, a.firm_draws)
    if why:
        print(f"GATE: {why}", file=sys.stderr)
        return 3
    return 0


def read_back(d: Path, tag: str, firm_draws: int) -> str:
    """The release runners' read-back gates (run_d438z7_firms.sh gates()): '' when every gate passes."""
    import pandas as pd

    m = json.loads((d / f"MANIFEST{tag}.json").read_text())
    why = []
    if "firms" in m and bool((m.get("firm_draws") or {}).get("on")) is not (firm_draws == 1):
        why.append(f"firm_draws {(m.get('firm_draws') or {}).get('on')} but D438_FIRM_DRAWS={firm_draws}")
    if "firms" in m and (m.get("window_cap") or {}).get("on") is not False:
        why.append(f"window_cap {m.get('window_cap')}")
    if not m.get("additivity_gate_pass"):
        why.append(f"(A) additivity gate {m.get('additivity_gate_max_abs_diff')}")
    if "firms" in m and not (m.get("tonne_gate") or {}).get("passed"):
        why.append(f"tonne gate {m.get('tonne_gate')}")
    C = pd.read_csv(d / f"V2_CHECKS{tag}.csv")
    idn = C[C["check"].str.startswith("identity")]["value"]
    if len(idn) == 0 or float(idn.max()) >= 1e-6:
        why.append(f"identity {float(idn.max()) if len(idn) else 'missing'}")
    A = C[C["check"].str.startswith("D438 (A)")]["value"]
    if len(A) and float(A.max()) >= 1e-6:
        why.append(f"D438 (A) row {float(A.max())}")
    fit = d / f"V2_FIRMS_FIT{tag}.csv"
    if fit.exists() and fit.stat().st_size > 1:
        F = pd.read_csv(fit)
        if len(F) and float(F["sum_rule_max_dev"].max()) > 1e-12:
            why.append(f"D438-b / D438-j sum rule {float(F['sum_rule_max_dev'].max())}")
    return "; ".join(why)


def batch(a) -> int:
    """Every seed x state x case not yet done, each as a subprocess (<= jobs at once); stops on a failure or low disk."""
    root = Path(a.root).expanduser()
    (root / "logs").mkdir(parents=True, exist_ok=True)
    (root / "markers").mkdir(exist_ok=True)
    if (root / "STOPPED").exists():
        print(f"refused: {root / 'STOPPED'} exists (read the log, fix, remove it)")
        return 2
    setting = dict(table=a.table, floor=a.floor, firm_draws=a.firm_draws, engine_v2=a.engine_v2 or "econ/west_econ/waterfall_v2.py")
    sp = root / "SETTING.json"
    if sp.exists() and json.loads(sp.read_text()) != setting:
        print(f"refused: {root} was started with {sp.read_text()}, not {setting}")
        return 2
    sp.write_text(json.dumps(setting, indent=1))
    states, seeds, cases = a.states.split(","), [int(s) for s in a.seeds.split(",")], a.cases.split(",")
    log = open(root / "logs" / "RUNNER.log", "a")

    def say(msg):
        line = f"{time.strftime('%F %T')} {msg}"
        print(line, flush=True)
        log.write(line + "\n")
        log.flush()

    say(
        f"firms_run batch start table={a.table} floor={a.floor} states={states} seeds={seeds} cases={cases} jobs={a.jobs} "
        f"engine_v2={setting['engine_v2']} commit={subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=REPO, capture_output=True, text=True).stdout.strip()}"
    )
    jobs = [(s, st, c) for s in seeds for st in states for c in cases if not (root / "markers" / f"DONE_{s}_{st}_{c}").exists()]
    stop = {"why": None}

    def go(job):
        s, st, c = job
        if stop["why"]:
            return job, None
        free = shutil.disk_usage(Path.home()).free / 2**30
        if free < MIN_FREE_GB:
            stop["why"] = f"under {MIN_FREE_GB} GiB free ({free:.1f})"
            return job, None
        out = root / f"seed{s}" / st
        out.mkdir(parents=True, exist_ok=True)
        cmd = [
            sys.executable,
            "-m",
            "econ.west_econ.firms_run",
            "one",
            "--table",
            a.table,
            "--state",
            st,
            "--seed",
            str(s),
            "--case",
            c,
            "--out",
            str(out),
            "--floor",
            repr(a.floor),
            "--firm-draws",
            str(a.firm_draws),
            "--draws",
            str(a.draws),
            "--dummy-draws",
            str(a.dummy_draws),
        ] + (["--engine-v2", a.engine_v2] if a.engine_v2 else [])
        t0 = time.time()
        with open(root / "logs" / f"seed{s}_{st}_{c}.log", "w") as lf:
            p = subprocess.run(cmd, cwd=REPO, stdout=lf, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONPATH=str(REPO)))
        if p.returncode:
            stop["why"] = f"seed {s} {st} {c}: exit {p.returncode} (log logs/seed{s}_{st}_{c}.log)"
            return job, None
        (root / "markers" / f"DONE_{s}_{st}_{c}").write_text(time.strftime("%F %T"))
        return job, round(time.time() - t0, 1)

    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for f in as_completed([ex.submit(go, j) for j in jobs]):
            (s, st, c), dt = f.result()
            if dt is not None:
                say(f"ok   seed {s} {st} {c} {dt}s")
    if stop["why"]:
        say(f"STOP: {stop['why']}")
        (root / "STOPPED").write_text(stop["why"])
        return 1
    (root / "DONE").write_text(time.strftime("%F %T"))
    say("firms_run batch end")
    return 0


def main(argv=None) -> int:
    """Command line: subcommands batch and one."""
    ap = argparse.ArgumentParser(prog="python -m econ.west_econ.firms_run", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("batch", "one"):
        p = sub.add_parser(name)
        p.add_argument("--table", choices=sorted(TABLES), required=True)
        p.add_argument("--floor", type=float, default=0.02, help="allocator sigma floor (0.02 the rebuild, D-RS-A2-06; 0.05 the release)")
        p.add_argument("--firm-draws", type=int, choices=(0, 1), default=1)
        p.add_argument("--draws", type=int, default=DRAWS)
        p.add_argument("--dummy-draws", type=int, default=DUMMY_DRAWS)
        p.add_argument("--engine-v2", default=None, help="gate only: another waterfall_v2 file (in a folder mirroring this one)")
        if name == "batch":
            p.add_argument("--states", required=True)
            p.add_argument("--seeds", default="1,2,3,4,5")
            p.add_argument("--cases", default="dummy,lo,hi")
            p.add_argument("--root", required=True)
            p.add_argument("--jobs", type=int, default=4)
        else:
            p.add_argument("--state", required=True)
            p.add_argument("--seed", type=int, required=True)
            p.add_argument("--case", choices=sorted(CASES), required=True)
            p.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    return batch(a) if a.cmd == "batch" else run_one(a)


if __name__ == "__main__":
    raise SystemExit(main())
