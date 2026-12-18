"""Build the article pack: A3, A11, A12 (+ range-only variants), A17, A19, A20, A21, A22, A24, and from the grid run
grid-20261209-1857fdc1: A1 (x4), A2, A8, A9, A13, A14, A15, A18, A25, A26, NDAA_PROVISIONS.csv + captions.txt, footnotes.txt, ARTICLE_NUMBERS.csv,
COMPLIANCE.csv. Figures go to OUT/figures/; a copy of every data CSV and the numbers go to validation/restructure/artfig/data/ (rule 6).

usage: python validation/restructure/artfig/src/build_pack.py OUT_DIR
Run identity (grid run, build, export, dates, caption tail) from packenv.py: MATCH_BUILD, MATCH_GRID_DATE, MATCH_GRID_RUN,
MATCH_GRID_COMMIT, MATCH_QEXPORT, MATCH_GRID_CSV, MATCH_PACK_DATE, MATCH_NDAA_TEXT, MATCH_CAPTION_TAIL (defaults = the 9 Dec pack);
the stock-definition wording from stockdef.py (MATCH_STOCK_DEF, MATCH_STOCK_LABEL)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

LANE = Path(__file__).resolve().parents[1]
REPO = LANE.parents[2]
sys.path.append(str(REPO))  # the repo root, for pipeline.paths
from pipeline.paths import release_dir  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import packenv  # noqa: E402  (the one place for the run identity; defaults = the 9 Dec pack)
import stockdef  # noqa: E402  (the headline stock definition's wording)

BUILD_X = packenv.BUILD  # the GRID-export build (MATCH_BUILD; one switch, shared with artgrid.py)
RETAL_BUILD = "98a6372d"  # the retaliation dollar runs' build (A11/A12/A21): no grid dependency, fixed

SRC = "validation/restructure/artfig/src"
DATA = "validation/restructure/artfig/data"
GRID_COMMIT = packenv.GRID_COMMIT  # MATCH_GRID_COMMIT; default 57576bbe for bb59b233
DATED = f"{packenv.ESTIMATES_AS_OF} ({{w}}; {packenv.NDAA_TEXT})."


def dated(b):
    """One build-id wording everywhere: grid figures cite model code + the grid-output commit; the retaliation
    dollar figures cite the build of their runs."""
    if not b:
        return f"Sourced data as of {packenv.PACK_DATE}; no model estimate."
    if b == RETAL_BUILD:
        return DATED.format(w=f"retaliation dollar runs at build {RETAL_BUILD}")
    return DATED.format(w=packenv.build_words(b))


NCOLS = ["key", "quantity", "scenario_state", "date", "unit", "p05", "p25", "p50", "p75", "p95", "n_draws", "run_id", "source_column"]

CAPTIONS = {
    "A3": (
        "The FY27 NDAA's deadlines all run from enactment, so the date it is signed sets them. We assume enactment between "
        "15 Dec 2026 and 31 Jan 2027 and date each deadline over that window (no single enactment date is shown). China's two truce suspensions end first: the October 2025 "
        "package on 10 Jan 2027 and the US-only gallium, germanium and antimony ban on 27 Jan (MOFCOM). Only Sec. 10321's licence requirement, which starts at enactment, can come sooner. Sec. 10321 (ECRA 1758A) "
        "has no sunset; from month 18 Commerce may change its chip thresholds. Assumption: the model starts every lever in one "
        "quarter, 2027Q3 at the central, drawn evenly from 2027Q3 to 2028Q2 (never before the run's enactment + 150 days). Blue: the deadlines at which a control takes effect (licences required; remote-access final rules; ally certification and US controls, and the latest date with the one-time waiver; the chip security requirement and interim final rule); grey: reports, reviews and proposed rules. Text pages: Sec. 10321 pp. 3843, 3848, 3851-52; "
        "Sec. 10323 pp. 3870-77, 3881-82; Secs. 10305-06 pp. 3804-08. {dated} Code: {src}/a3_timeline.py; data: {data}/A3_data.csv.",
        BUILD_X,
    ),
    "A11": (
        "We estimate the West's value added lost if neither truce suspension is renewed: the October 2025 package and the "
        "US-only ban return together. West = the US, Japan, South Korea, the Netherlands and Taiwan. Bars span the 5th-95th "
        "percentile of 10,000 model runs (named states: no central value); darker bars: first 12 months (2027), lighter: first "
        "24 months (2027-28). West total, first 12 months, 2025 dollars: $320M-$1.1bn leaky, $770M-$2.3bn strict. Assumptions: two "
        "enforcement states shown separately (leaky: rerouting tolerated; strict: third-country routes policed); contracts "
        "re-priced pro rata after 3 months; no retaliation beyond the two truce packages. * US uses, no industry row: the US-only ban's residual US use "
        "(mostly antimony), which has no industry in the input-output tables (footnote A11.4). Each package alone and China's other "
        "options are in footnote A11.3 (not drawn). {dated} Code: {src}/a11_a12_truce.py; "
        "data: {data}/A11_data.csv.",
        RETAL_BUILD,
    ),
    "A12": (
        "The same two states by economy. Japan's share of the West's first-12-month loss, per run: 26-77% leaky, 15-58% "
        "strict; the US share: 4-27% leaky, 17-60% strict (5th-95th percentile). Japan loses more than the US in 99% of "
        "leaky-state model runs and 45% of strict-state model runs. Shares of model runs are not probabilities. Bars span the "
        "5th-95th percentile of 10,000 model runs (named states: no central value); one colour per economy, darker: first 12 "
        "months (2027), lighter: first 24 months (2027-28). {dated} Code: {src}/a11_a12_truce.py; data: {data}/A12_data.csv.",
        RETAL_BUILD,
    ),
    "A19": (
        "China's monthly exports of rare-earth permanent magnets (GACC code 85051110, the rare-earth line of HS 8505.11), "
        "January 2024 to December 2025, to the world and to the US, in tonnes. Each point is a calendar-month total, drawn at mid-month. By our count, April-June 2025 exports to the "
        "world were 52% below April-June 2024, and May 2025 exports to the US 93% below May 2024; by July 2025 exports to the world were 6% above July 2024. Log scale, so the US line reads. Customs data, not model output. "
        "Sources: GACC statistics portal (raw files downloaded 8 Oct 2026, sha256 in raw/manifests/trade.csv); MOFCOM/GAC "
        "Announcement 2025 No. 18; Ford's Chicago plant: Bloomberg via Fortune, 13 Jun 2025, and Reuters. Code: {src}/a19_magnets.py; "
        "data: {data}/A19_data.csv.",
        None,
    ),
    "A20": (
        "The two Chinese export-control packages suspended under the 2025 truce, as written. The October 2025 package (MOFCOM/GAC "
        "2025 Nos. 55-58, MOFCOM 2025 Nos. 61 and 62) is a licensing regime and returns on 11 Jan 2027; the US-only ban "
        "(MOFCOM 2024 No. 46, item 2) is an in-principle ban and returns on 28 Jan 2027. The ban on dual-use exports to US "
        "military end users (item 1) was never suspended. China's world share is not shown per item: only gallium has a primary "
        "source in hand (99% of world primary low-purity output, USGS Mineral Commodity Summaries 2026). Sources: MOFCOM texts "
        "as held in the retaliation repository's evidence table at b115381 (ids in the data file). Code: {src}/a20_packages.py; "
        "data: {data}/A20_data.csv.",
        None,
    ),
    "A21": (
        "We estimate what Beijing's options would cost the West (the US, Japan, South Korea, the Netherlands and Taiwan) in "
        "value added in the first 12 months (January-December 2027, 2025 dollars). Lines span the 5th-95th percentile of "
        "10,000 model runs; no central value, as these are named states. Rows overlap and are not additive: both truce "
        "packages lapse, leaky $320M-$1.1bn and strict $770M-$2.3bn; a licence squeeze with every text renewed $4.2bn-$12bn; "
        "a crackdown (texts lapse plus policing) $12bn-$33bn. A targeted cut of AI inputs (optics, boards, fab materials) is not in "
        "the dollar model: the model measures it in months of Western compute delay (0.3-6.0 at end-2030), so it is not shown. {dated} Code: {src}/a21_options.py; data: {data}/A21_data.csv.",
        RETAL_BUILD,
    ),
    "A22": (
        "Each Chinese export control of 2025 (red) and the US concessions that followed (blue), with the calendar days between them by our "
        "count: MOFCOM/GAC 2025 No. 18 (4 Apr) was followed by BIS rescinding its EDA licence letters (2 Jul, +89 days) and "
        "the assurance that H20 licences would be granted (14 Jul, +101 days); MOFCOM 2025 No. 61 (9 Oct) by the Busan deal "
        "(White House fact sheet, 1 Nov, +23 days) and the BIS rule staying the Affiliates rule for a year (12 Nov, +34 days). "
        "Lutnick's link between the chip sales and the magnets deal is from a secondary report of his CNBC interview. Sources "
        "captured 9 Dec 2026 (~/match_data/captures_2026-12-09_artfig, sha256 per file). Code: {src}/a22_concessions.py; "
        "data: {data}/A22_data.csv.",
        None,
    ),
    "A24": (
        "Approval rates on one axis. Grey (sourced): BIS approved 113 of 169 licence applications for Huawei's suppliers "
        "between 9 Nov 2020 and 20 Apr 2021 (67% by our count; reported as 69%), and more than 91% for SMIC's suppliers, per "
        "BIS data released by the House Foreign Affairs Committee on 21 Oct 2021. Blue (model inputs, not outputs): the "
        "approval rate the model implies under Sec. 10323, 1 minus the assumed share of each cut that binds: tools 20% "
        "(whisker 0-80%, from the assumed range 0.2-1 of the binding share), spare parts 30% (0-90%), servicing 50% (1 minus "
        "a case-by-case denial share of 0.5; whisker 0-90%, from its assumed range 0.1-1), covered facilities 0% "
        "(prohibited outright). {dated} Code: {src}/a24_approvals.py; data: {data}/A24_data.csv.",
        BUILD_X,
    ),
    "A17": (
        "How the ChinaTalk compute model is built. Most inputs carry a range (1,441 of 1,743 parameter rows; the rest are "
        "fixed values); the grid runs each scenario 10,000 times, and figures report the median and the 5th-95th "
        "percentile of those runs (a figure run at fewer draws says so). Model size counted from this build. {dated} "
        "Code: {src}/a17_methods.py; data: {data}/A17_data.csv.",
        BUILD_X,
    ),
}

def _repro_now() -> str:
    """A17.4 on a new build: only what this tree and the release folder show (MATCH_PUBLIC_RELEASE: tools/reproduce.sh, the manifest-only
    captures). Without the release folder (e.g. a fresh clone) the same facts without the capture count; never a placeholder (packs2,
    lead: the facts-based wording is accepted, no HAND-CHECK / PLEASE CONFIRM text in a pack)."""
    rel = Path(os.environ.get("MATCH_PUBLIC_RELEASE", "<offload volume>/release/compute-model"))  # the published 1.0.0 folder (read only)
    mo = rel / "raw" / "MANIFEST_MANIFEST_ONLY.csv"
    if not ((rel / "tools" / "reproduce.sh").exists() and mo.exists()):
        return (f"Reproducibility, as of {packenv.PACK_DATE}: compute-model ships tools/reproduce.sh, which rebuilds the grid, the "
                "figure lanes and the article numbers from a checkout and compares them with the release's outputs; this pack was "
                f"rebuilt with it on model code {packenv.BUILD}. Third-party source captures that cannot be redistributed are listed by "
                "address and hash only (raw/MANIFEST_MANIFEST_ONLY.csv), so not every source is saved in the public repository.")
    n_mo = sum(1 for _ in open(mo)) - 1
    return (f"Reproducibility, as of {packenv.PACK_DATE}: compute-model 1.0.0 ships tools/reproduce.sh, which rebuilds the grid, the "
            "figure lanes and the article numbers from a checkout and compares them with the release's outputs; this pack was rebuilt "
            f"with it on model code {packenv.BUILD} (article numbers: no problems; what moved from 1.0.0 is listed in NUMBERS_DIFF.csv). "
            f"In 1.0.0, {n_mo:,} third-party source captures are listed by address and hash only (raw/MANIFEST_MANIFEST_ONLY.csv), "
            "so not every source is saved in the public repository.")


FOOTNOTES = {
    "A3": [
        "Sources. Statutory dates: House Rules Committee text of the FY27 NDAA (H.R. 11244), captured 9 Dec 2026 (sha256 a540dbf4...), "
        "read through ~/match_data/ndaa_fy27_capture/SECTIONS.csv; each day count is asserted against the captured quote in code. "
        "Truce dates: MOFCOM/GAC Announcement 2026 No. 58 (Anns. 2025 Nos. 55-58, 61, 62 suspended to 10 Jan 2027; evidence N1-025, "
        "grade A) and MOFCOM Announcement 2026 No. 59 (Ann. 2024 No. 46 item 2 suspended 28 Nov 2026-27 Jan 2027; evidence "
        "RV2D425C-MOFCOM59-suspension, grade A, verified); retaliation repository b115381.",
        "Assumptions. Enactment date: a pre-registered judgement (grade D), central 22 Dec 2026, range 15 Dec 2026-31 Jan 2027 "
        "(library/params/a1_policies.csv ndaa10323.enact_q); it is not a forecast. The model's cut start (params/scenario.csv "
        "scenario.cut_start_q) is conditioned on the run's statutory floor (enactment + 150 days, the first whole quarter after it; D-RS-CUTSTART-01), so each quarter from 2027Q3 to 2028Q2 gets an equal share of model runs (24-25% of model runs each, run " f"{packenv.GRID_RUN}); "
        "the model starts remote access about 1.4 quarters and AI OVERWATCH about 2.1 quarters after their statutory dates at the "
        "central (D-RS-FIX237-06).",
        "Correction to the brief: Sec. 10321's denials do not expire at 18 months. 1758A has no sunset; from 18 months after "
        "enactment Commerce may add to or modify the chip parameters, with at least 30 days' notice to Congress (1758A(f)(4)(B), "
        "pp. 3851-52). Whether (f)(7)(B) also waits 18 months for the restricted-chip line is ambiguous in the text.",
        "Sec. 10323's one-time waiver delays the 150-day deadline by at most 90 days; it never waives the controls. The (g)(2) "
        "60-day reimposition runs from a Commerce determination that an ally has weakened its controls, so it has no calendar date.",
        "Revision of a published ChinaTalk figure (rule 5). 'The Remote Access Rule Buys Six Months of Compute Lead' (ChinaTalk, "
        "Nov 2026; captured 9 Dec 2026, ~/match_data/captures_2026-12-09_artfig, sha256 0dd2f094...) said the suspension of "
        "the US-only gallium, germanium and antimony ban was 'still set to lapse on November 27, 2026'. Old -> new: MOFCOM "
        "Announcement 2026 No. 59 extended it to 27 Jan 2027. The article's 10 Jan 2027 date for the rest of the truce stands.",
    ],
    "A11": [
        "Method. 'Both lapse' is the registered neither-renewed reading (decision D-RS-A2-04, D438-z9a): per run, the loss of the "
        "October-package state plus the loss of the US-only-ban state (leaky: S2_tolerated + C0_S1_tolerated; strict: S2_policed + "
        "C0_S4_policed_relabel_ev). It is a sum of two states, not one composed run: the US lines they share are summed without a "
        "joint cap, and each state's first 12 months start at its own date (11 and 28 Jan 2027). The two terms are paired run "
        "by run (seed s with seed s+1), and the per-run totals equal the model's grid file exactly.",
        "Overlap. No input is in both packages, so none is counted twice. The October-package state carries magnets (Dy/Tb, SmCo), "
        "Ho/Er/Tm/Eu/Yb, diamond powder and graphite anode + LFP. The US-only-ban state carries gallium, germanium and antimony. "
        "Superhard material, which both legal texts name, is modelled only once, as diamond powder under the October package "
        "(D-RS-A2-04). Graphite enters only as the October package's anode block; the US-only ban's stricter graphite review is "
        "not modelled. Two US industries are hit by both states through different inputs: semiconductors (334413) and "
        "wire and cable (335920). Their losses are added without a joint cap. Combining them as independent shares instead "
        "would lower the strict total by at most $0.7M (2025 dollars) in any run (<1%); in the leaky state the US-only ban adds nothing to them.",
        "Context, not drawn (ranges only: 5th-95th percentile, first 12 months). Each package alone: the US-only ban adds nothing "
        "in the leaky state (zero in every model run; rerouting covers it) and $74M-$570M in the strict state (2025 dollars, as every dollar figure in this note). Other options "
        "China has, for scale only and not part of the truce collapse: a licence squeeze with every text renewed $4.2bn-$12bn; a "
        "crackdown, i.e. the texts lapse plus policing of named buyers, $12bn-$33bn. A targeted cut of AI inputs (optics, boards, "
        "fab materials) is not in the dollar model: the model measures it in months of Western compute delay, 0.3-6.0 at end-2030 "
        "(see A21).",
        "Industries: the model's named user lines, grouped by industry; 'US uses, no industry row' is the US-only ban's residual US "
        "use (mostly antimony), which has no industry in the input-output tables; 'all other' is every remaining line. Each bar's "
        "range is computed across runs for that row alone, so rows do not add to the total.",
        "Inputs. LFP237 rerun of the October-package states (runs_c_z10f_floor002_lfp237, engine b115381; grid part "
        "a2-rv2-floor002-lfp237-05c8907d14ad, restructure/lfp237 98a6372d) and the unchanged US-only-ban states "
        "(runs_c_z10f_floor002). Value added at 2025 prices.",
        "Sensitivity. The largest driver shown is the enforcement state: strict instead of leaky moves the West's first-12-month "
        "loss from $320M-$1.1bn to $770M-$2.3bn (2025 dollars). The ranking of inputs within a state is in A16 (separate lane).",
    ],
    "A12": [
        "Same runs and method as A11. Each economy's range is across runs for that economy alone.",
        "The US share of the first-12-month loss: 4-27% leaky, 17-60% strict (5th-95th percentile, per run). Shares of model runs "
        "(e.g. 'Japan higher in 45% of model runs') describe the model's spread, not probabilities.",
        "Sensitivity. As A11: the enforcement state moves the US loss most (2025 dollars: $26M-$150M leaky vs $220M-$890M strict in the first 12 months).",
    ],
    "A19": [
        "World = the sum of every partner row in the GACC pull (the query has no world row). Oct-Dec 2025 agree to the tonne with "
        "a later narrow pull (raw/trade_v2/gacc/gacc_Q37_..._2025_10-12.csv). The live GACC portal answers a scripted request with "
        "HTTP 412 and a JavaScript challenge (9 Dec 2026), so the October 2026 hand downloads are used unedited.",
        "Only events with a source in hand are marked. The claim that the first US assembly-line stoppages came four to nine weeks "
        "after the control is not marked: no primary source for the earliest stoppage date is in the evidence.",
    ],
    "A20": [
        "Every cell cites evidence rows (A20_data.csv: id, grade, verification status, URL, quote); the script asserts each "
        "quoted phrase. 'Sputtering targets' (in the brief) is not stated: the evidence holds No. 61's parts-and-components and "
        "0.1% de minimis text, not a sputtering-target line. World shares: only gallium (99% of world primary low-purity output, "
        "USGS MCS 2026) has a primary source in hand, so the world-share column is dropped and gallium's share is in "
        "the caption.",
        "Item 1 of 2024 No. 46 (US military end users) stays in force by inference: each suspension notice (2025 No. 72, 2026 No. 59) suspends item 2 only.",
    ],
    "A21": [
        "Run a2-rv2-floor002-lfp237-05c8907d14ad (draws_lfp237.npz, keys <state>|output_va/year_1/ALL), contract variant Tc3. "
        "Crackdown by economy (crackdown_y1_by_economy_* in ARTICLE_NUMBERS), 2025 dollars: US $3.4bn-$18bn, Japan $3.1bn-$8.3bn, South Korea "
        "$1.3bn-$13bn, Netherlands $38M-$900M, Taiwan $2M-$62M (5th-95th percentile, first 12 months).",
        "The targeted AI-input cut is not in the dollar model. Its library state (a targeted cut on the AI build-out: optics, "
        "boards, fab materials) is measured in months of Western compute delay: 0.3-6.0 months at end-2030 (5th-95th "
        "percentile; with the full truce collapse instead, 0.0-1.2), so it has no dollar row.",
    ],
    "A22": [
        "Captures (url, file, sha256, retrieved) in ~/match_data/captures_2026-12-09_artfig/manifest.csv: MOFCOM/GAC 2025 No. 18 "
        "as reproduced by the HK Trade and Industry Department; Synopsys statement of 2 Jul 2025; Nvidia blog of 14 Jul 2025; "
        "MOFCOM 2025 No. 61; White House fact sheet of 1 Nov 2025; Federal Register 2025-19846 (90 FR 50857); investingLive "
        "report of Lutnick on CNBC, 15 Jul 2025 (secondary: no verbatim transcript captured, so the brief's quote 'in the trade "
        "deal with the magnets' is not printed).",
        "Not shown for want of a captured primary source: the ethane licence reversal and the October 2025 Nexperia export ban.",
    ],
    "A24": [
        "Denominator. Huawei: 113 approved of 169 applications; 2 denied, 48 returned without action, the rest pending (Foley "
        "Hoag via JD Supra). 69% as reported by Reuters and Foley Hoag; 113/169 = 67%. SMIC: 'more than 91%' (Foley Hoag) / "
        "'more than 9 out of 10' (Reuters); the application count was not captured. Captures with sha256 in "
        "~/match_data/captures_2026-12-09_artfig/manifest.csv.",
        "Model inputs read from the current tables: params/scenario.csv scenario.cut_effectiveness.tool / .part; "
        "library/params/a1_policies.csv ndaa10323.service_denial (Sec. 10323(k)(7): servicing licensed case by case, no "
        "presumption of denial).",
    ],
    "A17": [
        f"Current model settings named in the article ({packenv.build_words(BUILD_X)}): grandfather window ally.leakage.window_q 1.3 quarters "
        "(about 4 months; assumed range 1-4 quarters, 3-12 months); servicing denied = case-by-case denial 0.5 (0.1-1) "
        "(under Sec. 10323 the denial share is the bite; the general servicing cut effectiveness is not applied); servicing fade in the 'reach' form (model.fade_form: reach, "
        "fab-run calibrations kept: cal_reach_F all; ASML-gated: cal_reach_O none).",
        "Reallocation responses (library/responses): none = fabs keep their product mix (static China); mix = AI work first within "
        "each fab; full = AI first call on every tool across the fleet; floor = fleet-wide AI priority until non-AI output would "
        "fall below realloc.rest_floor of baseline, 0.6 (assumed range 0.3-0.9, grade C, by analogy).",
        (
            f"Model-size counts from model code {BUILD_X} (grid outputs committed at {GRID_COMMIT}, merged into the figure branch as "
            "fddc657e; the per-run export's manifest records tree_dirty true because it was written before those grid outputs "
            "were committed, and the two commits differ only in grid/ output files): "
            if BUILD_X == packenv.OLD_BUILD  # the 9 Dec build's provenance note, kept verbatim
            else f"Model-size counts from {packenv.build_words(BUILD_X)}: "
        )
        + "parameter rows in the parameter table "
        "(grid/build.py setup), ranged rows (low < high), evidence claims (evidence/tables/evidence.csv), test functions "
        "(tests/), decisions (analysis_plan/decisions.yaml). Grades by row are in ARTICLE_NUMBERS.csv.",
        (
            "Reproducibility, as of 9 Dec 2026 (what is true now, not a claim about a shipped release): the release is not cut yet. "
            "An outsider reproduction from a clean checkout has been attempted; its log shows the parameter build (make params) "
            "failing on Linux x86_64, so a rebuild on another machine is not yet shown. The retaliation engine's working tree "
            "(retal_v2) is outside git. Some source captures are still missing, so not every source is saved. 35 core parameter rows "
            "cited working notes (.md) rather than captured sources until the MDSWEEP fix, which re-derived them from captures and "
            "is merged into this build."
            if BUILD_X == packenv.OLD_BUILD
            else _repro_now()
        ),
    ],
}

# rule 1..9 per figure: (pass/fail/na, note)
RULES = {
    "A3": [
        "pass: every date has its enactment range; the cut start has its drawn range",
        "pass: dates only; the central is the pre-registered model setting, labelled as such",
        "pass: enactment state and the one-quarter start labelled",
        "pass: MOFCOM and statute marked as sources",
        "pass",
        "pass: script + data committed on restructure/artfig",
        "pass: capture read-only, sha256 checked",
        "na: no model estimate; A16 exists in another lane",
        "pass: command in STATUS.md",
    ],
    "A11": [
        "pass: 5-95% only on every bar and total (named states)",
        "pass: 2 significant figures in titles and labels",
        "pass: enforcement states, contracts rule, retaliation scope named",
        "pass: 'we estimate'; model",
        "pass",
        "pass",
        "pass: runs read-only",
        "partial: enforcement-state swing given; within-state driver waits on A16",
        "pass: command in STATUS.md (needs the run folders, not in git); industries ranked on one horizon, year 1 "
        "(Jan-Dec 2027), stated in the subtitle (addendum 5 item 4)",
    ],
    "A12": ["pass", "pass", "pass", "pass", "pass", "pass", "pass", "partial: as A11", "pass: as A11"],
    "A19": [
        "na: customs data, no draws",
        "pass",
        "pass: sourced, not model",
        "pass: GACC named",
        "na",
        "pass",
        "pass: raw sha256 checked against the manifest",
        "na",
        "pass",
    ],
    "A20": ["na: sourced table", "pass", "pass", "pass: MOFCOM and USGS named", "na", "pass", "pass: evidence rows asserted", "na", "pass"],
    "A21": [
        "pass: 5-95% only (Class U)",
        "pass",
        "pass: overlap; not additive",
        "pass: 'we estimate'",
        "pass",
        "pass",
        "pass: draws read-only",
        "na: four named states",
        "pass",
    ],
    "A22": ["na: events", "pass", "pass", "pass: one link per event; one secondary, labelled", "na", "pass", "pass: captures with sha256", "na", "pass"],
    "A24": [
        "partial: model side shows assumed input ranges, not run spreads",
        "pass",
        "pass: like with like (approval rates)",
        "pass",
        "pass",
        "pass",
        "pass: captures with sha256",
        "na",
        "pass",
    ],
    "A17": [
        "na: schematic; counts are exact",
        "pass: title kept at the owner's request (79 characters, over the 70 limit)",
        "pass",
        "pass",
        "pass",
        "pass",
        "pass",
        "na",
        "pass; no reproducibility claim beyond what is true now (footnote A17.4; addendum 5 item 5)",
    ],
}


def _tilde(p) -> str:
    """A path as printed in captions: the home directory as ~ (the 9 Dec text's '~/match_data/qexport/...')."""
    p, h = str(p), str(Path.home())
    return "~" + p[len(h):] if p == h or p.startswith(h + "/") else p


# the headline stock definition stated in the grid captions (stockdef: follows the export's manifest, so the 9 Dec fu export keeps
# its 'frontier-usable installed AI compute' wording; an all-chips export states the full definition)
_STOCK_BASIS = f"{stockdef.HEADLINE_SHORT} installed AI compute" if stockdef.HEADLINE_DEF == "fu" else stockdef.HEADLINE_LABEL
GBASIS = (
    f"China alone; {_STOCK_BASIS}; delay = months behind China's own no-new-controls path, "
    "computed per run. Static China = fabs keep their product mix (no reallocation). No retaliation in this article."
)
GRUN = f"Run {packenv.GRID_RUN} (10,000 runs per state; per-run export {_tilde(packenv.QEXPORT)})."
CAPTIONS.update(
    {
        "A1": (
            "We estimate China's installed AI compute, end-2026 to end-2030, with no new controls and under the FY27 NDAA package; "
            "four files: China alone (linear, log) and with the US alone on the same axis (linear, log). Line: median; band: 5th-95th "
            "percentile of 10,000 model runs. The package is shown with static China (no reallocation); reallocation is in A9. "
            "US = the US with no new controls (the package alone does not change it; no retaliation in this article). Second output, memory bandwidth of the same chips: China's end-2030 installed TB/s is 185M (113-317) with no new controls and 137M (84-231) under the package (TBS_NUMBERS.csv). "
            "The export starts at end-2026; 2023-2026 history is not drawn. Points are quarter boundaries (the end of each quarter); the first point at which the package line leaves the no-new-controls line, end-2027Q2 (30 Jun / 1 Jul 2027) in runs whose cuts start in 2027Q3, is the day the leased-access cut (Sec. 10321(e)) takes effect, never before enactment + 150 days. {basis} {grun} {dated} Code: {src}/grid_levels.py; "
            "data: {data}/A1_china_data.csv etc.",
            BUILD_X,
        ),
        "A8": (
            "We estimate China's delay by quarter under the FY27 NDAA package and under Sec. 10323 alone, static China, to end-2030. "
            "Package: median 1.5 months at end-2028 (5-95%: 0.3-4.6) and 7.0 at end-2030 (2.6-13.0); Sec. 10323 alone 0.9 (<0.1-3.7) "
            "and 4.9 (1.2-11.2). Line: median; band (package) and dotted lines (Sec. 10323): 5th-95th percentile of 10,000 model runs. "
            "Points are quarter boundaries (the end of each quarter); the first non-zero package point, end-2027Q2 (30 Jun / 1 Jul 2027) in runs whose cuts start in 2027Q3, is the day the leased-access cut (Sec. 10321(e)) takes effect, never before enactment + 150 days. {basis} {grun} {dated} Code: {src}/grid_figs.py; data: {data}/A8_data.csv.",
            BUILD_X,
        ),
        "A9": (
            "We estimate China's delay under the package by how China reallocates its fabs: none (static China; median + band), "
            "mix (AI work first within each fab) and full (AI first call on every tool), at end-2030 (end-2028 in the data file). "
            "Mix and full are named states: 5th-95th percentile of 10,000 model runs only (the fleet-wide 'floor' state is withdrawn). {basis} {grun} {dated} Code: {src}/grid_levels.py; data: {data}/A9_data.csv.",
            BUILD_X,
        ),
        "A13": (
            "Months behind each side's own no-new-controls path: China under the FY27 NDAA package (static China) and the West (the US "
            "and allies, {stock}) under the truce collapse paired with it. The net gap is China's delay minus the "
            "West's in the same run; China's delay exceeds the West's in more than 99% of model runs at end-2028 and at end-2030 "
            "(shares of model runs, not probabilities). China: median + 5th-95th percentile; the West: range only (named retaliation state); the net gap per run is not "
            "drawn (its 5th-95th percentile is in A13_data.csv and ARTICLE_NUMBERS net_gap_2028 / net_gap_2030). Retaliation's dollar costs are in A11/A12. Points are quarter boundaries (the end of each quarter); the first non-zero package point, end-2027Q2 (30 Jun / 1 Jul 2027) in runs whose cuts start in 2027Q3, is the day the leased-access cut (Sec. 10321(e)) takes effect, never before enactment + 150 days. {basis} {grun} {dated} Code: {src}/grid_figs.py; "
            "data: {data}/A13_data.csv.",
            BUILD_X,
        ),
        "A15": (
            "US installed AI compute as a multiple of China's, and years since the US had China's level, no new controls vs the FY27 "
            "NDAA package (static China). China alone vs the US alone, {stock}. End-2030: multiple 15x (5-95%: 8-27) with no "
            "new controls, 19x (11-34) under the package; years behind 4.1 (3.6-4.6) and 4.4 (3.8-4.9); the package adds 0.2 years "
            "(0.1-0.5) per run. On memory bandwidth (TB/s) of the same chips, the second output, the US has 5.7x China's installed "
            "TB/s at end-2030 with no new controls (5-95%: 2.8-10.8), against 15x in H100e (TBS_NUMBERS.csv). "
            "Years behind reads the export's observed US path (end-2026 to end-2030, 4.0 years in-sample); a China "
            "level below the US's end-2026 level is dated before end-2026 at the US path's first-year rate (2.7x a year at the median). "
            "This is the low end: at the US's 2027-30 average rate (1.9x a year) it would be 4.2 years with no new controls (4.5 under "
            "the package). Line: median; band: 5th-95th percentile of 10,000 model runs. {basis} {grun} {dated} "
            "Code: {src}/grid_figs.py; data: {data}/A15_data.csv.",
            BUILD_X,
        ),
        "A18": (
            "NOT USED in the article (dropped: its data are elsewhere in the article); re-rendered in the A3 style on the final run so no stale file sits in the pack. Scorecard. Months of delay at end-2028 and end-2030. Only the static package row shows a median; every other row is a "
            "named state and shows the 5th-95th percentile of 10,000 model runs only. Reallocation: floor (fleet-wide AI priority "
            "down to a floor on non-AI output, 60%, assumed range 30-90%), mix (AI first within each fab), full (AI first on every tool). "
            "Fold: Sec. 10323 folded by the executive, US only (with Beijing's fold retaliation, which touches only the West). Bottom row: the West's own delay under the "
            "truce collapse (a separate basis). {basis} {grun} {dated} Code: {src}/grid_figs.py; data: {data}/A18_data.csv.",
            BUILD_X,
        ),
        "A26": (
            "China's installed AI compute, log scale: no new controls and the package with static China (median + band), and the "
            "package with mix and full reallocation (range only, named states). Points are quarter boundaries (the end of each quarter); the first point at which the package line leaves the no-new-controls line, end-2027Q2 (30 Jun / 1 Jul 2027) in runs whose cuts start in 2027Q3, is the day the leased-access cut (Sec. 10321(e)) takes effect, never before enactment + 150 days. {basis} {grun} {dated} Code: {src}/grid_levels.py; "
            "data: {data}/A26_data.csv.",
            BUILD_X,
        ),
    }
)
FOOTNOTES.update(
    {
        "A13": [
            "West = the US and allies under the truce collapse, measured against the West's own no-new-controls path, "
            "per run (export delay_west_installed). The truce collapse costs the West dollars (A11/A12) more than compute."
        ],
        "A15": [
            "Years behind = quarters since the US alone held China's installed level, divided by 4 (grid_figs.years_behind_us, "
            "D-ART-A15-YB-01: the observed US path in-sample, extrapolation before end-2026 at the US's first-year rate; equal per run "
            "to model.phase2.lag's lagfix02 lookup on the level basis). An independent review found the model's current lookup "
            "(LAGFIX-06 rule (i)) wrong for this use: it extrapolates back from each date at the first-year rate and so reads the four "
            "observed US years as about 2.6, discontinuous at the US's first point. At end-2030, 4.0 of the 4.1 years (no new "
            "controls) are in-sample; end-2026 and end-2027 medians 1.8 and 2.4 years with no new controls. The US path is "
            "the export's us_installed with no new controls for both lines (the package alone does not change the US; no retaliation in this article)."
        ],
        "A18": [
            "Shares and ranges are across model runs, not probabilities. Rows are not additive. Not used in the article; run "
            f"{packenv.GRID_RUN} (per-run export), re-rendered "
            + ("9 Dec (A5)." if BUILD_X == packenv.OLD_BUILD else f"{packenv.PACK_DATE}.")
        ],
    }
)
for k in ("A1", "A2", "A8", "A9", "A13", "A14", "A15", "A18", "A25", "A26"):
    RULES[k] = [
        "pass: 5-95% on every series; named states range only",
        "pass: 2 significant figures",
        "pass: basis, states and static China named",
        "pass: 'we estimate'; model",
        "pass",
        "pass: script + data committed on restructure/artfig",
        "pass: grid and export read-only",
        "na: grid figure",
        "pass: command in STATUS.md (needs the export, not in git)",
    ]


def caption(k: str, t: str, b) -> str:
    """One caption block as written to captions.txt: id, text with its dating sentence, and the item-12 tail
    (packenv.with_tail: MATCH_CAPTION_TAIL, appended once; empty = the 9 Dec text)."""
    # the retaliation companion's figures (A13, A18) carry retaliation states: no "No retaliation in this article." there
    basis = GBASIS.replace(" No retaliation in this article.", "") if k in ("A13", "A18") else GBASIS
    return packenv.with_tail(f"{k}. " + t.format(dated=dated(b), src=SRC, data=DATA, basis=basis, grun=GRUN, stock=stockdef.HEADLINE_SHORT))


MARK = "<!-- side files merged by build_pack.py below; regenerated on every run -->"


def merge_side_files(out: Path):
    """The artfig2 scripts (A5 / A6 / A16 and others) leave side files in OUT: captions_<x>.txt, footnotes_<x>.txt,
    ARTICLE_NUMBERS_<x>.csv, COMPLIANCE_<x>.csv, STATUS_<x>.md. Append them to the four main files (regenerated above, so the
    merge is idempotent) and to STATUS.md below MARK (the part below MARK is replaced on every run), so a rerun never drops them."""
    for name in ("captions", "footnotes"):
        for side in sorted(out.glob(f"{name}_*.txt")):
            text = side.read_text().rstrip("\n")
            if name == "captions":  # every caption block ends with the item-12 tail once (idempotent; empty tail = unchanged)
                text = "\n\n".join(packenv.with_tail(blk) if blk.strip() else blk for blk in text.split("\n\n"))
            with open(out / f"{name}.txt", "a") as f:
                f.write(text + "\n\n")
    for name in ("ARTICLE_NUMBERS", "COMPLIANCE"):
        main_ = pd.read_csv(out / f"{name}.csv")
        sides = []
        for p in sorted(out.glob(f"{name}_*.csv")):
            d_ = pd.read_csv(p)
            if name == "COMPLIANCE":  # pack-wide rows ('all') are per side file: tag them with its suffix
                d_.loc[d_.figure.astype(str) == "all", "figure"] = f"all ({p.stem.split('_', 1)[1]})"
            sides.append(d_)
        if sides:
            allc = list(main_.columns) + [c for s_ in sides for c in s_.columns if c not in main_.columns]
            m = pd.concat([main_] + sides, ignore_index=True).reindex(columns=allc)
            key = "key" if name == "ARTICLE_NUMBERS" else ["figure", "rule"]
            if name == "ARTICLE_NUMBERS":  # the same key from two side files is fine only when the values agree (e.g. A2's calendar keys)
                q_ = ["p05", "p50", "p95"]
                num_ = m[q_].apply(pd.to_numeric, errors="coerce")
                same = pd.Series(True, index=m.index)
                for k_, ix in m[m.duplicated("key", keep=False)].groupby("key").groups.items():
                    v_ = num_.loc[ix].to_numpy(float)
                    same.loc[ix] = bool(np.allclose(v_, v_[0], atol=1e-9, equal_nan=True))
                m = m[~(m.duplicated("key") & same)]
            dup = m[m.duplicated(key, keep=False)]
            if len(dup):
                raise SystemExit(f"{name}: duplicate keys across lanes: {sorted(set(map(str, dup[key].values.tolist())))[:10]}")
            m.to_csv(out / f"{name}.csv", index=False)
    st = out / "STATUS.md"
    if st.exists():
        body = st.read_text().split(MARK)[0].rstrip("\n")
        sides = sorted(list(out.glob("STATUS_*.md")) + list(out.glob("STATUS_*.txt")))
        if sides:
            body += "\n\n" + MARK + "\n" + "\n\n".join(f"## From {p.name}\n" + p.read_text() for p in sides)
        st.write_text(body + "\n")


def run(script, out):
    """Run one figure script of this directory with OUT as its argument."""
    subprocess.run([sys.executable, str(LANE / "src" / script), str(out)], check=True, cwd=REPO)


def main(out: Path):
    """Run every figure script, then write the captions, footnotes, ARTICLE_NUMBERS, COMPLIANCE and STATUS files."""
    out.mkdir(parents=True, exist_ok=True)
    for s in (
        "a3_timeline.py",
        "a11_a12_truce.py",
        "a17_methods.py",
        "a19_magnets.py",
        "a20_packages.py",
        "a21_options.py",
        "a22_concessions.py",
        "a24_approvals.py",
        "grid_figs.py",
        "grid_levels.py",
    ):
        run(s, out)
    NF = ("numbers_A3.csv", "numbers_A11_A12.csv", "numbers_methods.csv", "numbers_A19.csv", "numbers_A21.csv", "numbers_grid.csv", "numbers_levels.csv")
    nums = pd.concat([pd.read_csv(out / f) for f in NF])
    for f in NF:
        (out / f).unlink()
    nums = nums.reindex(columns=NCOLS)
    nums.to_csv(out / "ARTICLE_NUMBERS.csv", index=False)
    with open(out / "captions.txt", "w") as f:
        for k, (t, b) in CAPTIONS.items():
            if not any((out / "figures").glob(f"{k}.png")) and not any((out / "figures").glob(f"{k}_*.png")):
                f.write(f"{k}. NOT BUILT on this run.\n\n")
                continue
            f.write(caption(k, t, b) + "\n\n")
    with open(out / "footnotes.txt", "w") as f:
        for k, ns in FOOTNOTES.items():
            for i, n in enumerate(ns, 1):
                f.write(f"{k}.{i} {n}\n")
            f.write("\n")
    rows = []
    for fig, rs in RULES.items():
        for i, r in enumerate(rs, 1):
            st, _, note = r.partition(": ")
            rows.append(dict(figure=fig, rule=i, result=st, note=note))
    pd.DataFrame(rows).to_csv(out / "COMPLIANCE.csv", index=False)
    merge_side_files(out)
    if packenv.BUILD == packenv.OLD_BUILD and not os.environ.get("MATCH_CTS_PACK_DIR"):  # the 9 Dec behaviour (rule 6 copies, CTS pack)
        d = LANE / "data"
        d.mkdir(exist_ok=True)
        for p in (out / "figures").glob("A*_data.csv"):
            shutil.copy2(p, d / p.name)
        shutil.copy2(out / "ARTICLE_NUMBERS.csv", d / "ARTICLE_NUMBERS_now.csv")
        shutil.copy2(out / "NDAA_PROVISIONS.csv", d / "NDAA_PROVISIONS.csv")
        sup = release_dir() / "cts_pack/supporting"
        if sup.is_dir():
            shutil.copy2(out / "NDAA_PROVISIONS.csv", sup / "NDAA_PROVISIONS.csv")
    elif os.environ.get("MATCH_CTS_PACK_DIR"):  # a new build: the tree stays clean; the CTS pack copy goes only to the named new pack
        sup = Path(os.environ["MATCH_CTS_PACK_DIR"]).expanduser() / "supporting"
        if "2026-12-09" in str(sup):
            raise SystemExit(f"refusing to write into the 9 Dec CTS pack: {sup}")
        sup.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out / "NDAA_PROVISIONS.csv", sup / "NDAA_PROVISIONS.csv")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
