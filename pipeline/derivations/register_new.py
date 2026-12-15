"""Register new parameters from a verified research block (D-HC-70).

`apply_rederive` changes parameters that already exist; a proposal for an id that is not in the tables is logged there as "no such
parameter". This script is its counterpart for new ids. It reads a harvest file that names each new parameter, its file and block,
its unit and note, and where its derivation comes from:

- `source` = "<TAG>:<proposal param_id>": the derivation is the block's verified proposal
  (evidence/provenance/hillclimb/rederive/<TAG>/proposals.csv), or the verifier's amended version (verdicts.csv) when the verdict
  is "amend". A rejected or unverified proposal is refused.
- `source` = "direct": the harvest row itself carries method, function, evidence_ids, args and reason (a direct derivation,
  e.g. a judgement row the auditor checks).

Every derivation is evaluated with the method's own checks (pipeline.derivations.methods.call) against the ingested evidence table
before anything is written; a row whose derivation fails, whose evidence ids are not ingested, or whose id already exists is not
written, and the run says why. There is no range rule (there is no earlier value), and the reason says "new row". Rows are appended
to evidence/tables/parameter_rows.csv and derivations.csv, numbered after the last row of their file. Then run
`python -m pipeline.derivations.generate --write`.

Harvest columns: param_id, name (default: param_id), context (default "main"), file, block, unit, placeholder (y/n), ledger_id, note,
source, and for direct rows method, function, evidence_ids, args, reason.

Usage: python -m pipeline.derivations.register_new <harvest.csv> [--dry-run]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import pandas as pd

from .apply_rederive import method_label
from .generate import TABLES, load
from .methods import call

ROOT = Path(__file__).resolve().parents[2]
REDERIVE = ROOT / "evidence" / "provenance" / "hillclimb" / "rederive"
ROW_COLUMNS = ["param_id", "name", "context", "file", "row", "block", "unit", "placeholder", "ledger_id", "note", "yaml_token"]
DER_COLUMNS = ["param_id", "method", "function", "evidence_ids", "args", "reason"]


def source_derivation(source: str, rederive: Path = REDERIVE) -> dict:
    """The verified derivation a harvest row points at: the verifier's amended row if amended, else the accepted proposal."""
    tag, pid = source.split(":", 1)
    base = rederive / tag
    P = pd.read_csv(base / "proposals.csv", dtype=str, keep_default_na=False)
    V = pd.read_csv(base / "verdicts.csv", dtype=str, keep_default_na=False)
    p = P[P.param_id.str.strip() == pid]
    if p.empty:
        raise KeyError(f"{source}: no such proposal")
    v = V[V.param_id.str.strip() == pid]
    if v.empty:
        raise ValueError(f"{source}: proposal has no verdict (unverified)")
    v = v.iloc[-1]
    verdict = v["verdict"].strip().lower()
    if verdict not in ("accept", "amend"):
        raise ValueError(f"{source}: verdict is {verdict!r}")
    src = v if verdict == "amend" else p.iloc[-1]
    note = v.get("notes", "").strip()
    return dict(
        method=src["proposed_method"].strip(),
        function=src["function"].strip(),
        evidence_ids=src["evidence_ids"].strip(),
        args=src["args"].strip() or "{}",
        reason=src["reason"].strip(),
        provenance=f"from {tag} proposal {pid}, verifier: {verdict}" + (f" ({note})" if note else ""),
    )


def build(harvest: pd.DataFrame, rows: pd.DataFrame, der: pd.DataFrame, ctx, rederive: Path = REDERIVE) -> tuple[list, list, list]:
    """(new parameter rows, new derivation rows, log). Pure: writes nothing."""
    existing = set(rows.param_id) | set(der.param_id)
    next_row = rows.assign(r=pd.to_numeric(rows.row, errors="coerce")).groupby("file").r.max().fillna(0).astype(int).to_dict()
    new_rows, new_der, log, seen = [], [], [], set()
    for h in harvest.to_dict("records"):
        pid = h["param_id"].strip()
        try:
            if not pid or pid in existing or pid in seen:
                raise ValueError("id is empty, already in the tables, or repeated in the harvest")
            if not h.get("file", "").strip() or not h.get("block", "").strip() or not h.get("unit", "").strip():
                raise ValueError("file, block and unit are required")
            src = h.get("source", "").strip()
            if src == "direct":
                d = dict(
                    method=h["method"].strip(),
                    function=h["function"].strip(),
                    evidence_ids=h.get("evidence_ids", "").strip(),
                    args=h.get("args", "").strip() or "{}",
                    reason=h["reason"].strip(),
                    provenance="the lead's direct derivation",
                )
            elif ":" in src:
                d = source_derivation(src, rederive)
            else:
                raise ValueError(f"source {src!r} is neither 'direct' nor '<TAG>:<param_id>'")
            function = d["function"] if ":" in d["function"] else f"pipeline.derivations.methods:{d['function']}"
            ids = [i.strip() for i in d["evidence_ids"].split(";") if i.strip()]
            json.loads(d["args"])
            missing = [i for i in ids if i not in ctx.evidence]
            if missing:
                raise KeyError(f"evidence ids not ingested: {missing}")
            if not d["reason"]:
                raise ValueError("empty reason")
            vals = call(function, ctx, ids, d["args"])
        except Exception as e:  # noqa: BLE001 - every failure is logged, nothing is written for that row
            log.append(dict(param_id=pid, status="not registered", why=str(e)[:400]))
            continue
        f = h["file"].strip()
        next_row[f] = next_row.get(f, 0) + 1
        seen.add(pid)
        new_rows.append(
            dict(
                param_id=pid,
                name=h.get("name", "").strip() or pid,
                context=h.get("context", "").strip() or "main",
                file=f,
                row=str(next_row[f]),
                block=h["block"].strip(),
                unit=h["unit"].strip(),
                placeholder=h.get("placeholder", "").strip() or "n",
                ledger_id=h.get("ledger_id", "").strip(),
                note=h.get("note", "").strip(),
                yaml_token="",
            )
        )
        new_der.append(
            dict(
                param_id=pid,
                method=method_label(d["method"], function),
                function=function,
                evidence_ids=";".join(ids),
                args=d["args"],
                reason=d["reason"] + f" [new row, retaliation build S3 (D-HC-70): {d['provenance']}]",
            )
        )
        log.append(dict(param_id=pid, status="registered", why="|".join(vals)))
    return new_rows, new_der, log


def main(argv: list[str] | None = None) -> int:
    """Register a harvest's new parameter rows and their derivations (--dry-run writes nothing)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("harvest")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    harvest = pd.read_csv(a.harvest, dtype=str, keep_default_na=False)
    rows, der, ctx = load()
    new_rows, new_der, log = build(harvest, rows, der, ctx)
    n = len(new_rows)
    print(f"{a.harvest}: {n} registered, {len(log) - n} not registered")
    for x in log:
        if x["status"] != "registered":
            print(f"  {x['param_id']}: {x['why'][:200]}")
    if a.dry_run or not n:
        return 0 if n == len(log) else 1
    R = pd.read_csv(TABLES / "parameter_rows.csv", dtype=str, keep_default_na=False)
    D = pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False)
    pd.concat([R, pd.DataFrame(new_rows)[ROW_COLUMNS]]).to_csv(TABLES / "parameter_rows.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    pd.concat([D, pd.DataFrame(new_der)[DER_COLUMNS]]).to_csv(TABLES / "derivations.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    pd.DataFrame(log).to_csv(Path(a.harvest).with_suffix(".log.csv"), index=False)
    return 0 if n == len(log) else 1


if __name__ == "__main__":
    sys.exit(main())
