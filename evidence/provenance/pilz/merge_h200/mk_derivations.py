"""PILZ-MERGE item 8 (h200): the lane's derivations.csv / parameter_rows.csv edits (D-PILZ-MERGE-H200-03, -04). Idempotent: run once
from the worktree root, then `python -m pipeline.derivations.generate --write`."""

import csv
import json
from pathlib import Path

D = Path("evidence/tables/derivations.csv")
R = Path("evidence/tables/parameter_rows.csv")
TAG = "[PILZ-MERGE h200, D-PILZ-MERGE-H200-04, 2026-12-18]"


def _load(p):
    rows = list(csv.reader(open(p, newline="")))
    return rows[0], rows[1:]


def _save(p, head, rows):
    with open(p, "w", newline="") as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def main():
    head, rows = _load(D)
    ix = {r[0]: i for i, r in enumerate(rows)}
    if "h200.hk_admit_2027" in ix:
        print("already applied")
        return
    # (1) h200.hk_stock_m: re-based, values kept
    r = rows[ix["h200.hk_stock_m"]]
    r[3] = r[3] + ";PMH200-P23;F2-001;PMH200-P01;PMH200-D01;PMH200-D04"
    r[5] = (
        f"{TAG} Re-based, values kept 0.4 | 0.5 | 0.7 M: the US-licensed H200 stock held in Hong Kong. The first captured quotes placing it in "
        "Hong Kong: FT about 500,000 (Aug 2026, PMH200-P23, C) and Reuters about 600,000 (5 Nov 2026, F2-001, C), one anonymous-sourced "
        "report each, so the central cannot move to 0.6 (range rule) and both lie inside the range; BIS's licensed total, 879,868 H200 + "
        "MI325X (PMH200-P01, A), less about 0.12M sold (PMH200-D01) bounds the stock above the high. About 0.09M of it is billed to "
        "Chinese buyers, about 0.41M not (PMH200-D04). Read by the release states and, under model.licensed_hk_stock land, by "
        "china.hk_stock_q. " + r[5]
    )
    # (2) nonfab.licensed.cap: re-based, values kept
    r = rows[ix["nonfab.licensed.cap"]]
    r[3] = r[3] + ";PMH200-P01;PMH200-P06;PMH200-P09;PMH200-D01"
    r[5] = (
        f"{TAG} Re-based, values kept 0.4 | 0.85 | 1 M H100e. BIS had approved 879,868 H200 + MI325X for PRC companies by 11 May 2026 "
        "(3,444,160 requested; PMH200-P01, P06, HFAC's ECRA disclosure, A) under the 50%-of-US-shipments rule (PMH200-P09, A); less "
        "about 0.12M sold before 2027 (PMH200-D01) about 0.76M chips remain licensed, 0.76-1.0M H100e at 1.0 per H200 and about 1.3 per "
        "MI325X (split not disclosed): inside the range, near the central. " + r[5]
    )
    # (3) nonfab.licensed.share_ration: NOT changed (D-PILZ-MERGE-H200-04a: the low-end widening 0.002 -> 0 is left open; it would
    # move a pinned row for about 100 H100e a quarter)
    # (4) new row h200.hk_admit_2027
    rows.append(
        [
            "h200.hk_admit_2027",
            "judgement",
            "pipeline.derivations.methods:judgement",
            "PMH200-D05;PMH200-D03;PMH200-D04;PMH200-F03;PMH200-P11;PMH200-P12;PMH200-P22;PMH200-P24;PMH200-P36;PMH200-P37;F2-002;F2-003;Q6-2-005",
            json.dumps({"value_low": "0.02", "value_central": "0.15", "value_high": "1"}),
            "[PILZ-MERGE h200, D-PILZ-MERGE-H200-03, 2026-12-18] New row (judgement, grade D). Share of the US-licensed H200 stock held in Hong "
            "Kong (h200.hk_stock_m) that enters use in China, mainland or Hong Kong data centres, during 2027 under Beijing's gates (the "
            "customs bar, PMH200-P11; 'special circumstances' purchases, P12; NDRC case-by-case sign-off, P24). Read under "
            "model.licensed_hk_stock land (china.hk_stock_q). Central (PMH200-D05): the billed part held in HK, 0.09M (PMH200-D03), at 0.6 "
            "(its buyers own it; Beijing let about 10,000 a firm through in 2026, P22, F2-002, and points firms to HK, Q6-2-005) and the "
            "unbilled part, 0.41M (PMH200-D04), at 0.05 (NVIDIA no longer ships H200s into China, F03, and an NDRC sign-off is still "
            "needed; Doral's chip 'cooperation', P36, against 'no change' to US policy, P37): (0.09 x 0.6 + 0.41 x 0.05) / 0.5 = 0.15, "
            "about 75,000 H200. Low 0.02: one more 10,000-chip tranche. High 1: CTS's no-new-controls case, all of it in use in 2027 "
            "(techstatecraft.org/compute, appendix G, pathway D). Beijing's expected total approvals under 200,000 (F2-003, C) = 0.4, inside.",
        ]
    )
    _save(D, head, rows)
    ph, pr = _load(R)
    assert not any(x[0] == "h200.hk_admit_2027" for x in pr)
    pr.append(
        [
            "h200.hk_admit_2027",
            "h200.hk_admit_2027",
            "main",
            "params_resp/pilz_h200.csv",
            "1",
            "pilz_h200",
            "share",
            "n",
            "",
            "PILZ-MERGE h200 (D-PILZ-MERGE-H200-03). Read under model.licensed_hk_stock land (china.hk_stock_q). Share of the US-licensed "
            "H200 stock held in Hong Kong (h200.hk_stock_m) in use in China (mainland or Hong Kong data centres) during 2027 under "
            "Beijing's gates; lands evenly over 2027, netted against the scheduled licensed flow, before the cap. Judgement, grade D: the "
            "billed part (about 0.09M) at 0.6, the unbilled (about 0.41M; NVIDIA no longer ships H200s into China) at 0.05; high 1 = CTS.",
            "",
        ]
    )
    for x in pr:
        if x[0] == "h200.hk_stock_m":
            x[9] = x[9].replace("The H200 stock approved / staged for China,", "The US-licensed H200 stock held in Hong Kong (D-PILZ-MERGE-H200-04; FT about 500,000 in Aug, Reuters about 600,000 in Nov 2026, both C),")
            x[9] += " Also read under model.licensed_hk_stock land (D-PILZ-MERGE-H200-02)."
    _save(R, ph, pr)
    print("applied")


if __name__ == "__main__":
    main()


def apply_c1():
    """D-PILZ-MERGE-H200-01a: the two derivations read PMH200-D04-c1 (supersedes PMH200-D04). Idempotent."""
    head, rows = _load(D)
    for r in rows:
        if r[0] in ("h200.hk_stock_m", "h200.hk_admit_2027"):
            ids = r[3].split(";")
            r[3] = ";".join("PMH200-D04-c1" if e == "PMH200-D04" else e for e in ids)
            r[5] = r[5].replace("(PMH200-D04)", "(PMH200-D04-c1)").replace("(PMH200-D04,", "(PMH200-D04-c1,")
    _save(D, head, rows)
