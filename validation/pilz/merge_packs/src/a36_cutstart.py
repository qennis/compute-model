"""Footnote A3.6 (cut-start draw) for the article pack: the 9 Dec pack carried it as a hand-appended paragraph (no generator in the
repo), so merge_text does not write it. Re-derive the export counts of the cut quarter (ndaa_fy27_final, every seed) and append the
paragraph to PACK/footnotes.txt if it is not there yet (idempotent; replaces an existing A3.6 paragraph).

usage: a36_cutstart.py QEXPORT PACK"""

import sys
from collections import Counter
from pathlib import Path

import numpy as np

QX, PACK = map(Path, sys.argv[1:3])
QLAB = {2: "2027Q3", 3: "2027Q4", 4: "2028Q1", 5: "2028Q2"}
c = Counter()
for f in sorted((QX / "ndaa_fy27_final").glob("s*.npz")):
    c.update(np.asarray(np.load(f)["cut"]).ravel().tolist())
if sorted(c) != sorted(QLAB):
    sys.exit(f"cut quarters {sorted(c)} are not 2027Q3-2028Q2 ({sorted(QLAB)}): rewrite the A3.6 text")
n = sum(c.values())
lo, hi = min(c.values()) / n, max(c.values()) / n
counts = " / ".join(f"{c[k]:,}" for k in sorted(QLAB))
text = ("A3.6 Cut-start draw. The parameter table's row scenario.cut_start_q (params/scenario.csv) describes the draw before the "
        "statutory floor; under D-RS-CUTSTART-01 (the default) the draw is conditioned on each run's enactment + 150 days, giving "
        f"starts 2027Q3-2028Q2 at about 25% each ({100 * lo:.0f}-{100 * hi:.0f}%; export counts {counts} of {n:,} runs).")
fn = PACK / "footnotes.txt"
lines = [ln for ln in fn.read_text().rstrip("\n").split("\n") if not ln.startswith("A3.6 ")]
while lines and not lines[-1].strip():
    lines.pop()
fn.write_text("\n".join(lines) + "\n\n" + text + "\n")
print(text)
