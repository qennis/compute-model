"""D-PILZ-BANDWIDTH-02a / -03a: re-derive lane rows already added by add_rows.py (which keeps rows already present). Rewrites only the
named rows' lines in evidence/tables/derivations.csv (evidence_ids, args, reason) and parameter_rows.csv (note), line by line so the
rest of each file is untouched; then python -m pipeline.derivations.generate --write. Values come from add_rows.py's R list."""
import csv
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import add_rows  # noqa: E402  (builds R on import; writes only under __main__)

TAG = add_rows.TAG
WHICH = sys.argv[1:]


def line(vals):
    b = io.StringIO()
    csv.writer(b, quoting=csv.QUOTE_ALL, lineterminator="\n").writerow(vals)
    return b.getvalue()


def rewrite(path, fix):
    p = Path(path)
    lines = p.read_text().splitlines(keepends=True)
    hdr = next(csv.reader([lines[0]]))
    n = 0
    for k, ln in enumerate(lines[1:], 1):
        row = next(csv.reader([ln]))
        if row and row[0] in WHICH:
            assert line(row) == ln, f"{path}: line {k} does not round-trip"
            d = dict(zip(hdr, row))
            fix(d)
            lines[k] = line([d[h] for h in hdr])
            n += 1
    p.write_text("".join(lines))
    return n


rows = {x[0]: x for x in add_rows.R}
# ids cited as context only (a row that failed verification may not sit in a basis beside verified ones; D-RS-VER-02)
CONTEXT = {"bw.dom_hbm.2027": ["RHBM2-012"]}


def fix_der(d):
    param, f, block, unit, lo, c, hi, ids, why = rows[d["param_id"]]
    d["evidence_ids"] = ids
    a = json.loads(d["args"])
    a.update(value_low=str(lo), value_central=str(c), value_high=str(hi))
    if param in CONTEXT:
        a["context_ids"] = CONTEXT[param]
    d["args"] = json.dumps(a)
    d["reason"] = f"{TAG} " + ("D-PILZ-BANDWIDTH-02. " if param.startswith("nonhbm.") else "D-PILZ-BANDWIDTH-03. ") + "New row. " + why


def fix_pr(d):
    why = rows[d["param_id"]][8]
    d["note"] = "New row (lane PILZ bandwidth, " + ("D-PILZ-BANDWIDTH-02). " if d["param_id"].startswith("nonhbm.") else "D-PILZ-BANDWIDTH-03). ") + why


if __name__ == "__main__":
    print(rewrite("evidence/tables/derivations.csv", fix_der), rewrite("evidence/tables/parameter_rows.csv", fix_pr))
