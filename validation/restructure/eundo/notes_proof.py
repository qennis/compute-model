"""D-RS-EUNDO-01e: every params*/*.csv row (and parameter_grades.csv) compared before and after the note-only change:
all columns but `note` must be identical, row by row. Before = the given directory (a copy taken before the change) or a commit
(git show). Writes validation/restructure/eundo/EUNDO_NOTES_PROOF.csv. Usage: python notes_proof.py <before-dir-or-commit>"""

import io
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
ref = sys.argv[1]
files = subprocess.check_output(["git", "ls-files", "params*/*.csv", "evidence/tables/parameter_grades.csv"], cwd=ROOT, text=True).split()


def before(f):
    """The 'before' version of a CSV, from a directory or a commit."""
    if Path(ref).is_dir():
        return pd.read_csv(Path(ref) / f, dtype=str, keep_default_na=False)
    return pd.read_csv(io.StringIO(subprocess.check_output(["git", "show", f"{ref}:{f}"], cwd=ROOT, text=True)), dtype=str, keep_default_na=False)


out = []
for f in files:
    a, b = before(f), pd.read_csv(ROOT / f, dtype=str, keep_default_na=False)
    same_shape = list(a.columns) == list(b.columns) and len(a) == len(b)
    cols = [c for c in a.columns if c != "note"]
    diff_vals = int((a[cols] != b[cols]).any(axis=1).sum()) if same_shape else -1
    diff_note = int((a["note"] != b["note"]).sum()) if same_shape and "note" in a.columns else 0
    out.append(dict(file=f, rows=len(b), columns_compared=";".join(cols), rows_value_diff=diff_vals, rows_note_diff=diff_note))
d = pd.DataFrame(out)
d.to_csv(ROOT / "validation/restructure/eundo/EUNDO_NOTES_PROOF.csv", index=False)
print(d[["file", "rows", "rows_value_diff", "rows_note_diff"]][(d.rows_value_diff != 0) | (d.rows_note_diff != 0)].to_string(index=False))
print("files", len(d), "rows", int(d.rows.sum()), "value-diff rows", int(d.rows_value_diff.sum()), "note-diff rows", int(d.rows_note_diff.sum()))
