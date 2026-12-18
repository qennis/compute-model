"""The full results grid (SPEC_v1 sections 2-3): one command, every library entry x combo x side x axis x
line x horizon, on the shared draw index (seeds 1-5 x 2,000), written to grid/GRID.csv with grid/GRID_MANIFEST.json and grid/GRID_NOTES.csv.

    python -m grid.build --run-id <id> [--jobs 6] [--scratch DIR] [--keep-scratch] [--seeds 1 2 3 4 5] [--n 2000]
    python -m grid.build --run-id <id> --plan-only          # print the combos and stop
    python -m grid.build --run-id <id> --export-series DIR [--set-model K=V ...]   # also the per-draw quarterly series (D-RS-QX-01)
    python -m grid.build register-canonical --run-id <id>   # register a run as the new canonical (D-RS-GRID-09)

Decisions: analysis_plan/decisions.yaml D-RS-GRID-01 .. D-RS-GRID-10. In short:
  * Combos (D-RS-GRID-01): every example policy alone (R0) and paired with its trigger retaliation (retal_tcf where the policy's fold
    is drawn, `concession_u`; else retal_tc); the headline pairs (match_s4281 + retal_tc, match_fold + retal_tcf) x every realloc_*
    response, alone and with each other example flag response (idle_tools, idle_tools_net_ai, buy_ahead_none, demand_response_none,
    service_local, fade_discrete, fleet_wear_by_group (D-RS-B4W-04), fleet_wear_shared (D-RS-B4A-02), fleet_wear_anchored_v1 (D-RS-B4A-05), and any example response added later); every example months-model retaliation alone; every example
    v2 retaliation entry (incl. neither-renewed); chain_cowos30 / 60. Stub entries that are no other entry's base get their planned
    combos written not_built with the stub's reason, so they slot in by re-running once they become examples.
  * The side an entry does not shock is not_built in an entry-alone combo (no China cells for a retaliation alone, no West compute
    cells for a policy alone): never a zero by construction (D-RS-GRID-02).
  * Engines (D-RS-GRID-03): months and compute_pct from the default config (model.bseries.series at the phase-6 lead slice: the
    registered headline's model; West = the build-out); China h100e / gw from the D1 levels post-processor (the config's stock_def: all by default since D-PILZ-MERGE-ALLCOMPUTE-01, fu before) on the same runs;
    West h100e / gw from the C2 min-of-paths core (model.west_core stockflow, a levels-only run beside the default; provisional
    while the flag is off by default); v2 states' West months from the B1 runner (variant main), their West h100e / gw from the C2
    core on B1's texts.
  * usd (D-RS-GRID-04): USD million on every usd cell; B4's parts and B2 / B3 / B5 components in the `sector` column, the line's
    reading in the total row; see the decision for each line.
  * Status and notes (D-RS-GRID-05): each component's status / grade carried; every West cell that reads the build-out's power path is
    provisional with the note "gate0 pending census ruling" (D-RS-C2-G0 / D-RS-INT-07); every not_built cell has a reason in
    GRID_NOTES.csv; labels of D-RS-INT-TAKEOVER and D-RS-INT-FADE travel with their cells.

Phases: (1) West jobs per seed (parallel): the C2 core's levels for every retaliation text the plan needs and for every v2 state,
plus the West months of the retaliations alone, to a scratch .npz each; (2) core jobs per combo group (parallel, each over all seeds):
series, D1 levels, B4 / B2 / B3 usd, summarised in-process into a partial grid; (3) assembly: B5 export revenue, A2's v2 usd part, F1's firm_loss part,
fill_not_built, notes, validate_grid, GRID.csv, the manifest. The scratch folder is deleted at the end unless --keep-scratch.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import gc
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.paths import data_dir

ROOT = Path(__file__).resolve().parents[1]
GRID_DIR = ROOT / "grid"
OUT = GRID_DIR / "GRID.csv"
MANIFEST = GRID_DIR / "GRID_MANIFEST.json"
NOTES = GRID_DIR / "GRID_NOTES.csv"
A2_PART = GRID_DIR / "parts" / "a2_west_econ.csv"
A2_NOTES = GRID_DIR / "notes" / "a2_west_econ.csv"
F1_PART = GRID_DIR / "parts" / "f1_firm_loss.csv"  # F1's firm_loss (D-RS-F1-04 / -05), carried in like the A2 part
F1_NOTES = GRID_DIR / "notes" / "f1_firm_loss.csv"
TAKEOVER_NOTES = GRID_DIR / "notes" / "realloc_none_service_cut.csv"
# external inputs (D-RS-RELCLEAN-02): under the data root (pipeline.paths.data_dir: $MATCH_DATA_DIR, else ~/match_data, else data_ext/),
# or each set on its own by MATCH_B1_CUTS / MATCH_V2_RUNS; checked before phase 1 (preflight)
B1_CUTS = Path(os.environ.get("MATCH_B1_CUTS") or data_dir() / "restructure_b1" / "cuts.parquet")
V2_RUNS = Path(os.environ.get("MATCH_V2_RUNS") or data_dir() / "retal_v2_runs" / "d438")
PARAM_DIRS = ("params", "params_resp")  # one table: rows are keyed by name, so extra dirs move no other draw (the West core's rows are in
#                                             params/west_core.csv since D-RS-C2-14; D-RS-GRID-25)
SEEDS = (1, 2, 3, 4, 5)
N_PER_SEED = 2000
QH = (4, 8, 12, 16, 28)
CAL = ("2027Q1", "2027Q4", "2028Q4", "2030Q4")  # calendar horizons, each the END of that quarter on every side (D-RS-GRID-36):
# the West core's level at label L is end-of-L; China's (D1, D-RS-D1T-01) is start-of-L, so China's end-of-L is its step L + 1
LAST_LABEL = "2035Q4"  # the run's final quarter (configs/toy.yaml horizon)
CN_EOQ = 1  # China level index offset for an end-of-quarter cell (D-RS-GRID-36)
YEARS = (2027, 2028, 2029, 2030)
START_YEAR = 2027
HEADLINE = ("match_s4281", "retal_tc")
# D-RS-A10PAIR-01: combos whose fade_loss rest_fleet cell is the paired reading, the cut loss with service fade on less the same
# package with model.service_mode none on the same draws (one extra China-only run per seed), in place of the capped upper reading
PAIRED_FADE = ("ndaa_fy27_final+retal_tc",)
FOLD_PAIR = ("match_fold", "retal_tcf")
# D-RS-FILL237-02: (policy, retaliation) pairs run as one core combo each (no response), beside each policy's trigger pairing
# D-RS-FILL238-01 / -02: the fold-allies and H200-alone states at their trigger pairings, listed for the record (the plan deduplicates)
EXTRA_PAIRS = (("ndaa_fy27_final", "retal_tai"), ("match_ndaa10323_fold_allies", "retal_tcf"), ("ndaa_fy27_final_h200", "retal_tc"))
DEFAULT_EQUIV = ("buy_ahead", "demand_response")  # the config's defaults: a combo without their _none twin is that combo
CHAIN = {"chain_cowos30": {"cowos": 0.3}, "chain_cowos60": {"cowos": 0.6}}
GATE0 = "gate0 pending census ruling (D-RS-C2-G0; west.gate0 0.08|0.13|0.34 vs main's census 0.08|0.13|0.2; D-RS-INT-07)"
CANON_RUNS = (  # the canonical runs the headline is shown beside (evidence/tables/run_roles.csv), on their own draws (seed 1 x 1,000)
    {"run_id": "p6-3a18d479370d", "role": "canonical (seq 49)", "date": "2026-11-18"},
    {"run_id": "p6-c9e2eca0895e", "role": "canonical (seq 51, the last before the restructure)", "date": "2026-12-02"},
)
CANON_FILE = "runs/{run}/slice_p-central_op-defect/headline_table5.csv"
SIDE_SERIES = {"china": "delay_china_installed", "west": "delay_west_installed", "relative": "relative_installed"}
# F1's firm_loss: picked up when present, either as a module econ.west_econ.firm_loss with
# grid_part(run_id, seeds, n) -> a grid frame, or as a written part grid/parts/f1_firm_loss.csv (D-RS-GRID-12)
F1_MODULE = "econ.west_econ.firm_loss"
WEST_CORE_DEFAULT = [False]  # set at run start from configs/toy.yaml (model.west_core == stockflow: the core is the default West)
GATE0_PENDING = False  # the census ruling is settled (the widening stands): no gate0 reason (D-RS-GRID-13)
TIERS = GRID_DIR / "GRID_TIERS.csv"
D1_GAP_FAIL = 1e-3  # D-RS-GRID-25: D1's sources-sum check fails the build above this relative gap
D1_GAP_NOTE = (
    "largest relative gap, over draws, steps and scenarios, between D1's by-source China stock and the run's own total; "
    "the seed-1 smoke found 3.0e-4 in 5 of 2,000 draws at the last step (text_jpresist_alone, shocked), an open D1 finding"
)
GRID_DECISIONS = [f"D-RS-GRID-{i:02d}" for i in range(1, 44)] + ["D-RS-GRID-41a", "D-RS-GRID-42a"]  # every decision governing the build (D-RS-GRID-22)
CTS_TABLE = GRID_DIR / "CTS_COMPARISON.csv"
PROBE_TABLE = GRID_DIR / "GRID_CTS_PROBE.csv"  # D-RS-GRID-39
MONTHS_LINE = {"installed": "delay_installed", "used_trend": "delay_in_use_trend", "used_flat": "delay_in_use_flat"}
WEST_LINES = ("installed", "powered", "in_use", "added_q", "installed_power", "power_short", "power_capacity", "power_bound")
WEST_M = ("installed", "powered", "in_use", "added_q", "power_capacity")  # H100e lines (-> million H100e in the grid)
SRC = ("domestic", "licensed", "smuggled", "compliant", "stockpile", "rented_abroad")
TAKEOVER_LABEL = (
    "D-RS-INT-TAKEOVER label: Assumes China does not reallocate. One practitioner expects a service cut to hand China the "
    "fleet and says moving tools is then easier than reverse engineering (a capability, not intent). If China reallocates "
    "at any intensity above ~0.05, this row moves toward the full row (~0.1 months). Not a fourth response; no probability."
)
# Fleet-wear named slices (D-RS-B4W-04, D-RS-B4A-02, D-RS-B4A-05). The default is model.fleet_wear consistent (D-RS-B4A-05: one rest
# output per run with the uniform slack h); anchored v1, shared (known wrong in mechanism) and by_group run beside it, never averaged.
WEAR_DEFAULT_NOTE = (
    "model.fleet_wear consistent, the default since D-RS-B4A-05 (by_group's split of each tool group; the rest of the fleet "
    "at ONE output per run, the same for its wear and its cost: per chain R = min(1, (1 + h) x min r), h = "
    'fleet.rest.headroom from reported fab utilisation (RFL-009), R_logic = out["rest"]; the HBM chain reads its own R at '
    "the same h, an extrapolation from logic fabs). Against the default before, anchored v1: consistent - v1, M x TC "
    "realloc_none relative months, paired median -0.07 at q16 (p05 -1.60, p95 +0.34) and -0.40 at q28 (p05 -4.28, "
    "p95 +0.37) (validation/restructure/b4a/CONSISTENT_MEASURE.csv, seed 1 x 10,000); the medians of the levels move "
    "more: q16 7.72 -> 7.36, q28 18.93 -> 17.91 (shared 8.22 / 19.43). WHAT IT DOES TO THE REST'S BINDER: on logic "
    "the default is by_group x (1 + h): the rest's binding group runs at (1 + h) x its baseline utilisation, not full "
    "(highest logic u_rest p50 0.889 at q16, 0.866 at q28; at 1 in 26% of draws; "
    + "Fable's check round 2, CHECK_B4A_FABLE.csv, seed 1 x 300, M x TC"
    + " realloc_none). "
    "That is the pinning both debate sides rejected for by_group; it is kept because the evidence-based h, not the "
    "uncalibrated bu, sets the slack (the bu gap below is resolved, D-RS-BU-01d). CAVEATS: where a logic group clips at 1 (28.5% of "
    'the cut draw-steps) its wear implies less than the costed output out["rest"] (p50 0.027, max 0.133 of baseline '
    "output; bounded by h); and the HBM rest's own output loss is in no cost line (R_hbm < R_logic in 35% of "
    "realloc_none draws at q16 and 84% of realloc_full ones). Slices against the default, the same "
    "cells, paired median q16 / q28: shared +0.53 / +0.93, anchored v1 +0.07 / +0.40, by_group -0.26 / -0.35 "
    ""
    + "(validation/restructure/b4a/CONSISTENT_SLICE_SIZES.csv, seed 1 x 10,000)"
    + ". shared (one pool wearing at the AI chain's utilisation) is KNOWN WRONG IN MECHANISM (main's "
    "ruling, D-RS-B4W-01); by_group - shared was -0.87 at q16 and -1.43 at q28 on B4w's draws. bu GAP, RESOLVED (main, D-RS-BU-01d): the "
    "model's baseline per-group utilisation bu (a model output; ~0.77 is litho's, slack behind the etch / HBM bottleneck, not the "
    "binder's, which runs at 1.0 by construction; D-RS-BU-01c) against reported wafer-level fab "
    "utilisation (~94%, grade B) was a per-group misread of a wafer-level rate (read as the binding step's; our reading); bu still "
    "sets each rest group's wear level (R x bu / r)"
)
WEAR_SLICES = {
    "fleet_wear_by_group": (
        "D-RS-B4W named slice, not the headline: model.fleet_wear by_group (each fab group's part pool wears at its own "
        "utilisation, the rest at the baseline's times its own bottleneck). Read beside {twin} (the default, consistent, "
        "D-RS-B4A-05). It holds the rest's binding group at its baseline utilisation bu after the cut (after a litho cut usually litho, "
        "baseline ~0.77; D-RS-BU-01c), which "
        "both debate sides called a low end (DEBATE_FLEET_WEAR.csv); the default holds it at (1 + h) x bu, the same "
        "pinning scaled by 1 + h, and sits only 0.26 / 0.35 months above it (below). M x TC realloc_none "
        "relative months, paired by_group - consistent: median -0.26 at q16 (p05 -0.78, p95 0.00) and -0.35 at q28 "
        "(p05 -1.15) "
        + "(validation/restructure/b4a/CONSISTENT_SLICE_SIZES.csv, seed 1 x 10,000)"
        + "; by_group - shared -0.87 at q16 and -1.43 at q28 (B4w's draws)."
    ),
    "fleet_wear_shared": (
        "D-RS-B4A named slice, not the headline: model.fleet_wear shared, the rule before D-RS-B4A-02 (every tool group's "
        "whole part pool wears at the AI chain's utilisation), KNOWN WRONG IN MECHANISM (main's ruling, D-RS-B4W-01). Read "
        "beside {twin} (the default, consistent). M x TC realloc_none relative months, paired shared - consistent: median "
        "+0.53 at q16 (p05 -0.05, p95 +2.65) and +0.93 at q28 (p95 +5.25); mix / floor / full about 0 at the median "
        + "(validation/restructure/b4a/CONSISTENT_SLICE_SIZES.csv, seed 1 x 10,000)"
        + "; under a reallocation policy shared's paired realloc_cost is negative in 56.6-65.4% of draws (an "
        "artifact of the one pool; CONSISTENT_MEASURE.csv)."
    ),
    "fleet_wear_anchored_v1": (
        "D-RS-B4A named slice, not the headline: model.fleet_wear anchored, the default from D-RS-B4A-02 to "
        "D-RS-B4A-05 (the rest rebalanced from its own baseline balance, each group at F x bu / r). It wears the rest "
        'at F but costs it at out["rest"] (two rest outputs per run, D-RS-B4A-03), and its slack comes from the '
        "model's baseline utilisation bu, not from reported fab utilisation. Read beside {twin} (the default, "
        "consistent). M x TC realloc_none relative months, paired anchored v1 - consistent: median +0.07 at q16 "
        "(p05 -0.34, p95 +1.60) and +0.40 at q28 (p95 +4.28) " + "(validation/restructure/b4a/CONSISTENT_SLICE_SIZES.csv, seed 1 x 10,000)" + "."
    ),
}
WEAR_SLICE = "fleet_wear_by_group"  # B4w's name, kept for readers; WEAR_SLICES is the set
WEAR_LABEL = WEAR_SLICES[WEAR_SLICE]
REALLOC_NOTE = (
    "direct reading, the line (D-B4-01, D-RS-B4W-02): rest_loss less the same scenario's rest_loss_cut; zero under realloc_none "
    "by construction; status by its own reasons (ok on the registered pairs; provisional on a new policy or a named slice). The "
    "paired reading (rest_loss less realloc_none's rest_loss_cut) is a PROVISIONAL DIAGNOSTIC, not carried as a cell: under the "
    "shared fleet wear (the rule before D-RS-B4A-02, known wrong in mechanism) its median is negative (the rest inherits the AI "
    "chain's lower wear, an artifact: D-RS-B4W-01); under the default consistent (D-RS-B4A-05) it is non-negative in "
    '93.1-100% of draws, and the default wears the rest at the same output, out["rest"], that prices this line (logic '
    "only: the HBM rest's own loss is in no cost line, D-RS-B4A-05); "
    "econ.china_econ.run part paired_diagnostic; the four settings in validation/restructure/b4a/CONSISTENT_MEASURE.csv"
)
OWNED_NOTE = (
    "Chinese-owned basis (D-RS-B4W-03): realloc_cost and fade_loss value the core's Chinese-owned fleet (litho.N_W0, P2S-001) at "
    "B16-001's Chinese-owned fab-gate value, so no foreign-owned scaling is applied to them (it would count it twice); "
    "idle_stockpile_cost scales the customs fleet value and import pace by econ.cn.cn_owned_share 0.75|0.86|0.94 (grade C, "
    "P2S-001-q1; low widened by D-RS-PX3-05; D-B4-04)"
)
FADE_GAP = "{FADE_GAP}"  # replaced per combo at assembly by the run's own paired gap (fade_gap_text, D-RS-GRID-14)
FADE_LABEL = (
    "D-RS-INT-FADE named slice, not the headline: " + FADE_GAP + "; show the no-fade figure "
    "beside it at q16 and q28 (q24 is not in the grid's catalogue; D-RS-GRID-11): the companion combo is the same combo with "
    "fade_none in place of fade_discrete; the process-class rows copy the scanner rows without a source; the stockout term "
    "overlaps the parts pools; a fixed hard-down counts as fully restored."
)


# --- small helpers ------------------------------------------------------------------------------------------------------------------


def sh(*args) -> str:
    """Run a command in the repo root and return its stripped stdout (empty on failure)."""
    return subprocess.run(list(args), capture_output=True, text=True, cwd=ROOT, check=False).stdout.strip()


def blob(path: str) -> str:
    """The git blob sha (12) of a module file at HEAD, plus '+' if the working copy differs."""
    b = sh("git", "rev-parse", f"HEAD:{path}")[:12] or "untracked"
    dirty = sh("git", "status", "--porcelain", "--", path)
    return b + ("+" if dirty else "")


MODULES = {
    "core": ["model/bseries.py", "model/bchina.py", "model/bwest.py", "model/phase2.py"],
    "west_core": ["model/west_core.py"],
    "levels_d1": ["pipeline/levels/china.py"],
    "b1": ["pipeline/restructure/b1_run.py"],
    "b2": ["pipeline/econ/replacement_cost.py"],
    "b3": ["pipeline/retal/toolrev.py"],
    "b4": ["econ/china_econ/rest.py", "econ/china_econ/idle.py"],
    "b5": ["econ/china_econ/export_revenue.py"],
    "a2": ["econ/west_econ/grid_part.py", "econ/west_econ/waterfall_v2.py"],
    "f1": ["econ/west_econ/firms_grid.py", "econ/west_econ/waterfall_firms.py", "econ/west_econ/waterfall_v2.py"],
    "grid": ["grid/build.py", "grid/writer.py"],
}


def module_sha(key: str) -> str:
    """A short hash of the git blob shas of one module group's files (MODULES[key])."""
    return hashlib.sha256("|".join(blob(p) for p in MODULES[key]).encode()).hexdigest()[:12]


def quarterly_grid(horizon: dict):
    """core.make_grid, refusing a sub-stepped grid (BUG-03, BUG-10; D-RS-AUD-01): the cores' t=0 cohort weights are (1 + g dt)^-k, exact only at
    dt = 1, bwest._Pairwise sums at most 128 steps, and west_core is quarterly only; the grid is built at steps_per_quarter 1."""
    from model.core import make_grid

    spq = int(horizon.get("steps_per_quarter", 1))
    if spq != 1:
        raise SystemExit(f"grid.build: horizon.steps_per_quarter is {spq}; the grid is built on the quarterly grid only (BUG-10, D-RS-AUD-01)")
    return make_grid(horizon)


MODEL_SET_ENV = "GRID_EXPORT_MODEL_SET"  # --set-model (D-RS-QX-01): JSON {key: value} on cfg["model"], export runs only; the
#                                              environment carries it to every worker's setup(); unset: the config as it is


def model_set() -> dict:
    """The --set-model overrides passed to workers through the environment ({} when unset)."""
    return json.loads(os.environ.get(MODEL_SET_ENV) or "{}")


def setup():
    """(lead cfg, combined table, grid, library)."""
    from model import core
    from pipeline.restructure import policy_run as pr

    cfg = pr.lead_cfg()
    if model_set():
        cfg["model"] = {**cfg["model"], **model_set()}
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    dirs = [ROOT / d for d in PARAM_DIRS if (ROOT / d).is_dir()]
    table = core.apply_overrides(core.load_params(dirs), cfg.get("overrides"))
    return cfg, table, quarterly_grid(cfg["horizon"]), library()


def library():
    """The policy library, with the module tables' row ids as extra params."""
    from library import default_context, load_library
    from pipeline.restructure import policy_run as pr

    return load_library(ctx=default_context(extra_rows=tuple(pr.module_table().index)))


def batch_P(table, cfg, seed, n):
    """The parameter batch for one seed: the config's sampled rows plus A1's module rows, on the shared draw index."""
    from draws.index import module_matrix
    from model import batch, core
    from pipeline.restructure import policy_run as pr

    names, X = core.sample(table, n, seed, *core.sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    # A1's module rows (library/params/a1_policies.csv), drawn as module a1_policies on the index (D-RS-A1-03, draws/README)
    mt = pr.module_table()
    mn, MX = module_matrix(pr.MODULE, mt, cfg, seeds=[seed], n=n)
    for name in mt.index:
        P[name] = MX[:, mn.index(name)] if name in mn else float(mt.value_central[name])
    return P


# --- the plan -----------------------------------------------------------------------------------------------------------------------


def _mi(lib, i):
    """An entry's model inputs, through the library's guard: a non-default timing / leakage is refused (D-RS-RELCLEAN-02b)."""
    from library import refuse_unmapped, to_model_inputs

    return refuse_unmapped(to_model_inputs(lib.get(i)), i)


def trigger_retal(lib, pid) -> str:
    """The policy's headline pairing (D-RS-GRID-01): retal_tcf where its fold is drawn (concession_u), else retal_tc."""
    return "retal_tcf" if "concession_u" in _mi(lib, pid).c_A else "retal_tc"


def sunset_of(cfg, c_A) -> bool:
    """Whether a retaliation text sunsets (its own key, else the config's)."""
    return bool(c_A.get("sunset", cfg["model"].get("sunset")))


def plan(lib, cfg, extra_realloc=()) -> dict:
    """{'core': [combo dicts], 'retal': [...], 'v2': [...], 'chain': [...], 'stub': [...]} (D-RS-GRID-01). extra_realloc: (policy, retal)
    pairs whose realloc combos an export run adds (--export-realloc, D-RS-QX-01d); empty: unchanged."""
    from library import combo_id
    from pipeline.validation.a3_responses import combine

    P: dict[str, list[dict]] = {"core": [], "retal": [], "v2": [], "chain": [], "stub": []}
    pols = lib.ids(kind="policy", status="example")
    resp_ex = lib.ids(kind="response", status="example")
    realloc = sorted(r for r in resp_ex if r.startswith("realloc_"))
    flags = sorted(r for r in resp_ex if not r.startswith("realloc_") and r not in DEFAULT_EQUIV)

    def core_combo(policy, retal, responses, label=""):
        mi = _mi(lib, policy)
        c_A, fl = (dict(mi.c_A), {}) if not responses else combine(lib, dict(mi.c_A), responses)
        cfg_model = {**mi.cfg_model, **fl}
        ids = [x for x in (retal, *responses) if x]
        cid = combo_id(policy, *ids, lib=lib)
        return {
            "entry": policy,
            "combo": cid,
            "policy": policy,
            "retal": retal or "R0",
            "responses": list(responses),
            "c_A": c_A,
            "cfg_model": cfg_model,
            "new_policy": lib.get(policy)["status"] == "example" and policy.startswith("pol_"),
            "label": label,
            "sunset": bool(retal) and sunset_of(cfg, c_A),
        }

    for p in pols:
        P["core"].append(core_combo(p, None, []))
        P["core"].append(core_combo(p, trigger_retal(lib, p), []))
    for pol, ret in EXTRA_PAIRS:
        P["core"].append(core_combo(pol, ret, []))
    for pol, ret in (HEADLINE, FOLD_PAIR):
        for r in realloc:
            P["core"].append(core_combo(pol, ret, [r]))
            for f in flags:
                P["core"].append(core_combo(pol, ret, [r, f]))
    for pol, ret in extra_realloc:  # D-RS-QX-01d: export runs only; no flag cross-products
        for r in realloc:
            P["core"].append(core_combo(pol, ret, [r]))
    seen: set = set()
    uniq = []
    for c in P["core"]:
        if c["combo"] not in seen:
            seen.add(c["combo"])
            uniq.append(c)
    P["core"] = uniq
    for r in lib.ids(kind="retaliation", status="example"):
        we = _mi(lib, r).west_econ
        if we:
            P["v2"].append({"entry": r, "combo": r, "state": we.get("state")})
        elif r != "retal_r0":
            P["retal"].append({"entry": r, "combo": r, "retal": r})
    for ch in CHAIN:
        P["chain"].append({"entry": ch, "combo": ch})
    if "takeover_no_unlock" in resp_ex and "pol_immersion_sales_ban_all" in pols:
        # D-RS-INT-TAKEOVER item 1: the ban's takeover reading (ban + takeover_no_unlock, the takeover taken as given) needs the engine
        # told the takeover happens (takeover_ban on the ban's text); the library entry carries no such key, so a run would be the ban
        # alone under another name: not built until the engine is wired for it (D-RS-GRID-15)
        P["stub"].append(
            {
                "entry": "pol_immersion_sales_ban_all",
                "combo": combo_id("pol_immersion_sales_ban_all", "takeover_no_unlock", lib=lib),
                "reason": "the ban's takeover reading (D-RS-INT-TAKEOVER item 1) needs takeover_ban on the ban's text so the engine "
                "takes the takeover as given; not wired in the library yet (a run would be the ban alone)",
            }
        )
    bases = {lib.get(i).get("base") for i in lib.ids()}
    for i in lib.ids(status="stub"):
        if i in bases:
            continue
        e = lib.get(i)
        why = f"stub entry ({e.get('label', '')}); not built until its lane makes it an example (re-run grid.build)"
        if e["kind"] == "policy":
            P["stub"].append({"entry": i, "combo": i, "reason": why})
        elif e["kind"] == "response":
            for pol, ret in (HEADLINE, FOLD_PAIR):
                P["stub"].append({"entry": pol, "combo": combo_id(pol, ret, "realloc_none", i, lib=lib), "reason": why})
            if i == "takeover_no_unlock" and "pol_immersion_sales_ban_all" in pols:  # D-RS-INT-TAKEOVER item 1: the conditional cell
                P["stub"].append(
                    {
                        "entry": "pol_immersion_sales_ban_all",
                        "combo": combo_id("pol_immersion_sales_ban_all", i, lib=lib),
                        "reason": why + "; the ban's takeover reading, conditional on a takeover (D-RS-INT-TAKEOVER)",
                    }
                )
        else:
            P["stub"].append({"entry": i, "combo": i, "reason": why})
    for i in lib.ids(status="out_of_scope"):  # D-RS-P3NDAA-01: listed with the stubs, never built
        e = lib.get(i)
        why = f"out_of_scope entry ({e.get('label', '')}): {' '.join(str(e.get('note', '')).split())}"
        P["stub"].append({"entry": i, "combo": i, "reason": why})
    return P


def west_texts(lib, cfg, P) -> dict:
    """{(retal id, sunset): c_Z} every core combo and retaliation alone needs (the core's run_pairs key)."""
    out = {}
    for c in P["core"]:
        if c["retal"] != "R0":
            out[(c["retal"], sunset_of(cfg, c["c_A"]))] = dict(_mi(lib, c["retal"]).c_Z)
    for r in P["retal"]:
        out[(r["retal"], False)] = dict(_mi(lib, r["retal"]).c_Z)
    return out


def groups(P, size=8) -> list[list[dict]]:
    """Core combos grouped by cfg_model (one engine config each), in chunks of `size` scenarios."""
    by: dict = defaultdict(list)
    for c in P["core"]:
        by[json.dumps(c["cfg_model"], sort_keys=True)].append(c)
    out = []
    for g in by.values():
        scen = list(dict.fromkeys(_scen(c) for c in g))
        for k in range(0, len(scen), size):
            keep = set(scen[k : k + size])
            out.append([c for c in g if _scen(c) in keep])
    return out


def _scen(c) -> str:
    """The allied name of a combo's China text: the policy plus its responses (a pair and its R0 alone share it)."""
    return "+".join([c["policy"], *c["responses"]])


# --- phase 1: West jobs -------------------------------------------------------------------------------------------------------------


def west_job(args) -> str:
    """Phase 1 for one seed: West core levels and months for the plan's retaliation texts and v2 states, to a scratch .npz."""
    seed, n, texts, v2_states, scratch, *opt = args
    export = bool(opt and opt[0])  # --export-series (D-RS-QX-01): also keep the US core's installed level (scratch only)
    os.environ.setdefault("NUMBA_NUM_THREADS", "2")
    from model import bseries, bwest, west_core
    from pipeline.restructure import b1_run

    cfg, table, grid, _lib = setup()
    from pipeline.restructure import policy_run as pr

    pr.set_cut_high(table)
    P = batch_P(table, cfg, seed, n)
    cfg_core = west_core.config(cfg)
    Pd = bseries.derived(P, cfg_core)
    store: dict = {"cut": bseries.cut_steps(Pd, grid) // grid.spq}

    def keep(prefix, run):
        w = run["west_core"]["west"]
        for ln in WEST_LINES:
            x = run["C_used"] if ln == "in_use" else w["gw"] if ln == "installed_power" else w[ln]
            store[f"{prefix}|{ln}"] = np.asarray(x, dtype=float)
        if export:
            u = run["west_core"]["us"]
            for ln in US_LINES:
                store[f"{prefix}|us_{ln}"] = np.asarray(u["gw"] if ln == "installed_power" else u[ln], dtype=float)

    base = bwest.simulate(Pd, cfg_core, grid)
    keep("core|base", base)
    us = base["west_core"]["us"]  # the CTS comparison (tier 4): US and West stock, H100e, and B300e per H100e
    for r_ in ("us", "west"):
        store[f"cts|{r_}|installed_end2026"] = np.asarray(base["west_core"][r_]["installed_end2026"], dtype=float)
        store[f"cts|{r_}|installed"] = np.asarray(base["west_core"][r_]["installed"], dtype=float)
    store["cts|h100e_per_b300e"] = np.broadcast_to(np.asarray(Pd["west_core.h100e_per_b300e"], dtype=float), (n,)).copy()
    del us
    for (r, sunset), cz in texts.items():
        keep(f"core|{r}|{int(sunset)}", bwest.simulate(Pd, cfg_core, grid, {**cz, "sunset": sunset}, base))
    for c, cz in CHAIN.items():
        keep(f"core|{c}|0", bwest.simulate(Pd, cfg_core, grid, {**cz, "sunset": False}, base))
    del base
    # West months of a retaliation alone (default build-out, sunset false as C2's texts) and of the chain cuts (the core: the
    # build-out has no chip-supply gate)
    from model.phase2 import ranged_cut_high

    K = len(grid.quarter_steps) - 1 - round(ranged_cut_high(cfg))
    cut = bseries.cut_steps(bseries.derived(P, cfg), grid) // grid.spq
    pick = bseries._picker(cut, K, list(QH))
    alone = {(r, False): cz for (r, s), cz in texts.items() if not s}
    for (r, _s), d in bseries.west_delays(bseries.derived(P, cfg), cfg, grid, alone, tuple(MONTHS_LINE), pick).items():
        for m, x in d.items():
            store[f"months|{r}|{m}"] = 3.0 * x  # west_delays returns QUARTERS; series reports months = 3 x (D-RS-GRID-16)
    for (c, _s), d in bseries.west_delays(Pd, cfg_core, grid, {(c, False): cz for c, cz in CHAIN.items()}, tuple(MONTHS_LINE), pick).items():
        for m, x in d.items():
            store[f"months|{c}|{m}"] = 3.0 * x  # quarters -> months, as series (D-RS-GRID-16)
    # v2 states (the B1 runner, variant main: calendar start, window all, the v2 twins; D-RS-B1-01..09)
    if v2_states:
        cfg_b1 = b1_run.setup()[0]
        cfg_b1["params_dir"] = cfg["params_dir"]
        cfg_b1c = west_core.config(cfg_b1)
        if n != b1_run.N:  # raised, not asserted (python -O; RCB-09, D-RS-RELCLEAN-02)
            raise ValueError("B1's runner is fixed at 2,000 draws a seed")
        C = pd.read_parquet(B1_CUTS, filters=[("seed", "==", seed)])
        Q = b1_run.variant_params(P, cfg_b1, table, "v2", "calendar")
        eff = b1_run.effective(Q, cfg_b1)
        base_m = bseries._west(Q, cfg_b1, grid)
        base_c = bwest.simulate(bseries.derived(Q, cfg_b1c), cfg_b1c, grid)
        keep("v2core|base", base_c)
        for st in v2_states:
            c = C[(C.state == st) & (C.window == "all")]
            cuts = {k: g.sort_values("i").depth.to_numpy() for k, g in c.groupby("key")}
            Qs = copy.copy(Q)
            cz = b1_run.text(Qs, cuts, eff)
            run = bseries._west(Qs, cfg_b1, grid, cz, base_m)
            for k, x in b1_run.west_lines(Qs, cfg_b1, grid, base_m, run).items():
                if k[0] == "months":
                    store[f"v2months|{st}|{k[1]}|q{k[3]}"] = x
            del run
            keep(f"v2core|{st}", bwest.simulate(bseries.derived(Qs, cfg_b1c), cfg_b1c, grid, cz, base_c))
    f = Path(scratch) / f"west_s{seed}.npz"
    tmp = atomic_path(f)  # D-RS-GRIDMEM-01: the marker appears whole or not at all
    with open(tmp, "wb") as fh:
        np.savez(fh, **store)
    os.replace(tmp, f)
    return str(f)


# --- D-RS-GRIDMEM-01: atomic scratch markers, a resumable pool, a plan stamp, --jobs auto ----------------------------------------

STAMP = "grid_plan_stamp.json"  # the scratch's plan stamp: a scratch is reused only by the build it was made for
HEADROOM_GB = 2.0  # RAM left free by --jobs auto and the memory budget
POOL_ROUNDS = 6  # fresh pools tried after a broken one (workers halved each time, at least one)
# a core job's peak RSS (GB), measured on the build machine (D-RS-GRIDMEM-01; n = 2000, real config): ~1.1 GB + ~0.056 GB per combo at one
# seed, + ~0.0055 GB per combo per further seed (the per-draw cells held until the group's summary), + ~0.8 GB in the headline's
# group (tier 4 levels, the export / lead files); x 1.15 margin. A West job or a probe job: ~1.2 GB.
MEM_BASE_GB, MEM_COMBO_GB, MEM_COMBO_SEED_GB, MEM_HEADLINE_GB, MEM_OTHER_GB, MEM_MARGIN = 1.1, 0.056, 0.0055, 0.8, 1.2, 1.15


def atomic_path(final: Path) -> Path:
    """A temp name in the same folder; the writer renames it onto `final` (os.replace) once the file is whole, so a killed job
    never leaves a half-written marker that a resumed build would take as done."""
    final = Path(final)
    return final.with_name(f".tmp{os.getpid()}_{final.name}")


def core_mem_gb(combos, seeds, n) -> float:
    """Estimated peak RSS (GB) of one core job over these combos and seeds."""
    k = len(combos)
    hl = "+".join(HEADLINE) in {c["combo"] for c in combos}
    gb = MEM_BASE_GB + k * (MEM_COMBO_GB + MEM_COMBO_SEED_GB * max(len(seeds) - 1, 0)) * (n / N_PER_SEED) + (MEM_HEADLINE_GB if hl else 0.0)
    return round(gb * MEM_MARGIN, 3)


def available_gb() -> float:
    """Free RAM in GB (psutil, else the page counts, else 8)."""
    try:
        import psutil

        return psutil.virtual_memory().available / 2**30
    except Exception:  # no psutil: the page counts (macOS / Linux)
        try:
            return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30
        except (ValueError, OSError, AttributeError):
            return 8.0


def auto_jobs(peak_gb: float, avail_gb: float | None = None, cpus: int | None = None) -> int:
    """--jobs auto: floor((available RAM - 2 GB) / per-worker peak), capped at the CPU count, at least 1."""
    avail = available_gb() if avail_gb is None else avail_gb
    cpus = cpus or os.cpu_count() or 1
    return int(max(1, min(cpus, (avail - HEADROOM_GB) // max(peak_gb, 1e-9))))


STAMP_DIRS = (
    "model",
    "params",
    "params_resp",
    "params_levels",
    "params_econ",
    "params_china_econ",
    "params_retal",
    "configs",
    "grid",
    "pipeline",
    "econ",
    "library",
    "draws",
    "evidence/tables",
)
STAMP_GLOBS = ("validation/restructure/**/CTS_INDEPENDENCE*.csv",)
BUILD_OUTPUTS = ("grid/GRID.csv", "grid/GRID_NOTES.csv", "grid/GRID_TIERS.csv", "grid/GRID_CTS_PROBE.csv", "grid/GRID_MANIFEST.json", "grid/CTS_COMPARISON.csv")


def inputs_hash(root: Path | None = None, outputs=()) -> str:
    """sha256 over the sorted (path, content sha256) of every file the jobs may read: STAMP_DIRS and STAMP_GLOBS, tracked, untracked
    or ignored (__pycache__ skipped); the build's own outputs (BUILD_OUTPUTS and `outputs`) left out (D-RS-GRIDMEM-01a)."""
    root = Path(root or ROOT).resolve()
    skip = {(root / o).resolve() for o in BUILD_OUTPUTS} | {Path(o).expanduser().resolve() for o in outputs if o}
    files = set()
    for d in STAMP_DIRS:
        if (root / d).is_dir():
            files |= {f for f in (root / d).rglob("*") if f.is_file() and "__pycache__" not in f.parts and f.name != ".DS_Store"}
    for g in STAMP_GLOBS:
        files |= {f for f in root.glob(g) if f.is_file()}
    h = hashlib.sha256()
    for f in sorted(files):
        if f.resolve() in skip:
            continue
        fh = hashlib.sha256()
        with open(f, "rb") as fp:
            for chunk in iter(lambda: fp.read(1 << 20), b""):
                fh.update(chunk)
        h.update(f"{f.relative_to(root).as_posix()}\0{fh.hexdigest()}\n".encode())
    return h.hexdigest()


def plan_stamp(a, G, seeds, n, root: Path | None = None) -> dict:
    """What a scratch's parts depend on: the run id, seeds, n, every group's combos, the probe set, the export options, the model
    overrides, git HEAD and the content of every input the jobs read (inputs_hash; D-RS-GRIDMEM-01a)."""
    root = root or ROOT
    body = {
        "run_id": a.run_id,
        "seeds": list(seeds),
        "n": n,
        "groups": [[c["combo"] for c in g] + [json.dumps(g[0]["cfg_model"], sort_keys=True)] for g in G],
        "probe": json.loads(
            json.dumps({"params": list(getattr(a, "probe_params", None) or []), "info": getattr(a, "probe_info", None) or {}}, sort_keys=True, default=str)
        ),
        "export_series": bool(getattr(a, "export_series", None)),
        "export_combos": list(getattr(a, "export_combos", None) or []),
        "model_set": os.environ.get(MODEL_SET_ENV, ""),
        "head": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=root, check=False).stdout.strip(),
        "inputs_sha256": inputs_hash(root, (getattr(a, "out", None), getattr(a, "notes", None))),
    }
    return {"sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest(), **body}


def check_stamp(scratch: Path, stamp: dict, resume: bool = False) -> str:
    """Write the stamp into a fresh scratch; on reuse, the stamp must match (else stop: another build's parts). --resume needs one."""
    f = scratch / STAMP
    if f.exists():
        old = json.loads(f.read_text())
        if old.get("sha256") != stamp["sha256"]:
            diff = sorted(k for k in stamp if k != "sha256" and old.get(k) != stamp[k])
            raise SystemExit(f"scratch {scratch} holds another build's parts (plan stamp differs: {diff}); use a fresh --scratch")
        return "resumed"
    if resume:
        raise SystemExit(f"--resume: no plan stamp in {scratch}; nothing to resume")
    parts = [p_ for p_ in scratch.iterdir() if p_.name.endswith((".csv", ".npz"))] if scratch.exists() else []
    if parts:
        raise SystemExit(f"scratch {scratch} holds {len(parts)} parts and no plan stamp (an older build's); use a fresh --scratch")
    tmp = atomic_path(f)
    tmp.write_text(json.dumps(stamp, indent=1))
    os.replace(tmp, f)
    return "fresh"


def run_pool(tasks, jobs: int, label: str, budget_gb: float | None = None, rounds: int = POOL_ROUNDS, max_tasks_per_child=1, executor=None) -> dict:
    """Run tasks [(key, fn, args, marker Path, mem GB)] whose marker is missing, at most `jobs` at a time and, with a budget, only while
    the running tasks' memory estimates fit in it (the first always starts). A task's outputs are its own scratch files; the marker is
    written last. A worker killed from outside (memguard, OOM) breaks the pool: the tasks without a marker are re-submitted in a fresh
    pool with half the workers; finished tasks are kept. An exception raised inside a task stops the build as before.
    Each worker runs one task and exits (max_tasks_per_child=1), so a heavy task's memory is not carried into the next."""
    from concurrent.futures import FIRST_COMPLETED, wait
    from concurrent.futures.process import BrokenProcessPool
    import multiprocessing as mp

    executor = executor or ProcessPoolExecutor
    done: dict = {}
    w = max(1, int(jobs))
    for rnd in range(rounds + 1):
        todo = [t for t in tasks if not Path(t[3]).exists()]
        if not todo:
            return done
        if rnd:
            print(f"[{label}] round {rnd}: {len(todo)} tasks left, {w} workers", flush=True)
        kw = {"max_workers": min(w, len(todo))}
        if max_tasks_per_child:
            kw.update(max_tasks_per_child=max_tasks_per_child, mp_context=mp.get_context("spawn"))
        broken = False
        with executor(**kw) as ex:
            queue, running = list(todo), {}
            while queue or running:
                while queue and len(running) < kw["max_workers"]:
                    nxt = queue[0]
                    if running and budget_gb is not None and sum(t[4] for t in running.values()) + nxt[4] > budget_gb:
                        break
                    queue.pop(0)
                    try:
                        running[ex.submit(nxt[1], nxt[2])] = nxt
                    except BrokenProcessPool:
                        broken = True
                        break
                if broken or not running:
                    break
                fin, _ = wait(running, return_when=FIRST_COMPLETED)
                for f in fin:
                    t = running.pop(f)
                    try:
                        done[t[0]] = f.result()
                    except BrokenProcessPool:
                        broken = True
                        continue
                    print(f"{label}:", done[t[0]], flush=True)
                if broken:
                    break
            if broken:
                for f in running:
                    f.cancel()
        if broken:
            print(
                f"[{label}] a worker died (BrokenProcessPool): {sum(not Path(t[3]).exists() for t in tasks)} tasks without output; "
                f"re-submitting with {max(1, w // 2)} workers",
                flush=True,
            )
            w = max(1, w // 2)
    left = [t[0] for t in tasks if not Path(t[3]).exists()]
    if left:
        raise SystemExit(
            f"[{label}] {len(left)} tasks still without output after {rounds} fresh pools: {left[:10]}; the scratch keeps the "
            "finished parts: rerun with --resume"
        )
    return done


# --- phase 2: core jobs -------------------------------------------------------------------------------------------------------------


class _Capture:
    """Captures bseries.run_pairs' runs and bchina's cut machinery (for B3's cuts) during one series call."""

    def __enter__(self):
        from model import bchina, bseries

        self.runs, self.cuts = None, []
        self._rp, self._C = bseries.run_pairs, bchina._Cuts
        cap = self

        def rp(*a, **k):
            cap.runs = cap._rp(*a, **k)
            return cap.runs

        class C(self._C):
            def __init__(s, p, cfg, grid, c_A, N):
                super().__init__(p, cfg, grid, c_A, N)
                cap.cuts.append(s)

        bseries.run_pairs, bchina._Cuts = rp, C
        return self

    def __exit__(self, *exc):
        from model import bchina, bseries

        bseries.run_pairs, bchina._Cuts = self._rp, self._C


def b3_cuts(X, grid) -> dict:
    """B3's cuts from the core's cut machinery of one scenario run (D-RS-GRID-06): tool:<g>:<L> = cut(L, tool:<g>) (no new_g),
    tool:other:<L> = cut(L, tool:other) (the lever's own cut), service:<g>:<L> = cut(L, tool:<g>, service) (without the cover and
    rest_of factors: an upper reading, provisional); part:<L> defaults to service."""
    from pipeline.retal.toolrev import GROUPS

    out = {}
    for L in ("US", "NL", "JP"):
        for g in GROUPS:
            item = f"tool:{g}:{L}" if getattr(X, "vendors_mode", False) else f"tool:{g}"
            out[f"tool:{g}:{L}"] = np.clip(np.asarray(X.cut(L, item), dtype=float), 0, 1)
            out[f"service:{g}:{L}"] = np.clip(np.asarray(X.cut(L, f"tool:{g}", "service"), dtype=float), 0, 1)
        out[f"tool:other:{L}"] = np.clip(np.asarray(X.cut(L, "tool:other"), dtype=float), 0, 1)
    return out


PROBE_COMBOS = ("match_s4281+retal_tc+realloc_none", "match_fold+retal_tcf+realloc_none")  # D-RS-GRID-39
# D-RS-GRID-42: the default-config twins (no response); they take their +realloc_none pair's probe rows where every unpinned metric is
# bit-identical
PROBE_TWINS = {"match_s4281+retal_tc": "match_s4281+retal_tc+realloc_none", "match_fold+retal_tcf": "match_fold+retal_tcf+realloc_none"}
PROBE_Q = (8, 16, 28)
PROBE_SEED = 1
PROBE_CHUNK = 4  # params per probe job


def probe_pins(prm, table, ranged_rows) -> tuple[float, float, str]:
    """(low pin, high pin, kind) for a probed param (D-RS-GRID-40): its range; a slice row's p_low / p_high siblings; else central
    x 0.75 / 1.25 (pm25); ('', NaN) kind '' when none applies (a zero or missing central)."""
    rng = ranged_rows.get(prm)
    if rng is not None and rng[0] != rng[2]:
        return float(rng[0]), float(rng[2]), "range"
    if prm.endswith(".p_central"):
        stem = prm[: -len(".p_central")]
        if f"{stem}.p_low" in table.index and f"{stem}.p_high" in table.index:
            return float(table.value_central[f"{stem}.p_low"]), float(table.value_central[f"{stem}.p_high"]), "slice"
    try:
        c = float(table.value_central[prm])
    except (KeyError, TypeError, ValueError):
        return np.nan, np.nan, ""
    if not np.isfinite(c) or c == 0:
        return np.nan, np.nan, ""
    return 0.75 * c, 1.25 * c, "pm25"


def probe_job(args) -> str:
    """D-RS-GRID-39: pin each param at its low and its high on the probe combos (seed PROBE_SEED, n draws, all else as drawn) and
    write the p50s of the probed metrics with the unpinned run's p05-p95 width to scratch/probe_<i>.csv."""
    pi, params, n, scratch = args[:4]
    info = args[4] if len(args) > 4 else {}  # D-RS-GRID-42, -42a: {param: (kind, our_central or None, interpretation x-check or None)}
    os.environ.setdefault("NUMBA_NUM_THREADS", "2")
    from model import bseries, bwest, west_core
    from model.core import ranged
    from pipeline.levels import china as lv
    from pipeline.restructure import policy_run as pr

    cfg0, table, grid, lib = setup()
    WEST_CORE_DEFAULT[0] = cfg0["model"].get("west_core", "buildout") == "stockflow"
    pr.set_cut_high(table)
    P_ = plan(lib, cfg0)
    pc = [c for c in P_["core"] if c["combo"] in PROBE_COMBOS]
    assert {c["combo"] for c in pc} == set(PROBE_COMBOS) and all(not c["cfg_model"] for c in pc), "probe combos missing or not default config"
    tw = [c for c in P_["core"] if c["combo"] in PROBE_TWINS and not c["cfg_model"]]
    allied = {_scen(c): c["c_A"] for c in pc + tw}
    retal = {c["retal"]: dict(_mi(lib, c["retal"]).c_Z) for c in pc + tw}
    pairs = list(dict.fromkeys((_scen(c), c["retal"]) for c in pc))
    tpairs = {(_scen(c), c["retal"]): next((_scen(x), x["retal"]) for x in pc if x["combo"] == PROBE_TWINS[c["combo"]]) for c in tw}

    def cfg_for(prs):
        return dict(cfg0, phase2={"headline": prs[0][0], "allied": allied, "retaliation": {"R0": {}, **retal}, "report": {"grid": [list(p_) for p_ in prs]}})

    cfg = cfg_for(pairs)
    # every core combo on a probed pair with the default config takes the pair's rows
    share = {pr_: sorted(c["combo"] for c in P_["core"] if (_scen(c), c["retal"]) == pr_ and not c["cfg_model"]) for pr_ in pairs}
    sun = {pr_: sunset_of(cfg0, next(c["c_A"] for c in pc + tw if (_scen(c), c["retal"]) == pr_)) for pr_ in list(pairs) + list(tpairs)}
    cfg_core = west_core.config(cfg0)
    labels = [grid.labels[s_] for s_ in grid.quarter_steps]
    j27 = labels.index("2027Q4")
    rows_lv = lv.load_rows()
    ids = np.column_stack([np.full(n, PROBE_SEED), np.arange(n)])
    P0 = batch_P(table, cfg, PROBE_SEED, n)
    R_ = ranged(table)

    def metrics(Pp, prs=None) -> dict:
        prs = prs or pairs
        cfg_ = cfg if prs is pairs else cfg_for(prs)
        out = {}
        with _Capture() as cap:
            ser, _ = bseries.series(Pp, cfg_, grid, prs)
        base_z, _, cz, _ = cap.runs
        Pd = bseries.derived(Pp, cfg)
        Pw = bseries.derived(Pp, cfg_core)
        wb = bwest.simulate(Pw, cfg_core, grid)
        wbw = wb["west_core"]["west"]
        for pr_ in prs:
            s_ = ser[pr_]
            for h in PROBE_Q:
                for side, key in SIDE_SERIES.items():
                    out[(pr_, side, "months", "delay_installed", "diff", f"q{h}")] = s_[key][:, h]
            L = lv.china_levels(Pd, cfg_, grid, base_z, cz[pr_[0]], draw_ids=ids, rows=rows_lv)
            b_, sh_ = L["baseline"]["installed"]["total"], L["shocked"]["installed"]["total"]
            out[(pr_, "china", "h100e", "installed", "baseline", "2026Q4")] = b_[:, 0]
            jc = cn_level_step(j27)
            for lev, x in (("baseline", b_[:, jc]), ("shocked", sh_[:, jc]), ("diff", sh_[:, jc] - b_[:, jc])):
                out[(pr_, "china", "h100e", "installed", lev, "2027Q4")] = x
            ws = bwest.simulate(Pw, cfg_core, grid, {**retal[pr_[1]], "sunset": sun[pr_]}, wb)["west_core"]["west"]
            out[(pr_, "west", "h100e", "installed", "baseline", "2026Q4")] = np.asarray(wbw["installed_end2026"], dtype=float) / 1e6
            for ln, ax, div in (("installed", "h100e", 1e6), ("installed_power", "gw", 1.0)):
                src = "gw" if ln == "installed_power" else ln
                bb, ss = np.asarray(wbw[src], dtype=float)[:, j27] / div, np.asarray(ws[src], dtype=float)[:, j27] / div
                for lev, x in (("baseline", bb), ("shocked", ss), ("diff", ss - bb)):
                    out[(pr_, "west", ax, ln, lev, "2027Q4")] = x
        return out

    base = metrics(P0)
    twins = {}
    if tpairs:  # D-RS-GRID-42: a twin takes its pair's rows only if every unpinned metric is bit-identical
        tb = metrics(P0, list(tpairs))
        for tp, pp in tpairs.items():
            same = all(np.array_equal(tb[(tp, *k[1:])], v, equal_nan=True) for k, v in base.items() if k[0] == pp)
            tcombos = sorted(c["combo"] for c in P_["core"] if (_scen(c), c["retal"]) == tp and not c["cfg_model"])
            twins["+".join(tp)] = {"pair": "+".join(pp), "identical": bool(same), "combos": tcombos}
            if same:
                share[pp] = sorted(set(share[pp]) | set(tcombos))
    (Path(scratch) / f"probe_{pi}_twins.json").write_text(json.dumps(twins))
    rows = []

    def emit(prm, kind, lo, hi, got, reason=""):
        for k in base:
            w_ = float(np.subtract(*np.percentile(base[k], [95, 5])))
            if got is None:
                a_ = b2 = sw = np.nan
                if reason == "own_central_equals_kept":
                    sw = 0.0
            else:
                a_, b2 = float(np.median(got["low"][k])), float(np.median(got["high"][k]))
                sw = b2 - a_
            for combo in share[k[0]]:
                rows.append(
                    {
                        "param": prm,
                        "dep_kind": info.get(prm, ("",))[0],
                        "combo": combo,
                        "side": k[1],
                        "axis": k[2],
                        "line": k[3],
                        "level": k[4],
                        "horizon": k[5],
                        "pin_kind": kind,
                        "low": lo,
                        "high": hi,
                        "p50_low": a_,
                        "p50_high": b2,
                        "swing": sw,
                        "width_p05_p95": w_,
                        "swing_share": (abs(sw) / w_) if (w_ > 0 and np.isfinite(sw)) else np.nan,
                        "reason": reason,
                    }
                )

    def pinned(prm, lo, hi):
        got = {}
        for tag, v in (("low", lo), ("high", hi)):
            Pp = dict(P0)
            Pp[prm] = np.full(n, v)
            got[tag] = metrics(Pp)
        return got

    for prm in params:
        lo, hi, kind = probe_pins(prm, table, R_)
        if prm not in P0 or kind == "":
            emit(prm, "", np.nan, np.nan, None, "no_range" if prm in P0 else "not_drawn")
        else:
            emit(prm, kind, lo, hi, pinned(prm, lo, hi))
        inf = tuple(info.get(prm, ())) + (None, None, None)
        # D-RS-GRID-42: the kept central (low) against the derivation's own (high); -42a: the kept value against the CTS-relayed x-check
        for pk, val in (("own_central", inf[1]), ("interpretation", inf[2])):
            if val is None or prm not in P0:
                continue
            kept = float(table.value_central[prm])
            if np.isclose(kept, val, rtol=1e-12, atol=0):
                emit(prm, pk, kept, val, None, "own_central_equals_kept")
            else:
                emit(prm, pk, kept, val, pinned(prm, kept, val))
    part = Path(scratch) / f"probe_{pi}.csv"
    tmp = atomic_path(part)  # D-RS-GRIDMEM-01: the marker (written after the twins' file) appears whole or not at all
    pd.DataFrame(rows).to_csv(tmp, index=False, float_format="%.10g")
    os.replace(tmp, part)
    return str(part)


def draw_names(cfg) -> list[str]:
    """Every row the grid's runs draw: the draw table's sampled rows and A1's module rows (batch_P)."""
    from model import core
    from pipeline.restructure import policy_run as pr

    _cfg, table, _grid, _lib = setup()
    names, _ = core.sample(table, 2, 1, *core.sampling_args(cfg))
    return sorted(set(names) | set(table.index) | set(pr.module_table().index))


def power_modes(df, cfg, P=None) -> dict[str, str]:
    """{combo: model.west_core_power it runs under} (D-RS-AL-01): the config's, or a core combo's own cfg_model where it sets one.
    The GRID's dependency lists drop the West-core rows a combo's cells do not read (grid/cts_dep.west_core_read)."""

    def mode(m):  # D-RS-AL-01b item 5: the rules hold for west_core_scope west and west_core_paths min; else the lists before
        ok = m.get("west_core_scope", "west") == "west" and m.get("west_core_paths", "min") == "min"
        return m.get("west_core_power", "anchored") if ok else None

    base = mode(cfg["model"])
    own = {c["combo"]: mode({**cfg["model"], **c["cfg_model"]}) for c in (P or {}).get("core", []) if c.get("cfg_model")}
    return {k: own.get(k, base) for k in pd.unique(df.combo)}


def cts_columns(df, cfg, a):
    """The cts_dependent columns (grid/cts_dep.py, D-RS-GRID-38, -42) and the manifest's summary: the status source, each tagged
    param's kind and path and the share of cells tagged by tier."""
    from grid import cts_dep

    st, src, paths = a.cts_status, a.cts_src, a.cts_paths
    out = cts_dep.annotate(df, paths, src["tagged"], getattr(a, "probe", None), power_mode=power_modes(df, cfg, getattr(a, "plan", None)))
    built = out.status != "not_built"
    by_tier = {}
    for t_ in sorted(out._tier.unique()):
        m = built & (out._tier == t_)
        by_tier[f"tier {int(t_)}"] = {
            "built": int(m.sum()),
            "tagged": int((m & out.cts_dependent).sum()),
            "share_tagged": round(float((m & out.cts_dependent).sum() / max(int(m.sum()), 1)), 4),
        }
    kinds = pd.Series(src["tagged"]).value_counts()
    a.cts_dep = {
        "status": src,
        "n_status_rows": int(len(st)),
        "kinds": {k_: int(v) for k_, v in kinds.items()},
        "paths": {p: {"path": v[0], "reason": v[1], "kind": src["tagged"][p]} for p, v in sorted(paths.items())},
        "by_tier": by_tier,
        "probe": {
            "combos": list(PROBE_COMBOS),
            "twins": getattr(a, "probe_twins", {}),
            "seed": PROBE_SEED,
            "n": int(a.n),
            "horizons_q": list(PROBE_Q),
            "params": a.probe_params,
            "own_central": {p_: v[1] for p_, v in a.probe_info.items() if v[1] is not None},
            "interpretation": {p_: v[2] for p_, v in a.probe_info.items() if v[2] is not None},
            "table": PROBE_TABLE.name,
            "decision": "D-RS-GRID-39, D-RS-GRID-40, D-RS-GRID-42",
        },
        "swing_reasons": {k_: int(v) for k_, v in out.loc[out.cts_dependent, "cts_swing_reason"].value_counts().items()},
        "own_central_reasons": {k_: int(v) for k_, v in out.loc[out.cts_dependent, "cts_own_central_reason"].value_counts().items()},
        "decision": "D-RS-GRID-38, D-RS-GRID-39, D-RS-GRID-42",
    }
    return out


def cn_level_step(j):
    """China's level step for an end-of-quarter cell at quarter index j (label j): D1's levels are start-of-quarter (D-RS-D1T-01), so
    the end of quarter j is step j + 1 (D-RS-GRID-36). Pinned by tests/test_grid_timing.py."""
    return j + CN_EOQ


CN_FLOW_SOURCES = ("domestic", "licensed", "smuggled", "stockpile")


def china_cts_points(scope, added, labels) -> dict:
    """The CTS China points from China's start-of-quarter levels (D-RS-D1T-01, D-RS-GRID-36): scope (N, steps) the stock in Q4's
    scope, added {source: (N, quarters)} the quarter's flows, labels the quarter labels. end-2026 = step 0, end of 2027Q1 = step 1,
    end-2027 = step 4 (the end of label 2027Q4), 2027's gross additions = the flows of steps 0-3. Pinned by tests/test_grid_timing.py."""
    q1, q4 = labels.index("2027Q1"), labels.index("2027Q4")
    return {
        "china|end2026_equivalent": scope[:, q1],
        "china|t0_2027Q1": scope[:, cn_level_step(q1)],
        "china|end2027": scope[:, cn_level_step(q4)],
        "china|added_2027": sum(added[k][:, q1 : q4 + 1].sum(axis=1) for k in CN_FLOW_SOURCES),
    }


# --- --export-series (D-RS-QX-01): per-draw, calendar-indexed series of the export combos, as core_job's cells read them ------------

EXPORT_COMBOS = ("+".join(HEADLINE), "match_ndaa6040+retal_tc", "match_measures_all+retal_tc")
EXPORT_BASELINE = "baseline"  # the no-new-controls path: the headline combo's baseline arrays (its cfg_model is {}: the config's)
EXPORT_LAST = "2030Q4"  # coverage: end-2026 (the model's t=0) to the end of 2030Q4
EXPORT_DELAYS = ("delay_china_installed", "delay_west_installed", "relative_installed", "d_china", "d_west")
EXPORT_CN = ("installed", "in_use", "gw_installed_power")
US_LINES = ("installed", "powered", "added_q", "power_capacity", "installed_power", "power_short", "power_bound")  # the US core alone
#                                              (west_core["us"]; it has no in-use line: the West's in_use is the run's C_used)


def export_realloc_pairs(arg, lib) -> tuple:
    """--export-realloc POLICY+RETAL[,...] (D-RS-QX-01d) -> ((policy, retal), ...); each id must be a library entry."""
    if not arg:
        return ()
    out = []
    for k in [x.strip() for x in str(arg).split(",") if x.strip()]:
        parts = k.split("+")
        if len(parts) != 2 or any(x not in lib.entries for x in parts):
            raise SystemExit(f"--export-realloc wants POLICY+RETAL (library ids), got {k!r}")
        out.append(tuple(parts))
    return tuple(dict.fromkeys(out))


def export_combo_list(arg=None) -> tuple:
    """--export-combos a,b,c (D-RS-QX-01c): the export's combos; default EXPORT_COMBOS. The headline pair is always included: its
    baseline is the no-new-controls path."""
    if not arg:
        return EXPORT_COMBOS
    ks = [k.strip() for k in str(arg).split(",") if k.strip()]
    return tuple(dict.fromkeys(["+".join(HEADLINE), *ks]))


def export_columns(labels) -> dict:
    """Column -> calendar label per array family, from the builder's own conventions (cn_level_step / CN_EOQ, D-RS-GRID-36)."""
    jl = labels.index(EXPORT_LAST)
    prev = ["2026Q4"] + list(labels)  # China step s starts label s = the end of label s - 1 (step 0 = end-2026)
    cn_steps = range(cn_level_step(jl) + 1)
    return {
        "china_level": {
            "index": "China level step s (lv.china_levels, start-of-quarter, D-RS-D1T-01): the END of label s - 1; the "
            "grid's end-of-quarter cell at label j reads step cn_level_step(j) = j + 1",
            "labels": [f"end-{prev[s_]}" for s_ in cn_steps],
        },
        "china_flow": {
            "index": "quarter index j: the flow during label j (added_q; the grid's added_q cell at label j reads index j)",
            "labels": [f"during-{labels[j]}" for j in range(jl + 1)],
        },
        "west_level": {
            "index": "West core index j (C2 core, end-of-quarter): the END of label j (the grid's cell at label j reads j)",
            "labels": [f"end-{labels[j]}" for j in range(jl + 1)],
        },
        "west_t0": {"index": "one value per draw: the West / US core's installed_end2026 (CTS_COMPARISON's end2026)", "labels": ["end-2026Q4"]},
        "delay": {
            "index": "model quarter step s; bseries.series computes column k of a draw's slice at step cut + k and it is placed "
            "here at s = cut + k (NaN for s < the draw's cut). The grid's months / compute_pct cell q<k> is column s = "
            "cut + k. delay_china_installed and d_china compare China runs at step s (start-of-quarter: the end of "
            "label s - 1); delay_west_installed and d_west compare West build-out runs at index s (the end of label s); "
            "relative_installed = delay_china - delay_west at the same s, as the builder pairs them",
            "labels": [f"step{s_}" for s_ in cn_steps],
            "china_instant": [f"end-{prev[s_]}" for s_ in cn_steps],
            "west_instant": [f"end-{labels[s_]}" for s_ in cn_steps],
        },
    }


def mirror_of(Pd, cfg, n, labels):
    """export_arrays' mirror argument (D-PILZ-MERGE-MIRROR-01): None under model.us_stock_mirror off (the export unchanged), else the
    per-draw factor at the export's quarter ends and at end-2026 (west_core.mirror_factor; ones under stock_def all)."""
    from model import west_core

    if not west_core.mirror_on(cfg):
        return None
    t = west_core.quarter_end_years(labels)
    return {"q": west_core.mirror_factor(Pd, cfg, n, t), "end2026": west_core.mirror_factor(Pd, cfg, n, [2027.0])[:, 0]}


def export_arrays(L, W, wkey, s, cut, ids, labels, cts_series=None, mirror=None) -> dict:
    """One combo-seed's arrays, read from the same objects core_job's cells read (no recomputation). mirror (D-PILZ-MERGE-MIRROR-01,
    model.us_stock_mirror on): {"q": (N, quarters) factor, "end2026": (N,)} from west_core.mirror_factor; adds the US and West
    installed stock on China's stock definition, {us,west}_installed_mirror_{baseline,shocked} and _end2026_baseline (the all-chips
    lines are unchanged); None: nothing added."""
    jl = labels.index(EXPORT_LAST)
    ns, nq = cn_level_step(jl) + 1, jl + 1
    n = len(cut)
    out = {"draw_ids": np.asarray(ids, dtype=np.int64), "cut": np.asarray(cut, dtype=np.int64)}
    for lev in ("baseline", "shocked"):
        for ln in EXPORT_CN:
            out[f"china_{ln}_total_{lev}"] = L[lev][ln]["total"][:, :ns]
        for src in SRC:
            out[f"china_installed_{src}_{lev}"] = L[lev]["installed"][src][:, :ns]
        out[f"china_added_q_total_{lev}"] = L[lev]["added_q"]["total"][:, :nq]
        for src in SRC:  # D-RS-QX-01b: the quarter's gross additions by source
            out[f"china_added_q_{src}_{lev}"] = L[lev]["added_q"][src][:, :nq]
    for ln in WEST_LINES:
        div = 1e6 if ln in WEST_M else 1.0
        out[f"west_{ln}_baseline"] = W[f"core|base|{ln}"][:, :nq] / div
        if wkey:
            out[f"west_{ln}_shocked"] = W[f"{wkey}|{ln}"][:, :nq] / div
    for ln in US_LINES:
        div = 1e6 if ln in WEST_M else 1.0
        out[f"us_{ln}_baseline"] = W[f"core|base|us_{ln}"][:, :nq] / div
        if wkey:
            out[f"us_{ln}_shocked"] = W[f"{wkey}|us_{ln}"][:, :nq] / div
    for r_ in ("us", "west"):
        out[f"{r_}_installed_end2026_baseline"] = W[f"cts|{r_}|installed_end2026"] / 1e6
    if mirror is not None:  # D-PILZ-MERGE-MIRROR-01: the West carries the US share (no allied rows; allies are 12-14% of it)
        for r_ in ("us", "west"):
            out[f"{r_}_installed_mirror_end2026_baseline"] = out[f"{r_}_installed_end2026_baseline"] * mirror["end2026"]
            for lev in ("baseline", "shocked"):
                if f"{r_}_installed_{lev}" in out:
                    out[f"{r_}_installed_mirror_{lev}"] = out[f"{r_}_installed_{lev}"] * mirror["q"][:, :nq]
    out["h100e_per_b300e"] = W["cts|h100e_per_b300e"]
    cols = cut[:, None] + np.arange(s[EXPORT_DELAYS[0]].shape[1])[None, :]
    keep = cols < ns
    rows = np.broadcast_to(np.arange(n)[:, None], cols.shape)
    for name in EXPORT_DELAYS:
        cal = np.full((n, ns), np.nan)
        cal[rows[keep], cols[keep]] = s[name][keep]
        out[name] = cal
    if cts_series:
        out["cts_china_scope_all_baseline"] = cts_series["cts_china_scope_all_baseline"][:, :ns]
        out["cts_china_added_all_baseline"] = cts_series["cts_china_added_all_baseline"][:, :nq]
    return {k: np.asarray(v, dtype=np.int64 if k in ("draw_ids", "cut") else float) for k, v in out.items()}


def export_family(key: str) -> str:
    """The family (per-draw, delay, China flow or level, ...) of an exported array, which fixes its calendar map."""
    if key in ("draw_ids", "cut", "h100e_per_b300e"):
        return "per_draw"
    if key in EXPORT_DELAYS:
        return "delay"
    if key.startswith("china_added_q") or key == "cts_china_added_all_baseline":
        return "china_flow"
    if key.startswith("china_") or key == "cts_china_scope_all_baseline":
        return "china_level"
    if key.endswith(("_installed_end2026_baseline", "_installed_mirror_end2026_baseline")):
        return "west_t0"
    return "west_level"


def export_write(root, combo, seed, xs) -> None:
    """Write one combo's exported per-draw arrays for one seed as a compressed .npz."""
    d = Path(root) / combo
    d.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(d / f"s{seed}.npz", **xs)


def export_manifest(root, run_id, seeds, n, tree, combos=EXPORT_COMBOS) -> dict:
    """manifest.json: the run, the combos, units, and per array the family whose column -> calendar map applies (D-RS-QX-01)."""
    import yaml

    root = Path(root)
    combos = tuple(combos)
    grid = quarterly_grid(yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())["horizon"])
    labels = [grid.labels[s_] for s_ in grid.quarter_steps]
    names = (EXPORT_BASELINE, *combos)
    missing = [f"{k}/s{s_}.npz" for k in names for s_ in seeds if not (root / k / f"s{s_}.npz").exists()]
    if missing:
        raise SystemExit(f"--export-series: files not written (a reused scratch skips core jobs; use a fresh one): {missing}")
    arrays: dict = {}
    for k in names:
        with np.load(root / k / f"s{seeds[0]}.npz") as z:
            arrays[k] = {a_: {"shape_per_seed": list(z[a_].shape), "family": export_family(a_)} for a_ in z.files}
    gap = {}  # each package's own baseline against the no-new-controls path (each runs under its own cfg_model)
    for k in combos:
        g_ = 0.0
        for s_ in seeds:
            with np.load(root / EXPORT_BASELINE / f"s{s_}.npz") as b0, np.load(root / k / f"s{s_}.npz") as z:
                for a_ in ("china_installed_total_baseline", "west_installed_baseline"):
                    g_ = max(g_, float(np.max(np.abs(z[a_] - b0[a_]) / np.maximum(np.abs(b0[a_]), 1e-12))))
        gap[k] = g_
    m = {
        "decision": "D-RS-QX-01",
        "run_id": run_id,
        "git_head": tree.get("git_head"),
        "params_hash": tree.get("params_hash"),
        "tree_dirty": bool(tree.get("git_status_porcelain")),
        "module_sha_grid": module_sha("grid"),
        "model_overrides": model_set(),
        "canonical": False,
        "china_sources": {
            "domestic": "China's own fab output (domestic production)",
            "stockpile": "chips built from the stockpile of foreign-made dies (a non-fab stream that stops at "
            "nonfab.stockpile.end_yr; weighted as domestic output under stock_def fu, Q6)",
            "licensed": "licensed imports",
            "smuggled": "smuggled chips",
            "compliant": "compliant cards (imports)",
            "rented_abroad": "compute rented abroad (access, not chips China owns)",
            "domestic_production_keys": ["domestic"],
            "domestic_incl_foreign_dies_keys": ["domestic", "stockpile"],
            "added_q_basis": (
                "what enters the counted stock in the quarter: under stock_def fu (the default before D-PILZ-MERGE-ALLCOMPUTE-01) at each "
                "stream's FU share, not every chip made; under stock_def all, every chip"
            ),
            "stock_def": setup()[0]["model"].get("stock_def", "all"),
        },
        "regions": {"west_*": "the C2 core's West (US + allies; the GRID's west cells)", "us_*": "the C2 core's US alone (west_core['us'])"},
        **({} if setup()[0]["model"].get("us_stock_mirror", "off") in ("off", False) else {"mirror": (
            "D-PILZ-MERGE-MIRROR-01 (model.us_stock_mirror on): us|west_installed_mirror_* "
            "are the all-chips us|west_installed_* x west_core.mirror_factor, the US stock on China's stock definition (stock_def fu: x the US "
            "large-cluster share west_core.us_fu_share.T2k.<y>; fu_pen: x s + d (1 - s), d west_core.mirror_d: China's conv.small_cluster_value on the draw under small_cluster_d row, "
            "the s1..s3 scenario formula with the US's own R = s / (1 - s) under the scenarios, D-PILZ-MERGE-INTEG-01; "
            "all: x 1). Every China-vs-US comparison (multiple, years behind, US level beside China) reads them when present"
        )}),
        "combos": {
            EXPORT_BASELINE: "no new controls: the baseline arrays of " + "+".join(HEADLINE) + " (cfg_model {}, the config's own)",
            **{k: "package paired with its trigger retaliation, as in GRID.csv; baseline arrays are this combo's own (its cfg_model)" for k in combos},
        },
        "baseline_max_rel_gap_vs_no_new_controls": gap,
        "n": n,
        "seeds": list(seeds),
        "files": "<combo>/s<seed>.npz",
        "rows": "draw i of seed s is row i; draw_ids[:, 0] = seed, draw_ids[:, 1] = i (the grid's shared draw index)",
        "units": {
            "china_*/west_*/us_*/cts_* except gw lines": "M H100e (million H100-equivalents)",
            "china_gw_installed_power_*, west|us_installed_power_*, west|us_power_short_*": "GW",
            "west|us_power_bound_*": "0/1 indicator (power path binds)",
            "delay_*, relative_installed": "months",
            "d_china, d_west": "log(shocked / baseline) of the series' compute levels (compute_pct = 100 (1 - exp d))",
            "b300e": f"B300e = H100e / h100e_per_b300e; central {h100e_per_b300e():.6g} (grid.build.h100e_per_b300e(), "
            "west_core.h100e_per_b300e); the per-draw value is in each file's h100e_per_b300e",
        },
        "grid_cells": {
            "china h100e <line> <YYYYQn> <level>": "china_<line>_total_<level>[:, cn_level_step(labels.index(YYYYQn))]",
            "china h100e <source> <YYYYQn> <level>": "china_installed_<source>_<level>[:, same step]",
            "china h100e added_q <YYYYQn>": "china_added_q_total_<level>[:, labels.index(YYYYQn)]",
            "west h100e|gw <line> <YYYYQn> <level>": "west_<line>_<level>[:, labels.index(YYYYQn)]",
            "china|west|relative months installed q<k>": "delay_*[i, cut[i] + k]",
            "CTS_COMPARISON us|end2026, us|end2027": "us_installed_end2026_baseline; us_installed_baseline[:, labels.index('2027Q4')]",
            "CTS_COMPARISON china|end2026_equivalent, china|end2027": "cts_china_scope_all_baseline[:, 0], [:, 4] (stock_def all, in China less compliant cards; headline file only)",
        },
        "cts_multiple": (
            "the builder's CTS inputs (cts_table / china_cts_points) are baseline-only: US installed (us_installed_*) and "
            "China's Q4-scope stock under stock_def all (cts_china_scope_all_baseline). Under a package the builder has no "
            "stock_def-all China series; china_installed_total_* (the config's stock_def, the grid's h100e cells) is what exists"
        ),
        "quarter_labels": labels[: labels.index(EXPORT_LAST) + 1],
        "columns": export_columns(labels),
        "arrays": arrays,
    }
    (root / "manifest.json").write_text(json.dumps(m, indent=1))
    return m


def core_job(args) -> str:
    """Phase 2 for one combo group over all seeds: series, China levels and usd lines, summarised into a partial grid."""
    gi, combos, seeds, n, scratch, run_id, *opt = args
    export = opt[0] if opt else None  # --export-series DIR (D-RS-QX-01); None: nothing below changes
    export_combos = tuple(opt[1]) if len(opt) > 1 else EXPORT_COMBOS  # --export-combos (D-RS-QX-01c)
    os.environ.setdefault("NUMBA_NUM_THREADS", "2")
    from econ.china_econ import idle, rest
    from econ.china_econ import params as cep
    from grid import GridWriter
    from model import bseries
    from model.core import sampling_args
    from pipeline.econ import replacement_cost as rc
    from pipeline.levels import china as lv
    from pipeline.restructure import policy_run as pr
    from pipeline.retal import toolrev as tr

    cfg0, table, grid, lib = setup()
    WEST_CORE_DEFAULT[0] = cfg0["model"].get("west_core", "buildout") == "stockflow"
    pr.set_cut_high(table)
    cfg_model = combos[0]["cfg_model"]
    allied = {_scen(c): c["c_A"] for c in combos}
    retal: dict[str, dict] = {"R0": {}}
    for c in combos:
        if c["retal"] != "R0":
            retal[c["retal"]] = dict(_mi(lib, c["retal"]).c_Z)
    pairs = list(dict.fromkeys((_scen(c), c["retal"]) for c in combos))
    cfg = dict(
        cfg0,
        model=dict(cfg0["model"], **cfg_model),
        phase2={"headline": pairs[0][0], "allied": allied, "retaliation": retal, "report": {"grid": [list(p) for p in pairs]}},
    )
    rows = lv.load_rows()
    labels = [grid.labels[s] for s in grid.quarter_steps]
    calidx = [labels.index(h) for h in CAL]
    acc: dict = defaultdict(list)  # key -> [per-seed arrays]
    meta: dict = defaultdict(set)
    cts: dict = defaultdict(list)
    fade: dict = defaultdict(list)
    xab: dict = defaultdict(list)  # (combo, year, sector) -> per-seed x (the extra pool rented abroad, summed over the year)
    wmir: dict = defaultdict(list)  # (combo, line, horizon, level) -> per-seed West on China's stock definition (us_stock_mirror on)
    d1gap = 0.0
    for seed in seeds:
        P = batch_P(table, cfg, seed, n)
        with _Capture() as cap:
            ser, _ = bseries.series(P, cfg, grid, pairs)
        base_z, _, cz, _ = cap.runs
        Pd = bseries.derived(P, cfg)
        cut = bseries.cut_steps(Pd, grid) // grid.spq
        rowsN = np.arange(n)
        W = np.load(Path(scratch) / f"west_s{seed}.npz")
        assert np.array_equal(W["cut"], cut), "West job and core job disagree on the draws' cut quarters"
        ids = np.column_stack([np.full(n, seed), np.arange(n)])
        E = cep.draws(n, seed, sampling_args(cfg)[0])
        prices = rc.draw_prices(n, seed)
        Ptr = tr.draws(n=n, seed=seed)
        X = pd.DataFrame(
            {
                k: np.broadcast_to(np.asarray(Pd[k], dtype=float), (n,))
                for k in (
                    "surge.multiple",
                    "surge.delivery_cap",
                    "surge.parts.multiple",
                    "surge.window_q",
                    "t.us_rule",
                    "idle.logic.share",
                    "idle.etch.share",
                    "idle.warehoused.share",
                )
            }
        )
        scen_order = list(dict.fromkeys(a for a, _ in pairs))
        cut_of = {}
        if len(cap.cuts) == 1 + len(scen_order):
            cut_of = dict(zip(scen_order, cap.cuts[1:]))
        # D-RS-GRIDMEM-01: each scenario's levels are built when its first combo needs them and dropped after its last (one at a time
        # in memory, not all); china_levels is pure (its own inputs only), so the values are the same. Their "diff" level is not read.
        last_use = {_scen(c): i for i, c in enumerate(combos)}
        levels: dict = {}
        if "+".join(HEADLINE) in {c["combo"] for c in combos}:  # tier 4: China's stock as Q4 / D1's gate count it (all chips)
            cfg_all = dict(cfg, model=dict(cfg["model"], stock_def="all"))
            Lb = lv.china_levels(Pd, cfg_all, grid, bseries._china(Pd, cfg_all, grid), draw_ids=ids, rows=rows)["baseline"]
            inst, add_ = Lb["installed"], Lb["added_q"]
            scope = inst["total"] - inst["rented_abroad"] - inst["compliant"]  # in China, less the compliant cards (Q4's scope)
            # start-of-quarter levels (D-RS-D1T-01, D-RS-GRID-36): step 0 = end-2026 (the t=0 stock), step 1 = end of 2027Q1, step 4 =
            # end of 2027Q4; 2027's gross additions = the flows of steps 0-3 (2027Q1-2027Q4)
            for k_, v_ in china_cts_points(scope, add_, labels).items():
                cts[k_].append(v_)
            if export:
                cts_series = {"cts_china_scope_all_baseline": scope, "cts_china_added_all_baseline": sum(add_[k_] for k_ in CN_FLOW_SOURCES)}
        idle_a = idle.annual(idle.components(X, E, cfg), cut, START_YEAR, 9)
        fade_twin: dict = {}  # D-RS-A10PAIR-01: scenario -> rest_loss_cut of its no-service-fade twin (same draws)
        for ci, c in enumerate(combos):
            a, r = _scen(c), c["retal"]
            s = ser[(a, r)]
            k = c["combo"]
            if seed == 1 and k == "+".join(HEADLINE):  # the headline on the old canonical run's draws (seed 1, i < 1,000)
                lead = {
                    side: {
                        q: float(np.quantile(s[ser_][:1000, 16], qq)) for q, qq in (("p05", 0.05), ("p25", 0.25), ("p50", 0.5), ("p75", 0.75), ("p95", 0.95))
                    }
                    | {"share_over_1m": float((s[ser_][:1000, 16] > 1 + 1e-9).mean())}
                    for side, ser_ in SIDE_SERIES.items()
                }
                (Path(scratch) / "headline_lead.json").write_text(json.dumps(lead))
            if any(x in c["responses"] for x in FADE_COMBO):  # the fade label's paired gap (D-RS-GRID-14)
                for h in (16, 28):
                    fade[(k, h)].append(s["delay_china_installed"][:, h])
            for m, line in MONTHS_LINE.items():
                for h in QH:
                    acc[(k, "china", "months", line, f"q{h}", "diff", "")].append(s[f"delay_china_{m}"][:, h])
                    if r != "R0":
                        acc[(k, "west", "months", line, f"q{h}", "diff", "")].append(s[f"delay_west_{m}"][:, h])
                        acc[(k, "relative", "months", line, f"q{h}", "diff", "")].append(s[f"relative_{m}"][:, h])
            for h in QH:
                acc[(k, "china", "compute_pct", "installed_pct", f"q{h}", "diff", "")].append(100 * (1 - np.exp(s["d_china"][:, h])))
                if r != "R0":
                    acc[(k, "west", "compute_pct", "installed_pct", f"q{h}", "diff", "")].append(100 * (1 - np.exp(s["d_west"][:, h])))
                    acc[(k, "relative", "compute_pct", "installed_pct", f"q{h}", "diff", "")].append(100 * (1 - np.exp(s["d_china"][:, h] - s["d_west"][:, h])))
            # China levels (D1; M H100e, GW): totals and installed by source
            if a not in levels:
                L_ = lv.china_levels(Pd, cfg, grid, base_z, cz[a], draw_ids=ids, rows=rows)
                L_.pop("diff", None)
                gap = lv.check(L_)  # D1's sum check (D-RS-D1-02): the sources sum to the run's stock
                assert gap < D1_GAP_FAIL, f"D1 sources do not sum to the run's stock: {gap:.3e} (group {gi}, seed {seed})"
                d1gap = max(d1gap, gap)
                levels[a] = L_
                del L_
            L = levels[a]
            hz = [(f"q{h}", cut + h) for h in QH] + [(lab, np.full(n, j)) for lab, j in zip(CAL, calidx)]
            T_cn = L["baseline"]["installed"]["total"].shape[1]
            # China levels are start-of-quarter: an end-of-quarter cell reads step j + 1 (D-RS-GRID-36); added_q is the quarter's flow
            # (index j); a cell whose j + 1 is past the run's last step is not written (not_built, nb_reason)
            hz_cn = [(lab, cn_level_step(j), j) for lab, j in hz if int(np.max(cn_level_step(j))) < T_cn]
            series_cn = {"installed": L["baseline"]["installed"], "in_use": L["baseline"]["in_use"], "added_q": L["baseline"]["added_q"]}
            shk_cn = {"installed": L["shocked"]["installed"], "in_use": L["shocked"]["in_use"], "added_q": L["shocked"]["added_q"]}
            for lab, j, jq in hz_cn:
                for ln in ("installed", "in_use", "added_q"):
                    for lev, d in (("baseline", series_cn), ("shocked", shk_cn)):
                        acc[(k, "china", "h100e", ln, lab, lev, "")].append(d[ln]["total"][rowsN, jq if ln == "added_q" else j])
                for src in SRC:
                    acc[(k, "china", "h100e", src, lab, "baseline", "")].append(L["baseline"]["installed"][src][rowsN, j])
                    acc[(k, "china", "h100e", src, lab, "shocked", "")].append(L["shocked"]["installed"][src][rowsN, j])
                for lev in ("baseline", "shocked"):
                    acc[(k, "china", "gw", "installed_power_derived", lab, lev, "")].append(L[lev]["gw_installed_power"]["total"][rowsN, j])
            # West levels (C2 core; H100e -> M H100e) and relative h100e
            wkey = f"core|{r}|{int(sunset_of(cfg, c['c_A']))}" if r != "R0" else None
            mir = mirror_of(Pd, cfg, n, labels)  # D-PILZ-MERGE-MIRROR-01: None under model.us_stock_mirror off
            if export and k in export_combos:  # D-RS-QX-01: the arrays above, as the cells read them, per draw
                xs = export_arrays(L, W, wkey, s, cut, ids, labels, cts_series if k == "+".join(HEADLINE) else None, mir)
                export_write(export, k, seed, xs)
                if k == "+".join(HEADLINE):  # the no-new-controls path: this combo's baseline (cfg_model {}: the config's own)
                    export_write(export, EXPORT_BASELINE, seed, {k_: v_ for k_, v_ in xs.items() if not k_.endswith("_shocked") and k_ not in EXPORT_DELAYS})
            if wkey:
                for lab, j in hz:
                    for ln in WEST_LINES:
                        div = 1e6 if ln in WEST_M else 1.0
                        b, sh_ = W[f"core|base|{ln}"][rowsN, j] / div, W[f"{wkey}|{ln}"][rowsN, j] / div
                        acc[(k, "west", "h100e" if ln not in ("installed_power", "power_short") else "gw", ln, lab, "baseline", "")].append(b)
                        acc[(k, "west", "h100e" if ln not in ("installed_power", "power_short") else "gw", ln, lab, "shocked", "")].append(sh_)
                        if mir is not None and ln in ("installed", "in_use", "added_q"):  # D-PILZ-MERGE-MIRROR-01: the relative h100e cells
                            f_ = mir["q"][rowsN, np.minimum(j, mir["q"].shape[1] - 1)]
                            wmir[(k, ln, lab, "baseline")].append(b * f_)
                            wmir[(k, ln, lab, "shocked")].append(sh_ * f_)
            # usd (USD million)
            ann = lambda share, val, cut=cut: rest.annual_usd(share, val, cut, START_YEAR)
            if "rest_loss" in s:
                yrs, usd, cov = ann(s["rest_loss"] - s["rest_loss_cut"], E["econ.cn.rest_value_usd_bn_yr"])
                _years(acc, meta, k, "china", "realloc_cost", "", yrs, usd * 1e3, cov)
            if "fade_loss_rest" in s:
                if k in PAIRED_FADE:  # D-RS-A10PAIR-01: paired against the same package with model.service_mode none, same draws
                    if a not in fade_twin:
                        cfg_nf = dict(cfg, model=dict(cfg["model"], service_mode="none"))
                        ser_nf, _ = bseries.series(P, cfg_nf, grid, [(a, "R0")])
                        fade_twin[a] = np.asarray(ser_nf[(a, "R0")]["rest_loss_cut"], float)
                    share_f = np.asarray(s["rest_loss_cut"], float) - fade_twin[a]
                else:  # capped per draw-quarter at the rest's own cut loss: an upper reading (D-RS-GRID-27)
                    share_f = np.minimum(s["fade_loss_rest"], np.maximum(s["rest_loss_cut"], 0.0))
                yrs, usd, cov = ann(share_f, E["econ.cn.rest_value_usd_bn_yr"])
                _years(acc, meta, k, "china", "fade_loss", "rest_fleet", yrs, usd * 1e3, cov)
            lev_idle = {part: idle.levels(part, x, cfg)["diff"] for part, x in idle_a.items()}
            yrs9 = np.arange(START_YEAR, START_YEAR + 9)
            for part, x in lev_idle.items():
                if np.isfinite(x).all():
                    _years(acc, meta, k, "china", "idle_stockpile_cost", part, yrs9, x * 1e3, np.ones(9, bool))
            if all(np.isfinite(x).all() for x in lev_idle.values()):
                _years(acc, meta, k, "china", "idle_stockpile_cost", "", yrs9, sum(lev_idle.values()) * 1e3, np.ones(9, bool))
            # B2 replacement_cost, China (D-RS-GRID-26, -33, -34). Per quarter: T = baseline - shocked in_use total (it includes the
            # pool rented abroad); x = the change in the pool rented abroad in use (shocked - baseline installed rented_abroad x the
            # baseline's in-use / installed); D = T + x = domestic in-use lost. x >= 0: extra renting abroad replaces part of D,
            # cost = (D - x) x C + x x W. x < 0: the policy closes part of the pool abroad, compute lost, priced at W (the price China
            # paid; a lower bound): cost = D x C + |x| x W. The buy variant: the same at the year's Q4 on installed H100e at buy prices.
            for y in YEARS:
                qs = [labels.index(f"{y}Q{i}") for i in range(1, 5)]
                tot = np.zeros(n)
                xsum = np.zeros(n)
                for qi0 in qs:
                    qi = qi0 + CN_EOQ  # the end of quarter qi0 (China's start-of-quarter levels; D-RS-GRID-36); priced at qi0's rent
                    b, sh_ = L["baseline"]["in_use"], L["shocked"]["in_use"]
                    bi, si = L["baseline"]["installed"], L["shocked"]["installed"]
                    use_rate = np.divide(b["total"][:, qi], bi["total"][:, qi], out=np.zeros(n), where=bi["total"][:, qi] > 0)
                    x_ab = (si["rented_abroad"][:, qi] - bi["rented_abroad"][:, qi]) * use_rate
                    d_dom = (b["total"][:, qi] - sh_["total"][:, qi]) + x_ab
                    tot += rc.replacement_cost(np.where(x_ab >= 0, d_dom - x_ab, d_dom), labels[qi0], "china", prices) + rc.replacement_cost(
                        np.abs(x_ab), labels[qi0], "west", prices
                    )
                    xsum += x_ab
                xab[(k, str(y), "")].append(xsum)
                acc[(k, "china", "usd", "replacement_cost", str(y), "diff", "")].append(tot)
                q4 = labels.index(f"{y}Q4")
                q4c = q4 + CN_EOQ  # China's level at the end of the year's Q4 (D-RS-GRID-36)
                b, sh_ = L["baseline"]["installed"], L["shocked"]["installed"]
                x_q4 = sh_["rented_abroad"][:, q4c] - b["rented_abroad"][:, q4c]
                d_q4 = (b["total"][:, q4c] - sh_["total"][:, q4c]) + x_q4
                xab[(k, str(y), "basis_buy_installed_q4")].append(x_q4)
                acc[(k, "china", "usd", "replacement_cost", str(y), "diff", "basis_buy_installed_q4")].append(
                    rc.replacement_cost(np.where(x_q4 >= 0, d_q4 - x_q4, d_q4), f"{y}Q4", "china", prices, basis="buy")
                    + rc.replacement_cost(np.abs(x_q4), f"{y}Q4", "west", prices, basis="buy")
                )
                if wkey:
                    totw = np.zeros(n)
                    for qi in qs:
                        lost = (W["core|base|in_use"][:, qi] - W[f"{wkey}|in_use"][:, qi]) / 1e6
                        totw += rc.replacement_cost(lost, labels[qi], "west", prices)
                    acc[(k, "west", "usd", "replacement_cost", str(y), "diff", "")].append(totw)
                    lost = (W["core|base|installed"][:, q4] - W[f"{wkey}|installed"][:, q4]) / 1e6
                    acc[(k, "west", "usd", "replacement_cost", str(y), "diff", "basis_buy_installed_q4")].append(
                        rc.replacement_cost(lost, f"{y}Q4", "west", prices, basis="buy")
                    )
            # B3 toolmaker_revenue (West side; USD bn -> million), by firm, from the scenario's cut machinery
            if a in cut_of:
                quarters = START_YEAR + np.arange(grid.n) * grid.dt_q / 4.0
                res, years = tr.lost_revenue(b3_cuts(cut_of[a], grid), quarters, Ptr, dt_q=grid.dt_q)
                for (firm, line), v in res.items():
                    if line == "deliveries_not_made_share":
                        continue
                    for j, y in enumerate(years):
                        if y in YEARS:
                            sec = "" if line == "net" else line
                            acc[(k, "west", "usd", "toolmaker_revenue", str(y), "diff", f"{sec}|{firm}")].append(v[:, j] * 1e3)
                    meta[(k, "b3_firms")].add(firm)
            else:
                meta[(k, "b3_missing")].add(f"seed {seed}")
            if last_use[a] == ci:
                levels.pop(a, None)
            L = s = None
        # D-RS-GRIDMEM-01: a cell value that is a view of a whole per-seed series (s[...][:, h]) would keep that series alive until the
        # group's summary; hold a copy instead (the same values, so the same concatenation), then free the seed's arrays
        for d_ in (acc, fade):
            for v in d_.values():
                if v and isinstance(v[-1], np.ndarray) and v[-1].base is not None:
                    v[-1] = v[-1].copy()
        del ser, cap, levels, P, Pd, W, E, X, prices, Ptr, idle_a, base_z, cz, cut_of
        gc.collect()
        print(f"[core group {gi}] seed {seed} done", flush=True)
    for f_, d_ in (
        (Path(scratch) / f"fade_{gi}.npz", {f"{k_}|q{h}": np.concatenate(v) for (k_, h), v in fade.items()}),
        (Path(scratch) / "cts_china.npz", {k_: np.concatenate(v) for k_, v in cts.items()}),
    ):
        if d_:
            tmp = atomic_path(f_)
            with open(tmp, "wb") as fh:
                np.savez(fh, **d_)
            os.replace(tmp, f_)
    del fade, cts
    # summarise this group's combos into a partial grid
    w = GridWriter(run_id, module_sha("core"), n_draws=n * len(seeds))
    by_combo = {c["combo"]: c for c in combos}
    notes: list[dict] = []
    done_keys: set = set()
    for key, parts in acc.items():
        k, side, axis, line, hz_, lev, extra = key
        if lev == "shocked" or key in done_keys:
            continue
        c = by_combo[k]
        x = np.concatenate(parts)
        status, grade = cell_status(c, side, axis, line, extra)
        if axis in ("h100e", "gw"):
            sh_ = np.concatenate(acc[(k, side, axis, line, hz_, "shocked", extra)])
            if line == "power_bound":
                w.add_share(c["entry"], k, side, axis, "binding_power_share", hz_, x, sh_, grade=grade, status=status)
            else:
                w.add_levels(c["entry"], k, side, axis, line, hz_, x, sh_, grade=grade, status=status)
            if side == "west" and line in ("installed", "in_use", "added_q") and (k, "china", "h100e", line, hz_, "baseline", "") in acc:
                cb = np.concatenate(acc[(k, "china", "h100e", line, hz_, "baseline", "")])
                cs = np.concatenate(acc[(k, "china", "h100e", line, hz_, "shocked", "")])
                wr = (x, sh_)
                if (k, line, hz_, "baseline") in wmir:  # D-PILZ-MERGE-MIRROR-01: China against the West on the same stock definition
                    wr = (np.concatenate(wmir[(k, line, hz_, "baseline")]), np.concatenate(wmir[(k, line, hz_, "shocked")]))
                w.add_relative(c["entry"], k, "h100e", line, hz_, (cb, cs), wr, grade="D", status="provisional")
            if side == "west" and line == "installed":  # the supply path is the installed stock (D-RS-C2-09)
                w.add_levels(c["entry"], k, "west", "h100e", "supply_capacity", hz_, x, sh_, grade=grade, status=status)
            continue
        if axis == "usd":
            sec, _, firm = extra.partition("|")
            if side == "china" and line == "replacement_cost" and (k, hz_, sec) in xab:
                xs_ = np.concatenate(xab[(k, hz_, sec)])
                if (xs_ < -1e-12).any():
                    notes.append(
                        {
                            "entry": c["entry"],
                            "combo": k,
                            "side": side,
                            "axis": "usd",
                            "line": line,
                            "note": f"{sec or 'rent'} {hz_}: {XAB_NOTE} Share of draws with x < 0 in {hz_}: {float((xs_ < -1e-12).mean()):.3f}",
                        }
                    )
            if sec.startswith("basis_buy"):
                notes.append(
                    {
                        "entry": c["entry"],
                        "combo": k,
                        "side": side,
                        "axis": "usd",
                        "line": line,
                        "note": f"{sec} {hz_}: {BUY_NOTE} Share of draws < 0 (a gain) in {hz_}: {float((x < 0).mean()):.3f}",
                    }
                )
            w.add(c["entry"], k, side, axis, line, hz_, x, grade=grade, status=status, sector=sec, firm=firm, country=TR_COUNTRY.get(firm, ""))
            continue
        w.add(c["entry"], k, side, axis, line, hz_, x, grade=grade, status=status)
    # toolmaker_revenue totals over firms (within the line, the net reading; never across lines)
    tot_firms: dict = defaultdict(list)
    for key, parts in acc.items():
        k, side, axis, line, hz_, lev, extra = key
        if line == "toolmaker_revenue" and extra.startswith("|"):
            tot_firms[(k, hz_)].append(np.concatenate(parts))
    for (k, hz_), xs in tot_firms.items():
        c = by_combo[k]
        st, gr = cell_status(c, "west", "usd", "toolmaker_revenue", "")
        w.add(c["entry"], k, "west", "usd", "toolmaker_revenue", hz_, np.sum(xs, axis=0), grade=gr, status=st)
    for c in combos:
        notes += combo_notes(c, meta)
    part = Path(scratch) / f"core_{gi}.csv"
    # D-RS-GRIDMEM-01: the notes and the gap first, the marker (core_<g>.csv) last and atomically: a job killed before the rename has
    # no marker and is re-run whole (its other files are rewritten)
    pd.DataFrame(notes, columns=["entry", "combo", "side", "axis", "line", "note"]).to_csv(Path(scratch) / f"core_{gi}_notes.csv", index=False)
    (Path(scratch) / f"d1gap_{gi}.json").write_text(json.dumps({"group": gi, "max_rel_gap": d1gap}))
    tmp = atomic_path(part)
    w.frame().to_csv(tmp, index=False, float_format="%.17g")
    os.replace(tmp, part)
    return str(part)


XAB_NOTE = (
    "x = the change in the pool rented abroad (shocked - baseline), D = domestic in-use lost; x >= 0: cost = (D - x) x China "
    "price + x x West price (renting more abroad is replacement spending); x < 0: lost abroad pool priced at W, cost = D x China "
    "price + |x| x West price (compute lost where the market abroad is closed; a lower bound) (D-RS-GRID-33, D-RS-GRID-34)."
)
BUY_NOTE = (
    "buy variant (D-RS-B2-01): a lower bound where the loss is positive; negative = a gain (the shocked path holds more installed "
    "H100e at the year's Q4, e.g. buying ahead) (D-RS-GRID-26)."
)
TR_COUNTRY = {"asml": "NL", "asmi": "NL", "tel": "JP", "screen": "JP", "kokusai": "JP", "canon": "JP", "nikon": "JP", "amat": "US", "lam": "US", "kla": "US"}


def _years(acc, meta, k, side, line, sector, yrs, usd, cov):
    for j, y in enumerate(np.asarray(yrs)):
        if int(y) in YEARS:
            if cov[j]:
                acc[(k, side, "usd", line, str(int(y)), "diff", sector)].append(usd[:, j])
            else:
                meta[(k, "uncovered")].add(f"{line}:{int(y)}")


def cell_status(c, side, axis, line, extra) -> tuple[str, str]:
    """(status, grade) of a core combo's cell (D-RS-GRID-05)."""
    flags = set(c["responses"])
    china_status = "provisional" if (c["new_policy"] or "fade_discrete" in flags or flags & set(WEAR_SLICES)) else "ok"
    if side == "china":
        if axis in ("months", "compute_pct"):
            return china_status, "D"
        if axis == "h100e":
            return ("provisional" if line in SRC else china_status), "D"
        if axis == "gw":
            return "provisional", "D"
        if line == "realloc_cost":
            return ("ok" if china_status == "ok" else "provisional"), "D"
        if line == "fade_loss" and c["combo"] in PAIRED_FADE:  # D-RS-A10PAIR-01: the paired reading; grade D (the value-per-wafer row)
            return ("ok" if china_status == "ok" else "provisional"), "D"
        return "provisional", "D"
    if side == "west" and axis == "usd" and line == "toolmaker_revenue":
        return "provisional", "D"
    return "provisional", "D"  # West and relative: gate0 pending; West levels: C2 core off by default


def combo_notes(c, meta) -> list[dict]:
    """The GRID_NOTES rows that travel with one combo's cells."""
    k, e = c["combo"], c["entry"]
    out = []

    def add(side, axis, line, note):
        out.append({"entry": e, "combo": k, "side": side, "axis": axis, "line": line, "note": note})

    if c["retal"] != "R0" and GATE0_PENDING:
        for ax in ("months", "compute_pct", "h100e", "gw"):
            add("west", ax, "*", GATE0)
        for ax in ("months", "compute_pct", "h100e"):
            add("relative", ax, "*", GATE0)
    if c["retal"] != "R0":
        if WEST_CORE_DEFAULT[0]:
            add("west", "*", "*", "West months and levels: lane C2's min-of-paths core, the default West (D-RS-C2-09/10, int-westcore)")
        add("west", "h100e", "powered", WEST_POWERED_NOTE)
        add("west", "h100e", "installed", WEST_INSTALLED_NOTE)
        if c.get("sunset"):
            add("west", "*", "*", LAPSE_NOTE.format(retal=c["retal"]))
        elif not WEST_CORE_DEFAULT[0]:  # D-RS-GRID-43 AN-12: only while the core is not the default
            add(
                "west",
                "h100e",
                "*",
                "West levels: lane C2's min-of-paths core (model.west_core stockflow, default off: provisional; "
                "D-RS-C2-09/10); months beside them are the default build-out's (D-RS-GRID-03)",
            )
        add("west", "h100e", "*", ALLIES_SHARE_NOTE)  # AN-09
        add("west", "h100e", "installed", WEST_CTS_NOTE + " " + SALES_STEP_NOTE)  # AN-05, AN-14
        add("relative", "months", "*", REL_MONTHS_TIMING_NOTE)  # AN-01
    for side in ("china", "relative"):  # AN-01: the level cells' timing (D-RS-GRID-36, kept)
        for ax in ("h100e", "gw"):
            if not (side == "relative" and ax == "gw"):
                add(side, ax, "*", LEVEL_TIMING_NOTE)
    if c["retal"] != "R0" and (c["policy"], c["retal"]) in (HEADLINE, FOLD_PAIR) and set(c["responses"]) <= {"realloc_none"}:
        for side in ("china", "relative"):  # AN-08: filled from the run's fade twins at assembly
            add(side, "months", "*", FADE_HEADLINE)
    if c["new_policy"]:
        add("china", "*", "*", "new policy, first-pass mapping (grade D, provisional; D-RS-A1-03, D-RS-INT-03 item 6)")
    if "takeover_no_unlock" in c["responses"]:
        for side in ("china", "relative"):
            add(side, "*", "*", TAKEOVER4_LABEL)
    for r_ in c["responses"]:
        if r_.startswith("resp_") and r_.endswith(("_f", "_s")):
            add(
                "*",
                "*",
                "*",
                CERT_NOTE.format(
                    resp=r_, base=r_.rsplit("_", 1)[0], reading="C-B-fast" if r_.endswith("_f") else "C-B-slow, the config's default (so it equals the base)"
                ),
            )
    if "fade_none" in c["responses"]:
        for side in ("china", "relative"):
            add(
                side,
                "*",
                "*",
                "no-service-fade COMPANION of " + k.replace("fade_none", "fade_discrete") + " (D-RS-GRID-11; model.service_mode "
                "none): a reference to read the fade slice beside, at q16 and q28; not a response, never the headline",
            )
    if "fade_discrete" in c["responses"]:
        add("china", "months", "*", "read beside " + k.replace("fade_discrete", "fade_none") + " at q16 and q28 (the no-fade figure; D-RS-GRID-11)")
        for side in ("china", "relative"):
            add(side, "*", "*", FADE_LABEL)
    wear = [x for x in c["responses"] if x in WEAR_SLICES]
    if wear:
        for side in ("china", "relative"):
            add(side, "*", "*", WEAR_SLICES[wear[0]].format(twin=wear_twin(k)))
    elif c["retal"] != "R0" and (c["policy"], c["retal"]) in (HEADLINE, FOLD_PAIR) and len(c["responses"]) == 1 and c["responses"][0].startswith("realloc_"):
        for side in ("china", "relative"):  # the note quotes relative months: it travels with those cells too (D-RS-B4A-03)
            add(
                side,
                "*",
                "*",
                "named slices beside it (not the headline): " + "; ".join(wear_twin(k, add_slice=w) for w in WEAR_SLICES) + ". " + WEAR_DEFAULT_NOTE,
            )
    realloc_none = not any(r.startswith("realloc_") and r != "realloc_none" for r in c["responses"])
    if realloc_none and any(key.startswith("service:") and v not in (0, 0.0) for key, v in c["c_A"].items()):
        for side in ("china", "relative"):
            add(side, "*", "*", TAKEOVER_LABEL)
    add(
        "china",
        "h100e",
        "domestic|licensed|smuggled|compliant|stockpile|rented_abroad",
        f"installed by source (lane D1): the end-2026 starting split (levels.stock0_share.*, grade {split_grade()}) is drawn per draw "
        "(D-RS-D1-05); its central is Q4's composition (61 / 27 / 12; the filed H200 and Cambricon quarters, 60 / 26 / 14, "
        "are context only, D-RS-S0-02f), the ranges widened on CTS, IFP and Epoch (D-RS-D1E-02, -04) and domestic's low on Q4's own leg "
        "(0.39, D-RS-S0-02d). "
        "The by-source levels are Q4's, not CTS's or IFP's: at the model's own level (share x its total) domestic sits 0.66M H100e above "
        "CTS and 0.86M above IFP at end-2026 (Q4's other designers to end-2025, its D-graded 2026H2 projection and the right skew of its "
        "ranges, spread over the legs), smuggled and licensed within 0.14M of both. On the sources' own figures, on the model's definition "
        "(shipped, end-2026, RTX out), the split spans 50-54 / 31-38 / 12-16 with the mapping choices of D-RS-D1E-04 item 5; CTS's "
        "installed-basis shares (43 / 38 / 19) and Epoch's end-2025 Huawei + Cambricon-only split are on other definitions and not "
        "admitted (D-RS-D1E-06; research/D1E/total_gap.csv, split_sensitivity.csv); "
        + (
            "status: ok (graded C or better and the range rule held, D-RS-D1E-01, -04)"
            if not split_reason()
            else "provisional: graded D by cap, the central being Q4's composition (D-RS-D1E-06)"
        ),
    )
    add(
        "china",
        "gw",
        "installed_power_derived",
        "derived: installed H100e x facility W per H100e (levels.facility_w_per_h100e, C; D-RS-D1-03). " + CHINA_GW_NOTE,
    )
    add("china", "h100e", "installed", CHINA_BAND_NOTE + " " + FU_ALL_NOTE)  # AN-06, AN-07
    add("china", "h100e", "rented_abroad", FU_ALL_NOTE)
    add("china", "usd", "realloc_cost", REALLOC_NOTE)
    add("china", "usd", "realloc_cost|fade_loss|idle_stockpile_cost", OWNED_NOTE)
    if c["combo"] in PAIRED_FADE:
        add(
            "china",
            "usd",
            "fade_loss",
            "sector rest_fleet only, the PAIRED reading (D-RS-A10PAIR-01): the rest's cut loss (rest_loss_cut) less the same package's "
            "with model.service_mode none on the same draws, x econ.cn.rest_value_usd_bn_yr; grade D (the value-per-wafer row); the AI "
            "subfleet has no usd value row, so the total is not_built",
        )
    else:
        add(
            "china",
            "usd",
            "fade_loss",
            "sector rest_fleet only, an UPPER READING (D-RS-GRID-27): the rest's fade multiplier (fade_loss_rest, "
            "not output lost) capped per draw-quarter at the rest's own cut loss (rest_loss_cut) x econ.cn.rest_value_usd_bn_yr; the AI "
            "subfleet has no usd value row, so the total is not_built",
        )
    add(
        "china",
        "usd",
        "idle_stockpile_cost",
        "parts in sector (D-B4-02); total = sum of the diff parts where all are built "
        "(not_built under idle_tools: the core does not report the pool it puts to work)",
    )
    add(
        "*",
        "usd",
        "replacement_cost",
        "lane B2 rent basis on lost in-use H100e (a lower bound; D-RS-B2-01); sector "
        "basis_buy_installed_q4 = the buy variant on lost installed H100e at the year's Q4, never summed with rent; West from the C2 core",
    )
    add(
        "west",
        "usd",
        "toolmaker_revenue",
        "lane B3 net reading (total) by firm, other B3 lines in sector; cuts from the China core's cut "
        "machinery without the service cover / rest_of factors (an upper reading) and without dollar.py's buildable (D-B3-06): provisional (D-RS-GRID-06)",
    )
    if meta.get((k, "b3_missing")):
        add("west", "usd", "toolmaker_revenue", "not built: the batch China engine did not run this scenario (no cut machinery captured)")
    if meta.get((k, "uncovered")):
        add("china", "usd", "*", "not_built years: not every draw's slice covers the year: " + ", ".join(sorted(meta[(k, "uncovered")])))
    return out


def wear_twin(combo: str, add_slice: str | bool = False) -> str:
    """The default combo of a fleet-wear slice combo (any of WEAR_SLICES), or (add_slice: a slice's id; True
    for fleet_wear_by_group, B4w's call) that slice of a default combo: the same entry, the retaliation first and the responses sorted
    (library.combo_id's order, as fade_gaps builds the fade twin)."""
    head, *rest_ = combo.split("+")
    add = WEAR_SLICE if add_slice is True else add_slice
    rest_ = [x for x in rest_ if x not in WEAR_SLICES] + ([add] if add else [])
    return "+".join([head, *sorted(rest_, key=lambda x: (not x.startswith("retal_"), x))])


# --- phase 3: v2, retaliations alone, chain, B5, A2 ---------------------------------------------------------------------------------


def v2_b1_state(entry_state: str, entry: str) -> str | None:
    """The B1 state of a v2 entry (None: not run by B1)."""
    from pipeline.restructure.b1_cuts import BASE_STATES

    if entry.startswith("rv2_neither_"):
        reading = entry[len("rv2_neither_") :].rsplit("_Tc", 1)[0]
        return {"leaky": "neither_tolerated", "strict_border": "neither_policed"}.get(reading)
    return entry_state if entry_state in BASE_STATES else None


def west_side_rows(w, items, seeds, scratch, run_id):
    """Retaliations alone, the v2 states and the chain cuts: West months, h100e / gw, replacement_cost."""
    import yaml

    from pipeline.econ import replacement_cost as rc

    cfg = yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())
    grid = quarterly_grid(cfg["horizon"])
    labels = [grid.labels[s] for s in grid.quarter_steps]
    calidx = [labels.index(h) for h in CAL]
    Ws = [np.load(Path(scratch) / f"west_s{s}.npz") for s in seeds]
    cuts = [W["cut"] for W in Ws]
    n = len(cuts[0])
    prices = [rc.draw_prices(n, s) for s in seeds]
    notes = []
    for it in items:
        e, k, kind = it["entry"], it["combo"], it["kind"]
        if kind == "v2":
            st = it["b1"]
            if st is None:
                for ax_ in ("months", "h100e", "gw"):
                    notes.append(
                        {
                            "entry": e,
                            "combo": k,
                            "side": "west",
                            "axis": ax_,
                            "line": "*",
                            "note": "not_built: lane B1 has no West "
                            "run for this state (neither strict needs C0_S4_policed_relabel_ev's union, leaky_origin C0 origin's; "
                            "b1_cuts.NEITHER)",
                        }
                    )
                continue
            mk = lambda ln, h, st=st: f"v2months|{st}|{ln}|q{h}"
            pre, base = f"v2core|{st}", "v2core|base"
            cut = [np.zeros(n, int) for _ in seeds]
            it.get("unmapped", "")
        else:
            src = k
            mk = lambda ln, h, src=src: f"months|{src}|{next(m for m, v in MONTHS_LINE.items() if v == ln)}"
            pre, base, cut = f"core|{src}|0", "core|base", cuts
        for ln in MONTHS_LINE.values():
            for j, h in enumerate(QH):
                if kind == "v2":
                    x = np.concatenate([W[mk(ln, h)] for W in Ws])
                else:
                    x = np.concatenate([W[mk(ln, h)][:, j] for W in Ws])
                w.add(e, k, "west", "months", ln, f"q{h}", x, grade="D", status="provisional")
        rowsN = np.arange(n)
        hz = [(f"q{h}", [c + h for c in cut]) for h in QH] + [(lab, [np.full(n, jj)] * len(seeds)) for lab, jj in zip(CAL, calidx)]
        for lab, js in hz:
            for ln in WEST_LINES:
                div = 1e6 if ln in WEST_M else 1.0
                b = np.concatenate([W[f"{base}|{ln}"][rowsN, j] for W, j in zip(Ws, js)]) / div
                s = np.concatenate([W[f"{pre}|{ln}"][rowsN, j] for W, j in zip(Ws, js)]) / div
                ax = "gw" if ln in ("installed_power", "power_short") else "h100e"
                if ln == "power_bound":
                    w.add_share(e, k, "west", ax, "binding_power_share", lab, b, s, grade="D", status="provisional")
                else:
                    w.add_levels(e, k, "west", ax, ln, lab, b, s, grade="D", status="provisional")
                    if ln == "installed":
                        w.add_levels(e, k, "west", ax, "supply_capacity", lab, b, s, grade="D", status="provisional")
        for y in YEARS:
            qs = [labels.index(f"{y}Q{i}") for i in range(1, 5)]
            q4 = labels.index(f"{y}Q4")
            tot, buy = [], []
            for W, pr_ in zip(Ws, prices):
                t = np.zeros(n)
                for qi in qs:
                    t += rc.replacement_cost((W[f"{base}|in_use"][:, qi] - W[f"{pre}|in_use"][:, qi]) / 1e6, labels[qi], "west", pr_)
                tot.append(t)
                buy.append(rc.replacement_cost((W[f"{base}|installed"][:, q4] - W[f"{pre}|installed"][:, q4]) / 1e6, f"{y}Q4", "west", pr_, basis="buy"))
            w.add(e, k, "west", "usd", "replacement_cost", str(y), np.concatenate(tot), grade="D", status="provisional")
            bb_ = np.concatenate(buy)
            w.add(e, k, "west", "usd", "replacement_cost", str(y), bb_, grade="D", status="provisional", sector="basis_buy_installed_q4")
            notes.append(
                {
                    "entry": e,
                    "combo": k,
                    "side": "west",
                    "axis": "usd",
                    "line": "replacement_cost",
                    "note": f"basis_buy_installed_q4 {y}: {BUY_NOTE} Share of draws < 0 (a gain) in {y}: {float((bb_ < 0).mean()):.3f}",
                }
            )
        for ax in ("months", "h100e", "gw") if GATE0_PENDING else ():
            notes.append({"entry": e, "combo": k, "side": "west", "axis": ax, "line": "*", "note": GATE0})
        if kind == "v2":
            notes.append(
                {
                    "entry": e,
                    "combo": k,
                    "side": "west",
                    "axis": "*",
                    "line": "*",
                    "note": "lane B1 (variant main): calendar start (month 0 = "
                    "2027Q1, cut_start_q 0), depth window all, v2 stock / recovery twins; every cell a provisional LOWER BOUND "
                    f"(D-RS-B1-08): {it.get('unmapped', '')}; the three contract variants Tc0 / Tc3 / Tcinf share these cells "
                    "(only the dollar allocation differs)",
                }
            )
        if kind == "chain":
            notes.append(
                {
                    "entry": e,
                    "combo": k,
                    "side": "west",
                    "axis": "months",
                    "line": "*",
                    "note": "the C2 core's months (stockflow min): the "
                    "build-out has no chip-supply gate; provisional id until A1 adds chain-cut policies (D-RS-C2-06 item 6)",
                }
            )
    return notes


V2_NPZ_SUB = "V2_STEP_DRAWS_LINESUB-sub.npz"
B5_PARTS = {
    "leaky": ("S2_tolerated", "C0_S1_tolerated"),
    "strict_border": ("S2_policed", "C0_S4_policed"),
    "strict": ("S2_policed", "C0_S4_policed_relabel_ev"),
    "leaky_origin": ("S2_tolerated", "C0_S1_tolerated_origin"),
}


def b5_files(v2_items, seeds) -> list[tuple[Path, str, str]]:
    """The step-draw files b5_rows reads for the plan's v2 entries, as (path, what, command) for the preflight (D-RS-RELCLEAN-02).
    relabel_ev is read from the floor-0.02 runs, as the release build did (D-RS-A2-06)."""
    from econ.china_econ import export_revenue as xr

    roots = dict(xr.STATE_LIST)
    roots["C0_S4_policed_relabel_ev"] = "runs_c_z10f_floor002"
    shifted = tuple((s % 5) + 1 for s in seeds)
    need: dict[Path, str] = {}
    for it in v2_items:
        e = it["entry"]
        if e.startswith("rv2_neither_"):
            s2, c0 = B5_PARTS[e[len("rv2_neither_") :].rsplit("_Tc", 1)[0]]
        else:
            s2, c0 = it["state"], None
        for state, sds in ((s2, tuple(seeds)), (c0, shifted)):
            if not state:
                continue
            r = roots.get(state, "")
            if not r:
                need[V2_RUNS / f"<no step-draw run for {state}>"] = "none: econ.china_econ.export_revenue.STATE_LIST has no run for this state"
            for k in sds:
                floor = "" if r.startswith("runs_c_z10f") else " --alloc-sigma-floor 0.05"
                need[V2_RUNS / r / f"seed{k}" / state / V2_NPZ_SUB] = (
                    f"python -m econ.west_econ --state {state} --draws 2000 --seed {k}{floor} --out {V2_RUNS / r / f'seed{k}' / state}"
                )
    return [(f, "v2 step draws (B5 export_revenue)", cmd) for f, cmd in sorted(need.items())]


def preflight(a, v2_items, b1_states, seeds, n) -> list[str]:
    """Every external input the plan reads, checked before phase 1 (D-RS-RELCLEAN-02): one line per missing file with the command
    that makes it. v2 states need the B1 runner's draw count and seeds (RCB-09)."""
    bad = []
    if (b1_states or v2_items) and (n != N_PER_SEED or tuple(seeds) != SEEDS):
        bad.append(
            f"  v2 states need --n {N_PER_SEED} --seeds {' '.join(map(str, SEEDS))} (B1's cuts and the C0 seed shift are fixed to them); "
            f"got --n {n} --seeds {' '.join(map(str, seeds))}"
        )
    items = []
    if b1_states:
        items.append((B1_CUTS, "B1 per-draw cuts", f"python -m pipeline.restructure.b1_cuts build --out {B1_CUTS} --workers 3"))
    if not getattr(a, "allow_missing_v2", False):
        items += b5_files(v2_items, seeds)
    from pipeline.paths import missing

    return bad + missing(items)


def b5_rows(w, v2_items, seeds, allow_missing: bool = False) -> list[dict]:
    """China's export_revenue (B5) per v2 entry: net in the total row, components in sector (USD million); years 2027 (year_1),
    2028 (year_2). Neither-renewed: S2 at (s, i) + C0 at ((s mod 5) + 1, i) (D-RS-A2-04). A missing step-draw file is an error
    unless allow_missing (--allow-missing-v2: the cells are written not_built; D-RS-RELCLEAN-02)."""
    from econ.china_econ import export_revenue as xr
    from pipeline.restructure.b1_cuts import NEITHER  # noqa: F401  (the readings' parts are A2's: econ.west_econ.entries)

    roots = dict(xr.STATE_LIST)
    # relabel_ev's step draws are in the floor-0.02 runs (the floor moves the allocation, not the tonnes; D-RS-A2-06); its class split
    # rows are D-RS-B5-02's rule on its state YAML (econ/china_econ/data/class_split.csv; D-RS-GRID-28)
    if all((V2_RUNS / "runs_c_z10f_floor002" / f"seed{s}" / "C0_S4_policed_relabel_ev" / "V2_STEP_DRAWS_LINESUB-sub.npz").exists() for s in SEEDS):
        roots["C0_S4_policed_relabel_ev"] = "runs_c_z10f_floor002"
    npz = "V2_STEP_DRAWS_LINESUB-sub.npz"
    parts = {
        "leaky": ("S2_tolerated", "C0_S1_tolerated"),
        "strict_border": ("S2_policed", "C0_S4_policed"),
        "strict": ("S2_policed", "C0_S4_policed_relabel_ev"),
        "leaky_origin": ("S2_tolerated", "C0_S1_tolerated_origin"),
    }
    cache: dict = {}

    def per(state, window, sds):
        if (state, window, sds) not in cache:
            r = roots.get(state, "")
            fs = [V2_RUNS / r / f"seed{s}" / state / npz for s in sds] if r else []
            if not fs or not all(f.exists() for f in fs):
                cache[(state, window, sds)] = None
            else:
                cache[(state, window, sds)] = [xr.from_step_draws(f, state, s, window) for f, s in zip(fs, sds)]
        return cache[(state, window, sds)]

    shifted = tuple((s % 5) + 1 for s in seeds)  # C0's term of draw (s, i) is its engine draw ((s mod 5) + 1, i)
    notes = []
    for it in v2_items:
        e = it["entry"]
        if e.startswith("rv2_neither_"):
            reading = e[len("rv2_neither_") :].rsplit("_Tc", 1)[0]
            s2, c0 = parts[reading]
        else:
            s2, c0 = it["state"], None
        for window, y in (("year_1", "2027"), ("year_2", "2028")):
            a = per(s2, window, tuple(seeds))
            b = per(c0, window, shifted) if c0 else None
            if a is None or (c0 and b is None):
                miss = s2 if a is None else c0
                if not allow_missing:
                    raise SystemExit(f"{e}: no per-draw step arrays for {miss} under {V2_RUNS} (pass --allow-missing-v2 to build it not_built)")
                notes.append(
                    {
                        "entry": e,
                        "combo": e,
                        "side": "china",
                        "axis": "usd",
                        "line": "export_revenue",
                        "note": f"not_built: no per-draw step arrays for {miss} (V2_STEP_DRAWS; validation/b5/STATE_COVERAGE.csv)",
                    }
                )
                continue
            for comp in ("net_usd", "direct_usd", "extraterritorial_usd", "price_offset_usd", "customs_net_usd"):
                xa = np.concatenate([d[comp].to_numpy() for d in a])
                if b is not None:  # C0 at ((s mod 5) + 1, i), in the order of the S2 seeds
                    xa = xa + np.concatenate([d[comp].to_numpy() for d in b])
                w.add(e, e, "china", "usd", "export_revenue", y, xa / 1e6, grade="D", status="provisional", sector="" if comp == "net_usd" else comp[:-4])
        notes.append(
            {
                "entry": e,
                "combo": e,
                "side": "china",
                "axis": "usd",
                "line": "export_revenue",
                "note": "lane B5 first pass (grade D, provisional): "
                "total = net = direct + extraterritorial - price_offset; customs_net = direct - price_offset; the same for Tc0 / "
                "Tc3 / Tcinf (D-RS-B5-01..05)",
            }
        )
    return notes


NOT_BUILT_REASON = {
    ("west", "usd", "output_va"): "v2 dollar engine (west_econ) lines exist for v2 state entries only; months-model texts have no v2 state",
    ("west", "usd", "gross_output"): "as output_va",
    ("west", "usd", "supplier_va"): "as output_va",
    ("west", "usd", "delayed_capex"): "no v2 state has capital-goods inputs or D337 capital cells (D-RS-A2-05)",
    ("west", "usd", "firm_loss"): "no firm row: the firm engine (econ/west_econ/waterfall_firms.py) splits v2 states only; a months-model "
    "text has no v2 state (D-RS-F1-04)",
    ("china", "usd", "downstream_va"): "not built for lack of evidence (D-RS-B5-04 / -04a)",
    ("china", "usd", "export_revenue"): "lane B5 values China's lost exports of a v2 retaliation state only",
    ("china", "usd", "fade_loss"): "total not built: the AI subfleet's output has no usd value row; sector rest_fleet carries the rest",
}


def fade_gaps(scratch) -> dict:
    """{fade_discrete combo: {q16, q28: p50 of (fade_discrete - fade_none) China delay_installed per draw, twin}} from the core jobs'
    per-draw arrays (the twins are in different groups, so the pairing is made here, draw by draw)."""
    arr = {}
    for f in Path(scratch).glob("fade_*.npz"):
        z = np.load(f)
        arr.update({k: z[k] for k in z.files})
    out: dict[str, dict] = {}
    for key in arr:
        combo, h = key.rsplit("|", 1)
        if "fade_discrete" not in combo.split("+"):
            continue
        twin = "+".join(sorted(combo.replace("fade_discrete", "fade_none").split("+")[1:], key=lambda x: (not x.startswith("retal_"), x)))
        twin = combo.split("+")[0] + "+" + twin
        if f"{twin}|{h}" in arr:
            out.setdefault(combo, {"twin": twin})[h] = float(np.median(arr[key] - arr[f"{twin}|{h}"]))
    return out


def fade_gap_text(combo, gaps) -> str:
    """The fade label's text: the run's paired gap to the no-fade twin at q16 and q28, when both were run."""
    g = gaps.get(combo)
    if not g or "q16" not in g or "q28" not in g:
        return "a floor; its gap to no service fade is not computed in this run (no fade_none twin)"
    return (
        f"a floor: {g['q16']:.2f} months above no service fade at q16 and {g['q28']:.2f} at q28 (this run; p50 of the per-draw "
        f"difference from {g['twin']}, China delay_installed)"
    )


def fade_form_text(form: str = "continuous") -> str:
    """The default fade as the run's config has it (D-RS-FADE-07): reach at the strict per-row tiers since; continuous before."""
    if form == "reach":
        return (
            "the default fade is reach at the strict per-row tiers (model.fade_form reach: drift lost only where the fab cannot "
            "recalibrate; D-RS-FADE-07, main's note 219; continuous, the default before, is the slice fade_continuous)"
        )
    return "the default fade is continuous (model.service_mode decay, kept by D-RS-INT-FADE, uncalibrated)"


def fade_headline_text(df, combo, side, form: str = "continuous") -> str:
    """D-RS-GRID-43 AN-08: the headline pair's months beside its no-fade and discrete-fade twins (this run's p50s). form: the run's
    model.fade_form (D-RS-FADE-07)."""
    head, *rest_ = combo.split("+")
    base = [x for x in rest_ if x != "realloc_none"]

    def cid(extra):
        parts = base + ["realloc_none"] + extra
        return "+".join([head, *sorted(parts, key=lambda x: (not x.startswith("retal_"), x))])

    def p50(k, h):
        m = (df.combo == k) & (df.side == side) & (df.axis == "months") & (df.line == "delay_installed") & (df.horizon == h) & (df.level == "diff")
        v = df.loc[m, "p50"]
        return float(v.iloc[0]) if len(v) == 1 and np.isfinite(v.iloc[0]) else None

    got = {(t, h): p50(k, h) for t, k in (("d", combo), ("n", cid(["fade_none"])), ("x", cid(["fade_discrete"]))) for h in ("q16", "q28")}
    if any(v is None for v in got.values()):
        return f"service fade (D-RS-INT-FADE): {fade_form_text(form)}; the no-fade and discrete twins are not in this run"
    sh = {h: 1 - got[("n", h)] / got[("d", h)] if got[("d", h)] else float("nan") for h in ("q16", "q28")}
    # D-RS-GRID-43a: the paired-median figure was measured on the relative series only, so it is cited only there.
    paired = " (paired median about 38% / 37% on seed 1 x 300, CHALLENGE_NUMBERS AN-08)" if side == "relative" else ""
    return (
        f"service fade (D-RS-GRID-43 AN-08): {fade_form_text(form)}. delay_installed p50 here {got[('d', 'q16')]:.2f} at q16 / {got[('d', 'q28')]:.2f} at q28; with no service fade "
        f"{got[('n', 'q16')]:.2f} / {got[('n', 'q28')]:.2f} ({cid(['fade_none'])}); with the discrete form {got[('x', 'q16')]:.2f} / "
        f"{got[('x', 'q28')]:.2f} ({cid(['fade_discrete'])}). The fade carries {100 * sh['q16']:.0f}% of the q16 median and "
        f"{100 * sh['q28']:.0f}% at q28 as a difference of medians{paired}."
    )


def months_check(df) -> None:
    """Units guard (D-RS-GRID-16): a retaliation alone's West months must equal its headline pair's West months (the same West run,
    sunset false), cell for cell; a quarters / months slip shows as a factor of 3."""
    w = df[(df.side == "west") & (df.axis == "months")].set_index(["combo", "line", "horizon"])[["p05", "p50", "p95", "mean"]]
    for alone, pair in (("retal_tc", "match_s4281+retal_tc"), ("retal_tcf", "match_fold+retal_tcf")):
        if alone in w.index.get_level_values(0) and pair in w.index.get_level_values(0):
            a_, b_ = w.loc[alone].sort_index(), w.loc[pair].sort_index()
            if not np.allclose(a_.to_numpy(), b_.to_numpy(), rtol=1e-9, atol=1e-12, equal_nan=True):
                raise SystemExit(f"West months of {alone} alone differ from {pair}'s (units?):\n{(a_ / b_).head()}")


def f1_part(run_id, seeds, n):
    """Lane F1's firm_loss rows (D-RS-GRID-12): the module's grid_part(run_id=, seeds=, n=) when econ.west_econ.firm_loss exists, else a
    written part grid/parts/f1_firm_loss.csv; (None, None) when neither is on the tree. Rows must be grid rows (validated at merge)."""
    import importlib

    from grid import read_grid

    try:
        mod = importlib.import_module(F1_MODULE)
    except ModuleNotFoundError:
        mod = None
    if mod is not None and hasattr(mod, "grid_part"):
        return mod.grid_part(run_id=run_id, seeds=tuple(seeds), n=n), F1_MODULE
    if F1_PART.exists():
        return read_grid(F1_PART), str(F1_PART.relative_to(ROOT))
    return None, None


FADE_COMBO = ("fade_discrete", "fade_none")
# D-RS-GRID-43: notes from the numbers review
LEVEL_TIMING_NOTE = (
    "timing (D-RS-GRID-36, kept; D-RS-GRID-43 AN-01): a level cell (h100e, gw) at q<k> is the END of quarter cut + k "
    "(k + 1 quarters after the cut quarter starts; China's start-of-quarter step cut + k + 1, the West's end-of-quarter "
    "index cut + k), one quarter later than the same combo's China months and compute_pct at q<k> (index cut + k, k "
    "quarters after the cut starts). Do not quote a q<k> H100e or GW figure beside the q<k> months or per cent as the same "
    "date: on the headline the China installed diff at q8 / q16 / q28 is about 91% / 19% / 9% larger than at cut + k."
)
REL_MONTHS_TIMING_NOTE = (
    "timing (D-RS-GRID-43 AN-01): relative months pair China's months at index cut + k with the West's at its own "
    "end-of-quarter index; reading the West one index earlier moves relative months by under 0.01 at q16 and q28."
)
CHINA_GW_NOTE = (
    "The stock includes compute rented abroad (not powered in China): about 22% of it at 2027Q1, 14% at q16 and 10% at q28 "
    "(median), so the baseline and shocked GW overstate power in China by that share; the diff cells are unaffected (the "
    "rented-abroad diff is zero in every draw). The facility W per H100e is one 2025-26 figure held flat to 2035 (D-RS-D1-03), "
    "an upper reading at far horizons; the q28 level cells are provisional for both reasons (D-RS-GRID-43 AN-04)."
)
CHINA_BAND_NOTE = (
    "Level band (D-RS-D1-04; D-RS-GRID-43 AN-06): the model's ratio prior (conv.N_Z0_quarters 5 | 14.2 | 40, quarters of "
    "t=0 output) times an output row, not Q4's stock estimate: at end-2026 about 17% of draws fall inside Q4's p10-p90 and "
    "the band is about 6x as wide (CTS_COMPARISON china|end2026_equivalent). Months are not affected."
)
FU_ALL_NOTE = (
    "The frontier-usable and all-chips starting stocks are drawn apart (FX13): the subset exceeds the whole in about 14% of "
    "draws and the leased-share cap (conv.fu.rent_share_max) binds in 11.4%; headline effect within noise, at most -0.06 months "
    "at q16 and -0.18 at q28 (relative) on coherent draws (D-RS-GRID-43 AN-07)."
)
ALLIES_SHARE_NOTE = (
    "The West's install share is held at 0.847 (us_share + allies_share) while the US share falls (west_core.us_flow_ratio), "
    "so the allies' implied share rises from 0.097 to 0.115 in 2027 and 0.168 from 2028, unsourced: West install flows are "
    "an upper reading by up to 2.1% in 2027 and 8.4% from 2028 if the lost share leaves the West (D-RS-C2-07; "
    "D-RS-GRID-43 AN-09)."
)
WEST_CTS_NOTE = (
    "Near CTS (D-RS-EUNDO-01, Quinn's ruling 0b: the sales rows are CTS Table A38's points again, PX1's revenue-based "
    "level undone): the US and West installed stocks sit about 0.95 of CTS's end-2026 centrals (US 0.947, West 0.954) and "
    "the US end-2027 median is about 0.98 of CTS's, inside its p10-p90 (seeds 1-5 x 2,000 at the undo, "
    "validation/restructure/eundo/EUNDO_EFFECT.csv, against CTS_COMPARISON.csv's references). CTS is a cross-check, not "
    "a gate, so these cells keep their status (D-RS-GRID-43b). The West level's uncertainty sits mostly in two CTS-only "
    "rows: west_core.sales_scale (about 94-97% of the installed p05-p95 band) and west_core.us_share (about 47-49%), as "
    "read on grid-20261207-8904cb49 at PX1's level (GRID_CTS_PROBE.csv; re-read at the next build)."
)
SALES_STEP_NOTE = (
    "Each year's sales are spread on the growth to the next year, which at the central rows (2026 17M, 2027 47M B300e) "
    "puts a +72% quarter-on-quarter step at 2026Q4 -> 2027Q1 (about +29% a quarter inside 2026, +9% inside 2027; 2026's "
    "quarters 0.164 / 0.212 / 0.273 / 0.352 of the year); the model's shape is kept by D-RS-PX1-04's ruling (its +-1.3% "
    "end-2026 effect was measured at PX1's level) (D-RS-GRID-43 AN-14; D-RS-EUNDO-01c)."
)
FADE_HEADLINE = "{FADE_HEADLINE}"  # replaced at assembly from the run's fade_none / fade_discrete twins (D-RS-GRID-43 AN-08)
# D-RS-GRID-43: reason codes from the numbers review
WEAR_REASON = "fleet-wear named slice, not the headline (D-RS-B4W-04, D-RS-B4A-05)"
WEAR_SHARED_REASON = "; known wrong in mechanism (D-RS-B4W-01)"
GW_FAR = ("q28",)  # China gw levels at these horizons are provisional (AN-04): flat watts to 2035, rented-abroad stock included
GW_FAR_REASON = (
    "far-horizon level: one 2025-26 facility W per H100e held flat to 2035 and the stock includes rented-abroad compute (D-RS-D1-03; D-RS-GRID-43 AN-04)"
)
WEST_CTS_REASON = (
    "unused since D-RS-GRID-43b; its PX1 reading (23-29% below CTS) no longer holds after the E undo (D-RS-EUNDO-01c): "
    "the stocks sit about 0.95-0.98 of CTS's centrals (CTS_COMPARISON.csv; D-RS-GRID-43 AN-05)"
)
LFP_STATES = ("rv2_S4_policed", "rv2_S2_policed", "rv2_S2_tolerated", "rv2_neither_")  # D-RS-A2-07's block and the states that copied it
LFP_OPEN = ("TW",)  # D-RS-GRID-30a: economies whose LFP block is still open after D-RS-A2-07c (empty: no LFP code at all)
WEST_POWERED_NOTE = (
    "the West core's compute (D-RS-GRID-17): min(installed, power_capacity) per draw and quarter, the powered H100e; "
    "power binds in most baseline draws, so this, not installed, is the West's compute (tier 1)"
)
WEST_INSTALLED_NOTE = (
    "supply path: chips installed, powered or not (D-RS-GRID-17); 1.5-2x the core's compute where power binds. The CTS "
    "comparison (tier 4) uses this line because CTS counts chips installed from sales, not powered compute"
)
LAPSE_NOTE = (
    "the policy text lapses (sunset true) and its sunset passes to {retal}, so this pair's West run is {retal} WITH a sunset: it "
    "differs from {retal} alone (sunset false) (D-RS-GRID-24)"
)
TAKEOVER4_LABEL = (
    "D-RS-INT-TAKEOVER item 4: variant, default off, results seen; one pseudonymous expert, grade C, internal use; "
    "conditional on a takeover; its probability is not estimated (never 'certain')"
)
CERT_NOTE = (
    "{resp}: {base} under the certification reading {reading} (D-RS-INT-A3-03; D-RS-GRID-20); a reading of {base}, not a "
    "response of its own: keep it out of response tables"
)
USD_REASON = {
    "replacement_cost": "lower bound: market rent / buy price, no shock premium; lost in-use H100e from D1's allocation or the C2 core (D-RS-B2-01)",
    "toolmaker_revenue": "B3 cuts read from the core: service leg an upper reading, no buildable (D-RS-GRID-06; deviations.yaml D-B3-06)",
    "idle_stockpile_cost": "B4 first pass: buying-ahead and idle parts (deviations.yaml D-B4-02; grade D input)",
    "fade_loss": "upper reading: the rest's fade multiplier valued, capped per draw-quarter at the rest's cut loss; AI subfleet not valued (D-RS-GRID-27; the PAIRED_FADE combos carry the paired reading, D-RS-A10PAIR-01)",
    "export_revenue": "B5 first pass, grade D input (deviations.yaml D-RS-B5-01..05)",
    "gross_output": "A2 post-processing; lower bound where C0's antimony line has no industry row (D-RS-A2-05, D-RS-INT-03)",
    "supplier_va": "A2 post-processing; lower bound where C0's antimony line has no industry row (D-RS-A2-05, D-RS-INT-03)",
}


_SPLIT_GRADE: list = []
SPLIT_OK = ("A", "B", "C")


def split_grade() -> str:
    """The starting split's database grade (pipeline.levels.china.split_grade; D-RS-D1E-01), read once per build."""
    if not _SPLIT_GRADE:
        from pipeline.levels.china import split_grade as sg
        from pipeline.levels.china import split_rule_ok as sr

        _SPLIT_GRADE.extend([sg(), sr()])
    return _SPLIT_GRADE[0]


def split_rule_ok() -> bool:
    """The range rule on the starting split's rows (pipeline.levels.china.split_rule_ok; D-RS-D1E-01, -04), read once per build."""
    split_grade()
    return bool(_SPLIT_GRADE[1])


def split_reason() -> str:
    """The by-source provisional code, '' when the split is graded C or better and its rows satisfy the range rule."""
    if split_grade() not in SPLIT_OK:
        return f"by source: drawn starting split graded {split_grade()} (D-RS-D1-05; ok at C or better, D-RS-D1E-01)"
    if not split_rule_ok():
        return "by source: starting split's central moved without the range rule's basis (CONVENTIONS section 2; D-RS-D1E-04)"
    return ""


def reason_code(r, ci, own) -> str:
    """The provisional reason codes of a built cell ('' = none: ok), ' | '-joined (D-RS-GRID-13)."""
    side, axis, line = r["side"], r["axis"], r["line"]
    kind = ci.get("kind")
    rs = []
    china_like = side in ("china", "relative")
    if axis != "usd":
        if GATE0_PENDING and side in ("west", "relative"):
            rs.append(GATE0.split(" (")[0])
        if side in ("west", "relative") and axis in ("h100e", "gw") and not WEST_CORE_DEFAULT[0]:
            rs.append("C2 West core off by default (D-RS-C2-01, D-RS-C2-09/10)")
        if kind == "v2" and side == "west":
            rs.append("lower bound: unmapped inputs (D-RS-B1-08)")
        if kind == "chain":
            rs.append("chain cut: provisional id, C2 core months (D-RS-C2-06 item 6)")
        if side == "china" and axis == "h100e" and line in SRC and split_reason():
            rs.append(split_reason())
        if side == "china" and axis == "gw":
            rs.append("derived: facility watts per H100e (D-RS-D1-03)")
            if r.get("level") in ("baseline", "shocked") and r.get("horizon") in GW_FAR:
                rs.append(GW_FAR_REASON)
        # D-RS-GRID-43b: disagreeing with CTS alone is a diagnostic (WEST_CTS_NOTE, CTS_COMPARISON.csv), not a reason code
    else:
        if line in USD_REASON:
            rs.append(USD_REASON[line])
        if side == "west" and line == "replacement_cost" and kind == "v2":
            rs.append("lower bound: unmapped inputs (D-RS-B1-08)")
        if side == "west" and line == "replacement_cost" and kind == "chain":
            rs.append("chain cut: provisional id, C2 core months (D-RS-C2-06 item 6)")
        combo = r["combo"]
        if line in ("output_va", "gross_output", "supplier_va", "firm_loss") and combo.startswith(LFP_STATES) and LFP_OPEN:
            rs.append(
                f"open finding D-RS-A2-07 ({' / '.join(LFP_OPEN)} block only): its LFP cathode volume still rests on HS 284290 x "
                "grade-D shares (no import record captured); US / JP / KR re-derived from China's CN8 28429040 record "
                "(D-RS-A2-07c, D-RS-GRID-30a)"
            )
        if combo.startswith("rv2_neither_"):
            rs.append("two-state sum (S2 at (s, i) + C0 at ((s mod 5) + 1, i)), no joint cap (D-RS-A2-04)")
        china_like = side == "china" and line in ("realloc_cost", "idle_stockpile_cost", "fade_loss", "replacement_cost")
    if china_like and ci.get("new_policy"):
        rs.append("new policy, first-pass mapping (D-RS-A1-03)")
    if china_like and "takeover_no_unlock" in ci.get("responses", []):
        rs.append("takeover variant: conditional on a takeover, probability not estimated (D-RS-INT-TAKEOVER item 4)")
    wear = [x for x in ci.get("responses", []) if x in WEAR_SLICES]
    if china_like and wear:  # D-RS-GRID-43 AN-02 (D-RS-B4W-04's intent: the named slices are provisional)
        rs.append(WEAR_REASON + (WEAR_SHARED_REASON if "fleet_wear_shared" in wear else ""))
    if china_like and any(x in ci.get("responses", []) for x in FADE_COMBO):
        rs.append("fade slice / no-fade reference, not the headline (D-RS-INT-FADE, D-RS-GRID-11)")
    if not own and r["status"] == "provisional" and not rs:
        rs.append("lane status provisional (grade D input)")
    return " | ".join(dict.fromkeys(rs))


TIER_RULE = {
    1: "headline rows of every combo at q8 / q16 / q28: months delay_installed (China, West, relative); h100e baseline / shocked / "
    "diff of China installed and of the West core's compute (powered; the West installed line is the supply path, tier 5 there); "
    "gw installed_power(_derived) and West binding_power_share. Timing: the level rows (h100e, gw) at q<k> are the END of quarter "
    "cut + k, one quarter later than China's months / compute_pct at q<k> (cut + k): not the same date (D-RS-GRID-36, -43 AN-01)",
    2: "China h100e by source at horizons 2027Q1 and 2027Q4, each the END of that quarter (2027Q1 = end of 2027Q1 = the run's step 1; "
    "2027Q4 = end-2027 = step 4); the end-2026 stock (step 0) is CTS_COMPARISON's china|end2026_equivalent (D-RS-D1T-01, D-RS-GRID-36)",
    3: "usd lines output_va (v2 state x Tc), realloc_cost, fade_loss, export_revenue, replacement_cost",
    4: "the CTS comparison points: h100e installed baseline at 2027Q1 and 2027Q4 (China, West) and grid/CTS_COMPARISON.csv, with its "
    "diagnostic rows china|end2026_total_vs_cts and _vs_ifp (D-RS-GRID-32, -35)",
    5: "everything else",
}


def tiers(df) -> np.ndarray:
    """Each grid row's reading tier: 1 the headline lines at q8 / q16 / q28, 2 China by source, 3 usd lines, 4 the CTS-comparison levels, 5 the rest."""
    hq = df.horizon.isin(["q8", "q16", "q28"])
    t = np.full(len(df), 5)
    t4 = (df.axis == "h100e") & (df.line == "installed") & (df.level == "baseline") & df.horizon.isin(["2027Q1", "2027Q4"]) & df.side.isin(["china", "west"])
    t3 = (df.axis == "usd") & df.line.isin(["output_va", "realloc_cost", "fade_loss", "export_revenue", "replacement_cost"])
    t2 = (df.side == "china") & (df.axis == "h100e") & df.line.isin(SRC) & df.horizon.isin(["2027Q1", "2027Q4"])
    t1 = hq & (
        ((df.axis == "months") & (df.line == "delay_installed"))
        | ((df.axis == "h100e") & (df.side == "china") & (df.line == "installed"))
        | ((df.axis == "h100e") & (df.side == "west") & df.line.isin(["powered", "binding_power_share"]))
        | ((df.axis == "gw") & df.line.isin(["installed_power", "installed_power_derived"]))
    )
    for k, m in ((4, t4), (3, t3), (2, t2), (1, t1)):
        t[m.to_numpy()] = k
    return t


CTS_REF = {  # (low, central, high) and what they are; CTS ranges are 80% (p10-p90), D-RS-C1-01 item 3
    "us|end2026": (
        (27.5, 40.0, 52.5),
        "CTS US installed end-2026, 16M B300e (11-21M) x 2.5 H100e (USC1-CTS-001, -018), p10-p90; "
        "the West core's installed chips (supply path: CTS counts chips installed, not powered compute)",
    ),
    "west|end2026": ((32.5, 45.0, 57.5), "CTS US + allies end-2026, 18M B300e (13-23M) x 2.5 (USC1-CTS-004), p10-p90"),
    "us|end2027": (
        (87.5, 105.0, 125.0),
        "CTS US installed end-2027, 42M B300e (35-50M) x 2.5 (USC1-CTS-010), p10-p90; the West "
        "core's installed chips (supply path, powered or not: CTS counts chips installed) at the end of 2027Q4",
    ),
    "us|growth_2027": ((None, 105.0 / 40.0 - 1, None), "CTS central end-2027 / end-2026 - 1 (no stated range)"),
    "china|end2026_equivalent": (
        (3.73, 4.14, 4.59),
        "Q4-D-001-c1 China stock end-2026, in China, every chip (CTS states no China stock "
        "on this tree's evidence); the run's t=0 level (step 0, the start of 2027Q1; D-RS-D1T-01, D-RS-GRID-36); "
        "p10-p90",
    ),
    "china|t0_2027Q1": (
        (4.23, 4.65, 5.12),
        "Q4-D-001-c1 China stock at the END of 2027Q1 (2027-03-31: end-2026 + 2027Q1 additions); the run's step-1 level (D-RS-GRID-36); p10-p90",
    ),
    "china|end2027": (
        (None, None, None),
        "no reference; the END of 2027Q4, the run's step-4 level (China's levels are start-of-quarter, "
        "D-RS-D1T-01; the cell reads step j + 1 for label j, D-RS-GRID-36): four quarters after end-2026",
    ),
    "china|added_2027": ((None, None, None), "no reference; gross 2027 additions = the flows of steps 0-3 (2027Q1-2027Q4; D-RS-GRID-36)"),
    "china|growth_2027": ((None, None, None), "no reference; end-2027 (step 4) / end-2026 (step 0) - 1: four quarters (D-RS-GRID-36)"),
    "west|end2027": ((None, None, None), "no CTS figure for US + allies at end-2027; the core's installed chips at the end of 2027Q4"),
    "west|growth_2027": ((None, None, None), "no reference; end-2027 / end-2026 - 1 (installed chips)"),
}


D1E_GAP = ROOT / "research" / "D1E" / "total_gap.csv"  # D1e's per-flow decomposition of the end-2026 total
GAP_REFS = {"CTS": 3.5, "IFP": 3.2}  # fallback totals (M H100e, in China, end-2026) while D1e's file is absent (D-RS-GRID-32)
GAP_BASIS = (
    "shipped (not installed), in China, ex-RTX-class / compliant cards, ex-rented-abroad, end-2026 (the run's t=0 level, step 0; "
    "D-RS-D1T-01, D-RS-GRID-36); ours = the run's draws on this basis"
)


def d1e_gap(source: str, path=None) -> dict:
    """Lane D1e's decomposition against one comparator (CTS | IFP; the file's `source` column): the reason text naming the flows that
    put us above (positive gap, largest first), its reconciling total row (ours, theirs, gap) and the file's sha256. Without the file:
    reason 'decomposition pending (D1e)' and the fallback total for theirs (D-RS-GRID-32, -35)."""
    path = D1E_GAP if path is None else path
    if not Path(path).exists():
        return {"reason": "decomposition pending (D1e)", "theirs": GAP_REFS[source], "ours_d1e": None, "gap_d1e": None, "sha": None}
    raw = Path(path).read_bytes()
    g = pd.read_csv(path)
    g = g[g["source"].astype(str).str.upper() == source]
    tot = g[g["flow"].astype(str).str.lower().str.startswith("total")]
    if len(tot) != 1:
        raise ValueError(f"{path}: expected one total row for source {source}, found {len(tot)}")
    flows = g.drop(tot.index)
    if abs(flows["gap_m_h100e"].sum() - float(tot["gap_m_h100e"].iloc[0])) > 1e-3:
        raise ValueError(f"{path}: the {source} flows' gaps do not sum to the total row's gap")
    up = flows[flows["gap_m_h100e"] > 0].sort_values("gap_m_h100e", ascending=False)
    tag = f" (vs {source})"
    parts = [
        f"{str(r['flow']).replace(tag, '')} +{r['gap_m_h100e']:.3g}" + (f" [grade {r['driver_grade']}]" if isinstance(r.get("driver_grade"), str) else "")
        for _, r in up.iterrows()
    ]
    t = tot.iloc[0]
    reason = (
        f"D1e total_gap.csv vs {source}: ours {t['ours_m_h100e']:.4g} - theirs {t['theirs_m_h100e']:.4g} = {t['gap_m_h100e']:+.3g}; "
        f"flows that put us above: " + ("; ".join(parts) if parts else "none")
    )
    return {
        "reason": reason,
        "theirs": float(t["theirs_m_h100e"]),
        "ours_d1e": float(t["ours_m_h100e"]),
        "gap_d1e": float(t["gap_m_h100e"]),
        "sha": hashlib.sha256(raw).hexdigest(),
    }


CTS_B300E_KEYS = ("us|end2026", "west|end2026", "us|end2027")  # CTS_REF rows stated in B300e (converted at the model's row)


def h100e_per_b300e() -> float:
    """The model's central H100e per B300e conversion (params/west_core)."""
    from model import core

    return float(core.load_params(ROOT / "params").value_central["west_core.h100e_per_b300e"])


def cts_table(seeds, scratch, out) -> list[dict]:
    """Tier 4: the CTS comparison points, per-draw on the grid's draws (M H100e; growth as a share)."""
    Ws = [np.load(Path(scratch) / f"west_s{s}.npz") for s in seeds]
    import yaml

    grid = quarterly_grid(yaml.safe_load((ROOT / "configs" / "toy.yaml").read_text())["horizon"])
    labels = [grid.labels[s] for s in grid.quarter_steps]
    j27 = labels.index("2027Q4")
    x = {}
    for r_ in ("us", "west"):
        e26 = np.concatenate([W[f"cts|{r_}|installed_end2026"] for W in Ws]) / 1e6
        e27 = np.concatenate([W[f"cts|{r_}|installed"][:, j27] for W in Ws]) / 1e6  # the core's stock at the end of 2027Q4 (C2's gate)
        x[f"{r_}|end2026"], x[f"{r_}|end2027"], x[f"{r_}|growth_2027"] = e26, e27, e27 / e26 - 1
    cf = Path(scratch) / "cts_china.npz"
    if cf.exists():
        C = np.load(cf)
        for k in C.files:
            x[k] = C[k]
        x["china|growth_2027"] = C["china|end2027"] / C["china|end2026_equivalent"] - 1
    rows = []
    hb = h100e_per_b300e()
    for k, v in x.items():
        ref, what = CTS_REF.get(k, ((None, None, None), ""))
        if k in CTS_B300E_KEYS:  # D-RS-GRID-43 AN-13: CTS's B300e at the model's own conversion, not CTS's rounding 2.5
            ref = tuple(None if r_ is None else r_ * hb / 2.5 for r_ in ref)
            what = what.replace("x 2.5 H100e", "x 2.5").replace(
                "x 2.5",
                f"x {hb:.6g} H100e per B300e (west_core.h100e_per_b300e, the model's conversion; CTS's own rounding 2.5 gives 1% lower, D-RS-GRID-43 AN-13)",
            )
        q = np.percentile(v, [5, 10, 50, 90, 95])
        row = {
            "point": k,
            "unit": "share" if "growth" in k else "M H100e",
            "n": len(v),
            "p05": q[0],
            "p10": q[1],
            "p50": q[2],
            "p90": q[3],
            "p95": q[4],
            "mean": float(v.mean()),
            "ref_low": ref[0],
            "ref_central": ref[1],
            "ref_high": ref[2],
            "ref": what,
            "status": "provisional",
            "tier": 4,
        }
        if ref[0] is not None:
            row["median_in_ref"] = bool(ref[0] <= q[2] <= ref[2])
            row["share_draws_in_ref"] = float(((v >= ref[0]) & (v <= ref[2])).mean())
        rows.append(row)
    if "china|end2026_equivalent" in x:  # tier-4 diagnostics (D-RS-GRID-32, -35): our in-China end-2026 total against each comparator
        v = x["china|end2026_equivalent"]
        q = np.percentile(v, [5, 10, 50, 90, 95])
        for src in ("CTS", "IFP"):
            d = d1e_gap(src)
            if d["ours_d1e"] is not None and abs(q[2] - d["ours_d1e"]) > 0.01:  # D-RS-GRID-43 AN-10
                d["reason"] += (
                    f". NOTE: D1e's reconciliation (ours {d['ours_d1e']:.4g}, gap {d['gap_d1e']:+.2f}) predates D1t's re-dating of "
                    f"t=0 (D-RS-D1T-01); this row is at the re-dated level, p50 {q[2]:.4g} (gap {q[2] - d['theirs']:+.2f}), so "
                    f"{q[2] - d['ours_d1e']:+.2f}M of its gap is not in the flows listed; re-run pending (D-RS-GRID-36)"
                )
            rows.append(
                {
                    "point": f"china|end2026_total_vs_{src.lower()}",
                    "unit": "M H100e",
                    "n": len(v),
                    "p05": q[0],
                    "p10": q[1],
                    "p50": q[2],
                    "p90": q[3],
                    "p95": q[4],
                    "mean": float(v.mean()),
                    "ref_low": None,
                    "ref_central": d["theirs"],
                    "ref_high": None,
                    "ref": f"{src} total on the same basis (D1e's reconciling total row)",
                    "status": "provisional",
                    "tier": 4,
                    "basis": GAP_BASIS,
                    "gap_p50": q[2] - d["theirs"],
                    "ours_d1e": d["ours_d1e"],
                    "gap_d1e": d["gap_d1e"],
                    "reason": d["reason"],
                    "d1e_sha256": d["sha"],
                }
            )
    pd.DataFrame(rows).to_csv(out, index=False, float_format="%.6g")
    return rows


def run(a) -> int:
    """Build the whole grid for one run id: plan, phases 1-3, notes, validation, GRID.csv and the manifest."""
    t0 = time.time()
    sets = getattr(a, "set_model", None) or []
    if sets:  # D-RS-QX-01: a named-state export run (non-canonical); its GRID.csv is not a release grid
        if not getattr(a, "export_series", None):
            raise SystemExit("--set-model is for export runs only: give --export-series DIR")
        import yaml

        kv = {}
        for x in sets:
            k_, sep, v_ = x.partition("=")
            if not sep or not k_:
                raise SystemExit(f"--set-model wants KEY=VALUE, got {x!r}")
            kv[k_] = yaml.safe_load(v_)
        os.environ[MODEL_SET_ENV] = json.dumps(kv)
        print(f"model overrides (non-canonical export run): {kv}", flush=True)
    # F0 (D-RS-PF206-01 / -02): the tree's state before anything else (git_head, the whole status with untracked files, params_hash),
    # recorded in the manifest; register-canonical requires git_head = the sha and an empty status
    a.tree = tree_state()
    # tracked inputs at the commit? (taken before the run writes its own tracked outputs)
    a.dirty = bool(
        sh(
            "git",
            "status",
            "--porcelain",
            "--untracked-files=no",
            "--",
            "model",
            "params",
            "configs",
            "grid",
            "pipeline",
            "econ",
            "library",
            "draws",
            ":(exclude)grid/GRID*.csv",
            ":(exclude)grid/GRID_MANIFEST.json",
            ":(exclude)grid/CTS_COMPARISON.csv",
        )
    )
    from grid import GridWriter, read_grid, validate_grid

    seeds, n = tuple(a.seeds), a.n
    cfg, _table, _grid, lib = setup()
    WEST_CORE_DEFAULT[0] = cfg["model"].get("west_core", "buildout") == "stockflow"
    a.export_realloc = export_realloc_pairs(getattr(a, "export_realloc", None), lib)  # D-RS-QX-01d
    if a.export_realloc and not getattr(a, "export_series", None):
        raise SystemExit("--export-realloc is for export runs only: give --export-series DIR")
    P = plan(lib, cfg, a.export_realloc)
    a.plan = P  # D-RS-AL-01: each combo's west_core_power for the dependency lists (power_modes)
    texts = west_texts(lib, cfg, P)
    G = groups(P)
    v2_items = []
    for it in P["v2"]:
        b1 = v2_b1_state(it["state"], it["entry"])
        v2_items.append(dict(it, kind="v2", b1=b1))
    states = sorted({x["b1"] for x in v2_items if x["b1"]})
    print(
        f"plan: {len(P['core'])} core combos in {len(G)} groups; {len(P['retal'])} retaliations alone; {len(v2_items)} v2 entries "
        f"({len(states)} B1 states); {len(P['chain'])} chain cuts; {len(P['stub'])} stub combos; {len(texts)} West texts",
        flush=True,
    )
    if a.plan_only:
        for c in P["core"]:
            print("core", c["combo"], c["cfg_model"])
        for k in ("retal", "v2", "chain", "stub"):
            for c in P[k]:
                print(k, c["combo"], c.get("reason", ""))
        return 0
    bad = preflight(a, v2_items, states, seeds, n)  # D-RS-RELCLEAN-02: every external input, before phase 1
    if bad:
        print("preflight: FAILED\n" + "\n".join(bad), file=sys.stderr, flush=True)
        raise SystemExit(2)
    print(f"preflight: every external input present (data root {V2_RUNS.parent.parent})", flush=True)
    if getattr(a, "preflight", False):
        return 0
    free = shutil.disk_usage(Path.home()).free / 2**30
    print(f"disk free {free:.1f} GiB", flush=True)
    if free < 3:
        raise SystemExit("less than 3 GiB free: stop (disk discipline)")
    from grid import cts_dep

    a.cts_status, a.cts_src = cts_dep.load_status(ROOT)  # D-RS-GRID-38, -39: read once, at build time
    a.cts_paths = cts_dep.read_paths(sorted(a.cts_src["tagged"]), draw_names(cfg), ROOT)  # D-RS-GRID-42: cts_only and cts_sets_*
    a.probe_params = sorted(p_ for p_, (path, _) in a.cts_paths.items() if path in ("china", "west"))
    a.probe_info = {p_: (a.cts_src["tagged"][p_], a.cts_src["own_central"].get(p_), a.cts_src["interpretation"].get(p_)) for p_ in a.probe_params}
    print(
        f"tagged params: {len(a.cts_src['tagged'])} ({len(a.cts_src['cts_only'])} cts-only; {a.cts_src['source']}); on a probed path: "
        f"{len(a.probe_params)}, {sum(v[1] is not None for v in a.probe_info.values())} with an own-central pin",
        flush=True,
    )
    a.export_series = getattr(a, "export_series", None)
    if getattr(a, "export_combos", None) and not a.export_series:
        raise SystemExit("--export-combos is for export runs only: give --export-series DIR")
    if a.export_series:  # D-RS-QX-01
        a.export_combos = export_combo_list(getattr(a, "export_combos", None))
        missing = [k for k in a.export_combos if k not in {c["combo"] for c in P["core"]}]
        if missing:
            raise SystemExit(f"--export-series: combos not in the plan: {missing}")
        a.export_series = str(Path(a.export_series).expanduser().resolve())
        Path(a.export_series).mkdir(parents=True, exist_ok=True)
    scratch = Path(a.scratch or (data_dir() / f"grid_scratch_{a.run_id}"))
    scratch.mkdir(parents=True, exist_ok=True)
    a.scratch_dir = str(scratch)
    # D-RS-GRIDMEM-01: the plan stamp (a reused scratch must be this build's), the workers and the memory budget
    print(f"scratch {scratch}: {check_stamp(scratch, plan_stamp(a, G, seeds, n), bool(getattr(a, 'resume', False)))}", flush=True)
    for f_ in scratch.glob(".tmp*"):  # a killed job's unfinished temp files
        f_.unlink(missing_ok=True)
    mem = {gi: core_mem_gb(g, seeds, n) for gi, g in enumerate(G)}
    avail = available_gb()
    budget = None if getattr(a, "mem_budget", None) == 0 else (getattr(a, "mem_budget", None) or max(avail - HEADROOM_GB, MEM_OTHER_GB))
    jobs = a.jobs
    if str(jobs) == "auto":
        jobs = auto_jobs(float(np.median(list(mem.values()))) if mem else MEM_OTHER_GB, avail)
    jobs = int(jobs)
    print(
        f"workers {jobs} (--jobs {a.jobs}); RAM available {avail:.1f} GB; memory budget {budget if budget is None else round(budget, 1)} GB; "
        f"core job estimates {min(mem.values(), default=0):.2f}-{max(mem.values(), default=0):.2f} GB",
        flush=True,
    )
    timing = {}
    wtasks = [(s, west_job, (s, n, texts, states, str(scratch), bool(a.export_series)), scratch / f"west_s{s}.npz", MEM_OTHER_GB) for s in seeds]
    run_pool(wtasks, min(jobs, len(seeds)), "west job", budget)
    timing["phase1_west_s"] = round(time.time() - t0, 1)
    t1 = time.time()
    parts = []
    pchunks = [a.probe_params[i : i + PROBE_CHUNK] for i in range(0, len(a.probe_params), PROBE_CHUNK)]
    ctasks = [
        (-1 - pi, probe_job, (pi, ch, n, str(scratch), {p_: a.probe_info[p_] for p_ in ch}), scratch / f"probe_{pi}.csv", MEM_OTHER_GB)
        for pi, ch in enumerate(pchunks)
    ]  # first in the queue: the probe (D-RS-GRID-39)
    core_tasks = [
        (
            gi,
            core_job,
            (gi, g, seeds, n, str(scratch), a.run_id, *([a.export_series, a.export_combos] if a.export_series else [])),
            scratch / f"core_{gi}.csv",
            mem[gi],
        )
        for gi, g in enumerate(G)
    ]
    ctasks += sorted(core_tasks, key=lambda t: -t[4])  # the heaviest first (packing only: every job writes its own files)
    run_pool(ctasks, jobs, "core job", budget)
    timing["phase2_core_s"] = round(time.time() - t1, 1)
    if a.export_series:
        export_manifest(a.export_series, a.run_id, seeds, n, a.tree, combos=a.export_combos)
    probe_parts = [scratch / f"probe_{i}.csv" for i in range(len(pchunks))]
    a.probe = pd.concat([pd.read_csv(f_) for f_ in probe_parts], ignore_index=True) if probe_parts else pd.DataFrame()
    a.probe_twins = {}
    for i in range(len(pchunks)):  # D-RS-GRID-42: the twins' check, the same in every job (the same unpinned draws)
        f_ = scratch / f"probe_{i}_twins.json"
        if f_.exists():
            a.probe_twins.update(json.loads(f_.read_text()))
    a.probe.to_csv(Path(a.out).parent / PROBE_TABLE.name, index=False, float_format="%.10g")
    t2 = time.time()
    from grid.writer import read_grid as rg

    for gi in range(len(G)):
        parts.append(rg(scratch / f"core_{gi}.csv"))
    notes = [pd.read_csv(scratch / f"core_{gi}_notes.csv", keep_default_na=False) for gi in range(len(G))]
    notes = pd.concat(notes, ignore_index=True).to_dict("records")
    w = GridWriter(a.run_id, module_sha("west_core"), n_draws=n * len(seeds))
    items = [dict(it, kind="retal") for it in P["retal"]] + [dict(it, kind="chain") for it in P["chain"]]
    for it in v2_items:
        if it["b1"]:
            from pipeline.restructure.b1_run import unmapped_note

            it["unmapped"] = unmapped_note(it["b1"])
    notes += west_side_rows(w, items + v2_items, seeds, scratch, a.run_id)
    parts.append(w.frame())
    w5 = GridWriter(a.run_id, module_sha("b5"), n_draws=n * len(seeds))
    notes += b5_rows(w5, v2_items, seeds, bool(getattr(a, "allow_missing_v2", False)))
    parts.append(w5.frame())
    a2 = read_grid(A2_PART)
    parts.append(a2)
    for r in pd.read_csv(A2_NOTES, keep_default_na=False).to_dict("records"):
        notes.append({"entry": r["entry"], "combo": r["entry"], "side": "west", "axis": "usd", "line": r["line"], "note": r["note"]})
    f1, f1_how = f1_part(a.run_id, seeds, n)  # F1's firm_loss (D-RS-F1-05), through the grid's hook (D-RS-GRID-12)
    if f1 is not None:
        parts.append(f1)
        print(f"firm_loss: {len(f1)} rows from lane F1 ({f1_how})", flush=True)
        if F1_NOTES.exists():
            for r in pd.read_csv(F1_NOTES, keep_default_na=False).to_dict("records"):
                who = " ".join(x for x in (r["firm"], r["country"]) if x)
                notes.append(
                    {
                        "entry": r["entry"],
                        "combo": r["entry"],
                        "side": "west",
                        "axis": "usd",
                        "line": r["line"],
                        "note": (f"{who}: " if who else "") + r["note"],
                    }
                )
    a.f1_how = f1_how
    df = pd.concat(parts, ignore_index=True)
    # fill_not_built for every combo of the plan (D-RS-GRID-02): the side an entry does not shock, every line no module builds
    wn = GridWriter(a.run_id, module_sha("grid"))
    wn.rows = df.to_dict("records")
    n_before = len(wn.rows)
    combos = (
        [(c["entry"], c["combo"]) for c in P["core"]]
        + [(c["entry"], c["combo"]) for c in items]
        + [(c["entry"], c["combo"]) for c in v2_items]
        + [(c["entry"], c["combo"]) for c in P["stub"]]
    )
    for e, k in combos:
        wn.fill_not_built(e, k, horizons=QH, years=YEARS)
        for h in CAL:  # calendar horizons on the level axes
            wn.fill_not_built(e, k, horizons=(h,), years=(), axes=("h100e", "gw"))
    nb = pd.DataFrame(wn.rows[n_before:])
    stub_reason = {c["combo"]: c["reason"] for c in P["stub"]}
    kind_of = {c["combo"]: "policy_alone" if c["retal"] == "R0" else "pair" for c in P["core"]}
    kind_of.update({c["combo"]: c["kind"] for c in items + v2_items})
    for (e, k, side, axis, line), g_ in nb.groupby(["entry", "combo", "side", "axis", "line"]):
        hs = sorted(set(g_.horizon))
        if kind_of.get(k) == "v2" and axis == "usd" and {"2029", "2030"} & set(hs) and not set(hs) <= {"2029", "2030"}:
            for part in ([h for h in hs if h in ("2029", "2030")], [h for h in hs if h not in ("2029", "2030")]):
                notes.append(
                    {
                        "entry": e,
                        "combo": k,
                        "side": side,
                        "axis": axis,
                        "line": line,
                        "note": f"not_built ({', '.join(part)}): " + nb_reason(k, side, axis, line, kind_of.get(k), stub_reason, f1_how, part),
                    }
                )
            continue
        notes.append(
            {
                "entry": e,
                "combo": k,
                "side": side,
                "axis": axis,
                "line": line,
                "note": "not_built: " + nb_reason(k, side, axis, line, kind_of.get(k), stub_reason, f1_how, hs),
            }
        )
    df = pd.concat([df, nb], ignore_index=True)[list(a2.columns)]
    # status from the cell's reasons (D-RS-GRID-13): a built cell this build makes is provisional iff it has a reason code; a carried-in
    # part (A2, F1) keeps its own status and gets the reason codes too
    info = {c["combo"]: {"kind": kind_of.get(c["combo"]), "new_policy": c["new_policy"], "responses": c["responses"]} for c in P["core"]}
    info.update({c["combo"]: {"kind": c["kind"], "new_policy": False, "responses": []} for c in items + v2_items})
    reasons = [
        reason_code(r, info.get(r["combo"], {}), r["run_id"] == a.run_id) if r["status"] != "not_built" else ""
        for r in df[["combo", "side", "axis", "line", "level", "horizon", "sector", "status", "run_id"]].to_dict("records")
    ]
    df["_reason"] = reasons
    own = (df.status != "not_built") & (df.run_id == a.run_id)
    df.loc[own, "status"] = np.where(df.loc[own, "_reason"] != "", "provisional", "ok")
    carried = (df.status == "ok") & (df.run_id != a.run_id) & (df._reason != "")  # a carried-in ok cell with an open reason (D-RS-GRID-30)
    df.loc[carried, "status"] = "provisional"
    df["_tier"] = tiers(df)
    df = df.sort_values(["entry", "combo", "side", "axis", "line", "level", "country", "sector", "firm", "horizon"], kind="stable").reset_index(drop=True)
    errs = validate_grid(df[list(a2.columns)], library_ids=lib.ids())
    if errs:
        print("\n".join(errs[:40]))
        raise SystemExit(f"validate_grid: {len(errs)} errors")
    from grid.writer import write_grid

    months_check(df)
    keycols = ["entry", "combo", "side", "axis", "level", "line", "country", "sector", "firm", "horizon"]
    df[keycols + ["_tier", "status", "_reason"]].rename(columns={"_tier": "tier", "_reason": "reason"}).to_csv(Path(a.out).parent / TIERS.name, index=False)
    tier_tab = df.groupby(["_tier", "status"]).size().unstack(fill_value=0)
    prov = df[(df.status == "provisional") & (df._tier <= 4)]
    rc_counts: dict = defaultdict(int)
    for t_, rs in zip(prov._tier, prov._reason):
        for code in rs.split(" | ") if rs else ["lane status provisional"]:
            rc_counts[(int(t_), code)] += 1
    a.tiers = {
        "rule": TIER_RULE,
        "by_tier_status": {f"tier {int(t_)}": {k_: int(v) for k_, v in row.items()} for t_, row in tier_tab.iterrows()},
        "provisional_reasons_tiers_1_4": [{"tier": t_, "reason": c_, "cells": v} for (t_, c_), v in sorted(rc_counts.items())],
    }
    a.cts = cts_table(seeds, scratch, Path(a.out).parent / CTS_TABLE.name)
    diag = [r for r in a.cts if r["point"].startswith("china|end2026_total_vs_")]
    if diag:  # the diagnostics are not grid cells; GRID_TIERS lists them as tier 4 under the CTS table's name (D-RS-GRID-32, -35)
        pd.DataFrame(
            [
                {
                    "entry": "CTS_COMPARISON",
                    "combo": "",
                    "side": "china",
                    "axis": "h100e",
                    "level": "baseline",
                    "line": r["point"].split("|")[1],
                    "country": "",
                    "sector": "",
                    "firm": "",
                    "horizon": "2026Q4",
                    "tier": 4,
                    "status": "provisional",
                    "reason": r["reason"],
                }
                for r in diag
            ]
        ).to_csv(Path(a.out).parent / TIERS.name, mode="a", header=False, index=False)
    df = cts_columns(df, cfg, a)  # D-RS-GRID-38: the cts_dependent columns
    df = df.drop(columns=["_reason", "_tier"])
    write_grid(df, a.out)
    gaps = fade_gaps(scratch)
    for nt in notes:
        if FADE_GAP in nt["note"]:
            nt["note"] = nt["note"].replace(FADE_GAP, fade_gap_text(nt["combo"], gaps))
        if FADE_HEADLINE in nt["note"]:
            nt["note"] = nt["note"].replace(FADE_HEADLINE, fade_headline_text(df, nt["combo"], nt["side"], cfg["model"].get("fade_form", "continuous")))
    a.fade_gaps = {k_: v for k_, v in gaps.items()}
    nd = pd.DataFrame(notes).drop_duplicates()
    nd.to_csv(a.notes, index=False)
    timing["phase3_assemble_s"] = round(time.time() - t2, 1)
    timing["total_s"] = round(time.time() - t0, 1)
    manifest(a, df, P, G, timing, lib)
    if not a.keep_scratch:
        shutil.rmtree(scratch, ignore_errors=True)
    print(f"GRID.csv {len(df)} rows; {timing}", flush=True)
    return 0


def nb_reason(k, side, axis, line, kind, stub_reason, f1_how=None, horizons=()) -> str:
    """The reason a not_built cell is not built."""
    if k in stub_reason:
        return stub_reason[k]
    if line == "firm_loss" and side == "west":
        return (
            "lane F1's firm_loss does not cover this combo"
            if f1_how
            else "lane F1 (restructure/int-f1) builds firm_loss; not on this tree yet (dollar.py's firm lines are not in econ/west_econ)"
        )
    r = NOT_BUILT_REASON.get((side, axis, line))
    if side in ("china", "relative") and axis in ("h100e", "gw") and horizons and set(horizons) <= {LAST_LABEL}:
        return (
            "China's levels are start-of-quarter (D-RS-D1T-01): the end of the run's final quarter is past its last step, so the "
            "cell is not extrapolated (D-RS-GRID-36)"
        )
    if (
        kind == "v2"
        and axis == "usd"
        and line in ("output_va", "gross_output", "supplier_va", "export_revenue", "firm_loss")
        and horizons
        and set(horizons) <= {"2029", "2030"}
    ):
        return "the v2 engines write year 1 (2027) and year 2 (2028) of each state only; later years are not built (D-RS-GRID-29)"
    if kind == "policy_alone" and side in ("west", "relative") and axis != "usd":
        return "a policy alone (R0) shocks no West input: West and relative compute cells are not written (D-RS-GRID-02); see its pairing"
    if kind in ("retal", "v2", "chain") and side in ("china", "relative") and not (side == "china" and axis == "usd" and line == "export_revenue"):
        if side == "china" and axis == "usd" and line == "downstream_va" and r:
            return r
        return "a retaliation alone shocks no China lever: China and relative cells are not written (D-RS-GRID-02); see the policy pairings"
    if kind == "v2" and side == "west" and line == "firm_loss":
        return (
            "the firm engine (waterfall_firms) writes year 1 (2027) and year 2 (2028) only; later years are not built "
            "(D-RS-F1-04; built years and firms: grid/parts/f1_firm_loss.csv)"
        )
    if kind in ("retal", "chain") and axis == "usd" and side == "west" and line == "toolmaker_revenue":
        return "toolmaker_revenue is a policy's cut of tool sales to China (lane B3); a retaliation alone has none"
    if line == "binding_power_share" and side == "west" and kind == "policy_alone":
        return "a policy alone: no West run"
    if r:
        return r
    if kind == "policy_alone" and side == "west" and line == "replacement_cost":
        return "a policy alone (R0) removes no West compute: no West replacement_cost (D-RS-GRID-02)"
    if kind == "v2" and side == "west" and line == "replacement_cost":
        return "no West run for this v2 entry (lane B1 has no neither strict / leaky_origin state), so no lost H100e to price"
    if kind == "v2" and line == "toolmaker_revenue":
        return "toolmaker_revenue is a policy's cut of tool sales to China (lane B3); a v2 retaliation state has none"
    if line == "idle_stockpile_cost" and "+idle_tools" in k:
        return "total not built under idle_tools: the core does not report how much of the idle pool it puts to work (D-B4-02); parts in sector"
    if side == "west" and axis == "compute_pct":
        return (
            "West installed_pct is taken from model.bseries.series' d_west, which runs in pairs: read the policy pairing with this "
            "retaliation (the same West run); the B1 / C2 West runners do not return it"
        )
    if kind == "v2" and side == "west" and axis != "usd":
        return "lane B1 has no West run for this v2 entry"
    if axis == "usd" and line in ("replacement_cost", "realloc_cost", "idle_stockpile_cost", "toolmaker_revenue"):
        return "year not covered by every draw's slice, or the module does not run on this combo"
    if axis == "h100e" and side == "west" and line in ("power_capacity", "supply_capacity", "binding_power_share"):
        return "C2 core paths not run for this combo"
    return "no module builds this cell for this combo"


def canon_headline(run_id) -> dict:
    """{side: p05 / p25 / p50 / p75 / p95 / share_over_1m} of M x TC q16 in a canonical run's headline_table5.csv (the run folder, or the
    file at git HEAD when the sparse tree leaves the folder out)."""
    import io

    rel = CANON_FILE.format(run=run_id)
    f = ROOT / rel
    text = f.read_text() if f.exists() else sh("git", "show", f"HEAD:{rel}")
    if not text:
        return {}
    h = pd.read_csv(io.StringIO(text))
    h = h[(h.allied == "M") & (h.retaliation == "TC") & (h.q_since_cut == 16) & (h.regime == "hold")]
    out = {}
    for side, ser in SIDE_SERIES.items():
        r = h[h.series == ser]
        if len(r):
            r = r.iloc[0]
            out[side] = {k: float(r[k]) for k in ("p05", "p25", "p50", "p75", "p95")} | {"share_over_1m": float(r.share_over_1)}
    return out


def manifest(a, df, P, G, timing, lib):
    """The GRID_MANIFEST.json content: the run, the tree, module shas, the headline beside the canonical runs, timing."""
    import platform

    head = df[(df.combo == "match_s4281+retal_tc") & (df.axis == "months") & (df.horizon == "q16") & (df.line == "delay_installed")]
    new = {r.side: {"p05": r.p05, "p50": r.p50, "p95": r.p95, "mean": r.mean, "share_over_1m": r.share_over_1m, "status": r.status} for r in head.itertuples()}
    lf = Path(a.scratch_dir) / "headline_lead.json"
    lead = json.loads(lf.read_text()) if lf.exists() else None
    table = []  # one row per (run, side): the SIDE of every number is explicit
    for c in CANON_RUNS:
        cells = canon_headline(c["run_id"])
        for side in ("china", "relative", "west"):
            if side in cells:
                table.append(
                    {
                        "run": c["run_id"],
                        "role": c["role"],
                        "date": c["date"],
                        "draws": "seed 1, i < 1,000",
                        "side": side,
                        "series": SIDE_SERIES[side],
                        **cells[side],
                    }
                )
    if lead:
        for side in ("china", "relative", "west"):
            table.append(
                {
                    "run": a.run_id,
                    "role": "this build (restructure integration)",
                    "date": dt.date.today().isoformat(),
                    "draws": "seed 1, i < 1,000 (matched to the canonical runs)",
                    "side": side,
                    "series": SIDE_SERIES[side],
                    **lead[side],
                }
            )
    for side in ("china", "relative", "west"):
        if side in new:
            table.append(
                {
                    "run": a.run_id,
                    "role": "this build (restructure integration)",
                    "date": dt.date.today().isoformat(),
                    "draws": f"seeds {list(a.seeds)} x {a.n}",
                    "side": side,
                    "series": SIDE_SERIES[side],
                    **{k: new[side][k] for k in ("p05", "p50", "p95", "mean", "share_over_1m")},
                }
            )
    m = {
        "run_id": a.run_id,
        "built": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),  # UTC, with its offset (RCB-12, D-RS-RELCLEAN-02e)
        "branch": sh("git", "rev-parse", "--abbrev-ref", "HEAD"),
        "commit": sh("git", "rev-parse", "HEAD"),
        "dirty": a.dirty,
        "param_table_version": param_table_version(),
        **a.tree,
        "params_hash_rule": PARAMS_HASH_RULE,
        "external_inputs": external_inputs(),
        "command": " ".join(sys.argv),
        "draws": {"seeds": list(a.seeds), "n_per_seed": a.n, "total": a.n * len(a.seeds)},
        "slice": "phase-6 lead: setup_p central, smic_op defect",
        "python": platform.python_version(),
        "canonical_role": "none yet: Sunday's full rebuild registers the new canonical run (python -m grid.build register-canonical); "
        "until then this run id is a build label, not a canonical run",
        "units": {
            "months": "months",
            "compute_pct": "percent of installed compute lost (relative: REL_COMPUTE)",
            "h100e": "million H100e",
            "gw": "GW",
            "usd": "USD million (2025 prices where the module states it; never summed across lines)",
        },
        "module_sha": {k: module_sha(k) for k in MODULES},
        "module_files": {k: {p: blob(p) for p in v} for k, v in MODULES.items()},
        "inputs": {
            "a2_part": {
                "path": str(A2_PART.relative_to(ROOT)),
                "sha256": hashlib.sha256(A2_PART.read_bytes()).hexdigest(),
                "run_ids": sorted(pd.read_csv(A2_PART).run_id.unique().tolist()),
                "note": "carried in: the pinned v2 engine (38d1447b, floor 0.02) is independent of the model code; "
                "re-made by econ/tests/check_a2_v2_repro.py --draws-out + econ.west_econ.grid_part",
            },
            "f1_part": {
                "path": str(F1_PART.relative_to(ROOT)),
                "sha256": hashlib.sha256(F1_PART.read_bytes()).hexdigest(),
                "run_ids": sorted(pd.read_csv(F1_PART).run_id.dropna().unique().tolist()),
                "note": "carried in: firm_loss from the firm runs (waterfall_firms ac809522 on 38d1447b, floor 0.02); "
                "re-made by econ.west_econ.firms_run + pool_firms + econ.west_econ.firms_grid (D-RS-F1-03 / -04)",
            },
            "b1_cuts": {"path": str(B1_CUTS), "sha256": hashlib.sha256(B1_CUTS.read_bytes()).hexdigest()},
            "b5_runs": str(V2_RUNS),
        },
        "rows": {
            "total": len(df),
            "by_status": df.status.value_counts().to_dict(),
            "by_axis_status": {f"{a_}|{s}": int(v) for (a_, s), v in df.groupby(["axis", "status"]).size().items()},
            "by_side_axis": {f"{a_}|{s}": int(v) for (a_, s), v in df.groupby(["side", "axis"]).size().items()},
            "combos": int(df.combo.nunique()),
            "entries": int(df.entry.nunique()),
        },
        "run_ids": sorted(df.run_id[df.run_id != ""].unique().tolist()),
        "headline": {
            "combo": "match_s4281+retal_tc",
            "cell": "months delay_installed q16",
            "sides": {
                "china": "delay_china_installed: China's own delay",
                "relative": "relative_installed: China's delay less the West's (the series headline_table5 lists first)",
                "west": "delay_west_installed: the West's delay",
            },
            "table": table,
            **headline_text(table, new),
        },
        "timing": {
            "rule": "D-RS-GRID-36, kept by D-RS-GRID-43 AN-01",
            "china_months_compute_pct_q": "index cut + k: k quarters after the cut starts",
            "levels_q": "h100e / gw (China, West, relative) at q<k>: the END of quarter cut + k (China's start-of-quarter step cut + k + 1, "
            "the West's end-of-quarter index cut + k), one quarter later than China's months at q<k>",
            "west_months_q": "the West's end-of-quarter index; relative months pair it with China's cut + k (under 0.01 months at q16 / q28)",
            "calendar": "YYYYQn: the END of that quarter on every side",
        },
        "fade_gaps": getattr(a, "fade_gaps", None),
        "cts_dependent": getattr(a, "cts_dep", None),
        "d1_sum_gap": {
            "max_rel_gap": max((json.loads(f.read_text())["max_rel_gap"] for f in Path(a.scratch_dir).glob("d1gap_*.json")), default=None),
            "fail_above": D1_GAP_FAIL,
            "note": D1_GAP_NOTE,
        },
        "tiers": getattr(a, "tiers", None),
        "cts_comparison": getattr(a, "cts", None),
        "firm_loss_source": getattr(a, "f1_how", None),
        "pending": ([] if not GATE0_PENDING else ["C2 gate0 census conflict: West / relative cells provisional"])
        + [f"stub combo not built: {c['combo']}" for c in P["stub"]],
        "gate0_pending": GATE0_PENDING,
        "timing_s": timing,
        "groups": len(G),
        "decisions": GRID_DECISIONS,
    }
    (Path(a.out).parent / MANIFEST.name).write_text(json.dumps(m, indent=1, default=float))


WATERFALL = ROOT / "validation" / "restructure" / "waterfall" / "WATERFALL.csv"


def param_table_version(sha: str | None = None, root: Path | None = None) -> str:
    """The parameter-table version as pipeline.derivations.generate writes it (sha256 over the params files' sha256s, first 12),
    computed from the committed files (equal to generate's while generate --check passes). sha: the same from the files as committed
    at that commit (git show), the check register-canonical makes (F0, D-RS-PF206-01)."""
    import io

    root = ROOT if root is None else Path(root)
    r = pd.read_csv(io.StringIO(_text("evidence/tables/parameter_rows.csv", sha, root)), dtype=str, usecols=["file"])
    fs = sorted(f for f in r.file.dropna().unique() if f.startswith("params"))
    return hashlib.sha256("".join(hashlib.sha256(_text(f, sha, root).encode()).hexdigest() for f in fs).encode()).hexdigest()[:12]


def _git(root: Path, *args) -> bytes:
    return subprocess.run(["git", *args], capture_output=True, cwd=root, check=True).stdout


def _text(rel: str, sha: str | None, root: Path) -> str:
    """A file's text as Path.read_text gives it: the working copy (sha None) or the file at commit sha."""
    if sha is None:
        return (root / rel).read_text()
    return _git(root, "show", f"{sha}:{rel}").decode().replace("\r\n", "\n").replace("\r", "\n")


# every folder the build loads parameter rows from (D-RS-PF206-02): grid.build PARAM_DIRS; pipeline/levels/china.py load_rows;
# pipeline/econ/replacement_cost.py and pipeline/retal/toolrev.py; toolrev's FX rows; econ/china_econ/params.py; policy_run MODULE_TABLE
PARAMS_HASH_DIRS = (*PARAM_DIRS, "params_levels", "params_econ", "params_retal", "params_china_econ", "library/params")
PARAMS_HASH_RULE = (
    "sha256 over the sorted lines '<path> <git blob id>' of every file (recursive; dot-files and __pycache__ left out) "
    "under " + ", ".join(PARAMS_HASH_DIRS) + ": the build's own tree at its start; register-canonical recomputes it from "
    "the sha's tree. The guarantee is git_head = the sha with an empty git_status_porcelain; this is a second record"
)


def _hashed(path: str) -> bool:
    return not any(x.startswith(".") or x == "__pycache__" for x in Path(path).parts)


def params_hash(sha: str | None = None, root: Path | None = None) -> str:
    """PARAMS_HASH_RULE: of the working copy (sha None) or of the tree at commit sha (git ls-tree: never the working copy). Equal exactly
    when every file under PARAMS_HASH_DIRS is as committed and none is added or missing (F0, D-RS-PF206-01 / -02)."""
    root = ROOT if root is None else Path(root)
    items = []
    if sha is None:
        for d in PARAMS_HASH_DIRS:
            for f in sorted((root / d).rglob("*")):
                rel = f.relative_to(root).as_posix()
                if f.is_file() and _hashed(rel):
                    b = f.read_bytes()
                    items.append((rel, hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()))
    else:
        for line in _git(root, "ls-tree", "-r", sha, "--", *PARAMS_HASH_DIRS).decode().splitlines():
            meta, path = line.split("\t", 1)
            if _hashed(path):
                items.append((path, meta.split()[2]))
    return hashlib.sha256("\n".join(f"{p} {b}" for p, b in sorted(items)).encode()).hexdigest()


def git_status_porcelain(root: Path | None = None, *paths: str) -> str:
    """`git status --porcelain --untracked-files=all [-- paths]` as git prints it (every untracked file listed)."""
    return _git(ROOT if root is None else Path(root), "status", "--porcelain", "--untracked-files=all", *(("--", *paths) if paths else ())).decode()


def tree_state(root: Path | None = None) -> dict:
    """The build tree's state for the manifest (D-RS-PF206-02): git_head, git_status_porcelain (whole tree, untracked included) and
    params_hash, all of the build's own tree."""
    root = ROOT if root is None else Path(root)
    return {
        "git_head": _git(root, "rev-parse", "HEAD").decode().strip(),
        "git_status_porcelain": git_status_porcelain(root),
        "params_hash": params_hash(None, root),
    }


V2_NPZ = "V2_STEP_DRAWS_LINESUB-sub.npz"


def external_inputs() -> dict:
    """sha256 of the inputs outside the repository (D-RS-PF206-02): B1's cuts and every step-draw file b5_rows can read. A record only:
    there is no anchored reference to compare them with (open)."""

    def h(f):
        d = hashlib.sha256()
        with open(f, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                d.update(chunk)
        return d.hexdigest()

    fs = ([B1_CUTS] if B1_CUTS.exists() else []) + sorted(V2_RUNS.glob(f"*/seed*/*/{V2_NPZ}"))
    return {str(f): h(f) for f in fs}


PRE_F0_NOTE = "pre-F0 manifest, accepted by flag (--allow-pre-f0-manifest; D-RS-PF206-02)"


def register_checks(m: dict, sha: str, root: Path | None = None, allow_pre_f0: bool = False) -> list[str]:
    """Why a manifest may not be registered as sha's canonical run ([] when it may; D-RS-PF206-02): git_head and commit must be the sha,
    git_status_porcelain must be empty, and params_hash / param_table_version must equal the sha's. A manifest without git_head /
    git_status_porcelain / params_hash (from before F0) is refused unless allow_pre_f0."""
    bad = []
    fields = ("git_head", "git_status_porcelain", "params_hash")
    missing = [k for k in fields if k not in m]
    if missing and not (allow_pre_f0 and len(missing) == len(fields)):  # the flag: only a manifest with none of them (D-RS-PF206-02a)
        bad.append(
            f"the manifest lacks {', '.join(missing)}: rebuild through grid.freeze"
            + (
                "; --allow-pre-f0-manifest accepts only a manifest with none of the three (built before F0)"
                if len(missing) < len(fields)
                else ", or pass --allow-pre-f0-manifest"
            )
        )
    if "git_head" in m and m["git_head"] != sha:
        bad.append(f"git_head {str(m['git_head'])[:12]} is not {sha[:12]}")
    if "git_status_porcelain" in m:
        if m["git_status_porcelain"] is None:
            bad.append("git_status_porcelain is None: the build did not record its tree's status")
        elif m["git_status_porcelain"].strip():
            bad.append(f"git_status_porcelain is not empty: the build's tree was not the commit:\n{m['git_status_porcelain']}")
    if m.get("commit") != sha:
        bad.append(f"commit {str(m.get('commit'))[:12]} is not {sha[:12]}")
    return bad + params_at_commit_check(dict(m, commit=sha), root)


def params_at_commit_check(m: dict, root: Path | None = None) -> list[str]:
    """Why a manifest's params are not its commit's ([] when they are): its params_hash (where the manifest has one; register_checks
    requires it) and its param_table_version against the same computed from the files at m['commit'] (F0, D-RS-PF206-01 / -02)."""
    sha, bad = m["commit"], []
    if "params_hash" in m:
        at = params_hash(sha, root)
        if m["params_hash"] != at:
            bad.append(f"params_hash {str(m['params_hash'])[:12]} is not commit {sha[:12]}'s {at[:12]}")
    at_v = param_table_version(sha, root)
    if m.get("param_table_version") != at_v:
        bad.append(f"param_table_version {m.get('param_table_version')} is not commit {sha[:12]}'s {at_v}")
    return bad


def headline_text(table, new, wf_path=None) -> dict:
    """D-RS-GRID-43 AN-03: the manifest's side_note and why_it_moved, generated from the headline table and WATERFALL.csv
    (D-RS-GRID-41 / -41a), not hard-coded."""

    def get(run_pred, side, draws_pred=lambda d: True):
        for r in table:
            if run_pred(r["run"]) and r["side"] == side and draws_pred(r["draws"]):
                return r
        return None

    c9 = {s_: get(lambda x: x == "p6-c9e2eca0895e", s_) for s_ in ("relative", "china")}
    lead = {s_: get(lambda x: not x.startswith("p6-"), s_, lambda d: d.startswith("seed 1, i < 1,000")) for s_ in ("relative", "china")}
    f = lambda r: "n/a" if r is None else f"{r['p50']:.2f} ({r['p05']:.2f}-{r['p95']:.2f})"  # noqa: E731
    side_note = (
        f"p6-c9e2eca0895e's 8.20 is the RELATIVE series (relative_installed, q16): {f(c9['relative'])}; China's own delay there "
        f"is {f(c9['china'])} (seed 1, i < 1,000). This build on the same draws: relative {f(lead['relative'])}, China "
        f"{f(lead['china'])}; on all its draws: relative {f(new.get('relative'))}, China {f(new.get('china'))}. Compare like "
        "with like: side and draws."
    )
    wf_path = WATERFALL if wf_path is None else Path(wf_path)
    if not wf_path.exists():
        return {"side_note": side_note, "why_it_moved": "see validation/restructure/waterfall/WATERFALL.csv (not in this checkout)"}
    w = pd.read_csv(wf_path, dtype={"step": str})
    w = w[(w.side == "relative") & (w.q == "q16")].set_index("step")
    steps = w[w.kind == "step"]
    moved = steps[steps.delta_p50.abs() >= 0.005]
    parts = "; ".join(f"{st} {str(r.label).removeprefix('Other: ').split(' (')[0]} {r.delta_p50:+.2f}" for st, r in moved.iterrows())
    end, start = float(w.loc["E", "p50_after"]), float(w.loc["0", "p50_after"])
    like = float(w.loc["0d", "p50_after"])
    this = new.get("relative", {}).get("p50")
    why = (
        f"Relative q16, changes in the median (they add up; paired medians differ where per-draw changes are skewed, see the file): "
        f"from p6-c9e2's {start:.2f} to the frozen grid's {end:.2f} ({end - start:+.2f}). Draw set {float(w.loc['0d', 'delta_p50']):+.2f}: "
        f"c9e2's {start:.2f} was a high 1,000-draw median; like for like, its code on the grid's draws gives {like:.2f}, so the code "
        f"drift is {like:.2f} -> {end:.2f} ({end - like:+.2f}). Code steps: {parts}; every other step under 0.005 "
        f"(validation/restructure/waterfall/WATERFALL.csv, D-RS-GRID-41, -41a)."
    )
    if this is not None and abs(this - end) > 1e-6:
        why += f" This build's own relative q16 median is {this:.2f} ({this - end:+.2f} against the waterfall's end)."
    return {"side_note": side_note, "why_it_moved": why}


RUN_ROLES = ROOT / "evidence" / "tables" / "run_roles.csv"


def register_canonical(a) -> int:
    """The new-canonical step (D-RS-GRID-09): append the run to evidence/tables/run_roles.csv as canonical.
    Refused unless the manifest's tree was exactly --sha: git_head and commit the sha, an empty git_status_porcelain, the sha's params
    (register_checks; F0, D-RS-PF206-01 / -02)."""
    rr = RUN_ROLES
    t = pd.read_csv(rr, dtype=str, keep_default_na=False)
    m = json.loads(MANIFEST.read_text())
    if m["run_id"] != a.run_id:
        raise SystemExit(f"GRID_MANIFEST.json is run {m['run_id']}, not {a.run_id}: build the grid with --run-id {a.run_id} first")
    if m["dirty"]:
        raise SystemExit("the grid was built from a dirty tree: a canonical run needs committed inputs")
    sha = sh("git", "rev-parse", "--verify", "--quiet", f"{a.sha}^{{commit}}")
    if not sha:
        raise SystemExit(f"--sha {a.sha!r} is not a commit")
    bad = register_checks(m, sha, allow_pre_f0=a.allow_pre_f0_manifest)
    if bad:
        raise SystemExit("the grid's params are not those of its commit / not a clean build of the sha: " + "; ".join(bad))
    pre = [k for k in ("git_head", "git_status_porcelain", "params_hash") if k not in m]  # all three here (register_checks)
    if pre:
        print(f"WARNING: {PRE_F0_NOTE}: no {', '.join(pre)} in the manifest", file=sys.stderr)
    ext = m.get("external_inputs") or {}
    print(f"inputs outside the repository ({len(ext)}; sha256, recorded, compared with nothing: no anchored reference, open):")
    for k, v in ext.items():
        print(f"  {v}  {k}")
    seq = str(int(t.seq.astype(int).max()) + 1)
    t.loc[len(t)] = {
        "seq": seq,
        "run_id": a.run_id,
        "role": "canonical",
        "since": dt.date.today().isoformat(),
        "decided_by": a.decided_by,
        "note": f"python -m grid.build --run-id {a.run_id} (restructure grid; commit {sha[:12]}); GRID.csv and the docs read it"
        + (f"; {PRE_F0_NOTE}" if pre else ""),
    }
    t.to_csv(rr, index=False)
    print(f"run_roles.csv: {a.run_id} canonical (seq {seq}); name it in README and DECISION_BRIEF next")
    return 0


def main(argv=None) -> int:
    """Command-line entry: build the grid, or register a built run as canonical."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "register-canonical":
        ap = argparse.ArgumentParser(prog="grid.build register-canonical")
        ap.add_argument("--run-id", required=True)
        ap.add_argument("--decided-by", required=True)
        ap.add_argument("--sha", required=True, help="the commit the run was built at (the frozen sha)")
        ap.add_argument(
            "--allow-pre-f0-manifest",
            action="store_true",
            help="accept a manifest without git_head / git_status_porcelain / params_hash (logged in run_roles.csv)",
        )
        return register_canonical(ap.parse_args(argv[1:]))
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run-id", required=True, help="the run every built cell is recorded under (run_id column)")
    ap.add_argument(
        "--jobs",
        type=lambda v: v if v == "auto" else int(v),
        default=6,
        help="workers, or auto: floor((available RAM - 2 GB) / a core job's median peak), capped at the CPU count "
        "(D-RS-GRIDMEM-01); jobs start only while their memory estimates fit in --mem-budget",
    )
    ap.add_argument(
        "--mem-budget",
        type=float,
        default=None,
        metavar="GB",
        help="memory budget for the running jobs' estimates (default: available RAM - 2 GB at the start; 0: no budget)",
    )
    ap.add_argument(
        "--resume", action="store_true", help="resume from --scratch: needs its plan stamp to match; jobs with output are skipped (D-RS-GRIDMEM-01)"
    )
    ap.add_argument("--seeds", type=int, nargs="+", default=list(SEEDS))
    ap.add_argument("--n", type=int, default=N_PER_SEED)
    ap.add_argument("--scratch", default=None)
    ap.add_argument("--keep-scratch", action="store_true")
    ap.add_argument("--plan-only", action="store_true")
    ap.add_argument("--preflight", action="store_true", help="make the plan, check every external input it reads, then stop (exit 2 if any is missing)")
    ap.add_argument(
        "--allow-missing-v2",
        action="store_true",
        help="a deliberate partial build: a v2 state without its step-draw files is written not_built instead of stopping the build",
    )
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--notes", default=str(NOTES))
    ap.add_argument(
        "--export-series",
        default=None,
        metavar="DIR",
        help="also write per-draw, calendar-indexed quarterly series for the export combos to DIR (npz + manifest.json; "
        "D-RS-QX-01); the grid's cells are unchanged",
    )
    ap.add_argument(
        "--export-realloc", default=None, metavar="POLICY+RETAL", help="export runs only (D-RS-QX-01d): add that pair's realloc_* combos to the plan"
    )
    ap.add_argument(
        "--export-combos",
        default=None,
        metavar="A,B,C",
        help="with --export-series: the combos to export (default: the four of D-RS-QX-01); the headline pair, whose "
        "baseline is the no-new-controls path, always comes along (D-RS-QX-01c)",
    )
    ap.add_argument(
        "--set-model",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="with --export-series only: set cfg['model'][KEY] (YAML value) in every job, for a named-state export run "
        "(non-canonical; e.g. rented_us_migration=share, rented_us_migr_m=cts)",
    )
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
