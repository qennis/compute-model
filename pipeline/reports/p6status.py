"""Complete the phase-6 status draft with the Sobol table it was waiting for (one-off).

Phase 6 wrote its status section for docs/RUNLOG.md (recovered verbatim: DRAFT,
archive/recovered_scratchpad/43544470-ca20-4d43-a359-2d5b210f8d7c/p6status.md) while its canonical run's Sobol step was still to
come, with the placeholders SOBOL_PENDING and CAFFEINATE_PENDING; the step never finished and the section was never appended. This
writes docs/reorg/p6status_completed.md: the draft unchanged except that SOBOL_PENDING becomes the top 10 parameters by total-order
index from a run that completed the step (default: the canonical run), and the caffeinate line is dropped. docs/RUNLOG.md is not
touched.

Usage: python -m pipeline.reports.p6status [--run runs/<id>]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DRAFT = ROOT / "archive" / "recovered_scratchpad" / "43544470-ca20-4d43-a359-2d5b210f8d7c" / "p6status.md"


def main() -> None:
    """Write docs/reorg/p6status_completed.md: the phase-6 draft with its Sobol table filled in."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="")
    a = ap.parse_args()
    if a.run:
        run = (ROOT / a.run).resolve()
    else:
        con = duckdb.connect(str(ROOT / "evidence" / "match.duckdb"), read_only=True)
        ids = con.execute("SELECT run_id FROM canonical_run").df().run_id.tolist()
        con.close()
        run = ROOT / "runs" / ids[0]
    so = pd.read_csv(run / "p6_sobol.csv")
    nn = pd.read_csv(run / "narrow_next.csv")
    outputs = list(so.output.drop_duplicates())
    head = outputs[0]
    cols = [o for o in outputs if o in nn.columns][:4]
    top = nn.sort_values(head, ascending=False).head(10)
    n_params = len(so.param.unique())
    # The text below is kept as the record wrote it: it names RANGE_AUDIT.csv, REORG_STATUS.md and RUNLOG.md by their paths at the
    # time (archive/PATH_MAPPING.csv gives where each is now).
    lines = [
        f"Total-order Sobol indices from `{run.relative_to(ROOT)}/p6_sobol.csv` (Saltelli, 1,024 base samples, seed 1; {n_params} parameters: the top 15 of "
        "every outcome by Morris mu*, plus the common factors and correlations), top 10 by the first outcome, with evidence grades "
        "(`narrow_next.csv`: the model's own grade, from the pair-ledger ids in each params row, as in `RANGE_AUDIT.csv`; the evidence "
        "database grades a parameter from its derivation's evidence rows instead, and the two differ for many parameters: REORG_STATUS.md, "
        "question 11). *Filled in by the reorganisation from the pipeline's run of the same command; the rest of this section is the "
        "phase-6 session's draft, unchanged.*",
        "",
        "| Parameter | " + " | ".join(cols) + " | Grade |",
        "|---|" + "---|" * len(cols) + "---|",
    ]
    for _, r in top.iterrows():
        grade = r["evidence_grade"] if isinstance(r.get("evidence_grade"), str) and r["evidence_grade"] else "none"
        lines.append(f"| `{r['param']}` | " + " | ".join(f"{float(r[c]):.3f}" for c in cols) + f" | {grade} |")
    text = DRAFT.read_text()
    assert "SOBOL_PENDING" in text
    text = text.replace("SOBOL_PENDING", "\n".join(lines))
    text = "\n".join(line for line in text.splitlines() if line.strip() != "CAFFEINATE_PENDING") + "\n"
    note = (
        "<!-- The phase-6 session's status draft for RUNLOG.md (recovered from its transcript), completed by "
        "`python -m pipeline.reports.p6status` with the Sobol table from a run that finished the step. Not appended to RUNLOG.md. -->\n"
    )
    out = ROOT / "docs" / "reorg" / "p6status_completed.md"
    out.write_text(note + text)
    print("written:", out.relative_to(ROOT), "from", run.relative_to(ROOT))


if __name__ == "__main__":
    main()
