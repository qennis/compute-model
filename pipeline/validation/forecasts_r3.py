"""Registered forecasts, third registration (R3; D264; D-HC-54): China's domestic AI chip output in 2027Q1.

F15 is the model's unit of domestic output, conv.output_mh100e_q (China's domestic AI chip output per quarter at 2027Q1, in M H100e):
every "quarters of t=0 output" and "x fab output" row is measured in it, so its range is the one most worth testing on public data.
The ensemble is the canonical run p6-ff0103e32391's own 1,000 draws of the row (its sampler on its tracked parameter table and
config, seed 1), as R2 builds its ensembles (pipeline.validation.forecasts_r2).

Usage: python -m pipeline.validation.forecasts_r3 [--register | --check]
  --register appends R3 to validation/forecasts.yaml (refused once it is there), writes its ensemble
  (validation/forecast_ensembles_r3.csv) and records its hash in validation/forecasts.frozen.json; --check verifies the hash and that
  the ensemble and the quantiles reproduce from the run.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd
import yaml

from .forecasts_r2 import FROZEN, OUT, ROOT, _dump, _q, draws, reg_hash

ENSEMBLE = ROOT / "validation" / "forecast_ensembles_r3.csv"
REG = "R3"
RUN = "p6-ff0103e32391"
RUN_COMMIT = "d633d3ee"  # evidence/tables/runs.csv: the commit that holds the run
CREATED = "2026-10-29"
IDS = ["F15"]
ROW = "conv.output_mh100e_q"


def ensemble(D: pd.DataFrame) -> pd.DataFrame:
    """The third registration's ensemble (forecast F15)."""
    return pd.DataFrame(dict(F15=D[ROW]))


def forecasts(ens: pd.DataFrame) -> list[dict[str, Any]]:
    """The third registration's forecasts with their predictive quantiles."""
    q = _q(ens["F15"])
    return [
        dict(
            id="F15",
            statement="China's domestic AI chip output in 2027Q1 (calendar quarter), in million H100-equivalents",
            kind="continuous",
            model_quantity=f"{ROW} (China's domestic AI chip output per quarter at 2027Q1, M H100e; the unit of every 'quarters of t=0 output' row)",
            predictive=q,
            resolution=(
                "Epoch AI's AI chip sales data (epoch.ai/data), the 2027Q1 rows of chips made by Chinese vendors (Huawei Ascend, "
                "Cambricon, Hygon and the rest the data lists), summed in Epoch's own H100-equivalents, as first published with 2027Q1 "
                "in it. If Epoch gives half-years only, half its 2027H1 total. Cross-check, not the resolution: IDC's 2027H1 count of "
                "Chinese-vendor accelerators (via Reuters or Chinese relays) at Epoch's H100e a unit for each product."
            ),
            resolution_date="2027-10-31",
            scoring="CRPS",
            mapping=(
                "The row is drawn, not computed, so the forecast tests its range against the first public measurement. The record's "
                "measured rate for 2026H1 is 0.276M H100e a quarter, all domestic vendors (RVOL-031, Epoch's chip rows behind "
                "research/Q4/vintage_stock.csv); the range assumes output between no growth from there and growth into 2027Q1 "
                "(D-HC-54: low widened 0.30 -> 0.23)."
            ),
            condition=(
                "Epoch's H100e definition for these chips unchanged from its 2026 data (a redefinition is converted back at the ratio "
                "Epoch publishes, else the forecast is void)."
            ),
            evidence=["RVOL-031", "Q4-D-006", "Q4-1-035"],
        )
    ]


def registration() -> dict[str, Any]:
    """The third registration's record (run, commit, ensemble)."""
    return dict(
        id=REG,
        created=CREATED,
        run=RUN,
        model_commit=RUN_COMMIT,
        draws=1000,
        ensemble=ENSEMBLE.relative_to(ROOT).as_posix(),
        generator="pipeline/validation/forecasts_r3.py",
        deviation="D264",
        forecasts=list(IDS),
        note="Block VOL's proposal F15 (D-HC-54), registered on Quinn's go-ahead of 2026-10-29. Not an item of the calibration "
        "promotion test (analysis_plan.yaml calibration, registered before it), which reads validation/forecast_ensembles.csv only.",
    )


def register() -> None:
    """Append R3 to validation/forecasts.yaml as text (the registered forecasts' lines are left as they are), write the ensemble, record
    the hash. The earlier registrations' hashes must not move."""
    from .forecasts import frozen_hash

    text = OUT.read_text()
    doc = yaml.safe_load(text)
    if any(r["id"] == REG for r in doc.get("registrations") or []):
        sys.exit(f"{REG} is registered already (registered forecasts are not rewritten); use --check")
    before = (frozen_hash(doc), {r["id"]: reg_hash(doc, r["id"]) for r in doc.get("registrations") or []})
    ens = ensemble(draws(RUN))
    fc = forecasts(ens)
    head, tail = text.split("\nresolutions:\n")
    head_fc, head_reg = head.split("\nregistrations:\n")
    text = (
        head_fc
        + "\n"
        + _dump(fc)
        + "registrations:\n"
        + head_reg.rstrip("\n")
        + "\n"
        + _dump([registration()])
        + "resolutions:\n"
        + tail.rstrip("\n")
        + "\n"
        + "\n".join(
            "  " + ln for ln in _dump({f["id"]: {"observed": None, "resolved_on": None, "source": None, "condition_held": None} for f in fc}).splitlines()
        )
        + "\n"
    )
    new = yaml.safe_load(text)
    after = (frozen_hash(new), {r: reg_hash(new, r) for r in before[1]})
    if after != before:
        sys.exit("appending R3 would change an earlier registration's hash; nothing written")
    OUT.write_text(text)
    ens.assign(draw=range(len(ens))).to_csv(ENSEMBLE, index=False)
    frozen = json.loads(FROZEN.read_text())
    frozen.setdefault("registrations", {})[REG] = dict(
        sha256=reg_hash(new, REG),
        created=CREATED,
        run=RUN,
        ensemble=registration()["ensemble"],
        note="its entry under registrations and its forecasts; the resolutions are excluded",
    )
    FROZEN.write_text(json.dumps(frozen, indent=1, ensure_ascii=False) + "\n")
    for f in fc:
        print(f["id"], f["predictive"])


def problems() -> list[str]:
    """What --check finds wrong with R3 (empty: it is frozen and reproduces from the run)."""
    doc = yaml.safe_load(OUT.read_text())
    frozen = json.loads(FROZEN.read_text())
    rec = (frozen.get("registrations") or {}).get(REG)
    if rec is None:
        return [f"{REG}: no frozen record"]
    out = []
    if rec["sha256"] != reg_hash(doc, REG):
        out.append(f"{REG}: validation/forecasts.yaml differs from its frozen hash (a registered forecast was edited)")
    D = draws(RUN)
    ens = ensemble(D)
    reg = pd.read_csv(ENSEMBLE)
    if list(reg.columns) != [*IDS, "draw"] or len(reg) != len(ens):
        out.append(f"{REG}: {ENSEMBLE.name} has columns {list(reg.columns)} and {len(reg)} rows")
    elif (worst := float(np.max(np.abs(reg[IDS].to_numpy() - ens.to_numpy())))) > 1e-9:
        out.append(f"{REG}: the ensemble differs from {ENSEMBLE.name} (largest difference {worst:.3g})")
    regd = {f["id"]: f for f in doc["forecasts"]}
    for f in forecasts(ens):
        if regd.get(f["id"], {}).get("predictive") != f["predictive"]:
            out.append(f"{f['id']}: predictive {f['predictive']} recomputed, {regd.get(f['id'], {}).get('predictive')} registered")
    pq = ROOT / "runs" / RUN / "outputs" / "draw_parameters.parquet"
    if pq.exists():  # the run's own draws, where its outputs are present
        P = pd.read_parquet(pq, columns=[ROW])
        if (worst := float(np.max(np.abs(P[ROW].to_numpy() - D[ROW].to_numpy())))) > 1e-9:
            out.append(f"{REG}: the sampler's draws differ from the run's draw_parameters.parquet (largest difference {worst:.3g})")
    return out


def main() -> None:
    """Command line: register the third set of forecasts, or check it."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--register", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.register:
        return register()
    p = problems()
    if p:
        sys.exit("\n".join(p))
    print(f"{REG}: {len(IDS)} forecast frozen and reproduces from run {RUN}")


if __name__ == "__main__":
    main()
