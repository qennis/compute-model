"""PILZ-1234 lane 4: the historical AI-accelerator dataset (validation/pilz/chipgain/CHIP_DATASET.csv), built only from ingested
evidence rows (collection PILZ-CHG, and the Huawei roadmap rows RASC-* / MDS-053 already in the table). Each value column has an
_ev column naming the evidence id it was read from (or 'derived: ...' / 'inferred: ...' with the rule).

Basis (MATCH's H100e basis is 8-bit dense throughput / 1,979 TFLOP/s): ops8 = dense FP8 where the chip has it, else dense INT8
(basis int8), else 2 x dense FP16/BF16 for chips whose 8-bit rate is twice their FP16 rate by architecture (Huawei DaVinci,
basis fp16x2), else FP16 (V100, basis fp16_only: no 8-bit tensor path; kept out of the 8-bit fits). TPU v5p's FP8 is emulated at
its BF16 rate (kept, flagged). B300 / Rubin INT8 is cut down; their FP8 is used.

Usage (worktree root): python validation/pilz/chipgain/src/chip_dataset.py  -> validation/pilz/chipgain/CHIP_DATASET.csv
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "validation/pilz/chipgain/CHIP_DATASET.csv"

# canonical chip -> (vendor, class, node_class, aliases in the evidence `item` column)
CHIPS = {
    "V100": ("NVIDIA", "gpu", "16/12nm", ["V100"]),
    "T4": ("NVIDIA", "gpu", "16/12nm", ["T4"]),
    "A100": ("NVIDIA", "gpu", "7nm", ["A100"]),
    "A30": ("NVIDIA", "gpu", "7nm", ["A30"]),
    "A10": ("NVIDIA", "gpu", "10/8nm", ["A10"]),
    "H100 SXM": ("NVIDIA", "gpu", "5/4nm", ["H100 SXM"]),
    "H200": ("NVIDIA", "gpu", "5/4nm", ["H200"]),
    "H20": ("NVIDIA", "gpu", "5/4nm", ["NVIDIA HGX H20"]),
    "L40S": ("NVIDIA", "gpu", "5/4nm", ["L40S"]),
    "L4": ("NVIDIA", "gpu", "5/4nm", ["L4"]),
    "B200": ("NVIDIA", "gpu", "5/4nm", ["B200"]),
    "B300": ("NVIDIA", "gpu", "5/4nm", ["B300"]),
    "Rubin (VR200)": ("NVIDIA", "gpu", "3nm", ["Rubin (VR200)"]),
    "MI100": ("AMD", "gpu", "7nm", ["MI100"]),
    "MI250X": ("AMD", "gpu", "7nm", ["MI250X"]),
    "MI300X": ("AMD", "gpu", "5/4nm", ["MI300X"]),
    "MI325X": ("AMD", "gpu", "5/4nm", ["MI325X"]),
    "MI355X": ("AMD", "gpu", "3nm", ["MI355X"]),
    "MI455X": ("AMD", "gpu", "", ["MI455X"]),
    "Gaudi2": ("Intel", "asic", "7nm", ["Gaudi2"]),
    "Gaudi3": ("Intel", "asic", "5/4nm", ["Gaudi3"]),
    "TPU v4": ("Google", "asic", "7nm", ["TPU v4"]),
    "TPU v5e": ("Google", "asic", "", ["TPU v5e"]),
    "TPU v5p": ("Google", "asic", "", ["TPU v5p"]),
    "TPU v6e": ("Google", "asic", "", ["TPU v6e Trillium"]),
    "TPU v7 Ironwood": ("Google", "asic", "", ["TPU v7 Ironwood"]),
    "Trainium2": ("AWS", "asic", "", ["Amazon Trainium2", "Trainium2"]),
    "Ascend 910": ("Huawei", "asic", "7nm", ["Ascend 910"]),
    "Ascend 910B": ("Huawei", "asic", "SMIC 7nm (N+1/N+2)", ["Ascend 910B", "Huawei Ascend 910B"]),
    "Ascend 910C": ("Huawei", "asic", "SMIC 7nm (N+1/N+2)", ["Ascend 910C", "Huawei Ascend 910C"]),
    "Ascend 950PR": ("Huawei", "asic", "SMIC 7nm (N+1/N+2)", ["Ascend 950PR", "Huawei Ascend 950PR"]),
    "Ascend 960": ("Huawei", "asic", "SMIC 7nm (N+1/N+2)", ["Ascend 960", "Huawei Ascend 960"]),
    "Ascend 970": ("Huawei", "asic", "SMIC N+3", ["Ascend 970", "Huawei Ascend 970"]),
    "Biren BR100": ("Biren", "gpu", "7nm", ["Biren BR100"]),
    "Cambricon Siyuan 370": ("Cambricon", "asic", "7nm", ["Cambricon Siyuan 370"]),
    "Cambricon Siyuan 590": ("Cambricon", "asic", "SMIC 7nm (N+1/N+2)", ["Cambricon Siyuan 590"]),
    "Moore Threads MTT S4000": ("Moore Threads", "gpu", "", ["Moore Threads MTT S4000"]),
}
# fields read from rows in the evidence table that are not in collection PILZ-CHG (Huawei roadmap; already graded there)
EXTRA = {
    ("Ascend 950PR", "die_count"): ("2", "RASC-001"),
    ("Ascend 950PR", "die_area_mm2"): ("410", "RASC-014"),
    ("Ascend 960", "die_count"): ("4", "RASC-015"),
    ("Ascend 960", "die_area_mm2"): ("410", "RASC-015"),
    ("Ascend 970", "die_count"): ("4", "RASC-016"),
    ("Ascend 970", "die_area_mm2"): ("660", "RASC-016"),
    ("Ascend 910C", "die_area_mm2"): ("665.61", "RASC-027"),
}
# fields inferred by a stated rule (no row states them directly)
INFERRED = {
    ("H200", "release_year"): ("2024.5", "inferred: SXM shipped mid-2024 (CHG-W row notes); the Wikipedia list date is the PCIe card"),
    ("H20", "release_year"): ("2024.0", "inferred: Epoch's row (2023-11-09 announcement) shipped from early 2024"),
    ("H20", "die_count"): ("1", "inferred: a cut-down GH100 (monolithic)"),
    ("H20", "die_area_mm2"): ("814", "inferred: GH100 die (CHG-W H100 rows)"),
    ("H20", "transistors_bn"): ("80", "inferred: GH100 die (CHG-W H100 rows)"),
    ("H100 SXM", "die_count"): ("1", "inferred: monolithic GH100 (die area row)"),
    ("H200", "die_count"): ("1", "inferred: monolithic GH100 (die area row)"),
    ("Gaudi2", "release_year"): ("2022.37", "inferred: Intel launch May 2022 (Epoch row 2022-05-10)"),
    ("Gaudi2", "die_count"): ("1", "inferred: monolithic (Gaudi3 is the first two-die Gaudi, CHG-W Gaudi3 die_count)"),
    ("Ascend 910B", "release_year"): ("2023.25", "inferred: CSET 'likely released in 2022 ... unlikely marketed externally before early 2023'"),
    ("Ascend 950PR", "node_name"): ("SMIC N+2 (expert call; N+3 by another inference, RASC-018)", "RASC-014"),
    ("Ascend 960", "node_name"): ("SMIC N+2 (the 950 die, expert call)", "RASC-015"),
    ("Ascend 970", "node_name"): ("SMIC N+3 (expert call)", "RASC-016"),
    ("Ascend 910C", "node_name"): ("SMIC N+2 or TSMC N7 (910B-class dies)", "inferred: 910B-class dies (CHG-C 910C die_count note)"),
}
# explicit choices that win over the grade order (value, evidence id or rule)
OVERRIDE = {
    ("Ascend 910B", "fp16_dense_tflops"): ("376", "CHG-E-001"),  # Epoch's 376; CSET's 400 (CHG-C-012) counts vector units and an accounting change
    ("Ascend 910B", "release_date"): ("2023.0", "inferred: CSET (CHG-C-013) 'likely released in 2022' but not marketed externally before early 2023"),
    ("Ascend 960", "release_date"): ("2027.125", "MDS-054"),
    # TPU v6e has no native FP8: Google's TPU7x table gives v5p 459 / v6e 918 for BF16 and FP8 alike (CHG-W-151), so the 8-bit rate is
    # its INT8 1836 TOPs (CHG-W-150, gcp_tpu_v6e.html); the FP8 row is not used (independent check, item 2c)
    ("TPU v6e", "fp8_dense_tflops"): ("", ""),  # Huawei's 2026 roadmap: 960DT in 2027Q1 (RASC-012 / MDS-054); 960PR 2027Q3
}
# rows kept in the dataset but out of the fits: (chip) -> reason. A derated or re-released die says nothing about technology over time;
# the same die repackaged (910C = 2 x 910B dies, 960 = 4 x 950 dies) is a new package but not a new die.
EXCLUDE_AREA = {
    "A30": "derated GA100 bin (same die as A100)",
    "H20": "export-control derated GH100 (same die as H100)",
    "H200": "same GH100 die as H100 (memory upgrade)",
    "MI325X": "same silicon as MI300X",
    "Ascend 910C": "two 910B-class dies (same die)",
    "Ascend 960": "four 950 dies (same die, expert call)",
    "MI100": "AMD page's INT8 92.3 is suspect (equals its INT4 and BF16 figures)",
    "V100": "no 8-bit tensor path (FP16 only)",
    "TPU v5p": "FP8 emulated at the BF16 rate",
}
EXCLUDE_PKG = {k: v for k, v in EXCLUDE_AREA.items() if k in ("A30", "H20", "MI100", "V100", "TPU v5p")}
PRIORITY = {"A": 0, "B": 1, "C": 2, "D": 3}


def main():
    ev = list(csv.DictReader(open(ROOT / "evidence/tables/evidence.csv")))
    chg = [r for r in ev if r["evidence_id"].startswith("CHG-") and r["evidence_id"][4] in "WCE"]
    byid = {r["evidence_id"]: r for r in ev}
    got: dict = {}
    for r in chg:
        f = re.search(r"field (\w+)", r["notes"])[1]
        for chip, (_, _, _, al) in CHIPS.items():
            if r["item"] in al:
                got.setdefault((chip, f), []).append(r)
    pick = lambda rs: sorted(rs, key=lambda r: (PRIORITY[r["grade"]], r["evidence_id"]))[0]  # noqa: E731
    out = []
    for chip, (vendor, cls, ncls, _) in CHIPS.items():
        row = {"chip": chip, "vendor": vendor, "class": cls, "node_class": ncls}

        def val(f):
            if (chip, f) in OVERRIDE:
                return OVERRIDE[(chip, f)]
            if (chip, f) in EXTRA:
                v, e = EXTRA[(chip, f)]
                return v, e
            rs = got.get((chip, f))
            if not rs:
                return "", ""
            r = pick(rs)
            return (r["value"] or r["value_text"]), r["evidence_id"]

        for f, col in (("release_date", "release_year"), ("process_node", "node_name"), ("foundry", "foundry"), ("die_count", "die_count"),
                       ("die_area_mm2", "die_area_mm2"), ("transistors_bn", "transistors_bn")):
            v, e = val(f)
            row[col], row[col + "_ev"] = v, e
        for (c, col), (v, why) in INFERRED.items():
            if c == chip and not row.get(col):
                row[col], row[col + "_ev"] = v, why
        fp8, e8 = val("fp8_dense_tflops")
        i8, ei = val("int8_dense_tops")
        f16, e16 = val("fp16_dense_tflops")
        if fp8:
            row.update(ops8_tops=fp8, basis="fp8", ops8_ev=e8)
        elif i8:
            row.update(ops8_tops=i8, basis="int8", ops8_ev=ei)
        elif f16 and vendor == "Huawei":
            row.update(ops8_tops=f"{2 * float(f16):g}", basis="fp16x2", ops8_ev=f"derived: 2 x {e16} (DaVinci INT8 = 2 x FP16, CHG-C Ascend 910 rows 512 / 256)")
        elif f16:
            row.update(ops8_tops=f16, basis="fp16_only", ops8_ev=e16)
        else:
            row.update(ops8_tops="", basis="", ops8_ev="")
        if chip == "TPU v5p":
            row["basis"] = "fp8_emulated"
        row["in_pkg_fit"] = "n" if chip in EXCLUDE_PKG or not row["release_year"] or not row["ops8_tops"] else "y"
        row["in_area_fit"] = "n" if chip in EXCLUDE_AREA else "y"
        row["exclude_reason"] = EXCLUDE_AREA.get(chip, "")
        out.append(row)
    for r in out:
        n = lambda k: float(r[k]) if r.get(k) not in ("", None) and re.fullmatch(r"[\d.]+", str(r[k])) else None  # noqa: E731
        dc, da, tr, ops = n("die_count"), n("die_area_mm2"), n("transistors_bn"), n("ops8_tops")
        r["compute_area_mm2"] = f"{dc * da:g}" if dc and da else ""
        r["ops_per_mm2"] = f"{ops / (dc * da):.4f}" if ops and dc and da else ""
        r["density_mtr_mm2"] = f"{tr * 1000 / (dc * da):.1f}" if tr and dc and da else ""
        r["ops_per_btr"] = f"{ops / tr:.3f}" if ops and tr else ""
        r["h100e_per_package"] = f"{ops / 1979:.3f}" if ops and r["basis"] != "fp16_only" else ""
    cols = ["chip", "vendor", "class", "release_year", "release_year_ev", "ops8_tops", "basis", "ops8_ev", "h100e_per_package", "node_class",
            "node_name", "node_name_ev", "foundry", "foundry_ev", "die_count", "die_count_ev", "die_area_mm2", "die_area_mm2_ev",
            "compute_area_mm2", "transistors_bn", "transistors_bn_ev", "ops_per_mm2", "density_mtr_mm2", "ops_per_btr", "in_pkg_fit",
            "in_area_fit", "exclude_reason"]
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    print(len(out), "chips ->", OUT)


if __name__ == "__main__":
    main()
