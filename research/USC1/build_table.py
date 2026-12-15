"""Lane C1 (US / West compute evidence sweep): build the derivation-ready table from the evidence table.

Reads research/USC1/derivation_spec.csv (one row per quantity: how its low / central / high are obtained from named evidence rows) and
evidence/tables/evidence.csv (the ingested USC1 rows and any earlier rows a spec row names), and writes
research/USC1/derivation_table.csv. Nothing here is typed by hand except the spec's method, arguments and reason; every number comes
from an evidence row or from arithmetic on evidence rows stated in the spec.

Methods (column `method`):
  adopt      one evidence row: low / central / high = its low / value / high (a point gives low = central = high).
  envelope   several rows on the same quantity: central = the value of args.central (an evidence id) or the median of the values;
             low = min over rows of (low or value); high = max over rows of (high or value). The widen-only reading.
  sum        sum of the values, of the lows (low or value) and of the highs (high or value).
  product    product of the rows' values and of args.factors (literal numbers, each explained in the reason); low = product of the
             lows (low or value), high = product of the highs. Rows named in args.point_ids enter at their value only (their stated
             range is about something else). args.invert: ids that enter as 1/x (their low and high swap).
An id written T:<quantity>|<period> names a row built earlier in this table (its central / low / high and grade), so a derived
row can feed another; such ids are listed as they are written.
args.out_scale multiplies the result (unit change only). Grade: the worst grade of the rows read, unless args.grade overrides it with
a reason in the spec (the range rule: two independent A/B rows). The table's `evidence_ids` lists every row read.

Usage: python research/USC1/build_table.py
"""
from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ORDER = "ABCD"


def num(x: str) -> float | None:
    return float(x) if str(x).strip() not in ("", "nan") else None


def main() -> None:
    ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence" / "tables" / "evidence.csv"))}
    out = []
    built: dict[str, dict] = {}       # T:<quantity>|<period> -> {value, low, high, grade} of rows built so far
    for s in csv.DictReader(open(HERE / "derivation_spec.csv")):
        ids = [i.strip() for i in s["evidence_ids"].split(";") if i.strip()]
        missing = [i for i in ids if i not in ev and i not in built]
        if missing:
            raise SystemExit(f"{s['quantity']}: unknown evidence ids {missing}")
        rows = [ev[i] if i in ev else built[i] for i in ids]
        args = json.loads(s["args"] or "{}")
        m = s["method"]
        stray = [i for k in ("invert", "point_ids") for i in args.get(k, []) if i not in ids]
        if stray or args.get("central", ids[0]) not in ids:
            raise SystemExit(f"{s['quantity']}: args name ids not in evidence_ids: {stray or args.get('central')}")
        vals = [(num(r["value"]), num(r["low"]), num(r["high"])) for r in rows]
        if m == "adopt":
            v, lo, hi = vals[0]
            lo, hi = (lo if lo is not None else v), (hi if hi is not None else v)
        elif m == "envelope":
            pts = [x for x, _, _ in vals if x is not None]
            v = num(ev[args["central"]]["value"]) if "central" in args else statistics.median(pts)
            lo = min((l if l is not None else x) for x, l, _ in vals if (x is not None or l is not None))
            hi = max((h if h is not None else x) for x, _, h in vals if (x is not None or h is not None))
        elif m == "sum":
            v = sum(x for x, _, _ in vals)
            lo = sum(l if l is not None else x for x, l, _ in vals)
            hi = sum(h if h is not None else x for x, _, h in vals)
        elif m == "product":
            v = lo = hi = 1.0
            for i, (x, l, h) in zip(ids, vals):
                l, h = (x, x) if i in args.get("point_ids", []) else ((l if l is not None else x), (h if h is not None else x))
                if i in args.get("invert", []):
                    x, l, h = 1 / x, 1 / h, 1 / l
                v, lo, hi = v * x, lo * l, hi * h
            for f in args.get("factors", []):
                v, lo, hi = v * f, lo * f, hi * f
        else:
            raise SystemExit(f"unknown method {m}")
        scale = float(args.get("out_scale", 1))
        grade = max((r["grade"] for r in rows), key=ORDER.index)
        if args.get("grade"):
            grade = args["grade"]
        r3 = lambda x: "" if x is None else (f"{x * scale:.6g}" if "e" not in f"{x * scale:.6g}" else f"{x * scale:.0f}")  # noqa: E731
        built[f"T:{s['quantity']}|{s['period']}"] = dict(value=r3(v), low=r3(lo), high=r3(hi), grade=grade)
        out.append(dict(quantity=s["quantity"], unit=s["unit"], period=s["period"], value_low=r3(lo), value_central=r3(v), value_high=r3(hi),
                        interval=s["interval"], grade=grade, method=m, evidence_ids=";".join(ids), reason=s["reason"]))
    with open(HERE / "derivation_table.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} rows -> {HERE / 'derivation_table.csv'}")


if __name__ == "__main__":
    main()
