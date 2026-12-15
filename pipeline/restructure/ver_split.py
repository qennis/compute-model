"""D-RS-VER-04a 2-4: the debate's rulings, as superseding claims for pipeline.evidence.ingest --keep-superseded-labels.

Step 1 (claims_ver_split_1.csv):
  - PX1-P-023 / -024 / -026 / -027 superseded by interval rows (-v1: the same quote, uncertainty_type range, low and high, no
    central), and a derived row each (-d: the geometric mean sqrt(low x high), depends_on the interval row and PX1-P-022
    (Epoch's geometric-mean convention), grade B);
  - B3-J-028 re-quoted in pdftotext -layout order with the note mark dropped (the debate's quote, p.111).
Step 2 (claims_ver_split_2.csv), after step 1 is ingested: the in-force rows whose depends_on named the old ids for the central
  point at the -d rows instead (PX1-P-214-g1, -215..218-g1, PX1-P-235, PX1-P-030..034; PX1-P-211..213-g1 also drop PX1-P-027:
  no B300 rows before 2025-04); a depends_on id since superseded is written as its row in force, as ingest requires.

Usage: python -m pipeline.restructure.ver_split --store evidence/evkit/store --step 1|2
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence" / "provenance" / "restructure" / "VER"
SPLIT = {"PX1-P-023": "12247", "PX1-P-024": "29580", "PX1-P-026": "37229", "PX1-P-027": "43151"}
NO_B300 = ("PX1-P-211-g1", "PX1-P-212-g1", "PX1-P-213-g1")  # drop PX1-P-027: no B300 rows before 2025-04
DEPENDENTS = (
    "PX1-P-030",
    "PX1-P-031",
    "PX1-P-032",
    "PX1-P-033",
    "PX1-P-034",
    "PX1-P-211-g1",
    "PX1-P-212-g1",
    "PX1-P-213-g1",
    "PX1-P-214-g1",
    "PX1-P-215-g1",
    "PX1-P-216-g1",
    "PX1-P-217-g1",
    "PX1-P-218-g1",
    "PX1-P-235",
)
B3_J_028 = (
    "新規装置およびポストセールス他 新規装置 （注）２ 386,252 27,753 37,037 7,599 458,643 5,898 464,541 ポストセールス他 99,092 "
    "29,594 3,434 6,866 138,986 2,220 141,206"
)
NOTE = "Under D-RS-VER-04a (main's ruling via debate): "


def _next(B, eid: str, suffix: str = "v") -> str:
    n = 1
    while f"{eid}-{suffix}{n}" in B.ids:
        n += 1
    return f"{eid}-{suffix}{n}"


def step1(B) -> list[dict]:
    """Interval rows for the split rows (central dropped)."""
    out = []
    for eid, central in SPLIT.items():
        c = B.as_claim(eid)
        lo, hi = float(c["low"]), float(c["high"])
        assert f"{math.sqrt(lo * hi):.0f}" == central, (eid, math.sqrt(lo * hi))
        ivid = _next(B, eid)
        iv = dict(
            c,
            claim_id=ivid,
            supersedes=eid,
            labels_from=eid,
            verifier_status="unverified",
            value="",
            uncertainty_type="range",
            notes=(
                c["notes"] + " " + NOTE + f"the interval only; the central {central} was the lane's geometric mean, not a quote value, and moves to {eid}-d."
            ).strip(),
        )
        d = dict(
            c,
            claim_id=f"{eid}-d",
            supersedes="",
            labels_from=eid,
            verifier_status="unverified",
            value=central,
            low="",
            high="",
            uncertainty_type="point",
            grade="B",
            depends_on=f"{ivid};PX1-P-022",
            derivation=f"sqrt(low x high) of {eid} ({c['low']} x {c['high']}) = {central} (Epoch's geometric-mean convention, cf. PX1-P-022)",
            notes=NOTE + f"the derived central of {eid}'s interval, as Epoch's price tables state theirs (geometric mean).",
        )
        out += [iv, d]
    c = B.as_claim("B3-J-028")
    out.append(
        dict(
            c,
            claim_id=_next(B, "B3-J-028"),
            supersedes="B3-J-028",
            labels_from="B3-J-028",
            verifier_status="unverified",
            quote=B3_J_028,
            page_or_figure=(
                "有価証券報告書 (Yuho) FY2026/03, p.111 (収益認識関係: ポストセールス他 row; quote in "
                "pdftotext -layout order, the （注）２ mark after the row dropped as a mark)"
            ),
            notes=(
                c["notes"] + " " + NOTE + "an extraction-order artefact (the note mark's place differs between extractors); re-quoted in -layout order."
            ).strip(),
        )
    )
    return out


def step2(B) -> list[dict]:
    """Derived rows: the geometric mean of each interval."""
    from pipeline.evidence.inforce import resolve, steps

    step = steps(B.E) if hasattr(B, "E") else steps(B.Ei.reset_index())
    out = []
    for eid in DEPENDENTS:
        c = B.as_claim(eid)
        deps = [d for d in c["depends_on"].split(";") if d]
        new = []
        for d in deps:
            if d == "PX1-P-027" and eid in NO_B300:
                continue
            if d in SPLIT:
                new.append(f"{d}-d")  # the interval rows stay reached through the -d rows
            else:
                new += resolve(d, step)  # ingest: depends_on names the rows in force (PX1-P-201 -> -201-g1)
        if [x for x in new if x not in deps] == [] and len(new) == len(deps):
            continue
        out.append(
            dict(
                c,
                claim_id=_next(B, eid),
                supersedes=eid,
                labels_from=eid,
                verifier_status="unverified",
                depends_on=";".join(dict.fromkeys(new)),
                notes=(
                    c["notes"]
                    + " "
                    + NOTE
                    + "depends_on points at the derived geometric-mean rows (-d)"
                    + ("; PX1-P-027 dropped (no B300 rows before 2025-04)" if eid in NO_B300 else "")
                    + "."
                ).strip(),
            )
        )
    return out


def main() -> None:
    """Write the split's claims."""
    from pipeline.restructure.stg_ingest import TEMPLATE
    from pipeline.restructure.stg_round2 import Builder

    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--step", type=int, choices=[1, 2], required=True)
    a = ap.parse_args()
    B = Builder(Path(a.store))
    rows = step1(B) if a.step == 1 else step2(B)
    for c in rows:
        src = c["labels_from"]
        lf = json.loads(B.Ei.loc[src, "legacy_fields"] or "{}")
        c["corpus_sha256"] = lf.get("corpus_sha256", "")
        if c.get("capture_id"):
            B.ensure_capture(c["capture_id"])
    path = OUT / f"claims_ver_split_{a.step}.csv"
    pd.DataFrame(rows, columns=TEMPLATE + ["capture_id", "capture_id_hand_attached", "labels_from", "corpus_sha256"]).to_csv(
        path, index=False, quoting=csv.QUOTE_NONNUMERIC
    )
    print(len(rows), "claims ->", path.relative_to(ROOT))


if __name__ == "__main__":
    main()
