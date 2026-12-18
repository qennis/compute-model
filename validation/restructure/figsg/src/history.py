"""What our evidence tables hold on China / US installed AI compute stocks before the model's start (end-2026).
Reads ~/match_wt/qexport/evidence/tables/evidence.csv (by evidence_id); writes HISTORY.csv. Nothing is derived or summed here:
each row is one evidence row's own value; rows without a usable total say why."""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_cfg import WORK as _WORK  # noqa: E402
from pipeline.paths import worktrees_dir  # noqa: E402

EV = worktrees_dir() / "qexport/evidence/tables/evidence.csv"
HB = 2.52653
ev = {r["evidence_id"]: r for r in csv.DictReader(open(EV, encoding="utf-8"))}

# (evidence_id, region, date, date_decimal, value M H100e, low, high, basis, ours?, use in G1, note)
ROWS = [
    (
        "Q4-D-001-c1",
        "China",
        "end-2025",
        2025.99,
        2.30,
        "",
        "",
        "in-China stock, sum of vintage rows (units x H100e/unit), MC P50",
        "ours (derivation, grade D)",
        "plot",
        "value from the row's corrected value text ('end-2025 2.30M'); the row's value column is blank; P10-P90 not stated in the text, so no band",
    ),
    (
        "Q4-D-001-c1",
        "China",
        "mid-2026 (rows to Aug)",
        2026.62,
        2.91,
        "",
        "",
        "in-China stock, as above, MC P50",
        "ours (derivation, grade D)",
        "plot",
        "'mid-2026 (rows to Aug) 2.91M'; dated end-Aug 2026 (2026Q3)",
    ),
    (
        "Q4-D-001-c1",
        "China",
        "end-2026",
        2026.99,
        4.14,
        "",
        "",
        "in-China stock, as above, MC P50",
        "ours (derivation, grade D)",
        "plot (junction check only)",
        "'end-2026 4.14M'; the model's own end-2026 (export 2026Q4 baseline) is the plotted junction; this row is shown as a history marker beside it",
    ),
    (
        "Q4-1-036",
        "China",
        "early 2026",
        2026.25,
        2.80,
        "",
        "",
        "all-in stock (ChinaTalk demand-side estimate)",
        "ChinaTalk article (external to the model, independent of CTS)",
        "plot",
        "'~2.8 million H100e'; as_of '~early 2026 (published 2026-04-08)'; dated 2026Q1 end; point, no range",
    ),
    (
        "RRASA-030",
        "China",
        "end-2026",
        2026.99,
        4.6,
        "",
        "",
        "compute China has access to, incl. remote access (~1.05M, RRASA-023)",
        "IFP (external)",
        "context only",
        "an access figure (installed + rented abroad), IFP's projection made in Oct 2026; not an installed stock",
    ),
    (
        "D1E-IFP-004",
        "China",
        "end-2025",
        2025.99,
        0.402,
        0.309,
        0.523,
        "legal US-chip stock only (a component)",
        "IFP (external)",
        "no",
        "component, not a total; summing components would be a new derivation",
    ),
    ("D1E-EPO-001", "China", "end-2025", 2025.99, 0.66, 0.29, 1.6, "smuggled cumulative (a component)", "Epoch (external)", "no", "component, not a total"),
    (
        "D1E-P-001",
        "China",
        "end-2025",
        2025.99,
        0.7429,
        0.5976,
        0.9453,
        "domestic Huawei + Cambricon shipped to end-2025 (a component)",
        "Epoch (external)",
        "no",
        "component, not a total",
    ),
    (
        "USC1-CTS-007",
        "US",
        "end-2023",
        2023.99,
        0.31 * HB,
        0.18 * HB,
        0.42 * HB,
        "installed, 8-bit B300e (310k, 180k-420k)",
        "CTS (Table A14), not ours",
        "as CTS point only",
        "our evidence holds no US stock of our own for 2023-2025; this is CTS's number (also in CTS_POINTS HIST-US-2023)",
    ),
    (
        "USC1-CTS-006",
        "US",
        "end-2024",
        2024.99,
        1.5 * HB,
        0.9 * HB,
        2.0 * HB,
        "installed, 8-bit B300e (1.5M, 0.9-2.0M)",
        "CTS (Table A11), not ours",
        "as CTS point only",
        "CTS's number (CTS_POINTS HIST-US-2024)",
    ),
    (
        "USC1-CTS-005",
        "US",
        "end-2025",
        2025.99,
        5.1 * HB,
        3.5 * HB,
        6.6 * HB,
        "installed, 8-bit B300e (5.1M, 3.5-6.6M)",
        "CTS (Table A8), not ours",
        "as CTS point only",
        "CTS's number (CTS_POINTS HIST-US-2025)",
    ),
    (
        "USC1-ACCEL-038",
        "World",
        "end-2025",
        2025.99,
        15.0,
        "",
        "",
        "cumulative global AI compute capacity, no retirements, lower bound",
        "Epoch (external)",
        "no",
        "world, not US; context only",
    ),
]
GAPS = [
    (
        "",
        "China",
        "end-2023",
        2023.99,
        "",
        "",
        "",
        "",
        "",
        "omitted",
        "no China installed-stock total of ours (or independent of CTS) for end-2023 in evidence.csv; CTS's 80k B300e is in CTS_POINTS (HIST-China-2023)",
    ),
    (
        "",
        "China",
        "end-2024",
        2024.99,
        "",
        "",
        "",
        "",
        "",
        "omitted",
        "no China installed-stock total of ours for end-2024; CTS's 260k B300e is in CTS_POINTS (HIST-China-2024)",
    ),
    (
        "",
        "US",
        "end-2023 to end-2025",
        "",
        "",
        "",
        "",
        "",
        "",
        "omitted",
        "no US installed-stock estimate of our own; the model's US stock starts end-2026 from CTS Table A38 sales (west_core.sales.*); CTS's history is in CTS_POINTS",
    ),
]
out = []
for eid, reg, d, dd, v, lo, hi, basis, who, use, note in ROWS + GAPS:
    r = ev.get(eid, {}) if eid else {}
    out.append(
        dict(
            evidence_id=eid,
            region=reg,
            date=d,
            date_decimal=dd,
            value_m_h100e=round(v, 4) if v != "" else "",
            low_m_h100e=round(lo, 4) if lo != "" else "",
            high_m_h100e=round(hi, 4) if hi != "" else "",
            value_m_b300e=round(v / HB, 4) if v != "" else "",
            basis=basis,
            whose=who,
            use_in_g1=use,
            source_id=r.get("source_id", ""),
            grade=r.get("grade", ""),
            verification_status=r.get("verification_status", ""),
            as_of=r.get("as_of", ""),
            evidence_quote=(r.get("quote_en") or r.get("quote", ""))[:200],
            note=note,
        )
    )
    if eid:
        assert r, eid
with open(_WORK / "HISTORY.csv", "w", newline="") as f:  # MATCH_FIGSG_WORK (default validation/pilz/merge_cts/figsg_inputs)
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader()
    w.writerows(out)
print(len(out), "rows")
