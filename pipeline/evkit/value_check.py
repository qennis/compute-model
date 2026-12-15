"""Numbers not in their own quote: a worklist of evidence rows whose reported numbers their quote does not print.

For each evidence row with a quote and a number (value, low or high): does SOME declared scale
(`locate.DECLARED_SCALES`) make every reported number a number written in the quote (quote + quote_en)? evkit's strict
rules: exact numbers, no tolerance, one scale that must fit them all. Each row gets a status:

- `in quote`: a declared scale fits (the first that fits is given in `scale`);
- `derived`: no scale fits, but the row declares a derivation or depends_on (the id a correction supersedes, which ingest adds to
  depends_on, does not count: superseding a row does not explain its number);
- `absent`: neither. These are the worklist: the number has to be traced to where it comes from.

Quotes in brackets (``[table ...]``, the legacy record's placeholders) are skipped. Each row also says whether it is still in
force (no later row supersedes it) and which derivations name it, so a fix can be targeted.

Usage: python -m pipeline.evkit.value_check [--evidence evidence/tables/evidence.csv] [--derivations ...] [--out worklist.csv]
                                            [--all]  (--all keeps superseded rows; the default lists the evidence in force)
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import pandas as pd

from .locate import DECLARED_SCALES, value_in_quote

COLUMNS = ["evidence_id", "grade", "status", "scale", "value", "low", "high", "in_force", "derivations", "source_id", "quote"]


def _vals(r) -> list[float]:
    out = []
    for k in ("value", "low", "high"):
        try:
            v = float(r[k])
        except (ValueError, TypeError):
            continue
        if not math.isnan(v):
            out.append(v)
    return out


def superseded_ids(e: pd.DataFrame) -> set[str]:
    """Ids that a later row supersedes (the `supersedes` field ingest keeps in legacy_fields; build_db's evidence_current)."""
    out: set[str] = set()
    for lf in e.get("legacy_fields", pd.Series(dtype=str)):
        out |= _supersedes(lf)
    return out


def _supersedes(lf: str) -> set[str]:
    try:
        s = json.loads(lf).get("supersedes", "") if lf else ""
    except (ValueError, AttributeError):
        s = ""
    return {x.strip() for x in str(s).split(";") if x.strip()}


def declared_inputs(r) -> bool:
    """The row declares how its number was obtained: a derivation, or depends_on beyond the row it supersedes."""
    deps = {x.strip() for x in str(r.depends_on).split(";") if x.strip()} - _supersedes(r.get("legacy_fields", ""))
    return bool(str(r.derivation).strip() or deps)


def citing_derivations(d: pd.DataFrame | None) -> dict[str, list[str]]:
    """{evidence id: the parameters whose derivations cite it}."""
    out: dict[str, list[str]] = {}
    if d is None:
        return out
    for r in d.itertuples():
        for x in str(getattr(r, "evidence_ids", "")).split(";"):
            if x.strip():
                out.setdefault(x.strip(), []).append(r.param_id)
    return out


def classify(e: pd.DataFrame, d: pd.DataFrame | None = None, in_force_only: bool = True) -> pd.DataFrame:
    """Each quoted evidence row's status: in quote, derived or absent."""
    sup = superseded_ids(e)
    cites = citing_derivations(d)
    m = e[(e.quote != "") & ~e.quote.str.startswith("[")]
    rows = []
    for _, r in m.iterrows():
        vs = _vals(r)
        if not vs:
            continue
        in_force = r.evidence_id not in sup
        if in_force_only and not in_force:
            continue
        q = r.quote + " " + r.quote_en
        ok = [s for s in DECLARED_SCALES if value_in_quote(q, vs, s).status != "missing"]
        status = "in quote" if ok else ("derived" if declared_inputs(r) else "absent")
        rows.append(
            {
                "evidence_id": r.evidence_id,
                "grade": r.grade,
                "status": status,
                "scale": ok[0] if ok else "",
                "value": r.value,
                "low": r.low,
                "high": r.high,
                "in_force": in_force,
                "derivations": ";".join(sorted(set(cites.get(r.evidence_id, [])))),
                "source_id": r.source_id,
                "quote": r.quote[:200],
            }
        )
    return pd.DataFrame(rows, columns=COLUMNS)


def main(argv: list[str] | None = None) -> int:
    """Command line: write the numbers-not-in-quote worklist."""
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--evidence", default="evidence/tables/evidence.csv")
    p.add_argument("--derivations", default="evidence/tables/derivations.csv")
    p.add_argument("--out", default="")
    p.add_argument("--all", action="store_true", help="keep superseded rows (the kit trial's behaviour)")
    a = p.parse_args(argv)
    e = pd.read_csv(a.evidence, dtype=str, keep_default_na=False)
    d = pd.read_csv(a.derivations, dtype=str, keep_default_na=False) if Path(a.derivations).exists() else None
    out = classify(e, d, in_force_only=not a.all)
    if a.out:
        out[out.status == "absent"].to_csv(a.out, index=False)
    print(len(out), "rows with a quote and a number")
    print(pd.crosstab(out.grade, out.status, margins=True).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
