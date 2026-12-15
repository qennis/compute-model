"""Development parameters for the dollar step, before the lead registers the rc.* rows (S4; commits paused).

params_retal/retal_cost.csv does not exist until the harvest is registered and `pipeline.derivations.generate --write` runs. Until
then this helper evaluates the three audited harvest files (evidence/provenance/hillclimb/rederive/S3/harvest_rc.csv, harvest_prices.csv,
harvest_s4add.csv) the way register_new and generate would: every derivation through pipeline.derivations.methods.call against the
evidence table plus the claims not yet ingested (the RT* blocks' claims_verified.csv not in the table, and the S3L lead claims in
lead_claims.csv and lead_claims_s4add.csv, stored as ingest would store them; as build_harvest.py --check does). It writes a
params-format CSV (model.core.PARAM_COLUMNS) and grades/parameter_grades.csv beside it, to a development directory, never to params_retal/.

The rows are written in harvest order (harvest_rc, harvest_prices, harvest_s4add), the order register_new would number them in.

Usage (repo root): python -m pipeline.retal.devparams --out DIR
"""
from __future__ import annotations

import argparse
import csv
import io
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
S3 = ROOT / "evidence" / "provenance" / "hillclimb" / "rederive" / "S3"
HARVESTS = ("harvest_rc.csv", "harvest_prices.csv", "harvest_s4add.csv")
LEAD = ("lead_claims.csv", "lead_claims_s4add.csv")
PARAM_COLUMNS = ["param", "block", "value_low", "value_central", "value_high", "unit", "placeholder", "ledger_id", "note"]
ENV = "MATCH_RETAL_PARAMS"          # tests and the CLI read the development directory from this variable until params_retal/ exists


def _rd(p: Path) -> pd.DataFrame:
    return pd.read_csv(p, dtype=str, keep_default_na=False)


def context():
    """The derivations' Context: the evidence table plus every claim not yet ingested (RT* claims_verified, S3L lead claims)."""
    from pipeline.derivations.generate import load
    _, _, ctx = load()
    rd = ROOT / "evidence" / "provenance" / "hillclimb" / "rederive"
    for d in sorted(rd.iterdir()):
        p = d / "claims_verified.csv"
        if d.name.startswith("RT") and p.exists():
            for r in _rd(p).to_dict("records"):
                ctx.evidence.setdefault(r["claim_id"], dict(fields=dict(r), grade=r.get("grade", "")))
    for f in LEAD:
        for r in _rd(S3 / f).to_dict("records"):
            ctx.evidence.setdefault(r["claim_id"], dict(fields=dict(r), grade=r.get("grade", "")))
    return ctx


def harvest() -> pd.DataFrame:
    H = pd.concat([_rd(S3 / f) for f in HARVESTS], ignore_index=True)
    dup = H.param_id[H.param_id.duplicated()].tolist()
    assert not dup, f"repeated ids across the harvest files: {dup[:5]}"
    return H


def evaluate(H: pd.DataFrame, ctx) -> tuple[list[dict], list[dict], list[tuple[str, str]]]:
    """(params rows, grade rows, failures)."""
    from pipeline.derivations.apply_rederive import method_label
    from pipeline.derivations.grades import grade_cap, grade_of
    from pipeline.derivations.methods import call
    from pipeline.derivations.register_new import source_derivation
    egrades = {k: v.get("grade", "") for k, v in ctx.evidence.items()}
    out, grades, fails = [], [], []
    for h in H.to_dict("records"):
        pid = h["param_id"].strip()
        try:
            if h["source"].strip() == "direct":
                d = dict(method=h["method"], function=h["function"], evidence_ids=h["evidence_ids"], args=h["args"] or "{}")
            else:
                d = source_derivation(h["source"].strip())
            fn = d["function"] if ":" in d["function"] else "pipeline.derivations.methods:" + d["function"]
            ids = [i.strip() for i in d["evidence_ids"].split(";") if i.strip()]
            miss = [i for i in ids if i not in ctx.evidence]
            if miss:
                raise KeyError(f"unknown evidence ids {miss}")
            lo, c, hi = call(fn, ctx, ids, d["args"])
        except Exception as e:  # noqa: BLE001 - every failure is listed, none is written
            fails.append((pid, str(e)[:300]))
            continue
        out.append(dict(param=h.get("name", "").strip() or pid, block=h["block"], value_low=lo, value_central=c, value_high=hi,
                        unit=h["unit"], placeholder=h.get("placeholder", "") or "n", ledger_id=h.get("ledger_id", ""), note=h["note"]))
        m = method_label(d["method"], fn)
        cap = grade_cap(d["args"])
        grades.append(dict(param_id=pid, name=pid, context="main", method=m,
                           grade=grade_of(m, ";".join(ids), egrades, h["note"], d["args"]),
                           grade_cap_reason=f"capped at {cap[0]}: {cap[1]}" if cap else ""))
    return out, grades, fails


def _csv(rows: list[dict], cols: list[str]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(cols)
    for r in rows:
        w.writerow([r[c] for c in cols])
    return buf.getvalue()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="development params directory (never params_retal/)")
    a = ap.parse_args(argv)
    out = Path(a.out)
    assert out.resolve() != (ROOT / "params_retal").resolve(), "devparams never writes params_retal/"
    out.mkdir(parents=True, exist_ok=True)
    H = harvest()
    rows, grades, fails = evaluate(H, context())
    (out / "retal_cost.csv").write_text(_csv(rows, PARAM_COLUMNS))
    (out / "grades").mkdir(exist_ok=True)       # a subdirectory: load_params reads every *.csv of the params directory itself
    (out / "grades" / "parameter_grades.csv").write_text(_csv(grades, ["param_id", "name", "context", "method", "grade", "grade_cap_reason"]))
    print(f"devparams: {len(rows)} of {len(H)} rows evaluate, {len(fails)} fail -> {out / 'retal_cost.csv'}")
    for f in fails[:40]:
        print("  FAIL", *f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
