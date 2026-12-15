"""D-RS-HYG-02a: write MD_DATA_VIOLATIONS.csv, the .md citations in force that tests/test_no_md_data.py records (code modules and
rows), and print the counts. Run from the worktree root: python validation/restructure/hygiene/md_violations.py
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
import test_no_md_data as T  # noqa: E402

rows = [
    dict(**{"class": "code"}, id=m, md_paths="; ".join(sorted(v for f, v in T.md_literals() if f == m)), note=why)
    for m, why in sorted(T.VIOLATION_MODULES.items())
]
V = T.row_violations()
for cls in T.ROW_CLASSES:
    rows += [dict(**{"class": cls}, id=k, md_paths=v, note="") for k, v in sorted(V[cls].items())]
with open(T.BASELINE, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["class", "id", "md_paths", "note"], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print("code", len(T.VIOLATION_MODULES), {c: len(V[c]) for c in T.ROW_CLASSES})
