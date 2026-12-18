"""PILZ-1234 lane 4: the lane's claims file (docs/templates/claims_template.csv schema + capture_id) from the extraction tables the
capture helpers wrote (scratch work/chipgain/specs_west.csv, specs_china.csv, packaging_claims.csv; columns chip, field, value, url,
file, quote, note) and the hand-picked rows of Epoch AI's ML hardware dataset below. Each claim names the evkit manual capture of its
file (validation/pilz/chipgain/CAPTURES.csv), so ingest checks its quote against exactly the bytes listed in MANIFEST.csv.

Grades (source kind): vendor documents (datasheets, product pages, whitepapers, the vendor's own conference slides) A, official;
reputable technical press restating vendor specs, CSET, peer-reviewed papers and Epoch's compiled dataset B; Wikipedia tables, leaks,
analyst forecasts, press relaying anonymous sources C.

Usage (worktree root): python validation/pilz/chipgain/src/make_claims.py [--scratch DIR]  -> validation/pilz/chipgain/claims_chipgain.csv
"""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCRATCH = Path("<lane working folder>/chipgain")
CAP_DIR = Path.home() / "match_comms/to_mini/captures_2026-12-17_pilz/chipgain"
COLS = [
    "claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
    "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
    "verifier_notes", "supersedes", "notes", "capture_id", "value_text",
]
VENDOR = ("nvidia.com", "amd.com", "intel.com", "cloud.google.com", "blog.google", "hotchips.org", "hiascend", "mindspore",
          "cambricon.com", "huawei.com", "aws.amazon.com", "arxiv.org/pdf/2304.01433")
PRESS_B = ("tomshardware.com", "theregister.com", "servethehome.com", "trendforce.com", "cset.georgetown.edu", "techinsights.com",
           "chinadaily", "wccftech.com", "pedaily", "ithome")
FIELD = {
    "fp8_dense_tflops": ("dense FP8 throughput per package", "TFLOP/s"),
    "int8_dense_tops": ("dense INT8 throughput per package", "TOP/s"),
    "fp16_dense_tflops": ("dense FP16/BF16 tensor throughput per package", "TFLOP/s"),
    "release_date": ("release date", "date"),
    "process_node": ("process node", "node"),
    "foundry": ("foundry", "foundry"),
    "die_count": ("compute dies per package", "dies"),
    "die_area_mm2": ("area of one compute die", "mm2"),
    "io_die_count": ("IO dies per package", "dies"),
    "transistors_bn": ("transistors per package", "billion transistors"),
    "hbm_stacks": ("HBM stacks per package", "stacks"),
}
# Epoch AI, Data on machine learning hardware (CSV captured 2026-12-17): (item, field, value, unit, quote)
EPOCH = [
    ("Huawei Ascend 910B", "fp16_dense_tflops", "376", "TFLOP/s", "Huawei Ascend 910B,Huawei,GPU,,2022-03-17,16854.0,376000000000000.0"),
    ("Huawei Ascend 910C", "int8_dense_tops", "1504", "TOP/s", 'SemiAnalysis claims 780 TFLOP/s.",2024-10-15,,800000000000000.0,,,128000000000.0,3200000000000.0,,784000000000.0,700.0,,,,800000000000000.0,,1504000000000000.0'),
    ("Huawei Ascend 910C", "fp16_dense_tflops", "800", "TFLOP/s", "Huawei Ascend 910C,Huawei,GPU"),
    ("NVIDIA HGX H20", "int8_dense_tops", "296", "TOP/s", "NVIDIA HGX H20,NVIDIA,GPU,,2023-11-09,12000.0,148000000000000.0,,,96000000000.0,4000000000000.0,,,400.0,1000000000000.0,44000000000000.0,74000000000000.0,,,296000000000000.0"),
    ("Cambricon Siyuan 590", "int8_dense_tops", "512", "TOP/s", "512000000000000.0,,SMIC"),
    ("Amazon Trainium2", "fp8_dense_tflops", "1299", "TFLOP/s", "Amazon Trainium2,Amazon AWS,GPU,,2024-12-03,,667000000000000.0,1299000000000000.0"),
    ("Huawei Ascend 950PR", "fp8_dense_tflops", "1000", "TFLOP/s", "Huawei Ascend 950PR,Huawei,NPU,,,,,1000000000000000.0"),
    ("Huawei Ascend 960", "fp8_dense_tflops", "2000", "TFLOP/s", "Huawei Ascend 960,Huawei,NPU,,,,,2000000000000000.0"),
    ("Huawei Ascend 970", "fp8_dense_tflops", "4000", "TFLOP/s", "Huawei Ascend 970,Huawei,NPU,,,,,4000000000000000.0"),
]
EPOCH_URL = "https://epoch.ai/data/ml_hardware.csv"
# extracted rows left out (a quote evkit's locator cannot hold to a number, or a chip outside the dataset) and quotes replaced
DROP = {("H100 SXM", "die_count"), ("H100 PCIe", "die_count"), ("H200", "die_count"), ("Ascend 310", "int8_dense_tops"),
        ("Ascend 310", "fp16_dense_tflops"), ("Cambricon Siyuan 370", "hbm_stacks")}
QUOTE = {
    ("Rubin (VR200)", "process_node"): "R100 | Rubin | SXM7 | N/a | TSMC 3N | 338",
    ("Rubin (VR200)", "transistors_bn"): "R100 | Rubin | SXM7 | N/a | TSMC 3N | 338",
    ("MI250X", "die_count"): "enabling two GCDs to be integrated into a single package",
    ("UCLA chiplet cost model: die-alignment yield 99.9% per die and 99.9999% per pin", "packaging"): "We assume values of 99.9% for Yalignment",
}


def grade_of(url: str, note: str, kind: str = "") -> tuple[str, str, str]:
    """(grade, provenance, source_type)."""
    u = url.lower()
    if kind:
        return {
            "peer-reviewed": ("B", "independent", "peer-reviewed paper or thesis"),
            "vendor/foundry": (("B", "official", "vendor page") if "synopsys.com" in u or "semiengineering.com" in u else ("C", "independent", "press relaying a vendor or foundry")),
            "analyst-records": ("C", "third-party commercial", "analyst relayed by press"),
            "analyst-forecast": ("C", "third-party commercial", "analyst model or forecast"),
            "press-relaying-anonymous": ("C", "independent", "press relaying anonymous sources"),
            "expert-call": ("C", "unclear or leaked", "expert call"),
        }[kind]
    if "wikipedia.org" in u:
        return "C", "independent", "encyclopedia table"
    if "leak" in note.lower() or "kurnalsalts" in note.lower() or "estimate" in note.lower() or "inference" in note.lower():
        return "C", "unclear or leaked", "press (leak, estimate or inference)"
    if any(d in u for d in VENDOR):
        return "A", "official", "vendor spec, whitepaper or conference slides"
    if any(d in u for d in PRESS_B):
        return "B", "independent", "technical press restating vendor specs"
    return "C", "independent", "other"


def num(v: str) -> str:
    v = v.strip()
    return v if re.fullmatch(r"-?\d+(\.\d+)?", v) else ""


def decimal_year(v: str) -> str:
    """'2019-08-23' / '2024-11' / '2022-Q3' / '2025 Q1' / '2024' as a decimal year (mid-month, mid-quarter, mid-year)."""
    v = v.strip()
    if m := re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", v):
        return f"{int(m[1]) + (int(m[2]) - 1 + (int(m[3]) - 0.5) / 30.5) / 12:.3f}"
    if m := re.fullmatch(r"(\d{4})-(\d{2})", v):
        return f"{int(m[1]) + (int(m[2]) - 0.5) / 12:.3f}"
    if m := re.fullmatch(r"(\d{4})[- ]?Q([1-4])", v):
        return f"{int(m[1]) + (int(m[2]) - 0.5) / 4:.3f}"
    if re.fullmatch(r"\d{4}", v):
        return f"{int(v) + 0.5:.3f}"
    return ""


def value_cols(field: str, v: str) -> dict:
    """value / low / high (numbers only) and value_text (verbatim) for one extracted value."""
    v = v.strip()
    if field == "release_date":
        return {"value": decimal_year(v), "value_text": v}
    if n := num(v):
        return {"value": n, "value_text": v}
    if m := re.fullmatch(r"<\s*(\d+(?:\.\d+)?)", v):
        return {"value": "", "high": m[1], "value_text": v}
    if m := re.fullmatch(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)", v):
        lo, hi = float(m[1]), float(m[2])
        return {"value": f"{(lo + hi) / 2:g}", "low": m[1], "high": m[2], "value_text": v}
    return {"value": "", "value_text": v}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--scratch", default=str(SCRATCH))
    a = ap.parse_args(argv)
    sc = Path(a.scratch)
    caps = {Path(r["file"]).name if False else r["file"]: r for r in csv.DictReader(open(ROOT / "validation/pilz/chipgain/CAPTURES.csv"))}
    by_file = {Path(k).resolve(): v for k, v in caps.items()}
    rows = []

    def cap_of(f: str) -> dict:
        return by_file[Path(f).expanduser().resolve()]

    for tag, fn in (("W", "specs_west.csv"), ("C", "specs_china.csv")):
        for i, r in enumerate(csv.DictReader(open(sc / fn)), 1):
            if (r["chip"], r["field"]) in DROP:
                continue
            r["quote"] = QUOTE.get((r["chip"], r["field"]), r["quote"])
            c = cap_of(r["file"])
            g, prov, st = grade_of(r["url"], r["note"])
            qty, unit = FIELD[r["field"]]
            vc = value_cols(r["field"], r["value"])
            rows.append({
                **vc, "claim_id": f"CHG-{tag}-{i:03d}", "quantity": f"{r['chip']}: {qty}", "item": r["chip"],
                "unit": "year" if r["field"] == "release_date" else unit, "uncertainty_type": "point" if vc["value"] else "stated", "as_of": "2026-12-17", "source_title": Path(r["file"]).name,
                "url": c["url"], "date": "2026-12-17", "page_or_figure": "", "quote": r["quote"], "source_type": st, "provenance": prov,
                "grade": g, "verifier_status": "unverified", "notes": f"PILZ-1234 lane chipgain (D-PILZ-CHIPGAIN-01). field {r['field']}. {r['note']}",
                "capture_id": c["capture_id"],
            })
    ec = cap_of(str(CAP_DIR / "epoch/ml_hardware.csv"))
    for i, (item, field, v, unit, q) in enumerate(EPOCH, 1):
        qty, _ = FIELD[field]
        rows.append({
            "claim_id": f"CHG-E-{i:03d}", "quantity": f"{item}: {qty} (Epoch AI dataset)", "item": item, "value": v, "unit": unit,
            "uncertainty_type": "point", "as_of": "2026-12-17", "source_title": "Epoch AI, Data on machine learning hardware (CSV)",
            "url": EPOCH_URL, "date": "2026-12-17", "quote": q, "source_type": "compiled dataset", "provenance": "independent", "grade": "B",
            "verifier_status": "unverified", "notes": f"PILZ-1234 lane chipgain (D-PILZ-CHIPGAIN-01). field {field}; the CSV gives FLOP/s (x1e12 here). Roadmap rows (950/960/970) are Huawei targets.",
            "capture_id": ec["capture_id"],
        })
    for i, r in enumerate(csv.DictReader(open(sc / "packaging_claims.csv")), 1):
        r["quote"] = QUOTE.get((r["claim"], "packaging"), r["quote"])
        c = cap_of(r["file"])
        g, prov, st = grade_of(r["url"], r["note"], r["source_kind"])
        rows.append({
            "claim_id": f"CHG-P-{i:03d}", "quantity": r["quantity"], "item": r["claim"][:200], "value": r["value"], "low": r["low"], "high": r["high"],
            "unit": r["unit"], "uncertainty_type": "point" if r["value"] and not r["low"] else ("stated range" if r["low"] else "qualitative"),
            "as_of": r["as_of"], "source_title": r["source_title"], "url": c["url"], "date": r["as_of"], "quote": r["quote"], "source_type": st,
            "provenance": prov, "grade": g, "verifier_status": "unverified",
            "notes": f"PILZ-1234 lane chipgain (D-PILZ-CHIPGAIN-02), packaging yield. source kind {r['source_kind']}. {r['note']}",
            "capture_id": c["capture_id"],
        })
    for r in rows:
        if r.get("low") and r.get("value") and float(r["low"]) > float(r["value"]):
            r["low"] = ""
    out = ROOT / "validation/pilz/chipgain/claims_chipgain.csv"
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLS})
    print(len(rows), "claims ->", out)


if __name__ == "__main__":
    main()
