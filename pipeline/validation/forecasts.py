"""Pre-registered forecasts: near-term, checkable quantities the model implies, with resolution criteria and dates, written before
they resolve so they can be scored later (pipeline.validation.score_forecasts).

The model's baseline (no MATCH controls; the controls in force on 12 October 2026) starts in 2027Q1, so its first quarters are
forecasts of 2027. Each forecast is computed from the canonical ensemble's 1,000 draws (configs/toy.yaml, seed 1): a parameter
the baseline uses as it stands, or the baseline's own output. Where a forecast maps a model quantity to a published one (units,
prices), the mapping is stated and is itself an assumption. All are conditional on no new allied control on Chinese chipmaking
tools taking effect before the resolution date (the baseline is the no-cut world); if one does, the forecast is void, not wrong.

Once registered, the forecasts are frozen: --freeze records the SHA-256 of the forecasts (everything but the resolutions block, which
is filled in as they resolve) in validation/forecasts.frozen.json and keeps the ensemble they were computed from in
validation/forecast_ensembles.csv (for the CRPS); --check fails if the frozen hash differs, and recomputes the forecasts from the
model: while the model's inputs (model/*.py, configs/toy.yaml, params/*.csv) are those the forecasts last reproduced with exactly
(recorded in the frozen record), any differing number fails the check; once the model has been changed on purpose, the
registered forecasts stand as made and the check writes the current model's values beside them (build/forecasts_now.csv) without
failing. A plain run refuses to overwrite frozen forecasts.

Usage: python -m pipeline.validation.forecasts [--check | --freeze]   (a plain run writes validation/forecasts.yaml)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from .prior_predictive import _baseline

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "forecasts.yaml"
FROZEN = ROOT / "validation" / "forecasts.frozen.json"
ENSEMBLE = ROOT / "validation" / "forecast_ensembles.csv"
RESULTS = ROOT / "validation" / "results"
CREATED = "2026-10-16"
QS = [0.05, 0.25, 0.5, 0.75, 0.95]


def build() -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """The forecast ensembles and forecasts from 1,000 draws of the toy config."""
    from model.core import load_params, sample, sampling_args

    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    table = load_params(ROOT / cfg["params_dir"])
    st = cfg["stochastic"]
    names, X = sample(table, 1000, st["seed"], *sampling_args(cfg))
    D = pd.DataFrame(X, columns=names)
    with ProcessPoolExecutor(6) as ex:
        sims = pd.DataFrame(list(ex.map(_baseline_2q, [(i, names, X[i]) for i in range(1000)], chunksize=20)))
    ens = pd.DataFrame(
        dict(
            F1=sims.compute_ratio_2q,
            F2=sims.nonfab_share_h1,
            F3=2 * D["litho.M0"],
            F4=D["fleet.logic.ai_inflow_share"],
            F5=1 / (1 + D["fleet.rest.headroom"]),
            F7=(D["nonfab.licensed.u"] < D["nonfab.licensed.fill_prob"]).astype(float),
        )
    )
    q = lambda s: {f"q{int(k * 100):02d}": round(float(np.quantile(s, k)), 4) for k in QS}
    fc: list[dict[str, Any]] = [
        dict(
            id="F1",
            statement="China's in-country AI accelerator stock (H100e) at mid-2027 over its level at end-2026",
            kind="continuous",
            model_quantity="baseline installed compute C at the start of 2027Q3 over 2027Q1 (all streams)",
            predictive=q(ens.F1),
            resolution="Epoch AI's published estimate of China's in-country AI compute stock (H100e, its 8-bit metric) for 2027-06-30 divided by its estimate for "
            "2026-12-31, as first published; if Epoch publishes no such series, the Q4 method (research/Q4/work/scripts/V_build_stock.py) on Epoch's vendor data.",
            resolution_date="2027-10-31",
            scoring="CRPS on the ratio",
            mapping="Model compute (all streams, normalised) and Epoch's in-country H100e stock move alike; offshore rented compute is in the model and not in the observation.",
            evidence=["Q4-D-001"],
        ),
        dict(
            id="F2",
            statement="Non-domestic share (Nvidia licensed, smuggled, rented abroad) of the AI compute China added in 2027H1",
            kind="continuous",
            model_quantity="baseline non-fab inflow over all additions, 2027Q1-Q2",
            predictive=q(ens.F2),
            resolution="Additions in H100e by stream for 2027H1 from Epoch's and IDC's published estimates (as in research/Q4 and Q4/Q6), non-domestic over all.",
            resolution_date="2027-10-31",
            scoring="CRPS",
            mapping="Model streams as Q6 defines them.",
            evidence=["Q6-D-001", "Q6-D-002"],
        ),
        dict(
            id="F3",
            statement="Immersion scanners imported into China from the Netherlands in 2027H1 (units implied from value)",
            kind="continuous",
            model_quantity="2 x litho.M0 (baseline immersion imports a quarter)",
            predictive=q(ens.F3),
            resolution="Dutch-origin exports to China of HS 8486.20 (CBS/Comext) January-June 2027, converted to implied immersion tools at the $75M/$12M price split, "
            "exactly as trade_data/scripts/analysis.py builds A3_litho_from_NL.csv (the derivation of the litho.vintage rows).",
            resolution_date="2027-09-30",
            scoring="CRPS",
            mapping="The same conversion the parameter's derivation uses.",
            evidence=["TRADE-A3-008"],
        ),
        dict(
            id="F4",
            statement="Share of China's 2027H1 immersion scanner imports going to the AI fabs (SMIC's advanced lines, the Huawei-linked fabs, CXMT)",
            kind="continuous",
            model_quantity="fleet.logic.ai_inflow_share",
            predictive=q(ens.F4),
            resolution="China customs (GACC) imports of HS 8486.20.31 by importer province for 2027H1, allocated to the AI fabs as CTS Appendix E does (Shanghai SMIC "
            "share, Anhui CXMT, Guangdong Huawei-linked), over the national total.",
            resolution_date="2027-09-30",
            scoring="CRPS",
            mapping="CTS's province-to-fab allocation (a judgement, grade C).",
            evidence=["B20-010", "B20-011", "B20_inflow-017.6", "B20_inflow-018.6"],
        ),
        dict(
            id="F5",
            statement="SMIC's reported average capacity utilisation, 2027Q1 and 2027Q2",
            kind="continuous",
            model_quantity="1 / (1 + fleet.rest.headroom): utilisation of the rest of China's logic fleet at baseline",
            predictive=q(ens.F5),
            resolution="The simple mean of the utilisation rates in SMIC's 2027Q1 and 2027Q2 quarterly results announcements.",
            resolution_date="2027-08-31",
            scoring="CRPS",
            mapping="SMIC's fab utilisation stands for the rest fleet's tool utilisation (most of SMIC's capacity is mature-node, the rest fleet). "
            "SMIC reported 92.5-95.8% in 2025-26 (research/Q3), so this forecast tests the rest-headroom row's wide prior.",
            evidence=["Q3-D-009"],
        ),
        dict(
            id="F6",
            statement="A Dutch denial of a servicing licence for an NXT:1970i/1980i scanner in China is publicly reported before 2027-06-30",
            kind="binary",
            model_quantity="logic.pre_cut.NL = 0 (the baseline: no servicing denied under the September 2024 licence)",
            probability=0.05,
            resolution="A report by the Dutch government, ASML, or two independent news outlets of a refused servicing licence.",
            resolution_date="2027-06-30",
            scoring="Brier and log score",
            mapping="The baseline excludes the event; 0.05 is the probability the plan assigns to the model's assumption failing.",
            evidence=["B5-015", "B17-041", "B17-031"],
        ),
        dict(
            id="F7",
            statement="Nvidia's China (incl. Hong Kong) data-center revenue in the quarter ending April 2027 (FY2028 Q1) exceeds $2 bn",
            kind="binary",
            model_quantity="P(the licensed-import cap fills) = share of draws with nonfab.licensed.u < nonfab.licensed.fill_prob",
            probability=round(float(ens.F7.mean()), 3),
            resolution="Nvidia's 10-Q for FY2028 Q1: China data-center revenue if disclosed, else China revenue times the data-center share of total revenue.",
            resolution_date="2027-06-15",
            scoring="Brier and log score",
            mapping="Ration state: licensed flow 0.01-0.15 x domestic output (0.36M H100e a quarter, Q4-D-006), under $2 bn a quarter at up to $35k per H100e; fill "
            "state: 0.27-0.83 x, over $2.5 bn. The price per H100e of China-market parts is an assumption.",
            evidence=["Q4-D-006"],
        ),
    ]
    return ens, fc


def frozen_hash(doc: dict) -> str:
    """SHA-256 of the first registration (F1-F7): the document without its resolutions block, serialised canonically. Later
    registrations (the `registrations` block and the forecasts it lists; pipeline.validation.forecasts_r2) are left out: each has a
    hash of its own in the frozen record, so appending one leaves this hash as it was."""
    later = {i for r in doc.get("registrations") or [] for i in r["forecasts"]}
    body = {k: v for k, v in doc.items() if k not in ("resolutions", "registrations")}
    body["forecasts"] = [f for f in doc["forecasts"] if f["id"] not in later]
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def model_inputs_sha(at: str | None = None) -> str:
    """SHA-256 over the files the forecasts are computed from (model/*.py, configs/toy.yaml, params/*.csv), in the working tree or at
    a commit."""
    h = hashlib.sha256()
    if at:
        names = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", at, "model", "configs/toy.yaml", "params"], cwd=ROOT, capture_output=True, text=True
        ).stdout.split()
        files = sorted(
            n for n in names if n.endswith((".py", ".csv", ".yaml")) and (n.startswith("model/") and n.count("/") == 1 or not n.startswith("model/"))
        )
        for n in files:
            h.update(n.encode() + b"\0" + subprocess.run(["git", "show", f"{at}:{n}"], cwd=ROOT, capture_output=True).stdout)
        return h.hexdigest()
    for f in sorted([*ROOT.glob("model/*.py"), ROOT / "configs" / "toy.yaml", *ROOT.glob("params/*.csv")]):
        h.update(f.relative_to(ROOT).as_posix().encode() + b"\0" + f.read_bytes())
    return h.hexdigest()


def check() -> None:
    """Check the registered forecasts against their frozen hashes and runs."""
    doc = yaml.safe_load(OUT.read_text())
    frozen = json.loads(FROZEN.read_text()) if FROZEN.exists() else {}
    problems = []
    if frozen and frozen["sha256"] != frozen_hash(doc):
        problems.append("validation/forecasts.yaml differs from its frozen hash (a registered forecast was edited)")
    if (frozen.get("registrations") or {}).get("R2"):  # the second registration: frozen and reproduces from its run
        from .forecasts_r2 import problems as r2_problems

        problems += r2_problems()
    same = frozen.get("reproduced_with", {}).get("model_inputs_sha256") == model_inputs_sha() if frozen else True
    ens, fc = build()
    old = {f["id"]: f for f in doc["forecasts"]}
    differ = []
    for f in fc:
        o = old.get(f["id"])
        if o is None:
            problems.append(f"{f['id']}: not in the registered file")
            continue
        for key in ("predictive", "probability"):
            if f.get(key) != o.get(key):
                differ.append(f"{f['id']}: {key} {f.get(key)} recomputed, {o.get(key)} registered")
    if ENSEMBLE.exists():
        reg = pd.read_csv(ENSEMBLE)
        worst = float(np.max(np.abs(reg[ens.columns].to_numpy() - ens.to_numpy())))
        if worst > 1e-12:
            differ.append(f"the ensemble differs from validation/forecast_ensembles.csv (largest difference {worst:.3g})")
    (ROOT / "build").mkdir(exist_ok=True)
    pd.DataFrame([dict(id=f["id"], **(f.get("predictive") or {"probability": f.get("probability")})) for f in fc]).to_csv(
        ROOT / "build" / "forecasts_now.csv", index=False
    )
    if same:
        problems += differ
    (ROOT / "build" / "forecasts_check.txt").write_text("\n".join(problems + ([] if same else differ)) or "forecasts reproduce\n")
    if problems:
        sys.exit("\n".join(problems))
    if same:
        print(f"{len(fc)} forecasts reproduce from the model; frozen hash {'matches' if frozen else 'not recorded yet'}")
    else:
        w = frozen["reproduced_with"]
        print(
            f"frozen hash matches; the model has changed since the forecasts last reproduced exactly (commit {w['commit']}): the registered "
            f"forecasts stand as made; {len(differ)} differ from the current model's (build/forecasts_now.csv, build/forecasts_check.txt)"
        )


def freeze() -> None:
    """Freeze validation/forecasts.yaml: write its ensemble and hash."""
    doc = yaml.safe_load(OUT.read_text())
    ens = pd.read_parquet(RESULTS / "forecast_ensembles.parquet")
    ens.to_csv(ENSEMBLE, index=False)
    later = (json.loads(FROZEN.read_text()) if FROZEN.exists() else {}).get("registrations")  # later registrations' records are kept
    FROZEN.write_text(
        json.dumps(
            {
                "file": "validation/forecasts.yaml",
                "sha256": frozen_hash(doc),
                "created": doc["created"],
                "model_commit": doc["model_commit"],
                "note": "the resolutions block is excluded; it is filled in as forecasts resolve",
                **({"registrations": later} if later else {}),
            },
            indent=1,
            ensure_ascii=False,
        )
        + "\n"
    )
    print("frozen:", frozen_hash(doc))


def main() -> None:
    """Command line: build, check or freeze the forecasts."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--freeze", action="store_true")
    a = ap.parse_args()
    if a.check:
        return check()
    if a.freeze:
        return freeze()
    if FROZEN.exists():
        sys.exit("validation/forecasts.yaml is frozen (registered forecasts are not rewritten); use --check")
    ens, fc = build()
    RESULTS.mkdir(parents=True, exist_ok=True)
    ens.assign(draw=range(1000)).to_parquet(RESULTS / "forecast_ensembles.parquet", index=False)
    sha = subprocess.run(["git", "rev-parse", "--short=7", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    version = (ROOT / "build" / "param_table_version.txt").read_text().strip() if (ROOT / "build" / "param_table_version.txt").exists() else ""
    doc = {
        "created": CREATED,
        "model_commit": sha,
        "parameter_table_version": version,
        "draws": 1000,
        "condition": "No new allied control on Chinese chipmaking tools (MATCH or an equivalent) takes effect before the resolution date; else the forecast is void.",
        "forecasts": fc,
        "resolutions": {f["id"]: {"observed": None, "resolved_on": None, "source": None, "condition_held": None} for f in fc},
    }
    OUT.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=160))
    for f in fc:
        print(f["id"], f.get("predictive") or f.get("probability"))


def _baseline_2q(args):
    r = _baseline(args)
    from model import china
    from model.core import values

    from .prior_predictive import _C

    i, names, x = args
    p = values(_C["table"], dict(zip(names, x)))
    z = china.simulate(p, _C["cfg"], _C["grid"])
    qs = _C["grid"].quarter_steps
    C, made, inflow = z["C"][qs], z["made"][qs], z["inflow"][qs]
    r.update(compute_ratio_2q=float(C[2] / max(C[0], 1e-12)), nonfab_share_h1=float(inflow[:2].sum() / max((made[:2] + inflow[:2]).sum(), 1e-12)))
    return r


if __name__ == "__main__":
    main()
