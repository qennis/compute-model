"""Audit sample of the evidence table: a random sample, stratified by grade, re-checked by someone other than the original verifier
against the archived sources (protocol: docs/validation/audit_protocol.md).

- `draw`: sample 15 rows from each stratum (grades A, B, C, D, and ungraded) among rows that cite a source, with a fixed seed, and
  write validation/audit/sample.csv with everything the auditor needs (the claim, its locator and quote, the source, the archived
  copy, the saved research excerpt if any, and the automatic quote check), plus an empty verdicts file to fill in.
- `score`: read validation/audit/verdicts.csv and report the error rate (minor + major over verifiable rows) and the major-error
  rate, with Wilson 95% intervals, overall (weighted by stratum size) and by stratum -> validation/audit/results.csv.

The fresh audit of the evidence the census did not check, after its corrections: `draw --out validation/audit_phase7
--seed 20261017 --exclude validation/census/rows.csv validation/audit/sample.csv` samples only current rows (no later row supersedes
them) outside the excluded lists and outside the correction collections (AUD7, CEN7), and `score --dir` scores it.

Usage: python -m pipeline.validation.audit_sample draw [--out DIR --seed N --exclude CSV ...] | score [--dir DIR]
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "validation" / "audit"
PER_STRATUM = 15
SEED = 20261016
VERDICTS = ["correct", "minor error", "major error", "unverifiable"]


def draw(out: Path = AUDIT, seed: int = SEED, exclude: tuple[str, ...] = ()) -> None:
    """Draw the stratified audit sample of evidence rows and write it with an empty verdicts file."""
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    E = E[
        (E.source_id != "")
        & (E.origin != "derived table row")
        & ~E.verification_status.isin(["rejected", "retracted", "superseded (side-ledger version; the combined ledger's row is current)"])
    ]
    if exclude:  # current rows only, outside the excluded lists and the correction collections
        from .census import superseded_by

        gone = set(superseded_by(pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)))
        for f in exclude:
            gone |= set(pd.read_csv(ROOT / f, dtype=str, keep_default_na=False).evidence_id)
        E = E[~E.evidence_id.isin(gone) & ~E.collection.isin(["AUD7", "CEN7"])]
    E["stratum"] = E.grade.replace("", "ungraded")
    man = pd.read_csv(ROOT / "raw" / "manifests" / "sources.csv", dtype=str, keep_default_na=False).set_index("source_id")
    src = pd.read_csv(ROOT / "evidence" / "tables" / "sources.csv", dtype=str, keep_default_na=False).set_index("source_id")
    qc_path = ROOT / "build" / "quote_checks.csv"
    qc = pd.read_csv(qc_path, dtype=str, keep_default_na=False).set_index("evidence_id") if qc_path.exists() else pd.DataFrame()
    excerpts = {p.stem: str(p.relative_to(ROOT)) for p in (ROOT / "raw" / "legacy" / "research_excerpts").glob("**/*.txt")}
    picks = []
    for _stratum, g in E.groupby("stratum"):
        picks.append(g.sample(min(PER_STRATUM, len(g)), random_state=seed).assign(stratum_size=len(g)))
    S = pd.concat(picks)
    rows: list[dict[str, Any]] = []
    for r in S.itertuples():
        lf = json.loads(r.legacy_fields)
        a = man.loc[r.source_id] if r.source_id in man.index else None
        rows.append(
            dict(
                audit_id=f"AUD-{len(rows) + 1:03d}",
                evidence_id=r.evidence_id,
                stratum=r.stratum,
                stratum_size=r.stratum_size,
                origin=r.origin,
                collection=r.collection,
                item=r.item,
                quantity=r.quantity,
                value_text=r.value_text,
                unit_text=r.unit_text,
                as_of=r.as_of,
                quote=r.quote,
                quote_en=r.quote_en,
                locator=r.locator,
                grade_text=r.grade_text,
                notes=r.notes[:600],
                source_title=src.loc[r.source_id, "title"] if r.source_id in src.index else r.source_title,
                source_url=src.loc[r.source_id, "url"] if r.source_id in src.index else r.url,
                archived_copy=(a["archive_path"] if a is not None else ""),
                access_status=(a["access_status"] if a is not None else "not fetched (title-only or local source)"),
                research_excerpt=excerpts.get(lf.get("cand_id", ""), ""),
                automatic_quote_check=qc.loc[r.evidence_id, "status"] if r.evidence_id in qc.index else "",
            )
        )
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "sample.csv", index=False)
    pd.DataFrame(
        [dict(audit_id=r["audit_id"], evidence_id=r["evidence_id"], verdict="", what_was_checked="", finding="", corrected_value="", auditor="") for r in rows]
    ).to_csv(out / "verdicts_template.csv", index=False)
    print(len(rows), "rows sampled ->", (out / "sample.csv").relative_to(ROOT), pd.DataFrame(rows).stratum.value_counts().to_dict())


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for k successes in n trials."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def score(audit: Path = AUDIT) -> None:
    """Score the filled-in verdicts: error rates by stratum with Wilson intervals."""
    S = pd.read_csv(audit / "sample.csv", dtype=str, keep_default_na=False)
    V = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in sorted(audit.glob("verdicts*.csv")) if f.name != "verdicts_template.csv"])
    bad = set(V.verdict) - set(VERDICTS)
    assert not bad, f"unknown verdicts: {bad}"
    M = S.merge(V[["audit_id", "verdict"]], on="audit_id")
    rows = []
    for stratum, g in list(M.groupby("stratum")) + [("all (unweighted)", M)]:
        ver = g[g.verdict != "unverifiable"]
        k_any = int(ver.verdict.isin(["minor error", "major error"]).sum())
        k_major = int((ver.verdict == "major error").sum())
        lo, hi = wilson(k_any, len(ver))
        mlo, mhi = wilson(k_major, len(ver))
        rows.append(
            dict(
                stratum=stratum,
                sampled=len(g),
                verifiable=len(ver),
                unverifiable=int((g.verdict == "unverifiable").sum()),
                errors=k_any,
                error_rate=k_any / len(ver) if len(ver) else float("nan"),
                error_rate_ci95=f"{lo:.2f}-{hi:.2f}",
                major_errors=k_major,
                major_error_rate=k_major / len(ver) if len(ver) else float("nan"),
                major_ci95=f"{mlo:.2f}-{mhi:.2f}",
                stratum_size=int(g.stratum_size.iloc[0]) if stratum != "all (unweighted)" else int(S.drop_duplicates("stratum").stratum_size.astype(int).sum()),
            )
        )
    R = pd.DataFrame(rows)
    st = R[R.stratum != "all (unweighted)"]
    w = st.stratum_size / st.stratum_size.sum()
    R.loc[len(R)] = dict(
        stratum="all (weighted by stratum size)",
        sampled=int(st.sampled.sum()),
        verifiable=int(st.verifiable.sum()),
        unverifiable=int(st.unverifiable.sum()),
        errors=int(st.errors.sum()),
        error_rate=float((w * st.error_rate.fillna(0)).sum()),
        error_rate_ci95="",
        major_errors=int(st.major_errors.sum()),
        major_error_rate=float((w * st.major_error_rate.fillna(0)).sum()),
        major_ci95="",
        stratum_size=int(st.stratum_size.sum()),
    )
    R.to_csv(audit / "results.csv", index=False)
    print(R.to_string())


def main() -> None:
    """Command line: draw the audit sample or score its verdicts."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["draw", "score"])
    ap.add_argument("--out", default=str(AUDIT.relative_to(ROOT)), help="draw: the sample's folder")
    ap.add_argument("--dir", default=str(AUDIT.relative_to(ROOT)), help="score: the audit's folder")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--exclude", nargs="*", default=[], help="CSV files whose evidence_id rows are not sampled")
    a = ap.parse_args()
    if a.cmd == "draw":
        draw(ROOT / a.out, a.seed, tuple(a.exclude))
    else:
        score(ROOT / a.dir)


if __name__ == "__main__":
    main()
