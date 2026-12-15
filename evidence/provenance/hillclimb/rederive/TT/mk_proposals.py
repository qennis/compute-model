"""Block TT: write proposals.csv. Run: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/TT/mk_proposals.py (cwd = repo root)"""
import csv, json
from pathlib import Path

HERE = Path.cwd() / "docs" / "hillclimb" / "rederive" / "TT"
COLS = ["param_id", "name", "current", "current_method", "action", "proposed_method", "function", "evidence_ids", "args", "proposed",
        "range_rule_basis", "definition_fit", "reason", "confidence"]


def J(lo, c, hi, **extra):
    d = {"value_low": str(lo), "value_central": str(c), "value_high": str(hi)}
    d.update(extra)
    return json.dumps(d)


TOOL_REASON = (
    "Moved central 0.85 -> 0.8 on a tools mirror-trade test (hill-climb block TT, 2026-10-29; docs/hillclimb/readings/TT.md); ends kept. "
    "China's imports of US-origin SME tools (HS 8486.10/.20/.40, China customs by origin) set against US exports of the same lines to China "
    "(US Census), 2019-2026. After the US rules, US direct exports to China fell to 0.10-0.13 of a counterfactual grown at the rate of "
    "Japanese-origin tools (Dec 2025-Aug 2026, RTT-002), but China's recorded US-origin arrivals fell only to 0.29-0.41 (RTT-001): a "
    "third-country channel opened. Before the rules the US booked more tools to China than China recorded as US-origin (M/X 0.73-0.80); "
    "holding that ratio, US-origin tools arriving from third countries were USD 0.77-0.91 billion a year after the Dec 2024 rule and "
    "1.04-1.08 billion in Dec 2025-Aug 2026, 0.16-0.32 of the US-origin flow that direct exports no longer carried (RTT-003). Step by step "
    "(six months after each rule against six before, RTT-004) the channel rose by 0.14-0.21 of the direct fall at the Oct 2022 rule, 0.26-0.33 "
    "at Dec 2024 and 0.30-0.36 at the end of the Korean fabs' VEU status (Dec 2025), and fell at the Sep 2025 Affiliates rule; within 2026 it "
    "was level (USD 74 and 80 million a month in Jan-Apr and May-Aug). It is not Hong Kong (US-origin tool imports there USD 6-46 million a "
    "year, RTT-008), and Japanese tools show no such channel after Japan's own 2023 rule (RTT-005). Reading: if every third-country dollar "
    "were evasion of a denial, the US lever's tool bite in 2025-26 was about 0.68-0.84 (1 - 0.16..0.32). Two corrections pull opposite ways "
    "and neither can be sized from customs data: part of the channel is lawful (licensed supply of foreign-owned fabs consigned from the "
    "parent's country, uncontrolled US-origin tools from regional stock, second-hand tools), which raises the bite; and part of the lost "
    "flow is demand moving to Japanese, Dutch and domestic tools, so the denied flow is smaller than the lost flow, which lowers it. 0.8 "
    "takes the measured share at face value (leak 0.2, inside 0.16-0.32 and the steps' 0.14-0.36) with no discount for lawful flows, "
    "consistent with D-HC-55's choice for parts at the leak-generous end. The old central (0.85) assumed a leak below every measured "
    "post-2024 window. Ends kept: the low 0.2 (undetected diversion, second-hand tools moved between Chinese owners, deliveries under "
    "licences or before listing) is not ruled out by a measurement of one channel under rules that never denied whole tool classes to every "
    "Chinese buyer; the high 1 stands (the one adjudicated diversion, about 2% of the flow, RSC-005/006/007). Not counted here: US firms' "
    "tools made in Malaysia and Singapore (Malaysian-origin tools into China USD 0.2 billion a year in 2019, 3.1-3.9 billion in 2025-26, "
    "RTT-009), which is the reach of the US lever over foreign-made tools (reach_of, the ODD; block SC2/FE6 F10), not leakage. Form: the "
    "channel stepped up with each rule that cut direct exports and did not grow between rules, so a constant leak share on the cut (this "
    "row) is the right form; a separate time-growing transit channel is not called for on this record (eight months after the last step). "
    "Would settle: Taiwan's and Singapore's re-exports of US-origin tools to China by month; BIS/DOJ case records on tool re-exports after "
    "2024. Before: 0.2|0.85|1 (covers_evidence on RSC-007 [0.98]; block SC2 measured the row's headline effect at about 0.03 months for FE6's 0.5|0.9|1).")

TOOL_FIT = (
    "model/china.py bite0(kind='tool') (line ~1183) and model/bchina.py:721: under leak_scope class (configs/toy.yaml:63, default) the US "
    "lever's cut on whole tools is multiplied by p['scenario.cut_effectiveness.tool'] for good; allied levers' whole tools read "
    "ally.leakage.<L> (ally_leak_scope part, toy.yaml:71), so this row is the US lever's whole-tool leak. Tool imports are cut country-wide "
    "(service_scope fleet), so the row's leak is what crosses the border anyway; US-origin tools consigned through third countries is that "
    "channel's main measurable part, and China's origin-basis customs record it as US-origin imports the US did not book to China. The "
    "measured ratio is (transit) / (lost recorded US-origin flow) under past US rules, the nearest the record comes to 'leak share of a "
    "cut'; it is not the binding share of a future country-wide denial (past rules denied part of the flow; part of the lost flow is demand).")

ROWS = [
    {"param_id": "scenario.cut_effectiveness.tool", "name": "scenario.cut_effectiveness.tool", "current": "0.2|0.85|1",
     "current_method": "bounding/covers_evidence", "action": "move central", "proposed_method": "judgement",
     "function": "pipeline.derivations.methods:judgement",
     "evidence_ids": "RTT-001;RTT-002;RTT-003;RTT-004;RTT-005;RTT-007;RTT-008;RTT-009;RSC-005;RSC-006;RSC-007;RS1-004;RS1-005;RMIRROR-009",
     "args": J(0.2, 0.8, 1), "proposed": "0.2|0.8|1",
     "range_rule_basis": ("Central moved on official customs statistics (grade A: China GACC/Comtrade tariff line by origin, US Census exports, "
                          "UN Comtrade US exports by partner and Hong Kong imports by origin; RTT-001..004, 007, 008), as D-HC-55 did for parts; ends "
                          "unchanged (no narrowing). Fallback if the verifier holds that one channel's measurement cannot move the central: re-base "
                          "at 0.2|0.85|1 with these ids and this reason (0.85 lies inside 0.68-0.92, the bite with all or half of the measured channel counted as evasion)."),
     "definition_fit": TOOL_FIT, "reason": TOOL_REASON, "confidence": "low"},
    {"param_id": "ally.leakage.JP", "name": "ally.leakage.JP", "current": "0.2|0.9|1.0", "current_method": "bounding/covers_evidence",
     "action": "keep", "proposed_method": "bounding", "function": "pipeline.derivations.methods:covers_evidence",
     "evidence_ids": "B17-032;B17-033-g1;RS1-002;RS1-004;RSC-015;RMIRROR-011;RTT-005",
     "args": J("0.2", "0.9", "1.0", covers={"B17-032": [0.2, 0.9, 1.0], "B17-033-g1": [0.9, 1.0]}), "proposed": "0.2|0.9|1.0",
     "range_rule_basis": "keep (no change)",
     "definition_fit": "Share of the Japanese lever's whole-tool cut still reaching China at the start (ally_leak_scope part: whole tools read this row with its window).",
     "reason": ("Kept; add RTT-005 to the ids. Block TT's tools mirror (2026-10-29) finds Japan's own exports of SME tools (8486.10/.20/.40) to China "
                "and China's Japanese-origin record agreeing within 0.1 in every window from 2019 to Aug 2026, with no gap opening after Japan's "
                "23 Jul 2023 rule (RTT-005): Japanese whole tools, like Japanese parts (RMIRROR-011), went direct, not through third countries. "
                "The row's leak is licensed flow, which customs data cannot separate from denied flow (B17-032), so the values stand."),
     "confidence": "medium"},
    {"param_id": "ally.leakage.NL", "name": "ally.leakage.NL", "current": "0.6|1|1", "current_method": "transformation/computed",
     "action": "flag", "proposed_method": "", "function": "", "evidence_ids": "RTT-006", "args": "", "proposed": "0.6|1|1",
     "range_rule_basis": "flag (no change)",
     "definition_fit": "Share of the Dutch lever's whole-tool cut still reaching China at the start of a denial (grandfather window).",
     "reason": ("Flag, values kept. China recorded USD 8.9 billion a year of Dutch-origin tools in Dec 2025-Aug 2026 against Dutch-reported exports "
                "to China of 5.7 billion (indirect share 0.34, RTT-006; 0.17 to -0.05 in every earlier window). Three months carry it (Jan, Apr "
                "and May 2026: Comext 14, 32 and 36 USD million against China's 479, 102 and 275), which looks like provisional or misallocated "
                "Comext entries rather than transit. Re-check when Comext revises 2026 (and against CBS's own series) before reading it as a Dutch "
                "third-country channel."), "confidence": "low"},
]


def main(extra=()):
    rows = ROWS + list(extra)
    with open(HERE / "proposals.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
    print(len(rows), "proposals")


if __name__ == "__main__":
    import sys; sys.path.insert(0, str(HERE))
    try:
        from mk_proposals_p2 import P2
    except ImportError:
        P2 = []
    main(P2)
