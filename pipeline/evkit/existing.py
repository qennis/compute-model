"""A parameter's existing graded evidence for evkit's range rule, from the project's tables.

`evkit propose` alone runs the range rule on a campaign's new claims only. In MATCH it also passes, as `existing=`, the evidence
rows the parameter's derivation names (evidence/tables/derivations.csv, `evidence_ids`), so a new claim cannot quietly overrule
what justified the current range. Each row becomes a GradedClaim with its grade (evidence.csv), its independence key from its
document (the same key evkit gives a new claim from that document, so one document is one source) and its own numbers.

Its numbers are the evidence's, not necessarily the parameter's: a derivation may convert them (a percent into a share, a count
into a rate) or only use them to inform a judgement. A row is used only when its numbers lie inside the parameter's current
range, which is where a row the derivation adopts on the parameter's own scale must lie; every other row is listed as not used,
for a person to compare with the proposal by hand. Rows without a grade or without numbers are listed the same way.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .hillclimb import GradedClaim, source_key


def _num(x: str) -> float | None:
    try:
        return float(x) if str(x).strip() else None
    except ValueError:
        return None


def existing_claims(
    param: str, cur_low: float, cur_high: float, tables: Path, derivations: pd.DataFrame | None = None, evidence: pd.DataFrame | None = None
) -> tuple[list[GradedClaim], list[str]]:
    """(the derivation's evidence as GradedClaims on the parameter's scale, '<id>: <why not used>' for the rest)."""
    d = derivations if derivations is not None else pd.read_csv(Path(tables) / "derivations.csv", dtype=str, keep_default_na=False)
    e = evidence if evidence is not None else pd.read_csv(Path(tables) / "evidence.csv", dtype=str, keep_default_na=False)
    row = d[d.param_id == param]
    if row.empty:
        return [], [f"{param}: no derivation"]
    ids = [x.strip() for x in row.iloc[0].evidence_ids.split(";") if x.strip()]
    rows = e.drop_duplicates("evidence_id").set_index("evidence_id")
    lo_ok, hi_ok = min(cur_low, cur_high), max(cur_low, cur_high)
    tol = 1e-9 * max(1.0, abs(lo_ok), abs(hi_ok))
    used: list[GradedClaim] = []
    unused: list[str] = []
    for i in ids:
        if i not in rows.index:
            unused.append(f"{i}: not in evidence.csv")
            continue
        r = rows.loc[i]
        if r.grade not in ("A", "B", "C", "D"):
            unused.append(f"{i}: no grade")
            continue
        lo, hi, v = _num(r.low), _num(r.high), _num(r.value)
        lo, hi = (lo, hi) if lo is not None and hi is not None else (v, v) if v is not None else (None, None)
        if lo is None or hi is None:
            unused.append(f"{i}: no numbers")
            continue
        if not (lo_ok - tol <= lo <= hi_ok + tol and lo_ok - tol <= hi <= hi_ok + tol):
            unused.append(f"{i}: {lo:g}-{hi:g} {r.unit or r.unit_text} is outside the range (another scale, or what the derivation set aside)")
            continue
        key = source_key(r.url, "") if r.url.strip() else f"src:{r.source_id or i}"
        aliases = (f"src:{r.source_id}",) if r.url.strip() and str(r.source_id).strip() else ()  # one source row is one source
        used.append(GradedClaim(f"existing:{i}", r.grade, min(lo, hi), max(lo, hi), key, r.grade == "A", aliases))
    return used, unused
