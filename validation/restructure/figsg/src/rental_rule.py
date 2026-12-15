"""Is the 19 Nov 2026 US remote-access (rental) rule in our baseline 'no new controls' path, and in CTS's? -> RENTAL_RULE.csv"""

import csv
from pathlib import Path

Q = "~/match_wt/qexport/"
CT = "ct_style/cts_netassessment_text.txt"
R = [
    (
        "ours",
        "t.us_rule is NOT the rental rule",
        Q + "params/china_phase8b_q8.csv:2",
        "t.us_rule = quarters from S.4281 enactment to the (c)(1) US rules in effect (1.633|2|4); the bill's own rule timing, read only in MATCH scenarios",
        "the brief's param name points at the bill, not at the Nov 2026 rule",
    ),
    (
        "ours",
        "the rental rule is on in the baseline and every scenario",
        Q + "configs/toy.yaml:426-429",
        "rented_rule: drawn -- 'the rented stream and the leased pool lose nonfab.rented.rule_reach, in the baseline and every scenario alike'",
        "in our no-new-controls path",
    ),
    (
        "ours",
        "it is drawn with probability 1, effective at model start",
        Q + "params/china_phase7_q4q6.csv:26,27,36",
        "rule_prob 1|1|1; cut_lag_q 0|0|0 ('effective on Federal Register publication, scheduled 19 Nov 2026, before the model's start'); rule_enact_q 0",
        "in every draw from 2027Q1",
    ),
    (
        "ours",
        "its reach",
        Q + "params/china_phase7_q4q6.csv:25",
        "nonfab.rented.rule_reach 0.18|0.55|0.9: share of the rented stream and leased pool removed",
        "gross cut 0.55 at the central",
    ),
    (
        "ours",
        "code path",
        Q + "model/china.py:2376-2387, 2634-2635",
        "streams['rented'] *= (1 - rule_reach) from rule_step; leased pool cut by rule_reach at rule_step (policy and baseline arms alike)",
        "",
    ),
    (
        "ours",
        "US-site migration is OFF by default",
        Q + "configs/toy.yaml:449-459",
        "rented_us_migration: none (default) -- 'no migration (the rule before)'; m is a named state (zero|quarter|half|cts), never drawn",
        "our baseline nets the full 0.55 cut: none of the removed rentals re-enters at US sites",
    ),
    (
        "ours",
        "migration exists only as named states",
        Q + "configs/toy.yaml:1072-1075; params/rented_ussite.csv:2-5",
        "us_site_migration_zero / (quarter 0.25) / half 0.5 / cts 0.64 (= 1 - 0.2/0.55, CTS's one-fifth net cut at our reach)",
        "release results/named_states.csv family us_site_migration has them at q8/q16/q28 only (headline combo match_s4281+retal_tc)",
    ),
    (
        "ours",
        "the pack already shows the gap",
        "~/match_release/cts_pack/comparison.csv:14 (R1)",
        "CTS net cut 0.20 vs ours 0.55 (0.36-0.73), share of the rented stream and leased pool",
        "",
    ),
    (
        "ours",
        "what 'installed' includes",
        Q + "pipeline/levels/china.py:57,313",
        "China installed total includes source rented_abroad (the leased pool); CTS's installed (A-E) excludes remote access (F)",
        "so the rule moves our China installed level directly; CTS's installed level is untouched by it",
    ),
    (
        "CTS",
        "No new controls includes the Nov 2026 rule",
        CT + ":977-978 (p31)",
        "No new controls, where the US pursues no additional export controls beyond the November 2026 remote access rule.",
        "",
    ),
    (
        "CTS",
        "same, Appendix G",
        CT + ":4916-4917 (p114)",
        "No new controls maintains the rules as they were after the remote access rule in November 2026,",
        "",
    ),
    (
        "CTS",
        "net effect about a fifth",
        CT + ":1988-1990 (p53)",
        "No new controls includes the November 2026 remote access rule, which we assume cuts it by only about a fifth, because Chinese companies replace most",
        "CTS nets the cut after US-site replacement",
    ),
    (
        "CTS",
        "mechanism: lost in early 2027, made up mainly in US data centres",
        CT + ":5378-5386 (p123)",
        "Chinese companies lose most of that compute in early 2027 but make up most of the shortfall by the end of the year with data centers in the US",
        "obtained share 80% (55-95%) of wanted, Table G4 p164 line 7636-7637",
    ),
    (
        "CTS",
        "end-2026 baseline has no rule reduction yet",
        CT + ":5335-5338 (p122)",
        "We do not include any reductions resulting from the November 2026 remote access rule, as it is unclear whether a significant portion",
        "CTS's end-2026 starting point is pre-rule",
    ),
    (
        "CTS",
        "rule touches pathway F only",
        CT + ":7340-7421 (Table G1, p159-160)",
        "Installed in China (A-E) excludes remote access; F is a separate row; A-F = all six pathways",
        "CTS's installed-capacity multiple does not move with the rule",
    ),
    (
        "verdict",
        "both include the rule; the net differs",
        "",
        "Ours: rule in force from 2027Q1 at gross reach 0.55, no US-site migration (net cut 0.55). CTS: rule in force, net cut about 0.20 (most replaced at US sites).",
        "the matching curve is the named state us_site_migration_cts (m = 0.64), which needs a QX export combo (baseline+us_site_migration_cts and each package with it)",
    ),
]
with open(Path(__file__).resolve().parents[1] / "RENTAL_RULE.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["side", "finding", "where", "evidence", "consequence"])
    w.writerows(R)
print(len(R))
