"""The call on every evidence row that relays The Information (D-RS-TI-03, which re-files D-RS-TI-02).
Candidates: sources whose title / url names The Information, and rows whose quote, notes, legacy fields or source type name it
(case-insensitive; three hits that only use the phrase 'the information' as ordinary words are listed as such). Each row's call is
written here with its reason; registration in evidence/tables/testimony_sources.csv is per source id. Writes
validation/restructure/evfix223e/TI_RELAYS.csv. Run from the worktree root: python -m pipeline.restructure.evfix223_relays
"""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

from pipeline.derivations import elicitation as E
from pipeline.evkit.value_check import superseded_ids

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "evfix223e" / "TI_RELAYS.csv"
TI = "the-information"
FOLD, SEP, FOLD_X, NOT = "fold", "separate", "fold (exception: not TI's claim)", "not a relay"
REUTERS = "separate: one Reuters key"

# source id -> (source call, registered in the key?, why the source is or is not registered)
SOURCES = {
    "S-d3e89dd8e5": (FOLD, "y", "news relay; its one row is TI's report"),
    "S-d8beabb53e": (FOLD, "y", "news relay; both rows are TI's report"),
    "S-9127c85ac6": (FOLD, "y", "wire relay; its one row is TI's report"),
    "S-41c473db90": (FOLD, "y", "trade-press relay; its one row is TI's report"),
    "S-0b188b5e48": (FOLD, "y", "trade-press relay; its one row is TI's report"),
    "S-b99fd322bf": (FOLD, "y", "wire relay; its one row is TI's report"),
    "S-e401969f3f": (FOLD, "y", "news relay of TI's remote-access article; its one row is TI's report"),
    "S-8f2b6d39be": (FOLD, "y", "news relay of TI's HBM smugglers article (S-914c80bdb0); all three rows are TI's"),
    "S-e8909ed3c5": (FOLD, "y", "news relay; all three rows are TI's numbers"),
    "S-4e09014cd9": (FOLD, "y", "news; its one row rests on TI's reported rule"),
    "S-3400c98677": (FOLD, "y", "news relay; its one row is TI's report"),
    "S-1f0f5aefc8": (FOLD, "y", "mixed source (a Reuters exclusive): one row is TI's report, three are Reuters' own; folded conservatively"),
    "S-9b6877431a": (FOLD, "y", "news relay of TI; its one row is TI's report"),
    "S-b103dda2c6": (FOLD, "y", "aggregator relaying TI; its one row is TI's report"),
    "S-4ecbda7125": (FOLD, "y", "mixed source: two rows are TI's, one is not; folded conservatively (any TI row folds the id)"),
    "S-3d2217cdca": (FOLD, "y", "mixed source (think-tank report): one row is TI's, one is the author's own; folded conservatively"),
    "S-682798e55e": (FOLD, "y", "mixed source (Reuters with its own sources): one row is TI's, two are not; folded conservatively"),
    # folded by the call, not registered: their type is neither a listed document nor news, so as unlisted sources they are
    # refused for (b) (b_problems) and can never be a second unit; registering them with testimony false would make them
    # documents under D-RS-RULE-03h (test T6 in test_elicitation_rule.py), admitting rows now refused
    # The two Reuters / Potkin copies (P2A-015-c1, P2S-017-q1) share one Reuters key: Reuters adds a new
    # document (corporate records) and names Aishengna through its own source, so they are not folded into TI. Not registered:
    # a register row would make these 'secondary' / 'secondhand' types documents (D-RS-RULE-03h); unlisted, both are refused
    # for (b), so they cannot count as two units (stricter than one Reuters key).
    "S-5e60c51774": (
        REUTERS,
        "n",
        "Reuters / Potkin via The Standard HK; one Reuters key with S-62b2501133 (note 229); type 'secondary' (unlisted, refused for (b))",
    ),
    "S-62b2501133": (REUTERS, "n", "Reuters / Potkin via WDEZ; one Reuters key with S-5e60c51774 (note 229); type 'secondhand' (unlisted, refused for (b))"),
    "S-faa596059a": (FOLD, "n", "Implicator summarising TI; type 'secondhand' (unlisted, refused for (b))"),
    "T-03a9c42a5a": (FOLD, "n", "composite citation: JoongAng/TI plus Hana and SemiAnalysis; no source type (unlisted, refused for (b))"),
    "T-8a467f4c63": (FOLD, "n", "composite citation: ET News, TI via JoongAng, SemiAnalysis; no source type (unlisted, refused for (b))"),
    # separate
    "S-9ae2a35a18": (
        FOLD,
        "y",
        "mixed relay of TI / CNBC: the March-draft line names no source of its own (origin not verifiable, no capture), so it is not independent reporting; folded conservatively; the named official's accusation is the exception",
    ),
    "S-7fda866a92": (SEP, "n", "its one row is SCMP's reporting (a new named source), not TI's"),
    "S-944813cb26": (SEP, "n", "rows are CTS / TrendForce claims (a new document); TI is named only in a note"),
    "S-822ecb0a6f": (
        FOLD,
        "n",
        "mixed source (Tom's Hardware): P2A-016-q1 (and its predecessor P2A-016) carry TI's claim (parts from Japan, supplier delays capping 2026 output at ~5 units), the other rows are FT's / Reuters' reporting; folded conservatively (D-RS-TI-03 item 3, Fable FB-EV-06); unlisted type, so not registered",
    ),
    "S-a4452adecb": (
        SEP,
        "n",
        "not a relay of TI: Reuters' own exclusive (anonymous sources, specifications seen by Reuters); TI is named only in RCC-010's note as a contrast",
    ),
    "S-d9dff66278": (
        SEP,
        "n",
        "rows are SemiAnalysis' finding (a new named source) relayed by a Korean column; Q7-C-130's quantity also relays TI's HBM3E report as context (cited only by hbm.bond.share_jp, no TI-key row beside it); corrected per Fable FB-EV-06",
    ),
    "T-ebeb81484e": (SEP, "n", "our own judgement row (QS-TI-J01, D), not a relay; kept out of the fold (note 229)"),
    "S-27fd8a15dc": (NOT, "n", "'the information' as ordinary words"),
    "S-4f61078466": (NOT, "n", "'the information' as ordinary words"),
    "S-5acf087e7c": (NOT, "n", "'the information' as ordinary words"),
}
NOT_ROWS = {"RT9-053", "W2-161", "RT11-043"}  # the phrase 'the information' as ordinary words
# rows on a folded source whose own claim is not TI's (the recorded exceptions)
EXCEPTIONS = {
    "Q3-D-024": "SemiAnalysis yield estimate and CXMT's 1H26 results, relayed by JoongAng; not TI's",
    "Q6-1-021": "the author's own Malaysia capacity dataset; not TI's",
    "RDR-023": "Reuters' own reporting (three people familiar); not TI's",
    "RDR-025": "a statement quoted by Reuters; not TI's",
    "Q6-1-005": "a named official's public accusation (via CNBC): a new named source, not TI's",
    "F2-001": "Reuters' own reporting (two people familiar); not TI's",
    "F2-002": "Reuters' own reporting (one of the people); not TI's",
    "F2-004": "Reuters' own reporting (grey-market price); not TI's",
    "P2S-025": "FT's / the article's own localization figures; not TI's",
    "P2A-017": "FT's reporting and analyst forecast (SMIC testing since Sep 2025); not TI's",
    "P2A-017-q1": "as P2A-017 (FT); not TI's",
    "P2A-030": "the article's 18% litho localization figure; not TI's",
}
ROW_REASON = {
    "P2A-015": "superseded by P2A-015-c1; TI's numbers",
    "P2A-015-c1": "quote ends 'The Information said'",
    "P2S-017": "superseded by P2S-017-q1",
    "P2S-017-q1": "~5 / ~20 units are TI's (Reuters: 'The Information ... first reported'); Aishengna named by Reuters' source",
    "P2S-018": "TI via Implicator: output capped at ~5, parts from Japan",
    "P2A-016": "superseded by P2A-016-q1; its note records TI's wording via Implicator",
    "P2A-016-q1": "TI's claim: parts from Japan, supplier delays capped 2026 output at about five units",
    "P2A-040": "TI's wording via Implicator against Tom's",
    "P2A-040-g1": "as P2A-040",
    "B21-046": "JoongAng/TI HBM3E timing, with Hana and SemiAnalysis",
    "B6-023": "TI via JoongAng, with ET News and SemiAnalysis",
    "Q6-1-004": "attorney 'told The Information'",
    "RS-21": "'secondary coverage of The Information'",
    "Q6-2-023": "'Reported (The Information ...)'",
    "RDR-020": "'the Information reports'",
    "RDR-029": "'the Information report said'",
    "RDR-031": "'according to The Information's sources'",
    "RDR-038": "'the Information said'",
    "N1-032": "'the report said' (TI)",
    "RT20a-010": "TI's article: 'needs six to eight of them'",
    "RT20a-011": "TI's 'two people familiar with Huawei's supply chain'",
    "RT20a-012": "the broker 'told The Information'",
    "FADE-215-112": "TI via PANews",
    "QS-SP-025": "TI via PANews",
    "QS-SP-026": "TI via PANews",
    "Q3-D-023": "'The Information reported Monday'",
    "Q3-D-023-c1": "as Q3-D-023",
    "Q6-1-022": "'The Information reported that ByteDance ...'",
    "RDR-024": "'The Information reported that ... CAC'",
    "N1-010": "the reported rule is TI's (via Gizmodo / Forbes)",
    "QS-RT-012": "TI relayed by The Register",
    "F2-003": "'It reported' (TI)",
    "QS-RT-013": "relay of TI",
    "RDR-039": "AI Weekly relaying TI",
}


def main() -> None:
    """Write the call on every evidence row that relays The Information (TI_RELAYS.csv)."""
    ev = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    src = pd.read_csv(ROOT / "evidence" / "tables" / "sources.csv", dtype=str, keep_default_na=False).set_index("source_id")
    sup = superseded_ids(ev)
    reg = E.read_testimony()
    rows = []
    for sid, (call, regd, why) in SOURCES.items():
        for r in ev[ev.source_id == sid].to_dict("records"):
            i = r["evidence_id"]
            if call == NOT and i not in NOT_ROWS:
                continue
            rc = FOLD_X if call == FOLD and i in EXCEPTIONS else call
            rows.append(
                dict(
                    evidence_id=i,
                    source_id=sid,
                    source_title=src.loc[sid, "title"][:140],
                    source_type=r["source_type"],
                    grade=r["grade"],
                    in_force="n" if i in sup else "y",
                    row_call=rc,
                    row_reason=EXCEPTIONS.get(i) or ROW_REASON.get(i) or why,
                    source_call=call,
                    registered=regd,
                    source_reason=why,
                    key_now=reg.get(sid, {}).get("source_key", ""),
                )
            )
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    df = pd.DataFrame(rows)
    print(df.groupby(["source_call", "registered"]).agg(sources=("source_id", "nunique"), rows=("evidence_id", "size")))
    print(df.row_call.value_counts().to_dict())


if __name__ == "__main__":
    main()
