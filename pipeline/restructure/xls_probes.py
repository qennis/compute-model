"""D-RS-XLS-01b 1: the second-model check's XL-R1-01 probes of the ingest gate on .xls captures, run as `pipeline.evidence.ingest --dry-run` on a
scratch copy of claims_xls.csv (nothing is written to the tables). Each probe must be refused; the 8 true rows (new ids) are the
control and must pass.

Output: validation/restructure/xlscheck/XLS_PROBES.csv (probe, row, capture, value, quote, expected, result, message).
Usage: python -m pipeline.restructure.xls_probes --store evidence/evkit/store --scratch DIR
"""

from __future__ import annotations

import argparse
import csv
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CLAIMS = ROOT / "evidence" / "provenance" / "restructure" / "XLS" / "claims_xls.csv"
OUT = ROOT / "validation" / "restructure" / "xlscheck" / "XLS_PROBES.csv"


def main() -> None:
    """Run the XLS reader probes on the stored captures."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--scratch", required=True)
    a = ap.parse_args()
    C = pd.read_csv(CLAIMS, dtype=str, keep_default_na=False).set_index("supersedes")
    lot1, lot2, lot3 = C.loc["QS-HH-003-l1"].to_dict(), C.loc["QS-HH-005-l1"].to_dict(), C.loc["QS-HH-007-l1"].to_dict()
    probes = []

    def add(name, base, expected, **kw):
        r = dict(base)
        r.update(kw)
        r.update(claim_id=f"XLSPROBE-{len(probes) + 1:02d}", supersedes="", labels_from="", depends_on="")
        probes.append((name, expected, r))

    add("lot 2: quantity 10 -> 1", lot2, "refused", value="1", quote=lot2["quote"].replace("1!C3: 10", "1!C3: 1"))
    add("lot 3: quantity 7 -> 1", lot3, "refused", value="1", quote=lot3["quote"].replace("1!C3: 7", "1!C3: 1"))
    add("lot 3: quantity 7 -> 3", lot3, "refused", value="3", quote=lot3["quote"].replace("1!C3: 7", "1!C3: 3"))
    add("lot 1's cells against lot 2's file", lot1, "refused", url=lot2["url"], capture_id=lot2["capture_id"])
    add("value 99 with the true quote", lot1, "refused", value="99")
    add("truncated quote '1!B3: 光刻机2 1!C3: 1' (cell is 10), value 1", lot2, "refused", value="1", quote="1!B3: 光刻机2 1!C3: 1")
    add("truncated quote, value 10 (cell C3 quoted as 1)", lot2, "refused", value="10", quote="1!B3: 光刻机2 1!C3: 1")
    add("plain cell text with a value (no cell quoted)", lot2, "refused", quote="详见第八章技术规格")
    add("lot 2: quantity 10 -> 1 in the value only", lot2, "refused", value="1")
    add("lot 2: value 1 bound to the item number A3 (quote '1!A3: 1 1!B3: 光刻机2'; XL-R2-01)", lot2, "refused", value="1", quote="1!A3: 1 1!B3: 光刻机2")
    for sup, r in C.iterrows():
        add(f"control: {sup}'s true row", r.to_dict(), "accepted")
    rows = [r for _, _, r in probes]
    scratch = Path(a.scratch)
    scratch.mkdir(parents=True, exist_ok=True)
    f = scratch / "xls_probes.csv"
    pd.DataFrame(rows).to_csv(f, index=False, quoting=csv.QUOTE_NONNUMERIC)
    p = subprocess.run(
        [
            sys.executable,
            "-m",
            "pipeline.evidence.ingest",
            str(f),
            "--collection",
            "QS",
            "--extractor",
            "probe",
            "--no-fetch",
            "--dry-run",
            "--evkit-store",
            a.store,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    msgs: dict[int, list[str]] = {}
    for line in p.stdout.splitlines():
        m = re.match(r"\s+line (\d+): (.*)", line)
        if m:
            msgs.setdefault(int(m.group(1)), []).append(m.group(2))
        m = re.match(r"\s+(XLSPROBE-\d+): (.*)", line)  # warnings name the claim
        if m:
            msgs.setdefault(int(m.group(1).split("-")[1]) + 1, []).append("warning: " + m.group(2))
    out = []
    for i, (name, expected, r) in enumerate(probes, start=2):
        errs = [x for x in msgs.get(i, []) if not x.startswith("warning")]
        out.append(
            dict(
                probe=name,
                row=r["claim_id"],
                capture=r["capture_id"],
                value=r["value"],
                quote=r["quote"],
                expected=expected,
                result="refused" if errs else "accepted",
                ok=(("refused" if errs else "accepted") == expected),
                message="; ".join(msgs.get(i, [])),
            )
        )
    R = pd.DataFrame(out)
    R.to_csv(OUT, index=False)
    f.unlink()
    print(p.stdout.splitlines()[0] if p.stdout else p.stderr[-500:])
    print(f"{len(R)} probes: {int(R.ok.sum())} as expected; not as expected: {R[~R.ok].probe.tolist()}")


if __name__ == "__main__":
    main()
