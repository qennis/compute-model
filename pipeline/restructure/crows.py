"""The per-row check (D-RS-CROWS-01) of the rows on path "c-context-only (proposed)".

The rows are read from the frozen eligibility snapshot through the call eligible_incumbent() uses (grades._snapshot with the pinned
sha256), never typed by hand. Each row is checked against CONVENTIONS.md section 2 (c) as written:
  1. incumbent basis (method judgement / transformation; grade without the A/B ids D or none), from the snapshot;
  2. grade, from the snapshot;
  3. every A/B id is context, not a quantity on the row's basis (ID_READING, ROW_OVERRIDE: each reading with its reason);
  4. a first-hand practitioner could answer it, directly or through an observable that a pre-registerable map turns into the
     row's quantity (D-RS-CROWS-01b; PRACTITIONER, by row, with the observable and a map sketch).
A row is eligible only if all four hold. The readings are data in this module, so the file is rebuilt and checked by code:

    python -m pipeline.restructure.crows            # write validation/restructure/crows/CROWS_150.csv
    python -m pipeline.restructure.crows --check    # the file equals what the module builds; print the counts

Read-only on the model: no parameter, derivation, evidence or grade changes; the fade rows are classified, not edited.
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "crows" / "CROWS_150.csv"
D_NUMBER = "D-RS-CROWS-01g"
ELIGIBLE, NOT_ELIGIBLE = "eligible", "not eligible"

# --- criterion 3: each A/B id read against the rows that cite it ---------------------------------------------------------------
# context: no quantity on the row's basis; quantity: states a number (or a quantifier) on or near the row's basis; basis: the text
# or statement the row is a reading of (a statute or bill clause a legal row reads; the source a categorical value is adopted from).
CTX, QTY, BASIS = "context", "quantity", "basis"

_LEGAL = "primary legal text the row is a reading of (the row's quantity is what this text covers or allows)"
ID_READING: dict[str, tuple[str, str]] = {
    # fade / service
    "DRIFT-001": (CTX, "Lam: cannot service restricted China customers; customers self-service in downturns: mechanism, no drift share"),
    "DRIFT-003": (CTX, "ASML (Apr 2024): nothing stops servicing the China base: service availability, no drift rate without service"),
    "DRIFT-004": (CTX, "Hua Hong: improving self-maintenance (2023 measure): mechanism, no share"),
    "DRIFT-005": (CTX, "HLMC: fabs extend tool life by maintenance and part replacement: mechanism, no share"),
    "DRIFT-008": (CTX, "SMIC: service support suppliers few and mostly foreign: dependence, no correction share"),
    "W1-130": (CTX, "ASML patent: set-up calibration at install and after any major interruption: which events, not how often"),
    "W1-212-c1": (CTX, "ASML patent: reference-wafer calibration before the stability-module reset: procedure, not a rate"),
    # HBM
    "RHB-016": (CTX, "CXMT declines to state HBM technology, volume or capacity: a recorded absence"),
    "RHB-018": (CTX, "Tongfu: HBM packaging still led by international IDMs: who runs the back end, no count or share"),
    "RWEBRE-024": (CTX, "CXMT declines to state HBM volume or revenue share: a recorded absence"),
    "RHBX-004": (CTX, "Camtek MicroProf AP is one modular multi-sensor platform: commonality, no fitting share"),
    "RHBX-005": (CTX, "Camtek HBM tools use a new platform and optics: commonality against, no share"),
    "RHBX-006": (CTX, "Camtek Eagle: one modular platform over three generations: commonality, no share"),
    "RHBM2-003": (BASIS, "BIS rule text: TSV reveal etch controlled (3B001.c.3): the control scope the pre-cut share reads"),
    "RHFE-010": (CTX, "TrendForce: US OEM personnel withdrew from CXMT DRAM fabs from mid-Feb 2025: an event, no share"),
    "RHFE-011": (QTY, "TrendForce: the BIS rules cover all process nodes at CXMT: 'all' fixes the covered share at CXMT"),
    "P1A-018-q1": (
        QTY,
        "SMIC 2020: more than a year's worth of consumable parts: the number stock.cover_months' central rests on, near the basis of a multiplier on that cover (CK-01)",
    ),
    "RPAT2-018": (CTX, "Hwatsing/Tsinghua thinning-tool patent: capability, no delivery level"),
    # etch / litho / track domestic supply
    "P1A-008-q1": (CTX, "ESC customer validation 2-3 years: a qualification time, not a share or a start year"),
    "P1A-039-q1": (CTX, "Kema cumulative ESC output (>700 units) without a denominator: no share"),
    "RET-008": (CTX, "Yingjie: etch / PECVD RF supplies almost entirely imported now: today's dependence, not the end share or start year"),
    "RET-009": (CTX, "Fortune Precision: ESCs progressing, not qualified (2026): status, no share or year"),
    "RPAT2-015": (CTX, "Hengyunchang RF generator patent family: capability, no share"),
    "P1A-010-n1": (BASIS, "MKS and AE (both US) dominate: the row's categorical value (lever US) is adopted from this statement (args 'from')"),
    "P2A-015-c1": (QTY, "about five domestic immersion DUV tools this year and about 20 in 2027: a delivery rate on the row's basis"),
    "P2S-017-q1": (QTY, "about five this year and about 20 in 2027: a delivery rate on the row's basis"),
    "P2A-017-q1": (QTY, "SMIC testing from Sep 2025, line integration targeted from 2027: a date on the row's lag basis"),
    "P2S-019-q1": (QTY, "into SMIC's 28 nm line in 2027 at the earliest: a date on the row's lag basis"),
    "RPAT2-002": (CTX, "SMEE immersion flow-field patent: capability, no deliveries"),
    "RPAT2-003": (CTX, "SMEE immersion wafer-stage PCT filing: capability, no deliveries"),
    "P2A-033-c1": (CTX, "Cymer ArFi power specs: a benchmark for a domestic source, not a domestic share"),
    "RPAT-001": (CTX, "U-Precision's main stage customer is 'Company K': a relation, no share or year"),
    "RPAT-006": (CTX, "U-Precision dual-stage patents: capability, no share or year"),
    "RLI-007": (CTX, "Kingsemi: domestic track verification harder and longer (in-line WPH must meet the scanner's: a requirement, not a measured ratio)"),
    "RLI-009": (CTX, "Kingsemi: overseas tracks still a very high share (2026): today's share, not the end level or ramp length"),
    "RLI-012": (CTX, "Kingsemi core components mainly from Japan: dependence, no share"),
    "RLI-013": (CTX, "Kingsemi first immersion track accepted 2022Q4: an analogue start date, not the row's quantity"),
    "RLI-014": (CTX, "ArFi track not mastered in China (2019): status, no quantity"),
    "RLI-015": (CTX, "Kingsemi next-generation track to customers by end-2025: status, no quantity"),
    "RLI-022": (CTX, "Kingsemi robot and hot plate localised (by 2023): a track analogue, no scanner share or lag"),
    "RLI-023": (CTX, "Kingsemi localisation began before 2018: a track analogue, no scanner share or lag"),
    "RLI-026": (
        BASIS,
        "the front-end track is the only tool in line with the scanner: the one-per-scanner normalisation the row's value (= litho.N_W0) rests on",
    ),
    "RRST-014": (CTX, "Sinyang ArFi resist: grades on the market, scale-up under way: status, no year"),
    "RRST-019": (CTX, "TOK: Chinese ArF resist has not caught up: status, no year"),
    "RRST-023": (CTX, "Nata resist project below expectations: status, no year"),
    # domestic-tool import dependence (dom_imp): legal scope is context for a counterfactual share of deliveries stopped
    **{
        f"DTP-00{i}": (CTX, "Entity List / bill text: who is listed or covered; legal scope, not the share of domestic deliveries stopped")
        for i in range(1, 10)
    },
    "DTP-023": (CTX, "Kingsemi: listing impact controllable; robots, hot plates, pumps localised: qualitative, no share"),
    "DTP-024": (CTX, "Kingsemi: rolling stocks; a Japanese subsidiary for sourcing: qualitative, no share"),
    "DTP-025": (CTX, "Kingsemi 2026: some imported lead times lengthen; strategic stocks: qualitative, no share"),
    "DTP-028": (CTX, "Skyverse: upstream parts localisation meets mass production: qualitative, no share"),
    "DTP-029": (CTX, "Piotech hybrid bonder ordered and shipped (2024): a product fact, no share"),
    "P1A-053": (CTX, "Japan 2023 control scope (23 items): legal scope, not the share of deliveries stopped"),
    "P1S-055": (CTX, "Japan 2025 draft controls: legal scope, not the share of deliveries stopped"),
    # policy, legal and timing texts
    **{
        i: (BASIS, _LEGAL)
        for i in (
            "Q8-R1-016",
            "Q8-R1-028",
            "Q8-R1-042",
            "Q8-R1-054",
            "Q8-R1-058",
            "Q8-R1-068-q1",
            "Q8-R1-069-q1",
            "Q8-R1-084",
            "Q8-R1-085",
            "Q8-R1-088",
            "Q8-R1-093",
            "Q8-R1-099",
            "Q8-R2-006",
            "Q8-R2-007-q1",
            "Q8-R2-010-q1",
            "Q8-R2-011-q1",
            "Q8-R2-012-q1",
            "Q8-R2-015",
            "Q8-R2-016",
            "Q8-R2-017",
            "Q8-R2-018",
            "Q8-R2-021",
            "Q8-R2-022",
            "Q8-R2-032",
            "Q8-R2-033",
            "Q8-R2-035",
            "Q8-R2-038",
            "Q8-R2-039",
            "Q8-R2-056",
            "Q8-R2-057-q1",
            "Q8-R2-058",
            "Q8-R2-061",
            "Q8-R2-070",
            "Q8-R3-017",
            "Q8-R3-022",
            "Q8-R3-038",
            "Q8-V-001-q1",
            "Q8-V-002-q1",
            "Q8-V-004-q1",
            "Q8-V-007-q1",
            "RNDA-007",
            "RNDA-008",
            "RNDA-009",
            "RNDA-010",
            "RRASA-004",
            "RRASA-013",
            "RBILLS-025",
            "TEXT_DIFF-002.1-q1",
            "RT1-027",
            "RT1-029",
            "RT1-030",
            "RT19-017",
            "RT19-021",
            "RT19-023",
            "RT19-024",
            "RT19-025",
            "RT19-026",
            "RT19-028",
            "RT19-039",
        )
    },
    "Q8-R3-037": (CTX, "Dutch cabinet opposes the bill's extraterritorial reach: a stance, not the covered share"),
    "RERF-011": (CTX, "Dutch government: EU law has ways to mitigate extraterritorial provisions: a stance, not the covered share"),
    "RSC-022": (CTX, "ASML (Q2 2024): limits bite for some fabs on US/EU parts and technology: licensing, not the share withdrawn"),
    "RSC-026-q1": (CTX, "bill status (ordered reported 36-8): status, no start quarter"),
    "TEXT_DIFF-001.5-q1": (QTY, "bill text day counts (60 / 90 / 150 days; a waiver): the deadlines the timing row counts"),
    "TEXT_DIFF-003.5-n1": (QTY, "bill text day counts (240 days; a 60-day waiver): the deadlines the timing row counts"),
    "TEXT_DIFF-004.5-q1": (QTY, "bill text day counts (150 days; a 90-day waiver): the deadlines the timing row counts"),
    "IFR-01": (QTY, "the IFR is effective on publication: the enactment date the row counts quarters from"),
    "IFR-02": (QTY, "the IFR was released 16 Nov 2026: the enactment date the row counts quarters from"),
    "Q5-R1-049-g1": (CTX, "Ga/Ge licensing dates (2023) in the episode record: an episode, not a fold probability"),
    # accelerators
    "Q4-3-006-c2-q1": (QTY, "Tencent still sells P4 / P40 / V100 instances (Apr 2026): censored ages of about 35-38 quarters, a lower bound on the row"),
    # Western supply chains, minerals, end uses
    "P1a-004": (CTX, "foundries prioritised data-centre orders (2020-21): qualitative, no recovered share"),
    "P1a-027": (CTX, "DPAS rated orders take precedence: a rule of priority, no recovered share"),
    "P3A-013-c1": (CTX, "transformer / switchgear lead times: weeks of lead time, not months of stock held"),
    "P3S-010-q1": (CTX, "transformer / switchgear lead times: weeks of lead time, not months of stock held"),
    "P3A-027-g1": (CTX, "GOES imports 37,000 t a year (USMCA): a flow without the need it is a ratio of"),
    "P3S-026-q1": (QTY, "about 90% import reliance for high-grade GOES: a supply ratio on the row's basis"),
    "P3S-040-q1": (CTX, "GOES imports and Cliffs' output: flows, not the ratio as defined"),
    "P4A-003-q1": (BASIS, "MOFCOM's April 2025 controls name yttrium: the lever value (Z) is adopted from it"),
    "P4A-040-q1": (CTX, "MOFCOM whistleblower regime on rerouting: a rule, no rerouted share"),
    "P4A-048-q1": (CTX, "Teck investment, no completion date: no year"),
    "P4A-060-q1": (CTX, "China's gallium exports collapse (3 kg in a month): exports, not the share rerouted through third countries"),
    "P4A-061-q1": (CTX, "VAC's US magnet plant capacity: a capacity, not the EU share"),
    "P4S-011-q1": (QTY, "heavy REE exports still down about 50%; Japan received 4%, Germany none: the withheld share on or near the row's basis"),
    "P4S-013-q1": (QTY, "29 t of controlled REE to the US in Jul 2026 (8 t in June): the flow behind the withheld share"),
    "P4S-020-q1": (CTX, "US gallium imports and prices (USGS): not a rerouted share"),
    "P4S-021-q1": (CTX, "germanium imports and prices (USGS): not a design-out share"),
    "P4S-028-q1": (QTY, "Victory Giant's Vietnam / Thailand projects ready by 31 Dec 2028: a year on the row's basis"),
    "P4S-029": (QTY, "SE Asia about 12.3% of global PCB value (2025): a share near the row's basis"),
    "P4S-030-q1": (CTX, "Nittobo's T-glass market share: a vendor share, not China's spare capacity"),
    "P4S-031-q1": (CTX, "CCL / HVLP vendor shares and shortages: not China's spare capacity"),
    "P4S-032-q1": (CTX, "HVLP4 supply gap: not China's spare capacity"),
    "P4S-050-q1": (QTY, "terbium compounds and metals: China 100% of US imports (USGS): an origin share on the row's basis"),
    "P4S-051-q1": (CTX, "Japan's Dy/Tb imports from China down 75%; supply two-thirds of need: a shortfall, not a rerouted share"),
    "P4S-057-c1": (QTY, "about 62% of Taiwanese-owned PCB output in China: the China share the row is a share of"),
    "P4S-065-q1": (CTX, "Gold Circuit's Thai plant to grow five- to six-fold: a plant plan, not the substitutable share"),
    "PW-NEWB-028": (CTX, "EPRI: rotor forgings and blades are chokepoints: qualitative, no months of stock"),
    "PW-NEWB-029": (CTX, "BNEF: upstream turbine concerns: qualitative, no share"),
    "PW-NEWB-044": (CTX, "Trane: most factories on two shifts: qualitative spare capacity, no share"),
    "RT10b-071": (CTX, "USGS: HF used in semiconductor cleaning and etching, no share"),
    "RT10c-014": (CTX, "EC CRM study: lutetium uses listed, no shares"),
    "RT7-050": (CTX, "MKS: rare earths a raw-material risk: no share"),
    "RT7-053": (CTX, "ASML patent: permanent magnets in a stage motor: a use, not the user share"),
    "RT7-054": (CTX, "ASML patent: Halbach magnet actuators: a use, not the user share"),
    "RT7-055": (CTX, "Edwards patent: turbo pumps on process chambers: a use, not the user share"),
    "RT7-056": (CTX, "Applied patent: NdFeB magnetron magnets: a use, not the user share"),
    "RWM-015": (CTX, "Belgium-Congo germanium agreement (2024), no date of output: no year"),
    "RWM-027": (CTX, "Coherent InP capacity doubling: a capacity ramp, not a design-out share"),
    "RWM-029": (CTX, "Shin-Etsu makes Faraday rotators: a maker exists, no share"),
    "RWM-032": (CTX, "USGS: no effective substitutes for GaAs / GaN in some uses: qualitative, no share"),
    "RWM-033": (CTX, "USGS: Si or GaAs substitute for Ge in some electronics: qualitative, no share"),
    "TD-020": (CTX, "Chinese PCB imports into Mexico / SE Asia (2025): base flows, not leakage after a control"),
}
# (row, id) readings that differ from the id's default, each with its reason
ROW_OVERRIDE: dict[tuple[str, str], tuple[str, str]] = {
    ("west.electronics.sub_end_yr", "P4S-057-c1"): (CTX, "62% of Taiwanese PCB output in China: a share, not the end year"),
    ("hbm_bond.dom_imp.US", "Q8-R2-033"): (CTX, "EAR 744.23(a)(4)(i) scope: legal scope, not the share of domestic deliveries stopped"),
    ("hbm_metro.dom_imp.US", "Q8-R2-033"): (CTX, "EAR 744.23(a)(4)(i) scope: legal scope, not the share of domestic deliveries stopped"),
    ("hbm_metro.dom_imp.JP", "Q8-R2-033"): (CTX, "EAR 744.23(a)(4)(i) scope: legal scope, not the share of domestic deliveries stopped"),
    ("track.dom_imp.US", "Q8-R2-033"): (CTX, "EAR 744.23(a)(4)(i) scope: legal scope, not the share of domestic deliveries stopped"),
    ("track.dom_imp.JP", "Q8-R2-033"): (CTX, "EAR 744.23(a)(4)(i) scope: legal scope, not the share of domestic deliveries stopped"),
    ("litho.dom_imp.US", "Q8-R2-033"): (CTX, "EAR 744.23(a)(4)(i) scope: legal scope, not the share of domestic deliveries stopped"),
}

# --- criterion 4 (ratified by main, D-RS-CROWS-01b): a first-hand practitioner could answer it, directly or through an observable
# that a pre-registerable map turns into the row's quantity. Basis: 2(c)(1) first-hand practitioners (who ran, maintained or
# calibrated production tools of the class: OEM-side, non-OEM servicer, fab user); 2(c)(3) observables only, the mapping code
# registered before contact. Where the observable or the map is genuinely doubtful: not eligible (the filed borderline rule).
DIRECT, MAP = "direct", "via a pre-registerable map"
NO_FORECAST, NO_CF, NO_POLICY = "no: forecast", "no: counterfactual response", "no: legal, policy or political quantity"
NO_OUTSIDE, NO_DEF = "no: no 2(c)(1) practitioner", "no: definitional"
NO_MAP, NO_FIRST = "no: no pre-registerable map", "no: no first-hand observer of the quantity"
NO_OBS = "no: model construct without a plain observable"
NO_DEP = "no: dependence share needing a judgement of alternatives"
OK_CLASSES = (DIRECT, MAP)
NONE = "-"

_F2 = (
    "draft protocol (docs/elicitation/fade/questions.yaml, fade_map.py; not registered): F2 observable is overlay or focus drift "
    "per quarter between baseline runs, with and without OEM visits, and 'no fixed map from nm of drift to share-per-quarter loss "
    "exists; a map would be a free judgement and would cap the result at D'; F3 (the share of drift the fab's own baseline loop "
    "removes) is 'not mapped here'. Eligible in principle; no route into (c) today"
)
_RULED = (
    " Main's ruling (D-RS-CROWS-01d): an observable needs a pre-registerable map; a free-judgement map capped at D is no route, "
    "so 'eligible in principle' is not a category. CANDIDATE to re-assess after lane fadereach merges (it restructures these rows)"
)
_DRIFT = (
    NO_MAP,
    "unserviced drift as a share per quarter is a model construct; "
    + _F2.replace(". Eligible in principle; no route into (c) today", "")
    + "."
    + _RULED
    + ": an overlay / focus row may gain a direct map from 'overlay or focus drift per quarter between baseline runs'; an uptime / "
    "CD / yield row needs a registered map first",
    "drift per quarter on an unserviced tool (F2: nm of overlay / focus between baseline runs; for uptime- and CD-channel rows the "
    "channel's own observable, e.g. unscheduled downtime share by subsystem, or CD / dose drift)",
    "none: F2 says a map from nm to share-per-quarter loss would be a free judgement (caps at D); an uptime- or CD-channel map is not drafted",
)
_RECAL = (
    NO_MAP,
    "the share of drift Chinese servicers correct, a model construct; its observable is F3 (the share of drift the fab's "
    "own baseline loop removes without OEM help), which the draft protocol leaves 'not mapped here'." + _RULED + ": it needs a registered map first",
    "F3: share of drift the fab's own baseline loop removes without OEM help (0-1)",
    "none drafted: identity to the row would assume fab loop = Chinese servicer correction, a judgement",
)
_FORECAST = (
    NO_FORECAST,
    "a future level, year or lag that no practitioner has seen; today's observables (current share, a "
    "qualification under way) reach it only through an extrapolation choice, a free judgement in the map",
    "today's state only (current domestic share, qualifications under way)",
    "doubtful: extrapolation to the future level is a judgement",
)
_CF = (
    NO_CF,
    "the response to a cut that has not happened in the row's own terms (replacement share, lag or deliveries stopped); "
    "past partial episodes differ from the row's definition, so the map from them is genuinely doubtful",
    "past partial episodes only (e.g. restricted fabs since 2022, Entity Listings of Dec 2024)",
    "doubtful: the episodes did not cut the row's quantity as defined (OEM spares still flowed; stocks and localisation confound)",
)
_POLICY = (
    NO_POLICY,
    "a legal, policy or political quantity (what a text covers, a probability of a political act, a statutory "
    "lag): no 2(c)(1) practitioner (OEM-side, non-OEM servicer, fab user) is first-hand on it",
    NONE,
    NONE,
)
_OUTSIDE = (
    NO_OUTSIDE,
    "a quantity outside the production tools of 2(c)(1) (Western supply chains, minerals, end-use statistics, "
    "accelerator fleets): the first-hand practitioners and three incentive classes 2(c)(1) defines do not exist for it",
    NONE,
    NONE,
)
_DEF = (NO_DEF, "a definitional or normalised value (a lever, a one-to-one mapping): nothing to observe or elicit", NONE, NONE)

# ordered rules: (regex on param_id, (class, reason, observable, map sketch), borderline note or "")
PRACTITIONER: list[tuple[str, tuple[str, str, str, str], str]] = [
    (
        r"^svc\.scanner_q1\.setup\.lambda_q$",
        (
            DIRECT,
            "major interruptions per tool-quarter: step 3's hard-down / major-interruption events per tool-year, mapped by the "
            "draft fade_map F1 (not yet registered; divide by 4)",
            "F1: hard-down or major-interruption events per tool-year",
            "lambda_q = F1 / 4 (draft fade_map.map_f1, not yet registered)",
        ),
        "",
    ),
    (r"^svc\..*\.drift_q$", _DRIFT, ""),
    (r"^svc\..*\.recal$", _RECAL, ""),
    (
        r"^hbm_[a-z]+\.N_W0$",
        (
            NO_FIRST,
            "the installed tool count of China's HBM lines at the model start, a China-wide count. Main's ruling (D-RS-CROWS-01d): "
            "no single practitioner sees a country-wide count first-hand (borderline -> not eligible)",
            "tools of the class installed on the HBM line(s) the expert knows",
            "summing one-fab counts to a China-wide count needs coverage judgement",
        ),
        "borderline (CK-05): a China-wide count; one practitioner sees one fab's count, and the derivation says no record outside CXMT "
        "can count them; main ruled it not eligible (D-RS-CROWS-01d)",
    ),
    (
        r"^hbm_thin\.wheel_blade\.cover_scale$",
        (
            DIRECT,
            "months of grinding-wheel and dicing-blade stock a packaging fab holds, which fab users see; the row is that over "
            "stock.cover_months, a fixed division",
            "months of wheel / blade stock held at the fab",
            "answer / stock.cover_months central",
        ),
        "",
    ),
    (
        r"^realloc\.parts\.reach\.b21\.hbm_metro$",
        (
            NO_OBS,
            "the share of a model donor pool (the rest of China's HBM-metrology fleet) whose sensor modules fit the AI-line HBM tools. "
            "Main's ruling (D-RS-CROWS-01d): a model construct with no plain observable (borderline -> not eligible)",
            "doubtful: module fit seen tool by tool, not as a share of the model's donor pool",
            "none",
        ),
        "borderline (CK-05): a share of a model donor pool, perhaps 'via a map' rather than direct; main ruled it not eligible (D-RS-CROWS-01d)",
    ),
    (
        r"^track\.tau_D_rel$",
        (
            DIRECT,
            "throughput and uptime of a qualified domestic track relative to a Japanese one at the same scanner: seen by fab users running both",
            "domestic / Japanese track WPH x uptime at the same scanner",
            "identity (ratio)",
        ),
        "",
    ),
    (
        r"^scenario\.cut_effectiveness\.service$",
        (
            NO_POLICY,
            "main's ruling (D-RS-CROWS-01b): marked borderline, so not eligible under the filed rule (borderline -> not "
            "eligible), applied without regard to which way the row would go. CANDIDATE to return by the normal route under "
            "the amended criterion 4, e.g. observable 'the share of OEM service visits that stopped at your fab after the October "
            "2022 cut', with a registered map to a future cut",
            "candidate: share of OEM service visits that stopped at the expert's fab after the October 2022 cut",
            "candidate: a registered map from that episode to a future cut (not drafted)",
        ),
        "borderline: a policy-implementation share observed at the tools in past episodes; not eligible by the filed rule (main)",
    ),
    (r"^track\.N_W0$", _DEF, ""),
    (r"\.lever$", _DEF, ""),
    (r"^rc\.enduse\..*\.io_", (NO_DEF, "a definitional mapping of the input's users to an I-O industry: nothing to elicit", NONE, NONE), ""),
    (r"(dom_share_end|dom_start_yr|dom_end_yr|\.A_end|\.A_ramp_q|\.A_rel_end|delta_tool_q|sub_end_yr)$", _FORECAST, ""),
    (
        r"^litho\.(gen_spares|dom_jp_part)\.(alpha|delta_q)$",
        _CF,
        "borderline: non-OEM servicers at restricted fabs may have seen domestic sourcing of scanner spares, but OEM spares still flowed "
        "there (no shortfall to replace) and dom_jp_part's Japanese part is not named; not eligible by the filed rule",
    ),
    (
        r"\.dom_imp\.",
        (
            NO_DEP,
            "a present-day dependence share: the share of the group's domestic tool deliveries that depend on at least one "
            "L-origin critical subsystem with no non-L source in hand (not a counterfactual response; D-RS-CROWS-01g, FX-01). Main's "
            "ruling: not eligible under the borderline rule, since 'no non-L source in hand' needs a judgement of alternatives. "
            "CANDIDATE for re-assessment",
            "the share of a domestic maker's shipped tool models with an L-origin critical subsystem and no qualified non-L source, seen "
            "by the maker's field and service staff (partly by fab users)",
            "near-identity (share of models, weighted by deliveries); 'no non-L source in hand' needs a judgement of alternatives",
        ),
        "borderline (FX-01): 'no non-L source in hand' needs a judgement; main ruled it not eligible; candidate (D-RS-CROWS-01g)",
    ),
    (r"\.alpha_tool", _CF, ""),
    (r"^(fold|concession|cert|reach|t|scenario|nonfab|rc\.depth|retal|ally)\.|^hbm\.pre_cut\.", _POLICY, ""),
    (
        r"^fleet\.hbm\.ai_use_share$",
        (
            NO_FIRST,
            "the share of China's HBM-capable back-end lines working on HBM for AI at 2027Q1, a country-wide quantity. Main's "
            "ruling (D-RS-CROWS-01g): the same case as hbm_*.N_W0; pooling each expert's own line does not make anyone first-hand "
            "on the total (borderline -> not eligible)",
            "share of the HBM-capable back-end line's starts that are HBM for AI accelerators (the expert's line)",
            "pooling one-line shares to the China-wide share needs coverage judgement",
        ),
        "borderline (FX-02): a country-wide share seen one line at a time; main ruled it not eligible (D-RS-CROWS-01g)",
    ),
    (r"^(west|node)\.|^rc\.enduse\.|^conv\.life_max_q$", _OUTSIDE, ""),
]

_SLICE = (("US", "JP", "NL"), ("SA6691", "HSUB", "S4281", "HR8170"), ("us", "jp", "nl", "kr", "tw"))


def _slice(pid: str) -> str:
    """The row's slice (its variant or split): the q1 / b13b scanner table, a bill text, a lever country or an end-use country."""
    parts = pid.split(".")
    if pid.startswith("svc.scanner_q1."):
        return "q1 scanner table (default)"
    if pid.startswith("svc.scanner."):
        return "b13b scanner table (variant)"
    if parts[-1] in _SLICE[1]:
        return f"bill text {parts[-1]}"
    if parts[-1] in _SLICE[0]:
        return f"lever {parts[-1]}"
    if pid.startswith("rc.") and len(parts) > 3 and parts[3] in _SLICE[2]:
        return f"country {parts[3].upper()}"
    return "-"


def context_rows() -> list[dict[str, str]]:
    """The snapshot's context-only rows, by the call eligible_incumbent() uses (the pinned snapshot)."""
    from pipeline.derivations import grades as G

    snap = G._snapshot(str(G.SNAPSHOT), G.SNAPSHOT_SHA256)
    return [r for r in snap.values() if r["path"] == G.CONTEXT_PROPOSED]


def _grade_without(reason: str) -> str:
    m = re.search(r"without them grade (\w+)", reason)
    if not m:
        raise ValueError(f"no grade without the A/B ids in the snapshot reason: {reason!r}")
    return m.group(1)


def _practitioner(pid: str) -> tuple[str, str, str, str, str]:
    hits = [(c, b) for rx, c, b in PRACTITIONER if re.search(rx, pid)]
    if not hits:
        raise ValueError(f"{pid}: no practitioner reading")
    (cls, why, obs, mp), border = hits[0]
    return cls, why, obs, mp, border


_OVERLAY_FOCUS = re.compile(r"\b(overlay|focus)\b")


@lru_cache(maxsize=1)
def _notes() -> dict[str, str]:
    with open(ROOT / "evidence" / "tables" / "parameter_rows.csv", newline="") as f:
        return {r["param_id"]: r["note"] for r in csv.DictReader(f)}


def _channel(pid: str) -> str:
    """A fade row's channel, read from its parameter_rows note ('Channel: ...' in the Q1 table, 'acts on ...' in B13b)."""
    note = _notes()[pid]
    m = re.search(r"Channel: ([^.;(]*)", note) or re.search(r"acts on (\w+)", note)
    return m.group(1).strip() if m else ""


def _channel_border(pid: str) -> str:
    """CK-04: the overlay / focus observable (F2) fits only overlay and focus rows."""
    if not re.search(r"^svc\..*\.(drift_q|recal)$", pid):
        return ""
    ch = _channel(pid)
    if _OVERLAY_FOCUS.search(ch):
        return ""
    return (
        f"borderline (CK-04): channel '{ch}' (parameter_rows note) does not match the overlay / focus observable F2; its "
        "own observable (downtime share for uptime, CD / dose drift for CD) is not in the draft protocol; main ruled it not eligible (D-RS-CROWS-01d)"
    )


def decide(r: dict[str, str]) -> dict[str, str]:
    """One context-only row's per-row decision, from the readings of its A/B evidence ids."""
    pid = r["param_id"]
    ab = [i for i in r["ab_evidence_ids"].split(";") if i]
    reads = {}
    for i in ab:
        if (pid, i) in ROW_OVERRIDE:
            reads[i] = ROW_OVERRIDE[(pid, i)]
        elif i in ID_READING:
            reads[i] = ID_READING[i]
        else:
            raise ValueError(f"{pid}: no reading of A/B id {i}")
    failing = [i for i in ab if reads[i][0] != CTX]
    g_without = _grade_without(r["reason"])
    c1 = r["method"] in ("judgement", "transformation") and g_without in ("D", "none")
    cls, why, obs, mp, border = _practitioner(pid)
    border = border or _channel_border(pid)
    c3 = not failing
    c4 = cls in OK_CLASSES
    fails = []
    if not c1:
        fails.append(("2(b)/(c) incumbent basis", f"method {r['method']}, grade without the A/B ids {g_without}"))
    if not c3:
        fails.append(("2(c) opening: an A/B id is not context", "; ".join(f"{i} ({reads[i][0]}): {reads[i][1]}" for i in failing)))
    if not c4:
        fails.append((f"2(c) steps 1 and 3 ({cls})", why))
    if fails:
        decision = NOT_ELIGIBLE
        crit = " + ".join(c for c, _ in fails)
        reason = ". ".join(f"[{c}] {w}" for c, w in fails) + ". Changes only under (a)"
        if c3:
            reason += ". A/B ids are context"
    else:
        crit, decision = "2(c): all four criteria hold", ELIGIBLE
        reason = (
            f"A/B ids are context ({'; '.join(f'{i}: {reads[i][1]}' for i in ab)}); practitioner {cls}: {why}. "
            "Enters (c) only once an elicitation protocol for it is registered (note 200)"
        )
    return {
        "row": pid,
        "slice": _slice(pid),
        "current_status": f"{r['path']}; eligible_b {r['eligible_b']}; eligible_c False (refused until settled, D-RS-RULE-03a)",
        "decision": decision,
        "criterion_applied": crit,
        "reason": reason,
        "evidence_ids": ";".join(ab),
        "family": pid.split(".")[0],
        "method": r["method"],
        "grade_as_is": r["grade_as_is"],
        "grade_self_authored_as_d": r["grade_self_authored_as_d"],
        "grade_without_ab": g_without,
        "c1_incumbent_basis": "holds" if c1 else "fails",
        "c3_ab_context": "holds" if c3 else "fails",
        "ab_ids_not_context": ";".join(failing),
        "c4_practitioner": cls,
        "observable": obs,
        "map_sketch": mp,
        "borderline": border,
        "d_number": D_NUMBER,
    }


COLUMNS = [
    "row",
    "slice",
    "current_status",
    "decision",
    "criterion_applied",
    "reason",
    "evidence_ids",
    "family",
    "method",
    "grade_as_is",
    "grade_self_authored_as_d",
    "grade_without_ab",
    "c1_incumbent_basis",
    "c3_ab_context",
    "ab_ids_not_context",
    "c4_practitioner",
    "observable",
    "map_sketch",
    "borderline",
    "d_number",
]


def build() -> str:
    """The decision table as CSV text."""
    rows = [decide(r) for r in context_rows()]
    unused = set(ID_READING) - {i for r in context_rows() for i in r["ab_evidence_ids"].split(";")}
    if unused:
        raise ValueError(f"readings of ids no context row cites: {sorted(unused)}")
    buf = io.StringIO()
    w = csv.DictWriter(buf, COLUMNS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def counts(path: Path = OUT) -> str:
    """Summary counts of the decisions in the written table."""
    rows = list(csv.DictReader(path.read_text().splitlines()))
    by_dec = Counter(r["decision"] for r in rows)
    by_fam = Counter((r["family"], r["decision"]) for r in rows)
    combo = Counter((r["c3_ab_context"], r["c4_practitioner"]) for r in rows if r["decision"] == NOT_ELIGIBLE)
    lines = [
        f"rows {len(rows)}: " + ", ".join(f"{k} {v}" for k, v in sorted(by_dec.items())),
        "not eligible by (criterion 3, criterion 4): " + ", ".join(f"({a}, {b}) {v}" for (a, b), v in sorted(combo.items())),
        "not eligible on criterion 3 alone (criterion 4 holds): "
        + str(sum(1 for r in rows if r["decision"] == NOT_ELIGIBLE and r["c4_practitioner"] in OK_CLASSES)),
        "borderline: " + ", ".join(f"{r['row']} ({r['decision']})" for r in rows if r["borderline"].startswith("borderline")),
    ]
    for fam in sorted({f for f, _ in by_fam}):
        lines.append(f"  {fam}: eligible {by_fam[(fam, ELIGIBLE)]}, not eligible {by_fam[(fam, NOT_ELIGIBLE)]}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Write the table, or check that the written one equals what the module builds."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="the file equals what the module builds")
    a = ap.parse_args(argv)
    text = build()
    if a.check:
        if OUT.read_text() != text:
            print(f"{OUT}: differs from what pipeline.restructure.crows builds", file=sys.stderr)
            return 1
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(text)
    print(counts())
    return 0


if __name__ == "__main__":
    sys.exit(main())
