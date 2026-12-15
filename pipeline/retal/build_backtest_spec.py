"""Builds the frozen replay specification of the S5 backtests, pipeline/retal/spec/backtest_episodes.yaml, and its line in
spec/SHA256SUMS (as build_kint.py does for kint_exposure.csv). Usage (repo root):
    python -m pipeline.retal.build_backtest_spec [--check]

What it reads, and nothing else: the frozen records (evidence/provenance/hillclimb/rederive/RT9/episodes_verified.csv, SHA-256 checked;
claims_verified.csv for the claims the records rest on), the plan (analysis_plan.yaml retaliation_cost.backtests, the readings in
D288's and D297's notes, written into EPISODES and CHOICES below), the derivations (evidence/tables/derivations.csv and the evidence
table, for the leave-one-out rows, re-derived with pipeline.derivations.methods), and the names of the parameter rows (params_retal/)
for a structural dry run that lists the rows each replay reads: every value of that dry run is a constant 0.5 (no row's value
enters it) and its outputs are discarded unread. No replay of an episode on the real rows is run.

Every choice that is not mechanical is in CHOICES with its options, recommendation and reason, for the lead to review before phase 2.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd
import yaml

from . import backtest as bt
from . import dollar, params

OUT = bt.SPEC_FILE
DER = bt.ROOT / "evidence" / "tables" / "derivations.csv"
EVID = bt.ROOT / "evidence" / "tables" / "evidence.csv"

# ---------------------------------------------------------------------------------------------------------------- the episodes
# Record rows are the 1-based data rows of episodes_verified.csv; the builder copies each cited row's id, unit, grade, low, central
# and high from the file (and the test checks them against it).

US_3361_3 = {"prefixes": ["3361", "3362", "3363"]}
US_ASSEMBLY = {"codes": ["336111", "336112"]}
ICIO_MANUFACTURING = {"prefixes": ["C"]}
STOCKOUT_RULE = ("the first week with a shortfall after the stock (weeks from the cut at its start; a draw with none inside the replay "
                 "is censored at the replay's length)")
REROUTE_RULE = ("record: the share of the border cut that still arrived, 1 - arrival depth / border depth (central from the centrals; "
                "low = max(0, 1 - arrival high / border low), high = min(1, 1 - arrival low / border high)); method: the mean over the "
                "replay's weeks of the rerouting cover r R(w); the two-sided bar. Border and arrival series differ in scope and lag "
                "(review F4 caveat); the same for both methods (k does not enter)")


def _reroute_test(name, input_, country, border, arrival, note=""):
    return dict(name=name, records=[border, arrival], counted=False, why="discriminating test (review section 4): rerouting level, "
                "out of sample in the leave-one-out replay" + note,
                method_output=dict(kind="reroute_level", input=input_, country=country, scale=1.0),
                assess=dict(kind="reroute_pair", border=border, arrival=arrival, rule=REROUTE_RULE))


EPISODES: dict[str, dict] = {
    "RB1": dict(
        episode="2025 US magnets (MOFCOM Ann. 18 of 2025, Apr-Jul 2025)",
        start="2025-04-04",
        countries=["US"],
        instruments=[dict(inputs=["magnet", "re_sm", "re_gd", "re_tb", "re_dy", "re_lu", "re_sc", "yttrium"],
                          depth_row="rc.depth.tcb.ann18", depth_record=3,
                          why="Ann. 18's items (cases.yaml instrument ann18, D-HC-72) at the episode's border depth, row 3 "
                              "(8505.1110 magnets to the US, Apr-Jul 2025 vs 2024; the row rc.depth.tcb.ann18 adopts exactly this record, RT9-004); choice C2")],
        duration=dict(record=5, unit="months", weeks=15, why="row 5's central, 3.5 months from 4 Apr 2025 until the border flow was back "
                      "(border basis, the S3 rule), x 52/12 = 15.2 -> 15 weeks; choices C3, C4"),
        window=dict(weeks=17, why="the record's window, Apr-Jul 2025 (row 1); the method's loss stops with the cut, so the replay runs "
                    "the shorter of duration and window"),
        observable=dict(record=1, branch="ceiling", ceiling=1.96,
                        reading="D288 notes reading (2): RB1 takes the zero or below-ceiling branch (0.09bn, not distinguishable from "
                                "zero; ceiling 1.96bn); it covers NAICS 3361-3 only and is compared with the method's NAICS 3361-3 line",
                        method_output=dict(kind="va", countries=["US"], line="va_direct", industries=US_3361_3, scale=1.0)),
        beside=[_reroute_test("reroute_level_magnet", "magnet", "US", 3, 4),
                dict(name="weeks_to_stockout_magnet", records=[6], counted=False,
                     why="discriminating test: weeks to stock-out, Ford Chicago's magnet supplier (row 6; an upper bound on stock)",
                     method_output=dict(kind="stockout_week", inputs=["magnet"], country="US", scale=1.0),
                     assess=dict(kind="record", row=6, rule="two-sided bar on row 6; " + STOCKOUT_RULE))],
        variants=[],
        no_output=[(2, "industrial-production index change: the method gives value added and gross output lost, not an index"),
                   (7, "a stock record (Japan): not a method output and not in the replay's countries"),
                   (8, "a stock record (Europe): not a method output and not in the replay's countries"),
                   (9, "an essentiality test (evidence for rc.k.magnet): not a method output")]),
    "RB2": dict(
        episode="Japan 2025-26 (the heavy-rare-earth and dual-use measures against Japan)",
        start="2025-12-01",
        countries=["JP"],
        instruments=[dict(inputs=["re_dy", "re_tb", "yttrium"], depth_row="rc.bt.rb2.depth", depth_record=14,
                          why="the registered RB2 depth row (S4 gap 7, main's reply 026), row 14: Tb oxide at China's border to "
                              "Japan, Jan-Sep 2026; applied to Dy, Tb and Y (choice C5)")],
        duration=dict(record=10, unit="months", weeks=43, why="the cut was still in force at the end of the record; the replay covers "
                      "the record's window, Dec 2025-Sep 2026 (row 10), 304 days / 7 = 43.4 -> 43 weeks; choice C6"),
        window=dict(weeks=43, why="row 10's detection-ceiling window, Dec 2025-Sep 2026"),
        observable=dict(record=10, branch="ceiling", ceiling=4.89,
                        reading="D288 notes reading (3): RB2's ceiling is 4.89bn (record central 0)",
                        method_output=dict(kind="va", countries=["JP"], line="va_direct", industries="all", scale=1.0)),
        headline_overrides={},
        loo_force=["rc.reroute.yttrium.jp"],      # a SENSITIVITY ONLY row read by its twin in the variant both_lifted (C7, F4)
        notes=["Scope against the ceiling (review F8): the replay cuts three inputs (Dy, Tb, Y) against a ceiling that covers every "
               "measure against Japan (narrower), over all industries where the ceiling's first four months cover three industry groups "
               "(wider); the two do not cancel in any known way.",
               "Counted (F4, the lead's answer): neither Japan headline rule is lifted in either sample (yttrium.JP rerouting zero; "
               "Japan's stockpile not added to Dy/Tb). 'Both lifted' is reported beside, uncounted."],
        beside=[_reroute_test("reroute_level_yttrium", "yttrium", "JP", 14, 16,
                              "; the border row is terbium oxide, the arrival row yttrium oxide (one depth serves both, C5). Under the "
                              "counted spec yttrium's rerouting is zero (headline rule)"),
                dict(name="net_supply_missing", records=[19], counted=False,
                     why="discriminating test: share of required rare-earth supply missing (Argus, Aug 2026; row 19)",
                     method_output=dict(kind="missing_at", inputs=["re_dy", "re_tb", "yttrium"], country="JP", week=36, scale=1.0),
                     assess=dict(kind="record", row=19, rule="two-sided bar on row 19; method: the missing rate before the stock "
                                 "(depth x share x (1 - cover)) at week 36 (Aug 2026), the mean of Dy, Tb and Y; the record does not say "
                                 "whether stocks count (RT9-031)")),
                dict(name="months_to_stockout", records=[20], counted=False,
                     why="discriminating test: no stoppage 7-11 months after the halt (row 20, a lower bound)",
                     method_output=dict(kind="stockout_week", inputs=["re_dy", "re_tb", "yttrium"], country="JP", scale=12 / 52),
                     assess=dict(kind="floor", row=20, rule="floor branch: at least 25% of draws at or above row 20's central, 8 "
                                 "months; method: the earliest first stock-out over Dy, Tb and Y, in months (x 12/52); " + STOCKOUT_RULE))],
        variants=[dict(name="both_lifted", samples=["loo"], known_informed=False,
                       why="F4: the leave-one-out replay with both Japan headline rules lifted (yttrium.JP rerouting from its twin; "
                           "Japan's stockpile added to Dy/Tb), since both rest on the 2026 observation; beside, uncounted",
                       headline_overrides={"loo": {"reroute_zero": [], "stockpile_not_added": []}}),
                  dict(name="reroute_clock_0.5q", samples=["loo"], known_informed=False,
                       why="F9: C23's proposal keeps the in-sample central (2 quarters, Japan's 2026 yttria path); its low end beside",
                       fix={"rc.clock.reroute_q.hre": 0.5, "rc.clock.reroute_q.yttrium": 0.5}),
                  dict(name="reroute_clock_8q", samples=["loo"], known_informed=False, why="F9: C23's high end beside",
                       fix={"rc.clock.reroute_q.hre": 8.0, "rc.clock.reroute_q.yttrium": 8.0})],
        no_output=[(11, "industrial-production index change: not a method output"),
                   (12, "industrial-production index change: not a method output"),
                   (13, "industrial-production index change: not a method output"),
                   (15, "depth at arrival (dysprosium, all origins): border basis only; no China-only arrival row for Dy"),
                   (17, "depth at arrival: border basis only"),
                   (18, "finished magnets to Japan rose (not cut): no input of this replay")]),
    "RB3": dict(
        episode="Nexperia / Honda, Oct-Nov 2025",
        start="2025-10-04",
        countries=["US", "JP"],
        instruments=[dict(inputs=["legacy_chips"], depth_row="rc.depth.tcb.nexperia", depth_record=29,
                          why="row 29, the share of Nexperia's shipments halted (0.5|0.7|0.8; rc.depth.tcb.nexperia adopts RT9-035), "
                              "with Nexperia's share of the users' discrete supply standing in for the China share (row_assign; "
                              "choice C8)")],
        row_assign={"rc.share.legacy_chips.us": "rc.bt.rb3.nexperia_share_of_discretes",
                    "rc.share.legacy_chips.jp": "rc.bt.rb3.nexperia_share_of_discretes"},
        duration=dict(record=33, unit="weeks", weeks=5, why="row 33's central, 5.1 weeks (4 Oct to the civilian-use exemptions of 9 Nov "
                      "2025) -> 5 weeks; choices C4, C9"),
        window=dict(weeks=9, why="the record's window, Oct-Nov 2025 (rows 21-23)"),
        observable=dict(record=22, branch="two_sided", ceiling=None,
                        reading="D288 notes reading (1): RB3 is compared on the assembly-only row (USD 0.03/0.42/0.48bn, BEA "
                                "336111+336112) against the method's direct line",
                        method_output=dict(kind="va", countries=["US"], line="va_direct", industries=US_ASSEMBLY, scale=1.0)),
        notes=["Review F1 (known before the freeze, from the registered ranges alone): the replay's missing rate is at most 0.8 x 0.7 = "
               "0.56 of normal use a week, so over 5 weeks (9 beside) at most 2.8 (5.04) weeks of use go missing, below the stock's low "
               "end (3 in-sample, 6 leave-one-out): every draw is zero in both samples and both methods, and the counted test fails "
               "'under'. The counted spec stays as registered (the lead's recommendation (a)); FINAL says this outcome was known from "
               "spec arithmetic before any replay. The logged fix is the variant stock_unit_fix, beside, flagged known-informed.",
               "Review F6: about four fifths of Honda's lost units fell in November, after the replay's 5 weeks; 9 weeks beside."],
        beside=[dict(name="whole_chain", records=[21], counted=False,
                     why="D288 reading (1): the whole-chain row (0.98bn) is compared with direct plus supplier chain, reported "
                         "beside, not counted in the 4 of 5 (industries: choice C11; the assemblers' supplier chain includes services "
                         "and metals, wider than the record's NAICS 3361-3 value added per vehicle, review F8)",
                     method_output=dict(kind="va", countries=["US"], lines=["va_direct", "upstream_va"], industries=US_ASSEMBLY,
                                        scale=1.0),
                     assess=dict(kind="record", row=21, rule="two-sided bar on row 21")),
                dict(name="weeks_to_stockout_legacy_chips", records=[30], counted=False,
                     why="discriminating test: weeks from the ban to Honda's first cuts (row 30); this test exposes F1",
                     method_output=dict(kind="stockout_week", inputs=["legacy_chips"], country="US", scale=1.0),
                     assess=dict(kind="record", row=30, rule="two-sided bar on row 30; " + STOCKOUT_RULE))],
        variants=[dict(name="weeks_9", known_informed=False,
                       why="F6: the record's window Oct-Nov 2025 (9 weeks) beside the counted 5 (row 33); C9 (c)", weeks=9),
                  dict(name="stock_unit_fix", known_informed=True,
                       why="F1's logged fix (on_fail, a proposed deviation), KNOWN-INFORMED: RB3's counted result was known before the "
                           "freeze. The stock rows hold calendar weeks from the cut to the stop; read in weeks of normal use they are "
                           "the calendar weeks x the episode's missing rate (depth x share), as rc.stock.yttrium.jp already does "
                           "(RT9-039: 3.3 weeks is an upper bound). Uncounted.",
                       scale_rows={"rc.stock.legacy_chips.us": ["rc.depth.tcb.nexperia", "rc.bt.rb3.nexperia_share_of_discretes"],
                                   "rc.stock.legacy_chips.jp": ["rc.depth.tcb.nexperia", "rc.bt.rb3.nexperia_share_of_discretes"]})],
        no_output=[(23, "vehicles: the method has no unit output"),
                   (24, "Canada and Mexico: outside the method's countries (US, JP, NL, KR, TW); D288 keeps them a units row beside"),
                   (25, "a stock statement: evidence, not a method output"),
                   (26, "vehicles net of make-up: no unit output, and the method has no make-up after the cut"),
                   (27, "Japan's lines in vehicles: no unit output (Japan's value added is in the replay, not mapped to units)"),
                   (28, "an essentiality test (evidence for rc.k.legacy_chips): not a method output"),
                   (31, "a stock record (months at which lines did not stop): evidence, not a method output"),
                   (32, "a stock record (Europe): evidence, not a method output")]),
    "RB4": dict(
        episode="gallium and germanium 2023-24 (licensing from Aug 2023; US ban Dec 2024)",
        start="2023-08-01",
        countries=["US"],
        instruments=[dict(inputs=["gallium"], depth_row="rc.bt.rb4.depth.gallium.aug_dec_2023", depth_record=34,
                          why="F3: the episode's own depth on the replay's window: China's gallium exports Aug-Dec 2023 against 5/12 "
                              "of 2022 (RT9-062, the claim behind row 34), new row rc.bt.rb4.depth.gallium.aug_dec_2023 (harvest_bt.csv; "
                              "choice C26)"),
                     dict(inputs=["germanium"], depth_row="rc.bt.rb4.depth.germanium", depth_record=35,
                          why="the registered RB4 row, row 35: China's germanium exports, all destinations (germanium does not enter "
                              "the bar's observable; C15)")],
        row_assign={"rc.share.gallium.us": "rc.bt.rb4.share.gallium.us"},
        duration=dict(record=None, unit="weeks", weeks=22, why="the licensing ran on past the record; the replay covers the record's "
                      "window (choice C13)"),
        window=dict(weeks=22, why="row 45's ceiling is the 2023 dip in US gallium consumption: from the licensing (1 Aug 2023) to the "
                    "end of 2023, 153 days / 7 = 21.9 -> 22 weeks; choice C13"),
        observable=dict(record=45, branch="ceiling", ceiling=0.096,
                        reading="D288 notes / main's reply 026 (frozen): the zero/ceiling branch on recorded output loss as a share of "
                                "one year's US gallium use (ceiling 0.096); arrival depth and prices reported beside, not counted",
                        method_output=dict(kind="use_hit", input="gallium", country="US", scale=1.0)),
        notes=["F3: the China share is the episode's own (2022-23 China-origin arrivals over US metal imports, RT9-068 / RT9-064), not "
               "the truce-window rc.import_share.gallium.us; both new rows move against a pass.",
               "F5: the counted mapping (a), the output hit, is never above (b), the shortfall; (a) counts pending main's confirmation "
               "and (b) gets its own verdict beside."],
        beside=[dict(name="gallium_shortfall", records=[45], counted=False,
                     why="C12 (b) / F5: gallium not delivered after the stock, summed / 52, with its own verdict on row 45's ceiling",
                     method_output=dict(kind="shortfall", input="gallium", country="US", scale=1.0),
                     assess=dict(kind="ceiling", row=45, rule="ceiling branch on row 45 (0.096)")),
                _reroute_test("reroute_level_germanium", "germanium", "US", 36, 39,
                              "; germanium direct to the US (row 36) against US arrivals of Chinese germanium (row 39)")],
        variants=[],
        no_output=[(37, "US gallium import volume: the method has no trade flows"),
                   (38, "US germanium import volume: no trade flows"),
                   (40, "Japan's arrivals: border basis only, and Japan is not in the replay (choice C14)"),
                   (41, "Japan's arrivals: as row 40"),
                   (42, "price path: the method has no prices"),
                   (43, "price path: no prices"),
                   (44, "price path: no prices")]),
    "RB5": dict(
        episode="graphite 2023 (end-use review from Dec 2023)",
        start="2023-12-01",
        countries=["KR"],
        instruments=[dict(inputs=["graphite_natural"], depth_row="rc.bt.rb5.depth.kr", depth_record=47,
                          why="F8: Korea's own months, Dec 2023-Feb 2024 against the Jun-Oct 2023 mean (RT9-076, the claim behind row "
                              "47's central), new row rc.bt.rb5.depth.kr (harvest_bt.csv; choice C30); row 47's ends are Japan's. Natural "
                              "graphite only (row 53: artificial graphite was not cut); choice C16")],
        duration=dict(record=50, unit="months", weeks=17, why="row 50, 4 months until arrivals were back, x 52/12 = 17.3 -> 17 weeks"),
        window=dict(weeks=22, why="row 57's window, Dec 2023-Apr 2024"),
        observable=dict(record=57, branch="ceiling", ceiling=6.23,
                        reading="D288 notes reading (4): RB5's dollar ceiling is all Korean manufacturing, 6.23bn, tested on Korea "
                                "alone; the battery export fall (17.1%, mostly price) is context",
                        method_output=dict(kind="va", countries=["KR"], line="va_direct", industries=ICIO_MANUFACTURING, scale=1.0)),
        notes=["C18 / F8, Korea's price basis: the record is 2023 current US dollars (World Bank, RT9-096); the method's is 2025 dollars "
               "(route A). 2025 against 2024: KR manufacturing value-added deflator 117.63764 / 110.831689 (RT12-054, RT12c-012) x KRW "
               "per USD 1363.4381 / 1421.3963 (RT12c-003, RT12-012) = 1.018. 2023's deflator and rate are not in the evidence table, so "
               "2025 against 2023 is NOT quantified (flagged)."],
        beside=[_reroute_test("reroute_level_graphite", "graphite_natural", "KR", 47, 48,
                              "; row 47's ends are Japan's months (the central is Korea's)")],
        variants=[],
        no_output=[(46, "world border depth: an input reading, not an output"),
                   (49, "depth at arrival (Japan): border basis only, and Japan is not in the replay"),
                   (51, "pre-rule stock build: evidence for stock rows, not an output"),
                   (52, "a stock statement: evidence"),
                   (53, "artificial graphite not cut: evidence for the replay's scope (choice C16)"),
                   (54, "battery export value share: context (D288 reading 4), and the method has no export output"),
                   (55, "an index change: not a method output"),
                   (56, "battery export value: no trade output")]),
}

# ---------------------------------------------------------------------------------------------------------------- evidence map
# Same-event evidence from other blocks (ids not in RT9 that record the episode's own events). Part (a) is mechanical from the
# derivations: the ids an evidence-citing leave-one-out twin (the S3 auditor's re-derivations adopted by the lead, E6) drops from its
# row; part (b) is the builder's reading: event reports from the same source as one of the episode's RT9 claims, or the episode's own
# trade observations in another block. Choice C1.
SAME_EVENT_B: dict[str, list[tuple[str, str]]] = {
    "RB1": [("RMGR-020", "Suzuki Swift halt of 26 May 2025: the source and event of RT9-019"),
            ("RNDM-011", "CLEPA, months from the April 2025 controls to shutdowns: the source and event of RT9-018"),
            ("RT4-019", "CLEPA press release of 4 Jun 2025: the source of RT9-018")],
    "RB2": [("P4S-051-q1", "Caixin, Japan's heavy-rare-earth shortage, Aug 2026: the source of RT9-031"),
            ("V3G-FAB-F25", "TrendForce, Japan's yttrium and dysprosium imports H1 2026: the source of RT9-023")],
    "RB3": [("RT1-042", "Nexperia's own release on the 4 Oct 2025 order: the instrument of RB3 (as RT9-034)"),
            ("RT1-043", "the 9 Nov 2025 exemptions: the end of RB3's acute ban (as RT9-058)")],
    "RB4": [("RGA-002", "China's gallium exports in the first quarter of the Aug 2023 licensing: RB4's own depth series"),
            ("RWM-009", "China's gallium exports under licensing, 2023-24: RB4's own period"),
            ("RWM-012", "China's germanium exports, 2023-25: RB4's own period"),
            ("RWM-013", "US germanium imports 2025 vs 2024: the source of row 38 (RT9-067)")],
    "RB5": [("RT4-020", "KED, POSCO Future M's graphite inventory before 1 Dec 2023: RB5's own event (as RT9-082)")],
}

# ---------------------------------------------------------------------------------------------------------------- LOO rules
FAMILY_RULES: list[dict] = [
    dict(id="F1", match=dict(param=r"rc\.stock\.[a-z_0-9]+\.(us|jp|nl|kr|tw)", function="judgement", values=["3", "8", "26"]),
         what="the grade-D stock default 3 | 8 | 26 weeks (to_main 019 item 2; D294), the range of the RB1 and RB3 stops",
         by_episode={
             "RB1": dict(values=["3", "5.5", "26"],
                         reason="re-derived without RB1 as the S3 auditor did for rc.stock.magnet.us.loo_rb1 (E6, adopted by the lead): "
                                "from RB3's stops only (Honda 3.3 weeks RT9-039; European tier-1s 5-6.5 RT9-057; Toyota did not stop "
                                "RT9-056)"),
             "RB3": dict(values=["6", "7.4", "26"],
                         reason="re-derived without RB3 as the lead did for rc.stock.legacy_chips.*.loo_rb3 (G6): RB1's stops (Ford 6.4, "
                                "Suzuki 7.4, CLEPA 8.7 weeks) give 6 and 7.4; the high 26 rests on RB2's record (RT9-032)")}),
    dict(id="F2", match=dict(param=r"rc\.reroute\.[a-z_0-9]+\.(us|jp|nl|kr|tw)", function="judgement", values=["0", "0.15", "0.5"]),
         what="the grade-D rerouting default 0 | 0.15 | 0.5 (to_main 019 item 2), the range of the measured cases: Japan's yttria (RB2) "
              "and US germanium and gallium (RB4)",
         by_episode={
             "RB2": dict(values=["0", "0.13", "0.5"],
                         reason="re-derived without RB2 as the S3 auditor did for rc.reroute.hre.jp.loo_rb2 (E6): germanium to the US "
                                "0.13 (RT4-029; gallium RT4-028), widened to the default's ends"),
             "RB4": dict(values=["0", "0.12", "0.5"],
                         reason="re-derived without RB4 as the S3 auditor did for rc.reroute.gallium.us.loo_rb4 (E6): Japan's yttria 0.12 "
                                "(RT4-035, RT4-036), widened to the default's ends")}),
]

JUDGEMENT_RANGES: list[dict] = [
    dict(param=r"rc\.k\..+", values=["0", "0.5", "1"], source="S3 policy rows (4), D-HC-70: untested k is a grade-D judgement 0|0.5|1"),
    dict(param=r"rc\.depth\..+", values=["0", "0.5", "1"], source="the depth twins' judgement range (rc.depth.tcb.ann18.loo_rb1, to_main 019 item 6)"),
    dict(param=r"rc\.stock\..+", values=None, by_episode={"RB2": ["3", "8", "26"], "RB4": ["3", "8", "26"], "RB5": ["3", "8", "26"],
                                                           "RB1": ["3", "5.5", "26"], "RB3": ["6", "7.4", "26"]},
         source="the grade-D stock default (to_main 019 item 2; D294), itself re-derived without RB1 / RB3 (family rule F1)"),
    dict(param=r"rc\.reroute\..+", values=["0", "0.15", "0.5"], by_episode={"RB2": ["0", "0.13", "0.5"], "RB4": ["0", "0.12", "0.5"]},
         source="the grade-D rerouting default (to_main 019 item 2), itself re-derived without RB2 / RB4 (family rule F2)"),
]

# The builder's proposals for read rows the rules above do not settle (status no_judgement_range or lead). Never applied silently:
# each is a choice (C23-C25) and becomes a twin only when the lead registers it.
PROPOSALS: dict[tuple[str, str], dict] = {
    ("RB2", "rc.clock.reroute_q.hre"): dict(values=["0.5", "2", "8"], choice="C23"),
    ("RB2", "rc.clock.reroute_q.yttrium"): dict(values=["0.5", "2", "8"], choice="C23"),
    ("RB2", "rc.stockpile.jp"): dict(values=["0", "4", "26"], choice="C24"),
    ("RB1", "rc.clock.sub_full_q.magnet"): dict(values=["6", "28", "60"], choice="C25"),
}

# ---------------------------------------------------------------------------------------------------------------- choices
CHOICES: list[dict] = [
    dict(id="C1", episode="all", question="Which evidence is 'the episode's evidence' for the leave-one-out rows?",
         options=["(a) strict: the ids the episode's records cite, the RT9 claims tagged with the episode, closed over depends_on",
                  "(b) (a) plus same-event ids from other blocks: the ids each evidence-citing S3 twin (E6) drops from its row, and the "
                  "event reports listed in evidence_by_episode.same_event (same source or same event as an RT9 claim)",
                  "(c) (b) plus every id of the rows the lead gave an evidence-free fallback twin (stock.hre.jp, stock.yttrium.jp, "
                  "stock.gallium.us, stock.graphite_natural.kr, reroute.magnet.us, ...): wider, and includes general sources (JCER's "
                  "stockpile target, USGS stocks)"],
         recommendation="(b)",
         reason="Under (a) the 2025-26 trade records in RT4 (Japan's yttria RT4-035/036, US Ga/Ge RT4-028/029) are not RB2's or RB4's "
                "evidence, although the lead's own twins treat them so; (b) follows the lead's twins and adds only reports of the "
                "episodes' own events. Effect on the rows the replays read (all else equal): (b) adds rc.clock.reroute_q.hre and "
                ".yttrium and rc.stockpile.jp to RB2, and rc.clock.sub_full_q.magnet to RB1 (C23-C25); rows with registered twins are "
                "LOO rows under every option."),
    dict(id="C2", episode="RB1", question="Which inputs does RB1's depth reach?",
         options=["(a) Ann. 18's eight items (magnets and Sm, Gd, Tb, Dy, Lu, Sc, Y) at the magnet border depth (row 3)",
                  "(b) magnets only (the only item the depth record measures)"],
         recommendation="(a)", reason="TCB applies Ann. 18 to its eight items at this same depth (cases.yaml ann18, D-HC-72); the backtest "
                                      "tests that mapping. The elements' depth is not measured (row 3 is HS 8505.1110)."),
    dict(id="C3", episode="RB1", question="RB1's duration",
         options=["(a) row 5's central, 3.5 months (15 weeks)", "(b) row 5's high, 4 months (arrivals back in Aug; 17 weeks)",
                  "(c) drawn over 3-4 months"],
         recommendation="(a)", reason="Border basis (the S3 rule: stock, depth and rerouting on China's export series); the dollar step "
                                      "has one week count per run, so a drawn duration needs new code."),
    dict(id="C4", episode="all", question="Weeks from months or days",
         options=["(a) months x 52/12, days / 7, rounded to the nearest week", "(b) rounded up"],
         recommendation="(a)", reason="Neutral rounding; RB3 (5.1 weeks) is the only episode where a week matters by more than 10%."),
    dict(id="C5", episode="RB2", question="Which inputs does RB2's depth reach, and at what depth?",
         options=["(a) Dy, Tb and Y at rc.bt.rb2.depth (Tb oxide at the border, row 14)", "(b) Dy and Tb only",
                  "(c) (a) plus the other rare-earth compounds (row 17, arrival basis 0.51)"],
         recommendation="(a)",
         reason="Row 16 records yttrium oxide cut by 0.81 at arrival and the S3 twins of rc.stock.yttrium.jp and rc.reroute.yttrium.jp "
                "exist for RB2; China's direct yttrium oxide exports to Japan fell to about 1% (V3G-Y-F07), near row 14's 0.997, so one "
                "border depth serves the three. Row 17 is on arrival basis and names no element."),
    dict(id="C6", episode="RB2", question="RB2's duration",
         options=["(a) the record's window Dec 2025-Sep 2026, 43 weeks", "(b) from the text's date, 6 Jan 2026 (38 weeks)"],
         recommendation="(a)", reason="The de facto halt began in Dec 2025 (RT9-020's notes) and the ceiling's window starts there."),
    dict(id="C7", episode="RB2", question="Japan's yttria rerouting in RB2's replays",
         options=["(a) leave-one-out: rc.reroute.yttrium.jp.loo_rb2 (0|0.13|0.5); in-sample: zero, as in the headline",
                  "(b) zero in both, as in the headline (cases.yaml headline.reroute_zero)"],
         recommendation="(b) counted, with both Japan rules lifted beside (the lead's answer to review F4, pending main)",
         reason="Review F4: the headline's two Japan rules (yttrium.JP rerouting zero; stockpile not added to Dy/Tb) both rest on the "
                "2026 observation; lifting one and not the other was inconsistent, and both lifts reduce the loss. Counted: neither "
                "lifted. Beside, uncounted: variant both_lifted (leave-one-out sample)."),
    dict(id="C8", episode="RB3", question="How Nexperia's cut enters the stock-out (m = depth x China share x (1 - cover))",
         options=["(a) depth = rc.depth.tcb.nexperia (0.5|0.7|0.8, shipments halted) and the China share replaced by "
                  "rc.bt.rb3.nexperia_share_of_discretes (0.2|0.4|0.7)",
                  "(b) depth = halted x Nexperia's share, times the registered China share of legacy chips as well"],
         recommendation="(a)",
         reason="Main's reply 026 (S4 gap 7): the replay must not apply the 0.7 to the whole Chinese share of the users' discrete "
                "supply; the Nexperia share row is defined as Nexperia's share of the users' supply, so (b) counts China's share twice."),
    dict(id="C9", episode="RB3", question="RB3's duration",
         options=["(a) row 33's central, 5.1 weeks -> 5", "(b) 6 weeks (up)", "(c) the record's window Oct-Nov (9 weeks)"],
         recommendation="(a)", reason="The cut ended with the exemptions of 9 Nov; in the method the loss stops with the cut, so (c) "
                                      "equals (a) except for the week count."),
    dict(id="C10", episode="RB3", question="RB3's countries",
         options=["(a) US (the bar) and JP (beside)", "(b) US only"],
         recommendation="(a)", reason="Japan's lines that ship to the US are in the plan's observable; Mexico and Canada are outside "
                                      "the method (no output; D288 keeps them a units row beside)."),
    dict(id="C11", episode="RB3", question="The whole-chain row (beside, not counted): which method lines",
         options=["(a) direct + supplier-chain value added of BEA 336111+336112", "(b) direct value added of all NAICS 3361-3 plus the "
                  "assemblers' supplier chain"],
         recommendation="(a)", reason="The supplier chain of the assemblers already holds the parts makers' value added; (b) counts it "
                                      "twice."),
    dict(id="C12", episode="RB4", question="How 'recorded output loss as a share of one year's US gallium use' maps to the method",
         options=["(a) the use-weighted output hit of gallium's users, sum_j u_j min(1, k sh_j) / sum_j u_j (kint: x e_ij), summed over "
                  "the replay's weeks / 52", "(b) gallium not delivered after the stock (the shortfall), summed / 52"],
         recommendation="(a) counted pending main's confirmation (to_main 053), with (b) beside under its own verdict (review F5)",
         reason="The record is an output loss; RT9-064's notes read US gallium consumption as 'the nearest A measure of US output in "
                "Ga-using lines'. (b) is the gallium not consumed, which exceeds the output lost whenever k < 1."),
    dict(id="C13", episode="RB4", question="RB4's window",
         options=["(a) 1 Aug-31 Dec 2023 (22 weeks), the year of the consumption dip the ceiling is built on",
                  "(b) 52 weeks from 1 Aug 2023", "(c) to the US ban and beyond (2023-25)"],
         recommendation="(a)", reason="The ceiling is the 2023 dip against 2022 (RT9-073); a longer window compares losses after 2023 with "
                                      "a 2023 ceiling. The depth now matches the window too (C26)."),
    dict(id="C14", episode="RB4", question="RB4's countries",
         options=["(a) US only", "(b) US and JP"], recommendation="(a)",
         reason="The bar's record is a share of US gallium use; Japan's records are arrival depths (no output figure)."),
    dict(id="C15", episode="RB4", question="RB4's depth rows",
         options=["(a) the registered rc.bt.rb4.depth.gallium / .germanium (all destinations, rows 34, 35)",
                  "(b) germanium direct to the US (row 36, 1.0) for germanium"],
         recommendation="(a) for germanium; gallium's depth is now the window's (C26)",
         reason="Germanium does not enter the bar's observable (gallium use), so the germanium choice is immaterial (review C15)."),
    dict(id="C16", episode="RB5", question="RB5's scope",
         options=["(a) natural graphite, Korea only, at row 47's border depth, 17 weeks", "(b) natural and synthetic graphite",
                  "(c) Korea and Japan"],
         recommendation="(a)", reason="Row 53: artificial graphite was not cut; D288 reading (4): tested on Korea alone."),
    dict(id="C17", episode="RB5", question="RB5's method line",
         options=["(a) Korea's direct value added over ICIO manufacturing industries (C*)", "(b) over every industry"],
         recommendation="(a)", reason="The ceiling is all Korean manufacturing (row 57); graphite's users are manufacturers, so (a) and "
                                      "(b) should agree."),
    dict(id="C18", episode="all", question="Price basis: the method gives USD at 2025 prices; RB1-RB3's records are USD at 2024 prices, "
                                          "RB5's 'USD bn' (2023-24 dollars, basis unstated)",
         options=["(a) compare as is (scale 1), flagged", "(b) the lead registers rc.bt price rows (2025 / 2024) from RT12c and the "
                  "spec's scale reads them"],
         recommendation="(a)",
         reason="The gap is small against the bar: US manufacturing value-added deflator 2025/2024 = 121.316 / 121.0335 = 1.0023 "
                "(RT12c-006 and rc.price.va_defl.us); for Japan about 1.05 (GDP deflator 2025/2024 and the yen's rate, RT12c-002/008). "
                "It bears only on the band edges and on ceilings, never on the factor of 3. A scale needs a row (no value enters by hand)."),
    dict(id="C19", episode="all", question="Labels (reporting only, not the bar)",
         options=["(a) RB3 informative; RB1, RB2, RB4, RB5 ceiling checks only (every zero or below-ceiling record)",
                  "(b) only RB2 and RB5 ceiling checks (the two D288 names)"],
         recommendation="(a)", reason="D288: 'each test is labelled informative (a tight record or a two-sided band) or a ceiling check "
                                      "only'; RB1 and RB4 take the ceiling branch by the frozen readings, so they are not two-sided tests."),
    dict(id="C20", episode="all", question="The cascade (Ann. 61's foreign-direct rule)",
         options=["(a) 0 in every replay", "(b) TCB's rc.depth.tcb.ann61 for RB1/RB2"],
         recommendation="(a)", reason="Ann. 61 was announced in Oct 2025 and never in force (rc.depth.tcb.ann61's note); no episode had a "
                                      "foreign-direct rule."),
    dict(id="C21", episode="all", question="The headline rules of cases.yaml in the replays",
         options=["(a) as in the headline (fallback tokens; Japan's stockpile not added to hre; yttrium.JP rerouting zero), except C7",
                  "(b) none"],
         recommendation="(a)", reason="The backtest tests the method as the headline runs it."),
    dict(id="C22", episode="RB1, RB2, RB3, RB4", question="Family rules for the grade-D defaults (F1 stock 3|8|26, F2 rerouting "
                                                         "0|0.15|0.5) without the episode",
         options=["(a) the lead's and the S3 auditor's twin values for the same family (F1: RB1 3|5.5|26, RB3 6|7.4|26; F2: RB2 "
                  "0|0.13|0.5, RB4 0|0.12|0.5) for every row of the family the replay reads",
                  "(b) re-derive each row separately"],
         recommendation="(a)", reason="Each default is one judgement over the episodes' records, so its re-derivation without an episode "
                                      "is one value per episode; the twins already registered fix it. Each read row still needs its twin "
                                      "registered (loo.read, registered: false)."),
    dict(id="C23", episode="RB2", question="rc.clock.reroute_q.* (1|2|6 quarters) rests on RB2 alone (Japan's yttria rerouting over 2026, "
                                          "RT4-035/036) and no judgement range is recorded",
         options=["(a) proposal: 0.5 | 2 | 8 quarters, grade D (the central kept for want of any other record; both ends widened)",
                  "(b) keep 1|2|6 (not out of sample)", "(c) the lead's own range"],
         recommendation="(a) or (c); labelled: its central is NOT out of sample (review F9), both ends beside (variants "
                        "reroute_clock_0.5q, reroute_clock_8q)",
         reason="Without RB2 no record measures how fast rerouting builds; RB1's mirror (RT4-101) and RB4's "
                "Ga/Ge arrivals give levels, not clocks. This is a proposal, not a derivation."),
    dict(id="C24", episode="RB2", question="rc.stockpile.jp (0|4|26 weeks; read through yttrium) cites RB2's reports (RT4-022, B11-009) "
                                          "beside JCER's target (RT4-010) and METI's budget (RT4-011)",
         options=["(a) proposal: the same values re-derived from RT4-010/011 alone (the 60-180-day target sets them)",
                  "(b) the lead re-derives"],
         recommendation="(a)", reason="The row's reason sets its values from the stockpiling target; the 2026 reports only say stock was "
                                      "released."),
    dict(id="C25", episode="RB1", question="rc.clock.sub_full_q.magnet (6|28|60 quarters, the model's west row) cites RMGR-020 (Suzuki's "
                                          "2025 halt, RB1) among 30 ids",
         options=["(a) proposal: unchanged values without RMGR-020 (a stoppage date does not measure a substitution clock)",
                  "(b) the lead re-derives"],
         recommendation="(a)", reason="Only under C1 (b); the other 29 ids set the clock."),
    dict(id="C26", episode="RB4", question="Review F3: RB4's China share and gallium depth are not the episode's own",
         options=["(a) new rows from the episode's records: rc.bt.rb4.share.gallium.us 0.278|0.377|0.377 (2022-23 Chinese-origin "
                  "arrivals over metal imports, RT9-068/064) standing in for rc.share.gallium.us, and rc.bt.rb4.depth.gallium.aug_dec_2023 "
                  "0.526|0.776|1 (RT9-062 on the replay's window)", "(b) the registered rows (truce-window import share 0.080; calendar "
                  "2023 depth 0.53)"],
         recommendation="(a), the lead's proposed answer (pending main)",
         reason="The plan replays each episode with its own depth, dates and countries; both new rows move against a pass. Registered "
                "by the lead from harvest_bt.csv."),
    dict(id="C27", episode="RB3", question="Review F1: RB3 is zero in every draw by construction (stock low end above the most the "
                                          "replay can draw down)",
         options=["(a) freeze as registered; RB3 fails; on_fail's fix as a proposed deviation, the failed result kept",
                  "(b) a deviation now putting the stock rows on one unit"],
         recommendation="(a), the lead's recommendation (pending main)",
         reason="The counted spec stays as registered. The logged fix (stock in weeks of normal use = calendar stop-weeks x the "
                "episode's missing rate) is the variant stock_unit_fix, beside, uncounted, flagged known-informed: RB3's result was "
                "known before the freeze."),
    dict(id="C28", episode="RB3", question="Review F6: the replay's 5 weeks end before most of the recorded loss",
         options=["(a) 5 weeks counted (row 33), 9 weeks beside", "(b) 9 weeks counted"], recommendation="(a)",
         reason="Row 33 is the episode's duration; the record's window is reported beside as variant weeks_9."),
    dict(id="C29", episode="RB1, RB2, RB3, RB4, RB5", question="Discriminating tests beside the bar (review section 4), uncounted",
         options=["(a) rerouting level (border against arrival: RB1 rows 3/4, RB2 14/16, RB4 36/39, RB5 47/48), net supply missing "
                  "(RB2 row 19), weeks to stock-out (RB1 row 6, RB3 row 30, RB2 row 20 as a floor), each with its rule in its "
                  "assess block", "(b) none"],
         recommendation="(a)",
         reason="Two-sided records of grade A or B that test the rerouting default and the stock rows out of sample; the trace now "
                "carries the missing rate and the cover. They are the same for both methods (k does not enter)."),
    dict(id="C30", episode="RB5", question="Review F8: rc.depth.tcb.graphite_review takes its ends from Japan's months",
         options=["(a) rc.bt.rb5.depth.kr 0.729|0.786|0.828 from Korea's own months (RT9-076)", "(b) row 47 as registered"],
         recommendation="(a), the lead's proposed answer", reason="Korea's record has its own months; the replay is Korea-only (D288 "
                                                                   "reading 4). Row 47's central rounds the same figure (0.79)."),
    dict(id="C31", episode="RB2, RB5", question="Review F8: notes on RB2's scope against its ceiling and on Korea's price basis",
         options=["(a) stated in each episode's notes", "(b) not stated"], recommendation="(a)",
         reason="RB2: three inputs against a ceiling over every measure; all industries against three groups for four months. Korea: "
                "2025/2024 basis +1.8% quantified (RT12-054, RT12c-012, RT12c-003, RT12-012); 2025/2023 not quantified (no 2023 deflator "
                "or rate in the evidence table)."),
]


# ---------------------------------------------------------------------------------------------------------------- building

def _rd(p: Path) -> pd.DataFrame:
    return pd.read_csv(p, dtype=str, keep_default_na=False)


def _record(recs: dict, n: int | None) -> dict | None:
    if n is None:
        return None
    r = recs[n]
    return dict(row=n, id=r["id"], low=r["low"], central=r["central"], high=r["high"], unit=r["unit"], grade=r["grade"],
                text=r["observable"])


def _spec_unchecked() -> params.Spec:
    """params.spec() without the SHA-256 check (the builder rewrites one spec file and SHA256SUMS)."""
    cases = yaml.safe_load((params.SPEC / "cases.yaml").read_text())
    return params.Spec(hashes={}, cases=cases, inputs=pd.DataFrame(params._csv("inputs.csv")).set_index("input"),
                       concordance=params.concordance(), unread=pd.DataFrame(params._csv("unread.csv")), names={})


def twin_same_event(der: pd.DataFrame, strict: dict[str, set]) -> dict[str, list[tuple[str, str]]]:
    """Part (a) of the same-event map: for each evidence-citing twin <row>.loo_<ep>, the ids its row cites and it does not (and that are
    not another episode's strict evidence)."""
    out: dict[str, dict[str, str]] = defaultdict(dict)
    for t in der.index:
        if ".loo_rb" not in t:
            continue
        base, e = t.rsplit(".loo_", 1)
        ep = e.upper()
        tw = set(bt.cited(der.loc[t, "evidence_ids"]))
        if not tw or base not in der.index:
            continue
        for i in sorted(set(bt.cited(der.loc[base, "evidence_ids"])) - tw - strict[ep]):
            if not any(i in strict[o] for o in strict if o != ep):
                out[ep].setdefault(i, f"dropped by the twin {t} (S3 audit E6)")
    return {ep: sorted(v.items()) for ep, v in out.items()}


# ---------------------------------------------------------------------------------------------------------------- harvest_bt.csv
# Rows for the lead to register (python -m pipeline.derivations.register_new <file>): the episodes' own rows the review asked for
# (F3, F8) and the eleven leave-one-out twins the spec needs (F7). Each derivation is evaluated here with pipeline.derivations.methods.

HARVEST_FILE = bt.ROOT / "evidence" / "provenance" / "hillclimb" / "rederive" / "S5" / "harvest_bt.csv"
HCOLS = ["param_id", "name", "context", "file", "block", "unit", "placeholder", "ledger_id", "note", "source", "method", "function",
         "evidence_ids", "args", "reason"]
M = "pipeline.derivations.methods:"
TAG = " [new row, retaliation build S5 phase 1 (L8), for the lead's registration after main's answer to to_main 053]"


def _computed(inputs: dict, formula: dict, values: list[str]) -> str:
    return json.dumps(dict(inputs=inputs, formula=formula, value_low=values[0], value_central=values[1], value_high=values[2]))


def _judgement(values) -> str:
    return json.dumps(dict(value_low=str(values[0]), value_central=str(values[1]), value_high=str(values[2])))


def harvest_rows(der: pd.DataFrame, prow: pd.DataFrame) -> list[dict]:
    rows = []

    def add(pid, unit, note, method, function, ids, args, reason):
        rows.append(dict(param_id=pid, name="", context="main", file="params_retal/retal_cost.csv", block="retal_cost", unit=unit,
                         placeholder="n", ledger_id="", note=note, source="direct", method=method, function=M + function,
                         evidence_ids=ids, args=args, reason=reason + TAG))

    add("rc.bt.rb4.share.gallium.us", "share",
        "RB4 replay: China's share of US gallium supply in the episode's own years, 2022-23 (RT9-068, RT9-064). Stands in for "
        "rc.share.gallium.us in RB4's replay only.",
        "transformation", "computed", "RT9-068;RT9-064",
        _computed({"cn22": ["RT9-068", "4300"], "cn23": ["RT9-068", "2034"], "imp22": ["RT9-064", "11400"], "imp23": ["RT9-064", "11400"]},
                  {"low": "round((cn22 + cn23) / (imp22 + imp23), 3)", "central": "round(cn22 / imp22, 3)", "high": "round(cn22 / imp22, 3)"},
                  ["0.278", "0.377", "0.377"]),
        "New row; review F3 (S5_SPEC_REVIEW): the plan replays each episode with its own depth, dates, countries and duration, and the "
        "registered rc.import_share.gallium.us (0.040|0.080|0.376) is the 2025-26 truce window's. The episode's own share: US arrivals of "
        "unwrought gallium of Chinese origin, 4,300 kg in 2022 and 2,034 kg in 2023 (RT9-068, A), over US gallium metal imports of 11,400 kg "
        "in each year (RT9-064, A; rc.imports_supply.gallium.us is 1, so imports are the supply). Central and high = 2022, the last year "
        "wholly before the licensing (0.377); low = 2022-23 together (0.278), which includes the months after the cut. The range is "
        "narrow; the auditor applies the range rule.")
    add("rc.bt.rb4.depth.gallium.aug_dec_2023", "share",
        "RB4 replay: depth at China's border, gallium exports (both lines), all destinations, on the replay's own window Aug-Dec 2023 "
        "(RT9-062).",
        "transformation", "computed", "RT9-062",
        _computed({"oct": ["RT9-062", "250"], "nov": ["RT9-062", "1530"], "dec": ["RT9-062", "7030"], "y22": ["RT9-062", "94399"],
                   "y23": ["RT9-062", "44747"]},
                  {"low": "round(1 - y23 / y22, 3)", "central": "round(1 - (oct + nov + dec) / (y22 * 5 / 12), 3)", "high": "1"},
                  ["0.526", "0.776", "1"]),
        "New row; review F3: RB4's replay window is 1 Aug-31 Dec 2023 (C13), but rc.bt.rb4.depth.gallium's central 0.53 is calendar 2023 "
        "against 2022, which includes the June-July rush. On the window: China's exports Aug 0, Sep 0, Oct 250, Nov 1,530, Dec 7,030 kg "
        "(RT9-062, A) = 8,810 kg against 5/12 of 2022's 94,399 kg: 0.776 missing (central). High 1 = Aug-Sep 2023 (the record's own high). "
        "Low 0.526 = calendar 2023 against 2022 (44,747 kg; the record's central, which dilutes the window with the pre-control months).")
    add("rc.bt.rb5.depth.kr", "share",
        "RB5 replay: depth at China's border, natural graphite (2504.10) to Korea, Dec 2023-Feb 2024, Korea's own months (RT9-076).",
        "transformation", "computed", "RT9-076",
        _computed({"base": ["RT9-076", "3912"], "dec": ["RT9-076", "1062"], "jan": ["RT9-076", "774"], "feb": ["RT9-076", "672"]},
                  {"low": "round(1 - dec / base, 3)", "central": "round(1 - (dec + jan + feb) / (3 * base), 3)", "high": "round(1 - feb / base, 3)"},
                  ["0.729", "0.786", "0.828"]),
        "New row; review F8: rc.depth.tcb.graphite_review (0.24|0.79|0.99, row 47) takes its ends from Japan's months for a Korea-only "
        "replay. Korea's own months (RT9-076, A): Jun-Oct 2023 mean 3,912 t a month; Dec 1,062, Jan 774, Feb 672 t. Central = the three "
        "months together, 1 - 2,508 / 11,736 = 0.786 (row 47 rounds it to 0.79); low = December alone (0.729); high = February (0.828).")
    base_reason = ("New row; leave-one-out twin of {row} for the RB1 backtest (plan backtests.out_of_sample; family rule F1 of "
                   "pipeline/retal/spec/backtest_episodes.yaml, choice C22): {row} is the grade-D stock default 3 | 8 | 26 weeks, whose "
                   "low end and central rest on the RB1 and RB3 stops; re-derived without RB1 as the S3 auditor did for "
                   "rc.stock.magnet.us.loo_rb1 (E6): from RB3's records only (Honda's lines stopped 3.3 weeks after the ban, RT9-039; "
                   "European tier-1s were days from stopping at 5 to 6.5 weeks, RT9-057; Toyota, holding several months, did not stop, "
                   "RT9-056): 3 | 5.5 | 26 weeks. No RB1 record (Ford, Suzuki, CLEPA) informs it. Grade D. (Inherits the unit issue of "
                   "review F1: calendar weeks to a stop read as weeks of normal use.)")
    for el in ("re_dy", "re_gd", "re_lu", "re_sc", "re_sm", "re_tb", "yttrium"):
        row = f"rc.stock.{el}.us"
        add(f"{row}.loo_rb1", prow.loc[row, "unit"], f"leave-one-out twin of {row} for the RB1 backtest (family rule F1). Grade D.",
            "judgement", "judgement", "RT9-039;RT9-057;RT9-056", _judgement(["3", "5.5", "26"]), base_reason.format(row=row))
    for el in ("hre", "yttrium"):
        row = f"rc.clock.reroute_q.{el}"
        add(f"{row}.loo_rb2", prow.loc[row, "unit"], f"leave-one-out twin of {row} for the RB2 backtest (choice C23). Grade D. Its central "
            "is not out of sample.", "judgement", "judgement", "", _judgement(["0.5", "2", "8"]),
            f"New row; leave-one-out twin of {row} for the RB2 backtest (choice C23): the rerouting clock 1 | 2 | 6 quarters rests on "
            "RB2 alone (Japan's yttria rerouting over months 2-8 of the 2026 cut, RT4-035/036), and no judgement range is recorded. "
            "Without RB2 no record measures how fast rerouting builds (RB1's magnet mirror RT4-101 and RB4's Ga/Ge arrivals give levels, "
            "not clocks). A grade-D judgement: both ends widened to 0.5 and 8 quarters; the central 2 is kept for want of any other record, "
            "so the central is NOT out of sample (review F9); the replay reports both ends beside.")
    row = "rc.stockpile.jp"
    add(f"{row}.loo_rb2", prow.loc[row, "unit"], f"leave-one-out twin of {row} for the RB2 backtest (choice C24). Grade D.",
        "judgement", "judgement", "RT4-010;RT4-011", _judgement(["0", "4", "26"]),
        f"New row; leave-one-out twin of {row} for the RB2 backtest (choice C24): the row cites RB2's 2026 reports (Caixin RT4-022; the "
        "2026 releases, B11-009) beside JCER's statement of the JOGMEC target (60 days of domestic consumption, up to 'such as 180 days' "
        "for high-risk minerals, RT4-010, B) and METI's budget for its expansion (RT4-011). Re-derived from RT4-010/011 alone the values "
        "stand: 0 (nothing held for the material), 4 (about half of the 60-day target, 8.6 weeks, as the target includes private "
        "inventories), 26 (the 180-day case). The 2026 reports said only that stock was released; without them the central could be "
        "higher (the review's reading), so keeping 4 is the strict side. Grade D.")
    row = "rc.clock.sub_full_q.magnet"
    d = der.loc[row]
    ids = ";".join(i for i in bt.cited(d["evidence_ids"]) if i != "RMGR-020")
    add(f"{row}.loo_rb1", prow.loc[row, "unit"], f"leave-one-out twin of {row} for the RB1 backtest (choice C25).", d["method"],
        d["function"].split(":")[-1], ids, d["args"],
        f"New row; leave-one-out twin of {row} for the RB1 backtest (choice C25): the row (the model's west.nd_magnet.soften_full_q "
        "derivation) cites RMGR-020, Suzuki's halt of 26 May 2025 (RB1's event, the source of RT9-019), among 30 ids. A stoppage date "
        "does not measure the clock to full substitution; the other 29 ids set it. The same derivation without RMGR-020: values unchanged.")
    return rows


def harvest_text(rows: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=HCOLS, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def check_harvest(rows: list[dict], ctx) -> list[tuple[str, tuple]]:
    """Every harvest derivation evaluated with the method's own checks (as register_new does)."""
    from pipeline.derivations.methods import call
    out = []
    for r in rows:
        ids = bt.cited(r["evidence_ids"])
        missing = [i for i in ids if i not in ctx.evidence]
        assert not missing, (r["param_id"], missing)
        out.append((r["param_id"], call(r["function"], ctx, ids, r["args"])))
    return out


def pending_names() -> list[str]:
    """Harvest rows not yet in params_retal (the lead registers them)."""
    if not HARVEST_FILE.exists():
        return []
    have = set(params.load(params.PARAMS_DIR).index)
    return [r for r in _rd(HARVEST_FILE)["param_id"] if r not in have]


# ---------------------------------------------------------------------------------------------------------------- dry run and build

def dry_reads(sp: params.Spec, table: pd.DataFrame, episodes: dict, extra: list[str] | tuple = ()) -> dict[tuple[str, str, str, str], set[str]]:
    """Rows each replay reads, by episode, method, sample and variant: a structural run in which every row is the constant 0.5 (no row's
    value enters; the outputs are discarded unread), through bt.structural_run, the code path phase 2 takes (the same case and
    overrides, the LOO swap of the episodes' `loo.read` twins, the row assignments and the variants' operations). `episodes`: the
    spec's episodes (or EPISODES before their LOO lists exist); `extra`: row names not yet registered (harvest_bt.csv)."""
    from model.core import PARAM_COLUMNS

    from .draws import central
    names = list(table.index) + [x for x in extra if x not in table.index]
    syn = pd.DataFrame([[k, "t", "", "0.5", "", "u", "n", "", ""] for k in names], columns=PARAM_COLUMNS).set_index("param")
    P = central(syn)
    out = {}
    for ep_id, ep in episodes.items():
        for method in dollar.METHODS:
            for sample in bt.SAMPLES:
                for v in [None] + list(ep.get("variants", [])):
                    if v is not None and sample not in v.get("samples", bt.SAMPLES):
                        continue
                    res, _ = bt.structural_run(ep_id, ep, P, sp, method, sample, dollar.Exposure.ones(), v)
                    out[(ep_id, method, sample, (v or {}).get("name", ""))] = set(res.read)
                    del res
    return out


def read_sets(spec: dict | None = None) -> dict:
    """The dry run's read sets for the spec's own episodes (phase 2's `allowed`)."""
    spec = spec if spec is not None else bt.load_spec()
    return dry_reads(_spec_unchecked(), params.headline_table(params.load(params.PARAMS_DIR)), spec["episodes"], pending_names())


def _assessment(recs: dict, a: dict) -> dict:
    """A beside row's assessment block from the frozen records (see the rule in each)."""
    k = a["kind"]
    if k == "record":
        r = recs[a["row"]]
        return dict(branch="two_sided", central=r["central"], low=r["low"], high=r["high"], rule=a["rule"])
    if k == "ceiling":
        r = recs[a["row"]]
        return dict(branch="ceiling", central=r["central"], low=r["low"], high=r["high"], ceiling=float(r["high"]), rule=a["rule"])
    if k == "floor":
        r = recs[a["row"]]
        return dict(branch="floor", central=r["central"], low=r["low"], high=r["high"], floor=float(r["central"]), rule=a["rule"])
    if k == "reroute_pair":
        b, v = recs[a["border"]], recs[a["arrival"]]
        bc, bl, bh = float(b["central"]), float(b["low"] or b["central"]), float(b["high"] or b["central"])
        ac, al, ah = float(v["central"]), float(v["low"] or v["central"]), float(v["high"] or v["central"])
        return dict(branch="two_sided", central=round(1 - ac / bc, 4), low=round(max(0.0, 1 - ah / bl), 4),
                    high=round(min(1.0, 1 - al / bh), 4), rule=a["rule"])
    raise ValueError(k)


def build() -> dict:
    recs = {r["row"]: r for r in bt.records()}
    claims = bt.claims_table()
    der = _rd(DER).set_index("param_id")
    prow = _rd(bt.ROOT / "evidence" / "tables" / "parameter_rows.csv").set_index("param_id")
    sp = _spec_unchecked()
    full = params.load(params.PARAMS_DIR)
    table = params.headline_table(full)
    from pipeline.retal.devparams import context
    ctx = context()

    harvest = harvest_rows(der, prow)
    hvals = dict(check_harvest(harvest, ctx))
    pending = [r["param_id"] for r in harvest if r["param_id"] not in full.index]

    strict = {e: bt.episode_evidence(e, list(recs.values()), claims) for e in bt.EPISODES}
    twin_part = twin_same_event(der, strict)
    same_event = {e: [dict(id=i, why=w) for i, w in twin_part.get(e, [])] +
                  [dict(id=i, why=w) for i, w in SAME_EVENT_B.get(e, []) if i not in dict(twin_part.get(e, []))]
                  for e in bt.EPISODES}
    for e in bt.EPISODES:
        missing = [x["id"] for x in same_event[e] if x["id"] not in ctx.evidence]
        assert not missing, f"{e}: same-event ids not in the evidence table: {missing}"

    for ep in EPISODES.values():
        ep["weeks"] = min(int(ep["duration"]["weeks"]), int(ep["window"]["weeks"]))
    reads = dry_reads(sp, table, EPISODES, pending)      # pass 1: before the LOO lists exist (no swap)

    def vals(name):
        if name in full.index:
            return [str(full.loc[name, c]) for c in ("value_low", "value_central", "value_high")]
        return list(hvals[name]) if name in hvals else None

    def make(reads):
        episodes, bound = {}, set()
        for ep_id, ep in EPISODES.items():
            _episode(ep_id, ep, reads, episodes, bound)
        return episodes, bound

    def _episode(ep_id, ep, reads, episodes, bound):
        evid = strict[ep_id] | {x["id"] for x in same_event[ep_id]}
        own = tuple(x["depth_row"] for x in ep["instruments"]) + tuple(ep.get("row_assign", {}).values())
        read_any = set().union(*(v for k, v in reads.items() if k[0] == ep_id))
        bound |= read_any | set(own)
        read_any |= set(ep.get("loo_force", []))
        hit = bt.hits(evid, der)
        hit += [r for r in own if r not in hit]
        hit += [t.rsplit(".loo_", 1)[0] for t in der.index if t.endswith(f".loo_{ep_id.lower()}") and t.rsplit(".loo_", 1)[0] not in hit]
        read_rows, not_read = [], defaultdict(list)
        for pid in sorted(hit):
            rd = bt.rederive(pid, der, evid, ctx, ep_id, FAMILY_RULES, JUDGEMENT_RANGES, own_depth=own)
            if pid not in read_any:
                not_read[rd.status].append(pid)
                continue
            x: dict = dict(row=pid, status=rd.status, twin=rd.twin, values=list(rd.values) if rd.values else None, note=rd.note,
                           current=vals(pid))
            if rd.status in ("no_judgement_range", "lead"):
                prop = PROPOSALS.get((ep_id, pid))
                if prop:
                    x.update(status="proposal", values=list(prop["values"]), note=rd.note + f"; builder's proposal, choice {prop['choice']}")
            if x["twin"]:
                x["registered"] = bool(x["twin"] in full.index)
                bound.add(x["twin"])
                tv = vals(x["twin"])
                if tv is not None and x["values"] is not None:
                    assert [float(v) if v else None for v in tv] == [float(v) if v else None for v in x["values"]], (pid, tv, x["values"])
            read_rows.append(x)
        ins = [dict(inputs=list(x["inputs"]), depth_row=x["depth_row"], depth_record=_record(recs, x["depth_record"]),
                    depth_values=vals(x["depth_row"]), registered=x["depth_row"] in full.index, why=x["why"]) for x in ep["instruments"]]
        ob = ep["observable"]
        o = dict(record=_record(recs, ob["record"]), branch=ob["branch"], ceiling=ob["ceiling"], reading=ob["reading"],
                 method_output=ob["method_output"])
        beside = [dict(name=b["name"], records=[dict(record=_record(recs, n)) for n in b["records"]], counted=False, why=b["why"],
                       method_output=b["method_output"], assess=_assessment(recs, b["assess"])) for b in ep["beside"]]
        episodes[ep_id] = dict(
            episode=ep["episode"], label=bt.label(ob["branch"]), start=ep["start"], countries=list(ep["countries"]),
            instruments=ins, cascade=0, row_assign=dict(ep.get("row_assign", {})),
            headline_overrides=ep.get("headline_overrides", {}),
            duration=dict(record=_record(recs, ep["duration"]["record"]), unit=ep["duration"]["unit"], weeks=ep["duration"]["weeks"],
                          why=ep["duration"]["why"]),
            window=dict(ep["window"]), weeks=ep["weeks"],
            observable=o, beside=beside, variants=list(ep.get("variants", [])), notes=list(ep.get("notes", [])),
            no_output=[dict(record=_record(recs, n), why=w) for n, w in ep["no_output"]],
            loo=dict(read=read_rows, not_read={k: dict(count=len(v), rows=v) for k, v in sorted(not_read.items())}),
            rows_read=dict(count=len(read_any)))
    episodes, _ = make(reads)                            # pass 2: the same path phase 2 takes, with the LOO swaps
    reads = dry_reads(sp, table, episodes, pending)
    episodes, bound = make(reads)
    again = dry_reads(sp, table, episodes, pending)
    assert again == reads, "the dry run's read sets are not at a fixed point"
    vsha, present = bt.rows_values_sha(full, bound)
    binding = dict(
        rule="phase 2 refuses unless every hash below matches the tree, the builder reproduces this file byte for byte, every twin "
             "is registered at the values above, and nothing is pending",
        spec_files={k: v for k, v in sorted(params.spec_hashes().items()) if k != "backtest_episodes.yaml"},
        code=bt.code_hashes(),
        params=dict(dir="params_retal", names=sorted(bound), names_sha256=bt.names_sha(bound), values_sha256=vsha, present=present,
                    pending=pending))
    return dict(
        version=2,
        plan="analysis_plan.yaml retaliation_cost.backtests (registration, episodes, out_of_sample, pass_bar, kint, on_fail); D288 "
             "notes (the frozen readings); D297 (kint); the independent review S5_SPEC_REVIEW.md (F1-F9) and the lead's proposed "
             "answers (to_main 053, pending main)",
        records=dict(file="evidence/provenance/hillclimb/rederive/RT9/episodes_verified.csv", sha256=bt.RECORDS_SHA, rows=bt.RECORDS_ROWS),
        freeze=dict(deviation=bt.FREEZE_ID, rule="phase 2 runs only if this file's SHA-256 is in the deviation's notes, written directly "
                    "after the file name; and only after harvest_bt.csv is registered and this file rebuilt (binding.params.pending empty)"),
        harvest=dict(file=str(HARVEST_FILE.relative_to(bt.ROOT)), rows=[r["param_id"] for r in harvest]),
        draws=dict(n=1000, seed=1, table="params_retal headline table (rows noted SENSITIVITY ONLY excluded)", common_random_numbers=True),
        methods=list(dollar.METHODS),
        samples=dict(loo="the test: rows resting on the episode read their leave-one-out twins",
                     in_sample="the full rows: a fit check only"),
        pass_bar=dict(band=list(bt.BAND), factor=bt.FACTOR, ceiling_share=bt.CEILING_SHARE, build_min=bt.BUILD_MIN, of=5,
                      two_sided="central inside the 5-95% band and the median within a factor of 3 of the central (central > 0)",
                      ceiling="record zero or below a stated ceiling: at least 25% of draws at or below the ceiling",
                      report="over- or under-prediction, the ratio median / central, and the record's percentile in the draws",
                      counted="only each episode's `observable` counts toward the 4 of 5; every beside row and variant has its own "
                              "verdict, printed, never counted"),
        kint_rule="D297: if the registered method fails the 4-of-5 bar and more of its failing episodes over-predict than under-predict, "
                  "and kint passes, kint becomes the headline (both printed, the switch disclosed); if both fail, both are reported "
                  "with no further tuning. Applied to the leave-one-out results of the counted observables.",
        final_disclosure=[
            "Four of the five tests are ceiling checks against grade-C detection ceilings; a method that predicts no loss passes them.",
            "RB3 is zero in every draw by construction (review F1), known from spec arithmetic before any replay; the logged fix is beside, "
            "flagged known-informed.",
            "Per ceiling check (phase-2 output columns): share_zero (draws exactly zero), share_at_or_below, ratio_to_ceiling (median / "
            "ceiling), q95_to_ceiling.",
            "No backtest tests k, the industry split or anything beyond 43 weeks; the headlines run six years.",
            "Leave-one-out and in-sample side by side; the choices that moved toward a pass (C7 as first written, C12) with the "
            "alternative's verdict beside (variant both_lifted; gallium_shortfall).",
            "These tests do not separate the registered method from kint unless one of them fails."],
        evidence_by_episode={e: dict(strict=sorted(strict[e]), same_event=same_event[e]) for e in bt.EPISODES},
        family_rules=FAMILY_RULES, judgement_ranges=JUDGEMENT_RANGES,
        binding=binding,
        episodes=episodes, choices=CHOICES)


HEADER = """# The S5 backtests' replay specification (phase 1; analysis_plan.yaml retaliation_cost.backtests; D288, D297).
# GENERATED by python -m pipeline.retal.build_backtest_spec from the frozen records (RT9 episodes_verified.csv, SHA-256 checked),
# the plan's readings and the derivations; do not edit by hand. Hashed in spec/SHA256SUMS. Frozen when the lead records this file's
# SHA-256 in deviation D315's notes: python -m pipeline.retal.backtest --phase2 refuses to run until then.
# Every choice that is not mechanical is under `choices`, for the lead's review before phase 2.
"""


def render(spec: dict) -> str:
    return HEADER + yaml.safe_dump(json.loads(json.dumps(spec)), sort_keys=False, width=140, allow_unicode=True)


def write(text: str) -> str:
    OUT.write_text(text)
    h = hashlib.sha256(text.encode()).hexdigest()
    sums = params.SPEC / "SHA256SUMS"
    lines = [ln for ln in sums.read_text().splitlines() if ln.strip() and not ln.endswith(" backtest_episodes.yaml")]
    lines.append(f"{h} backtest_episodes.yaml")
    sums.write_text("\n".join(sorted(lines, key=lambda x: x.split(maxsplit=1)[1])) + "\n")
    return h


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="rebuild and compare with the committed file byte for byte")
    a = ap.parse_args(argv)
    text = render(build())
    htext = harvest_text(harvest_rows(_rd(DER).set_index("param_id"),
                                      _rd(bt.ROOT / "evidence" / "tables" / "parameter_rows.csv").set_index("param_id")))
    if a.check:
        same_h = HARVEST_FILE.exists() and HARVEST_FILE.read_text() == htext
        print("harvest_bt.csv: " + ("same" if same_h else "DIFFERS"))
        same = OUT.exists() and OUT.read_text() == text
        print("backtest_episodes.yaml: " + ("same" if same else "DIFFERS"))
        return 0 if same and same_h else 1
    HARVEST_FILE.parent.mkdir(parents=True, exist_ok=True)
    HARVEST_FILE.write_text(htext)
    h = write(text)
    print(f"backtest_episodes.yaml: SHA-256 {h}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
