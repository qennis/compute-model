#!/usr/bin/env python3
"""PARAMS_APPENDIX generator for the MATCH methods pack.

Reads (read-only) the evidence tables of the MATCH repo and writes one CSV row per parameter row:
    evidence/tables/parameter_rows.csv    id, name, context, file, row, block, unit, placeholder, ledger_id
    evidence/tables/parameter_grades.csv  grade (A-D or none), grade_cap_reason, method
    evidence/tables/derivations.csv       method, function, evidence ids, args (value_low/central/high for most rows), reason
Values (low / central / high) are the values the model reads: the row of the params file named in parameter_rows.csv
(params/*.csv, params_smic/, params_ymtc/). Where the row lives in a config (file "config:configs/...") the values are the
derivation's args if it states them. For the main context the values are also checked against the canonical run's
params_used.csv (column matches_canonical_run).

Covers params/ (the model's rows), params_retal/ (the retaliation dollar step's rows; the model never reads them), params_smic/,
params_ymtc/ and config-held rows: every row of parameter_rows.csv. Column `table` names the folder.

Usage (from the repo root): python3 docs/methods/tools/params_appendix.py [--run runs/p6-4199c1bd08bb] [--out docs/methods/PARAMS_APPENDIX.csv]
"""

import argparse
import csv
import json
from pathlib import Path


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[3]))
    ap.add_argument("--run", default="runs/p6-4199c1bd08bb")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "PARAMS_APPENDIX.csv"))
    a = ap.parse_args()
    repo = Path(a.repo)
    tables = repo / "evidence" / "tables"
    rows = read(tables / "parameter_rows.csv")
    grades = {r["param_id"]: r for r in read(tables / "parameter_grades.csv")}
    derivs = {r["param_id"]: r for r in read(tables / "derivations.csv")}

    files: dict = {}

    def file_row(fname, name):
        if fname not in files:
            p = repo / fname
            files[fname] = {r["param"]: r for r in read(p)} if p.exists() else {}
        return files[fname].get(name)

    canon = {r["param"]: r for r in read(repo / a.run / "params_used.csv")} if (repo / a.run / "params_used.csv").exists() else {}

    cols = [
        "param_id",
        "name",
        "table",
        "context",
        "block",
        "value_low",
        "value_central",
        "value_high",
        "unit",
        "ranged",
        "grade",
        "grade_cap_reason",
        "method",
        "derivation_function",
        "evidence_ids",
        "n_evidence",
        "ledger_id",
        "placeholder",
        "file",
        "row",
        "values_source",
        "matches_canonical_run",
        "reason_first_300",
    ]
    out = []
    for r in rows:
        pid, name, ctx = r["param_id"], r["name"], r["context"]
        d, g = derivs.get(pid, {}), grades.get(pid, {})
        lo = mid = hi = ""
        src = ""
        fr = file_row(r["file"], name) if not r["file"].startswith("config:") else None
        if fr is not None:
            lo, mid, hi, src = fr["value_low"], fr["value_central"], fr["value_high"], r["file"]
        else:
            try:
                args = json.loads(d.get("args") or "{}")
            except json.JSONDecodeError:
                args = {}
            if "value_central" in args:
                lo, mid, hi, src = args.get("value_low", ""), args.get("value_central", ""), args.get("value_high", ""), "derivation args"
            else:
                src = "not stated (" + r["file"] + ")"
        try:
            # as model.core.ranged: a missing bound reads the central; ranged iff low < high
            lo_, hi_ = (lo if lo != "" else mid), (hi if hi != "" else mid)
            rng = "y" if lo_ != "" and hi_ != "" and float(lo_) < float(hi_) else "n"
        except ValueError:
            rng = "n"
        match = ""
        if ctx == "main" and r["file"].startswith("params/") and name in canon:
            c = canon[name]
            match = "y" if (c["value_low"], c["value_central"], c["value_high"]) == (lo, mid, hi) else "n"
        ev = [e for e in (d.get("evidence_ids") or "").split(";") if e]
        out.append(
            dict(
                param_id=pid,
                name=name,
                table=r["file"].split("/")[0].replace("config:configs", "config"),
                context=ctx,
                block=r["block"],
                value_low=lo,
                value_central=mid,
                value_high=hi,
                unit=r["unit"],
                ranged=rng,
                grade=g.get("grade", ""),
                grade_cap_reason=g.get("grade_cap_reason", ""),
                method=d.get("method", g.get("method", "")),
                derivation_function=d.get("function", ""),
                evidence_ids=";".join(ev),
                n_evidence=len(ev),
                ledger_id=r["ledger_id"],
                placeholder=r["placeholder"],
                file=r["file"],
                row=r["row"],
                values_source=src,
                matches_canonical_run=match,
                reason_first_300=(d.get("reason") or "").replace("\n", " ")[:300],
            )
        )
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)
    from collections import Counter

    print(f"{len(out)} rows -> {a.out}; by table:", dict(Counter(x["table"] for x in out)))
    for tb in ("params", "params_retal"):
        sel = [x for x in out if x["table"] == tb]
        print(f"{tb}: {len(sel)} rows, ranged {sum(x['ranged'] == 'y' for x in sel)}, grades", dict(Counter(x["grade"] for x in sel)))
    print("params/ rows not matching the canonical run's params_used.csv:", [x["name"] for x in out if x["matches_canonical_run"] == "n"][:20])


if __name__ == "__main__":
    main()
