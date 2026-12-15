"""Block MIRROR: write proposals.csv. Run: nice -n 10 .venv-uv/bin/python -I docs/hillclimb/rederive/MIRROR/mk_proposals.py"""
import csv
import json
from pathlib import Path

HERE = Path.cwd() / "docs" / "hillclimb" / "rederive" / "MIRROR"
COLS = ["param_id", "name", "current", "current_method", "action", "proposed_method", "function", "evidence_ids", "args", "proposed",
        "range_rule_basis", "definition_fit", "reason", "confidence"]
J = "pipeline.derivations.methods:judgement"
C = "pipeline.derivations.methods:covers_evidence"


def jargs(lo, c, hi):
    return json.dumps({"value_low": lo, "value_central": c, "value_high": hi})


rows = [
    dict(param_id="scenario.cut_effectiveness.part", name="scenario.cut_effectiveness.part", current="0.1|0.5|1", current_method="judgement/judgement",
         action="move central", proposed_method="judgement", function=J,
         evidence_ids="RMIRROR-001;RMIRROR-002;RMIRROR-003;RMIRROR-005;RMIRROR-007;RMIRROR-008;RMIRROR-010;RMIRROR-011;RSC-016;RSC-021;B18-016",
         args=jargs("0.1", "0.7", "1"), proposed="0.1|0.7|1",
         range_rule_basis=("Central moved on official customs statistics (grade A: China GACC/Comtrade tariff line by origin, US Census exports, "
                           "UN Comtrade US exports by partner; RMIRROR-001/002/003/005/008) that measure the cross-border channels of parts leakage; "
                           "the ends are unchanged (no narrowing). If the verifier holds that a component measurement cannot move a judgement's central, "
                           "the fallback is re-base: keep 0.1|0.5|1 with these ids and this reason."),
         definition_fit=("model/china.py bite0(): under leak_scope class (configs/toy.yaml:63) a lever's cut on parts is multiplied by "
                         "p['scenario.cut_effectiveness.part'] for good (cut() = win x bite x share), and under ally_leak_scope part (toy.yaml:71; "
                         "china.ally_leak_class) the allied levers' parts take the same row. Part and tool imports are cut country-wide by default "
                         "(service_scope fleet, toy.yaml:185-192), so in-China diversion between fabs is not a leak route of this row; what leaks is what "
                         "crosses the border anyway: (a) controlled-origin parts consigned through third countries, (b) the same firms' parts made "
                         "elsewhere (re-origination), (c) parts declared under other headings, (d) hand-carry, smuggling, false origin. Customs data "
                         "measure (a) and (b) and bound (c): China records imports by origin, so (a) shows as US-origin imports the US did not book "
                         "to China (RMIRROR-002) and (b) as other origins rising (RMIRROR-003). The measured ratio is replaced flow over lost flow, "
                         "where the lost flow (RMIRROR-001) is the US-origin 8486.90 shortfall against a Japanese-origin benchmark: the nearest the "
                         "record comes to 'leak share of a cut'. It is not the binding share of a future country-wide denial: the past rules denied "
                         "only part of the line, and part of the shortfall is demand (domestic substitution, a falling US share of new tools)."),
         reason=("Moved central 0.5 -> 0.7 on the 8486.90 mirror-trade test (hill-climb block MIRROR, 2026-10-28; docs/hillclimb/readings/MIRROR.md). "
                 "After the US rules of Oct 2022, Oct 2023 and Dec 2024, China's imports of US-origin SME parts fell to 0.23-0.35 of a counterfactual "
                 "grown at the rate of Japanese-origin parts (P3-P4 windows, RMIRROR-001; US share of all origins 0.36-0.41 before, 0.12 in Dec 2025-Aug 2026), "
                 "a shortfall of USD 1.5-2.2B a year. Almost none of it came back through third countries: (a) the US-origin flow consigned through "
                 "third countries (China's US-origin imports less the US's own exports to China) fell from USD 1.0-1.5B a year (0.56-0.67 of US-origin) "
                 "to 0.23-0.39B (0.37-0.48) after the Dec 2024 rule, and 0.39-0.82B (0.34-0.58) between Oct 2022 and Nov 2024 (RMIRROR-002), the reverse of what transshipment would show, and US exports of the heading to Korea, Taiwan, "
                 "Singapore and Hong Kong held or fell from 2021 to 2025 (RMIRROR-004/005); (b) parts of hub origin (Korea, Taiwan, Singapore, Malaysia) "
                 "replaced -0.02 to 0.13 of the lost flow beyond the Japanese benchmark, and every non-US/JP/NL origin together at most 0.18-0.31 "
                 "(RMIRROR-003; an upper bound, since it counts Korean, Austrian and German makers' own growth); the Japanese and Korean ledgers agree "
                 "with China's within about 0.2 throughout (RMIRROR-011), so the hub rise is genuine hub exports, not relabelling; (c) the US-origin "
                 "lines that could carry misdeclared parts rose by at most USD 0.5B a year (a ceiling of 0.34 of the lost flow, with other drivers; "
                 "RMIRROR-010); (d) the Dec 2024 rule cut US direct exports to China by 0.29 and US-origin arrivals by 0.20 in six months while hub "
                 "origins moved with Japan's (RMIRROR-008). Measured cross-border leak: about 0.05-0.15 of the lost flow, at most about 0.3. Central "
                 "0.7 = 1 - (0.1 measured cross-border substitution + 0.2 allowance for what customs cannot see: hand-carry and smuggling, false origin, "
                 "and the stronger incentive to route around a country-wide denial than around the past end-use rules, under which most parts stayed "
                 "legal). The channel can carry volume when buyers want it: before the Oct 2023 rule USD 0.74B of US-origin parts came through third "
                 "countries in two quarters, then stopped the month after the rule took effect (RMIRROR-007). Low end 0.1 kept on the Russia analogue "
                 "(KSE, Jan 2024: coalition machine-tool spares into Russia down only 14% under country-wide sanctions); high 1 kept (US Oct 2022 servicing "
                 "denial and the Dutch NXT:2000i+ deliveries stopped in full). Would settle it: BIS/DOJ case records on SME parts after Dec 2024; "
                 "Applied/Lam/KLA China parts-and-service revenue after a rule; US, Japanese and Dutch exports of 8486.90 to every destination monthly "
                 "with China's imports of the same origins (the test here, extended past 2026-08); Korean, Singaporean and Malaysian imports of US-origin "
                 "8486.90 against their own exports to China. [was 0.1|0.5|1 by judgement (RSC-016, RSC-021, B18-016).]"),
         confidence="low"),
    dict(param_id="scenario.cut_effectiveness", name="scenario.cut_effectiveness", current="0.2|0.7|1", current_method="judgement/judgement",
         action="keep", proposed_method="judgement", function=J,
         evidence_ids="RSC-005;RSC-006;RSC-007;RS1-004;RS1-005;RSC-016;B18-016;RMIRROR-001;RMIRROR-002;RMIRROR-003;RMIRROR-009",
         args=jargs("0.2", "0.7", "1"), proposed="0.2|0.7|1", range_rule_basis="keep (no change)",
         definition_fit=("model/china.py bite0(): read only under leak_scope goods or all (variants; the default is class, toy.yaml:63), where one row "
                         "multiplies every lever's tool and part cut. The parts evidence (RMIRROR-001..003) and the tools contrast (RMIRROR-009) each "
                         "measure one class's cross-border channel."),
         reason=("Kept; the existing reason stands. Block MIRROR (2026-10-28) adds the parts half: after the US rules almost none of the lost "
                 "US-origin 8486.90 flow came back through third countries (cross-border substitution about 0.05-0.15, at most 0.3; RMIRROR-001..003), "
                 "consistent with the 0.7 central; for tools the third-country channel grew after the Dec 2024 rule (RMIRROR-009), which the class rows "
                 "carry separately. Variant row only."),
         confidence="medium"),
    dict(param_id="scenario.cut_effectiveness.tool", name="scenario.cut_effectiveness.tool", current="0.2|0.85|1", current_method="bounding/covers_evidence",
         action="flag", proposed_method="bounding", function=C,
         evidence_ids="RSC-005;RSC-006;RSC-007;RS1-004;RS1-005;RSC-014;RMIRROR-006;RMIRROR-009",
         args=json.dumps({"value_low": "0.2", "value_central": "0.85", "value_high": "1", "covers": {"RSC-007": [0.98]}}),
         proposed="0.2|0.85|1", range_rule_basis="keep values (flag only)",
         definition_fit=("model/china.py bite0() under leak_scope class: the share of a lever's cut on whole tools that binds. RMIRROR-009 is the same "
                         "transit test as for parts, on 8486.20; it measures a channel's growth, not a binding share, so it goes in evidence_ids, not covers."),
         reason=("Values kept; FLAG for a tools block. The transit test that finds no parts leakage finds the opposite for whole tools: US-origin "
                 "8486.20 that China records but the US did not book as exports to China went from -0.36/-0.52 of China's US-origin record (2019; "
                 "the year before Oct 2022) to +0.10 (Dec 2024-Nov 2025) and +0.58 (Dec 2025-Aug 2026; USD 1.50B recorded against 0.59B booked; "
                 "RMIRROR-009); and US parts exports to Malaysia rose 6.1x from 2021 to 2025 while Malaysian-origin tools into China rose 8.6x (RMIRROR-006): "
                 "tool assembly moved offshore, so the tools reach China as Malaysian origin. Part of the indirect flow may be lawful (uncontrolled tools "
                 "shipped from regional stock); the record cannot tell. A tools mirror against US exports to every destination, monthly, would say whether "
                 "the 0.85 central survives."),
         confidence="medium"),
    dict(param_id="ally.leakage.JP", name="ally.leakage.JP", current="0.2|0.9|1.0", current_method="bounding/covers_evidence",
         action="keep", proposed_method="bounding", function=C,
         evidence_ids="B17-032;B17-033-g1;RS1-002;RS1-004;RSC-015;RMIRROR-011",
         args=json.dumps({"value_low": "0.2", "value_central": "0.9", "value_high": "1.0", "covers": {"B17-032": [0.2, 0.9, 1.0], "B17-033-g1": [0.9, 1.0]}}),
         proposed="0.2|0.9|1.0", range_rule_basis="keep (no change)",
         definition_fit=("Under ally_leak_scope part (toy.yaml:71) this row and its window apply to the Japanese lever's whole tools only; its parts "
                         "take scenario.cut_effectiveness.part (china.ally_leak_class). RMIRROR-011 is a parts mirror, so it does not bear on this row's values."),
         reason=("Kept. The 8486.90 mirror (block MIRROR) shows Japan's own exports of parts to China and China's Japanese-origin record agreeing "
                 "within about 0.2 in every window, with no gap opening at Japan's 23 Jul 2023 rule (RMIRROR-011; PL's RPL-002/006): Japanese parts kept "
                 "flowing directly, not through third countries. Under the default, Japanese parts read the class row, which block MIRROR re-bases."),
         confidence="medium"),
]
with open(HERE / "proposals.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "proposals")
