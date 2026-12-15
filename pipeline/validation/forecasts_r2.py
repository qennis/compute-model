"""Registered forecasts, second registration (R2; D223): seven forecasts that resolve on public official data
between February and August 2027, earlier than most of the first registration's (F1-F7, pipeline.validation.forecasts).

Each is an input the canonical run p6-02e25a9d3a50 draws and its baseline uses as it stands, mapped to a published customs count or
share. The ensemble is the run's own 1,000 draws (its sampler on its tracked parameter table runs/<run>/params_used.csv and config
runs/<run>/config.yaml, seed 1), so it is draw for draw the canonical run's; where the run's outputs are present
(runs/<run>/outputs/draw_parameters.parquet, not committed) the check also compares the draws with them.

- F8, F9: China's imports of plasma dry-etch machines (HS 84862041), calendar 2026 and 2027Q1. The model's etch group imports
  etch.rate_q x etch.N_W0 a quarter, constant in the baseline (model.import_rate own; pullforward off), etch.rate_q being imports a
  quarter over the fleet acquired by 2027Q1; its derivation measures that fleet China-wide as ETCH_FLEET machines (CU1-002: 10,536 in
  2019-2025 + 2026 at its January-August pace). So the pace in machines is etch.rate_q x ETCH_FLEET. January-August 2026 is observed
  (ETCH_JA) and enters 2026 as a constant; September-December takes the model's t=0 pace (4/3 of a quarter).
- F10, F11: China's imports of lithography machines (84862031 + 84862039) from the Netherlands, calendar 2026 and 2027Q1. The model's
  lithography group (ArFi at Chinese-owned fabs) imports litho.M0 a quarter over a fleet of litho.N_W0; the Dutch lines are a
  superset (dry DUV, i-line, foreign-owned fabs), taken to import at the group's rate over their own fleet acquired by 2027Q1
  (NL_FLEET: CU1-010, 1,210 in 2019-2025 + 2026 at its January-August pace).
- F12, F13: China's share of US imports of sintered NdFeB magnets by weight (HTS 8505.11.0070), September-December 2026 and
  January-June 2027: west.nd_magnet.origin_share, whose range covers that Census share (MG1).
- F14: China's share of US imports of liquid-dielectric transformers over 100 MVA by count (HTS 8504.23.0080), January-June 2027:
  west.transformer.china_share, whose range covers that share (P3S-001, TD-010).

Usage: python -m pipeline.validation.forecasts_r2 [--register | --check]
  --register appends R2 to validation/forecasts.yaml (refused once it is there), writes its ensemble
  (validation/forecast_ensembles_r2.csv) and records its hash in validation/forecasts.frozen.json; --check verifies the hash and
  that the ensemble and the quantiles reproduce from the run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "forecasts.yaml"
FROZEN = ROOT / "validation" / "forecasts.frozen.json"
ENSEMBLE = ROOT / "validation" / "forecast_ensembles_r2.csv"
REG = "R2"
RUN = "p6-02e25a9d3a50"
RUN_COMMIT = "fa6fa66"  # evidence/tables/runs.csv: the run's git sha and parameter-table version
RUN_TABLE = "de0d9c8711b9"
CREATED = "2026-10-23"
IDS = ["F8", "F9", "F10", "F11", "F12", "F13", "F14"]
QS = [0.05, 0.25, 0.5, 0.75, 0.95]

# China's customs counts (CU1, grade A; pipeline/evidence/customs_cu1.py on the raw layer): machines, partner China left out
ETCH_2019_2025, ETCH_JA = 10536, 1052  # CU1-002: plasma dry etch 84862041, 2019-2025 and 2026 January-August
NL_2019_2025, NL_JA = 1210, 117  # CU1-010: lithography 84862031 + 39 from the Netherlands, the same periods
ETCH_FLEET = ETCH_2019_2025 + ETCH_JA * 12 / 8  # 12,114: acquired by 2027Q1, as etch.rate_q's derivation builds it
NL_FLEET = NL_2019_2025 + NL_JA * 12 / 8  # 1,385.5: the same construction for the Dutch lines

CONDITION_TOOLS = (
    "No new allied control on Chinese chipmaking tools (MATCH or an equivalent) takes effect before the end of the "
    "forecast's period; else the forecast is void."
)
CONDITION_MAGNETS = (
    "No Chinese export control on rare-earth magnets or their materials beyond those in force on 2026-10-23 (a "
    "suspended measure taking effect again included) takes effect before the end of the forecast's period; else the "
    "forecast is void."
)
CONDITION_TRANSFORMERS = (
    "No new Chinese export control on transformers or their inputs, and no new US trade measure specific to "
    "Chinese transformers, takes effect before the end of the forecast's period; else the forecast is void."
)
GACC = (
    "China customs (GACC) monthly imports by commodity and trading partner (stats.customs.gov.cn), unit 'u' (machines), summed over "
    "trading partners other than China itself, as pipeline/evidence/customs_cu1.py counts them; the months as first published (a "
    "month the portal never publishes: UN Comtrade's tariff-line record of China's imports for it)"
)
CENSUS = "US Census Bureau international trade API (timeseries/intltrade/imports/hs), general imports by country, as first published"


def draws(run: str = RUN) -> pd.DataFrame:
    """The run's 1,000 parameter draws, from its committed parameter table and config (the run's own sampler and seed)."""
    from model.core import load_params, sample, sampling_args

    rd = ROOT / "runs" / run
    cfg = yaml.safe_load((rd / "config.yaml").read_text())
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(rd / "params_used.csv", d)
        table = load_params(d)
    names, X = sample(table, cfg["stochastic"]["draws"], cfg["stochastic"]["seed"], *sampling_args(cfg))
    return pd.DataFrame(X, columns=names)


def ensemble(D: pd.DataFrame) -> pd.DataFrame:
    """The seven forecasts' ensembles from the draws (one row a draw)."""
    etch_q = D["etch.rate_q"] * ETCH_FLEET  # dry-etch machines a quarter at t=0
    nl_q = D["litho.M0"] / D["litho.N_W0"] * NL_FLEET  # Dutch lithography machines a quarter at t=0
    return pd.DataFrame(
        dict(
            F8=ETCH_JA + 4 / 3 * etch_q,
            F9=etch_q,
            F10=NL_JA + 4 / 3 * nl_q,
            F11=nl_q,
            F12=D["west.nd_magnet.origin_share"],
            F13=D["west.nd_magnet.origin_share"],
            F14=D["west.transformer.china_share"],
        )
    )


def _q(s: pd.Series) -> dict[str, float]:
    return {f"q{int(k * 100):02d}": round(float(np.quantile(s, k)), 4) for k in QS}


def forecasts(ens: pd.DataFrame) -> list[dict[str, Any]]:
    """The second registration's forecasts with their predictive quantiles."""
    q = {c: _q(ens[c]) for c in ens.columns}
    etch_map = (
        f"etch.rate_q is imports a quarter over the fleet acquired by 2027Q1, which its derivation measures China-wide on this line: "
        f"{ETCH_FLEET:,.0f} machines (CU1-002: {ETCH_2019_2025:,} in 2019-2025 + 2026 at its January-August pace). The baseline's pace "
        "is constant (pullforward off), so machines a quarter = etch.rate_q x 12,114. The line is China-wide (every fab and node), "
        "wider than the group (the etch serving the ArFi fleet): the rate is the row's, the fleet the line's. Month-to-month noise (234-514 a quarter in "
        "2023-2026) is not in the model."
    )
    nl_map = (
        f"The model's lithography group is ArFi at Chinese-owned fabs (litho.M0 a quarter over litho.N_W0); the Dutch lines are a superset "
        "(dry DUV, i-line, foreign-owned fabs), assumed to import at the group's rate over their own fleet acquired by 2027Q1, "
        f"{NL_FLEET:,.1f} machines (CU1-010: {NL_2019_2025:,} in 2019-2025 + 2026 at its January-August pace), the check block CU "
        "made (docs/hillclimb/readings/CU.md section 4). Machines a quarter = litho.M0 / litho.N_W0 x 1,385.5. The model's median "
        "rate (0.17 a year) is above the Dutch count's 2026 January-August pace (0.145 a year over 1,210): the forecast tests the "
        "lithography rate against the customs count. F3 reads the same imports from the Dutch side, by value."
    )
    nd_map = (
        "west.nd_magnet.origin_share is China's share of the West's NdFeB magnet supply, direct and embedded; its range covers this Census "
        "share (MG1-001 to -004: 0.921, 0.889, 0.903 in 2023-2025, 0.824 in 2026 January-August). The bare-magnet share is mostly an "
        "upper proxy for the embedded one (docs/hillclimb/readings/MG.md section 3.1), so a right row puts the observation in the "
        "upper part of the ensemble. Two different periods of one draw: F12 and F13 share their ensemble."
    )
    tr_map = (
        "west.transformer.china_share is China's share of US supply of large power transformers; its range (0.015 | 0.04 | 0.2) covers "
        "the unit shares of this line (P3S-001 2.2% in 2025; TD-010 2.1%). Census's own count: 2.7% (2023H1), 2.6%, 2.7%, 3.9%, 3.4%, "
        "1.3% (2025H2), 6.6% (2026H1, of which March 2026 holds 68 of China's 106 units, an entry TD-010 judges an error). Counted "
        "as recorded: no entry is excluded."
    )
    return [
        dict(
            id="F8",
            statement="China's imports of plasma dry-etch machines (HS 84862041), calendar 2026, machines",
            kind="continuous",
            model_quantity=f"{ETCH_JA:,} (January-August 2026, observed) + 4/3 x etch.rate_q x {ETCH_FLEET:,.0f} (September-December at the "
            "baseline's t=0 pace)",
            predictive=q["F8"],
            resolution=f"Units of 84862041 imported in January-December 2026. {GACC}.",
            resolution_date="2027-02-28",
            scoring="CRPS",
            mapping=etch_map + " The model has no 2026: its 2027Q1 pace stands for the last four months of 2026.",
            condition=CONDITION_TOOLS,
            evidence=["CU1-002", "CU1-011"],
        ),
        dict(
            id="F9",
            statement="China's imports of plasma dry-etch machines (HS 84862041), 2027Q1, machines",
            kind="continuous",
            model_quantity=f"etch.rate_q x {ETCH_FLEET:,.0f} (the baseline's import pace at t=0 = 2027Q1)",
            predictive=q["F9"],
            resolution=f"Units of 84862041 imported in January-March 2027. {GACC}.",
            resolution_date="2027-05-31",
            scoring="CRPS",
            mapping=etch_map,
            condition=CONDITION_TOOLS,
            evidence=["CU1-002", "CU1-011"],
        ),
        dict(
            id="F10",
            statement="China's imports of lithography machines (HS 84862031 + 84862039) from the Netherlands, calendar 2026, machines",
            kind="continuous",
            model_quantity=f"{NL_JA} (January-August 2026, observed) + 4/3 x litho.M0 / litho.N_W0 x {NL_FLEET:,.1f} (September-December at "
            "the baseline's t=0 rate)",
            predictive=q["F10"],
            resolution=f"Units of 84862031 and 84862039 imported from trading partner the Netherlands (荷兰) in January-December 2026. {GACC}.",
            resolution_date="2027-02-28",
            scoring="CRPS",
            mapping=nl_map + " The model's 2027Q1 rate stands for the last four months of 2026.",
            condition=CONDITION_TOOLS,
            evidence=["CU1-010", "CU1-001"],
        ),
        dict(
            id="F11",
            statement="China's imports of lithography machines (HS 84862031 + 84862039) from the Netherlands, 2027Q1, machines",
            kind="continuous",
            model_quantity=f"litho.M0 / litho.N_W0 x {NL_FLEET:,.1f}",
            predictive=q["F11"],
            resolution=f"Units of 84862031 and 84862039 imported from trading partner the Netherlands (荷兰) in January-March 2027. {GACC}.",
            resolution_date="2027-05-31",
            scoring="CRPS",
            mapping=nl_map,
            condition=CONDITION_TOOLS,
            evidence=["CU1-010", "CU1-001"],
        ),
        dict(
            id="F12",
            statement="China's share of US imports of sintered NdFeB magnets by weight (HTS 8505.11.0070), September-December 2026",
            kind="continuous",
            model_quantity="west.nd_magnet.origin_share",
            predictive=q["F12"],
            resolution=f"{CENSUS}: HS10 8505110070, GEN_QY2_MO (kg) summed over September-December 2026 for CTY_CODE 5700 (China) over the "
            "same for CTY_CODE '-' (all countries), as pipeline/evidence/census_mg1.py computes a year's share.",
            resolution_date="2027-03-15",
            scoring="CRPS",
            mapping=nd_map,
            condition=CONDITION_MAGNETS,
            evidence=["MG1-001", "MG1-002", "MG1-003", "MG1-004", "B10-032"],
        ),
        dict(
            id="F13",
            statement="China's share of US imports of sintered NdFeB magnets by weight (HTS 8505.11.0070), January-June 2027",
            kind="continuous",
            model_quantity="west.nd_magnet.origin_share",
            predictive=q["F13"],
            resolution=f"{CENSUS}: HS10 8505110070, GEN_QY2_MO (kg) summed over January-June 2027 for CTY_CODE 5700 (China) over the same "
            "for CTY_CODE '-' (all countries), as pipeline/evidence/census_mg1.py computes a year's share.",
            resolution_date="2027-08-31",
            scoring="CRPS",
            mapping=nd_map,
            condition=CONDITION_MAGNETS,
            evidence=["MG1-001", "MG1-002", "MG1-003", "MG1-004", "B10-032"],
        ),
        dict(
            id="F14",
            statement="China's share of US imports of liquid-dielectric transformers over 100 MVA by count (HTS 8504.23.0080), January-June 2027",
            kind="continuous",
            model_quantity="west.transformer.china_share",
            predictive=q["F14"],
            resolution=f"{CENSUS}: HS10 8504230080, GEN_QY1_MO (number of units) summed over January-June 2027 for CTY_CODE 5700 (China) "
            "over the same for CTY_CODE '-' (all countries).",
            resolution_date="2027-08-31",
            scoring="CRPS",
            mapping=tr_map,
            condition=CONDITION_TRANSFORMERS,
            evidence=["P3S-001", "TD-010"],
        ),
    ]


def registration() -> dict[str, Any]:
    """The second registration's record (run, commit, table version, ensemble)."""
    return dict(
        id=REG,
        created=CREATED,
        run=RUN,
        model_commit=RUN_COMMIT,
        parameter_table_version=RUN_TABLE,
        draws=1000,
        ensemble=ENSEMBLE.relative_to(ROOT).as_posix(),
        generator="pipeline/validation/forecasts_r2.py",
        deviation="D223",
        forecasts=list(IDS),
        note="Each forecast carries its own condition. Not items of the calibration promotion test (analysis_plan.yaml calibration, "
        "registered before them), which reads validation/forecast_ensembles.csv only.",
    )


def reg_hash(doc: dict, reg_id: str = REG) -> str:
    """SHA-256 of a later registration: its entry and its forecasts (canonical JSON)."""
    reg = next(r for r in doc["registrations"] if r["id"] == reg_id)
    body = {"registration": reg, "forecasts": [f for f in doc["forecasts"] if f["id"] in reg["forecasts"]]}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _dump(obj: Any) -> str:
    return yaml.safe_dump(obj, sort_keys=False, allow_unicode=True, width=160)


def register() -> None:
    """Append R2 to validation/forecasts.yaml as text (the registered forecasts' lines are left as they are), write the ensemble, record
    the hash."""
    from .forecasts import frozen_hash

    text = OUT.read_text()
    doc = yaml.safe_load(text)
    if any(r["id"] == REG for r in doc.get("registrations") or []):
        sys.exit(f"{REG} is registered already (registered forecasts are not rewritten); use --check")
    before = frozen_hash(doc)
    ens = ensemble(draws())
    fc = forecasts(ens)
    head, tail = text.split("\nresolutions:\n")
    text = (
        head
        + "\n"
        + _dump(fc)
        + _dump({"registrations": [registration()]})
        + "resolutions:\n"
        + tail.rstrip("\n")
        + "\n"
        + "\n".join(
            "  " + ln for ln in _dump({f["id"]: {"observed": None, "resolved_on": None, "source": None, "condition_held": None} for f in fc}).splitlines()
        )
        + "\n"
    )
    new = yaml.safe_load(text)
    if frozen_hash(new) != before:
        sys.exit("appending R2 would change the first registration's hash; nothing written")
    OUT.write_text(text)
    ens.assign(draw=range(len(ens))).to_csv(ENSEMBLE, index=False)
    frozen = json.loads(FROZEN.read_text())
    frozen.setdefault("registrations", {})[REG] = dict(
        sha256=reg_hash(new),
        created=CREATED,
        run=RUN,
        ensemble=registration()["ensemble"],
        note="its entry under registrations and its forecasts; the resolutions are excluded",
    )
    FROZEN.write_text(json.dumps(frozen, indent=1, ensure_ascii=False) + "\n")
    for f in fc:
        print(f["id"], f["predictive"])


def problems() -> list[str]:
    """What --check finds wrong with R2 (empty: it is frozen and reproduces from the run)."""
    doc = yaml.safe_load(OUT.read_text())
    frozen = json.loads(FROZEN.read_text())
    out = []
    rec = (frozen.get("registrations") or {}).get(REG)
    if rec is None:
        return [f"{REG}: no frozen record"]
    if rec["sha256"] != reg_hash(doc):
        out.append(f"{REG}: validation/forecasts.yaml differs from its frozen hash (a registered forecast was edited)")
    D = draws()
    ens = ensemble(D)
    reg = pd.read_csv(ENSEMBLE)
    if list(reg.columns) != [*IDS, "draw"] or len(reg) != len(ens):
        out.append(f"{REG}: {ENSEMBLE.name} has columns {list(reg.columns)} and {len(reg)} rows")
    else:
        worst = float(np.max(np.abs(reg[IDS].to_numpy() - ens.to_numpy())))
        if worst > 1e-9:
            out.append(f"{REG}: the ensemble differs from {ENSEMBLE.name} (largest difference {worst:.3g})")
    regd = {f["id"]: f for f in doc["forecasts"]}
    for f in forecasts(ens):
        if regd.get(f["id"], {}).get("predictive") != f["predictive"]:
            out.append(f"{f['id']}: predictive {f['predictive']} recomputed, {regd.get(f['id'], {}).get('predictive')} registered")
    pq = ROOT / "runs" / RUN / "outputs" / "draw_parameters.parquet"
    if pq.exists():  # the run's own draws, where its outputs are present
        P = pd.read_parquet(pq)
        cols = ["etch.rate_q", "litho.M0", "litho.N_W0", "west.nd_magnet.origin_share", "west.transformer.china_share"]
        worst = float(np.max(np.abs(P[cols].to_numpy() - D[cols].to_numpy())))
        if worst > 1e-9:
            out.append(f"{REG}: the sampler's draws differ from the run's draw_parameters.parquet (largest difference {worst:.3g})")
    return out


def main() -> None:
    """Command line: register the second set of forecasts, or check it."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--register", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.register:
        return register()
    p = problems()
    if p:
        sys.exit("\n".join(p))
    print(f"{REG}: {len(IDS)} forecasts frozen and reproduce from run {RUN}")


if __name__ == "__main__":
    main()
