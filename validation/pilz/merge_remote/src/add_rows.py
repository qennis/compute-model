"""PILZ-MERGE item 9 (D-PILZ-MERGE-REMOTE-01): append (or rewrite in place) the row nonfab.rented.us_migr.m_drawn in
evidence/tables/parameter_rows.csv and evidence/tables/derivations.csv (the two tables stay line-aligned), then run
`python -m pipeline.derivations.generate --write` to write params/rented_ussite.csv.

Usage (worktree root): python validation/pilz/merge_remote/src/add_rows.py
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PR, DV = ROOT / "evidence/tables/parameter_rows.csv", ROOT / "evidence/tables/derivations.csv"
ROW = "nonfab.rented.us_migr.m_drawn"

LOW, CENTRAL, HIGH = "0", "0", "0.64"

EVIDENCE = [
    # CTS (one source; Pilz & Khan): the net cut (one-fifth), the at-risk share, the US-located share, the expectation of US growth
    "QS-USS-005", "QS-USS-004-l1", "QS-USS-002", "QS-USS-007", "QS-USS-016", "QS-USS-017",
    # capacity and counter-evidence already in force
    "QS-USS-011", "QS-USS-032", "RT16-028",
    # closers already in force
    "QS-USS-026-l1", "Q6-1-015", "QS-USS-028", "QS-USS-029", "QS-USS-030", "QS-USS-031",
]  # + the PILZREM-* rows ingested by this lane (NEW_EVIDENCE, filled after the ingest)
NEW_EVIDENCE = [
    # D-PILZ-MERGE-REMOTE-01, ingested by this lane (collection PILZREM, captures in evidence/evkit/store and
    # $MATCH_COMMS_DIR/inbox/captures_2026-12-18_pilz_merge/remote/): interest but no observed lease (008, 009, C); the closer in train
    # (006 B, 007 B, 010 B, 011 A, 026 C); removals observed but re-let to others, not Chinese migration (002 A, 004 B); CTS relayed
    # (012, C); third-country preference and shift elsewhere (013, 021, D)
    "PILZREM-008", "PILZREM-009", "PILZREM-006", "PILZREM-007", "PILZREM-010", "PILZREM-011", "PILZREM-026",
    "PILZREM-002", "PILZREM-004", "PILZREM-012", "PILZREM-013", "PILZREM-021",
]

NOTE = (
    "Lane PILZ-MERGE remote (D-PILZ-MERGE-REMOTE-01; model/us_migration.py). m drawn per draw: the share of the leased compute the drawn "
    "remote-access rule removes that re-enters China's stock at US-located data centres, read under model.rented_us_migration share and "
    "rented_us_migr_m drawn (the default since D-PILZ-MERGE-REMOTE-01; deviation D-PILZ-MERGE-REMOTE-DEV-01). Low and central 0: no "
    "new or expanded Chinese lease of US-sited compute reported since 19 Nov 2026 (the default before was m = 0 as a point). High "
    "0.64 = round(1 - f / r, 2), CTS's one-fifth net cut (QS-USS-005, f = 0.2) read at our rule_reach central (r = 0.55): every "
    "replacement CTS counts put at US sites, so an upper end. The point states (m_zero, m_quarter, m_half, m_cts) stay as named scenarios."
)

REASON = (
    "[lane PILZ-MERGE remote, D-PILZ-MERGE-REMOTE-01, 2026-12-18] New row (widen-only from the point m = 0, CONVENTIONS section 2 (a): "
    "no primary and no two independent A/B sources state a migration share). Transformation (computed): low and central are the "
    "named constant z = 0 (the prior point: no new or expanded Chinese lease of US-sited compute is reported between 19 Nov and 18 Dec "
    "2026 in the 21 sources captured by this lane (PILZREM-*): Reuters reports only that Tencent and Alibaba \"have both looked into using "
    "US data centers\" (PILZREM-008, -009, C, anonymous); Oracle removed rule-hit contracts and re-let the capacity to others "
    "(PILZREM-002, A; -004, B), not a Chinese move to US sites; and the US-site route may close within weeks (Lutnick, sworn, 17 Dec: "
    "an extension to domestic data centres in interagency review, PILZREM-006, B; -007, B; Cotton and Moolenaar letters, PILZREM-011, A; "
    "-010, B), which the low and central reflect without a drawn closure (no policy mixture); the high is CTS's one-fifth net cut read at our rule_reach, round(1 - f / "
    "r, 2), f = 0.2 from QS-USS-005 (C: \"cuts it by only about a fifth, because Chinese companies replace most of what they lose, "
    "mainly in US data centers\"), r = nonfab.rented.rule_reach central 0.55 (a judgement row, C), = 0.64, the same number as the "
    "named state m_cts. It is an upper end, not a central: it counts every replacement channel CTS names (US data centres, licensed "
    "access, non-complying providers, rentals below the threshold) as US migration, while in this model licensed access and "
    "non-compliance are already outside the removed pool (rule_reach = scope x (1 - approval) x (1 - leakage)), so only the US part "
    "belongs in m; \"mainly\" puts that part above half, 0.32-0.64. Recorded, not used: CTS's own interval for the access Chinese "
    "companies keep, 80% (55-95%) of what they want (Appendix G, pathway F), gives a net cut of 0.05-0.45, i.e. m = 0.18-0.91 at r = "
    "0.55 with every channel counted as US; 0.60 at CTS's own at-risk share 0.50 (QS-USS-004-l1). Drawn PERT with its mode at the "
    "central 0 (the config's distribution): mean 0.11, median about 0.08, 95th percentile about 0.29. Grade capped at C "
    "(rule_reach, a judgement input; QS-USS-005 C; cts_dependent). Assumes no US-site closer (closers with status as in m_zero)."
)

ARGS = {
    "value_low": LOW,
    "value_central": CENTRAL,
    "value_high": HIGH,
    "inputs": {"f": ["QS-USS-005", 0.2]},
    "params": {"r": ["nonfab.rented.rule_reach", "central"]},
    "constants": {"z": [0, "the prior point m = 0: no new or expanded Chinese US-site lease reported since 19 Nov 2026 (D-PILZ-MERGE-REMOTE-01)"]},
    "formula": {"low": "z", "central": "z", "high": "round(1 - f / r, 2)"},
    "grade_cap": {
        "grade": "C",
        "reason": "a cap only (no grade above C): the high reads nonfab.rented.rule_reach, a judgement row (C), and QS-USS-005 (C, cts_dependent); the row grades D because its low and central are a judgement constant with no A-C quantity behind them",
    },
}


def put(path, header, row):
    rows = list(csv.reader(open(path, newline="")))
    assert rows[0] == header, (path, rows[0])
    hit = [i for i, r in enumerate(rows) if r and r[0] == ROW]
    if hit:
        rows[hit[0]] = row
    else:
        rows.append(row)
    with open(path, "w", newline="") as f:
        csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(rows)


def main():
    pr_header = ["param_id", "name", "context", "file", "row", "block", "unit", "placeholder", "ledger_id", "note", "yaml_token"]
    dv_header = ["param_id", "method", "function", "evidence_ids", "args", "reason"]
    put(PR, pr_header, [ROW, ROW, "main", "params/rented_ussite.csv", "7", "rented_ussite", "share", "n", "", NOTE, ""])
    ev = ";".join(EVIDENCE + NEW_EVIDENCE)
    put(DV, dv_header, [ROW, "transformation", "pipeline.derivations.methods:computed", ev, json.dumps(ARGS), REASON])


if __name__ == "__main__":
    main()
