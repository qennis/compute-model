"""MODEL_QA_A3.csv / .md text numbers moved to the reruns on 57576bbe / grid-20261209-bb59b233 (q3, q4, q4s, q4fa
and the final GRID.csv fade_loss rest_fleet cells). Every replacement must hit at least once over the .md and the .csv together
(the lists are shared by both files, and the same figure can stand in several places); the script stops otherwise, except for the
pairs in SHADOWED, which an earlier pair always rewrites first (D-RS-RELCLEAN-02c).
Usage: python update_qa_text.py PACK_DIR PRE_A5_MD (reads PACK/_pre_a5 copies, writes PACK files)"""

import sys
from pathlib import Path
import pandas as pd

P = Path(sys.argv[1])
COMMON = [
    ("43.7% (20.7-67.2)", "42.5% (19.7-65.6)"),
    ("43.5% (20.9-66.8)", "42.2% (20.0-65.3)"),
    ("49.5% (27.1-70.7)", "48.4% (26.0-69.5)"),
    ("38.8% (15.6-63.7)", "37.2% (14.5-62.2)"),
    ("38.8%", "37.2%"),
    ("$3.8-17.6bn", "$3.7-16.8bn"),
    ("$7.9-27.7bn", "$7.5-26.2bn"),
    ("(median $15.6bn)", "(median $14.8bn)"),
    ("(median $8.7bn)", "(median $8.3bn)"),
    (
        "cbc 2028 0.2 / 3.4 / 9.8, 2030 3.8 / 8.7 / 17.6; svcpod 2028 0.7 / 5.8 / 15.1, 2030 7.9 / 15.6 / 27.7",
        "cbc 2028 0.0 / 2.3 / 7.3, 2030 3.7 / 8.3 / 16.8; svcpod 2028 0.4 / 3.9 / 11.0, 2030 7.5 / 14.8 / 26.2",
    ),
    ("9.06 (3.25-16.72)", "8.43 (2.96-15.57)"),
    ("8.00 (2.44-15.54)", "7.41 (2.14-14.48)"),
    ("7.66 (2.13-15.08)", "7.05 (1.84-14.02)"),
    ("1.28 (0.39-2.86)", "1.23 (0.37-2.69)"),
    ("6.92 (1.76-14.61)", "6.36 (1.54-13.58)"),
    ("1.76-14.61", "1.54-13.58"),
    ("explain 1.05 of the 1.41-month", "explain 0.98 of the 1.34-month"),
    (
        "US-only fold, 7.97: allied rules 4.32, fold probability 2.06, relief fractions 1.52, timing 0.07, tools lost 0. Fold with allies following, 7.33: allied rules 3.98, probability 2.33, relief 1.47, timing 0.07, allies following -0.51.",
        "US-only fold, 7.349: allied rules 3.986, fold probability 1.928, relief fractions 1.372, timing 0.063, tools lost 0. Fold with allies following, 6.747: allied rules 3.664, probability 2.171, relief 1.325, timing 0.064, allies following -0.477.",
    ),
    ("mean 7.33;", "mean 6.75;"),
    ("max 7.1e-15 (US fold), 3.6e-15 (fold_allies)", "max 7.1e-15 (US fold), 3.6e-15 (fold_allies)"),
    ("(6.34 vs 7.66)", "(5.77 vs 7.05)"),
    ("from 7.18 to 0", "from 6.63 to 0"),
    ("median 0, mean 0.64, 95th 3.42", "median 0, mean 0.60, 95th 3.20"),
    ("mean 0.64, p95 3.42", "mean 0.60, p95 3.20"),
    ("(grid 50709811)", "(final grid bb59b233)"),
    ("| $8.7bn |", "| $8.3bn |"),
    ("| $15.6bn |", "| $14.8bn |"),
    ("6.92", "6.36"),
    (
        "cell's run id differs from the A10 caption's (1857fdc1-realloc vs cc616859-all), but the values are identical",
        "cell is the final grid's (grid-20261209-bb59b233), the run the A10 caption reads",
    ),
    ("grid-20261209-50709811", "grid-20261209-bb59b233"),
    ("model d9c68a4a (cells bit-identical to cc616859)", "model code bb59b233 (checkout 57576bbe)"),
    ("qexport grid-20261209-cc616859", "qexport grid-20261209-bb59b233"),
    ("model 2e160aaf", "model code bb59b233 (checkout 57576bbe)"),
    ("grid-20261209-cc616859-all lines", "grid-20261209-bb59b233 grid/GRID.csv (line numbers as of grid-20261209-cc616859-all)"),
    ("draw for draw (6.92, 1.76-14.61)", "draw for draw (6.36, 1.54-13.58)"),
]
CSV_EXTRA = [
    ("The 44% comes from", "The 43% (was 44% before the cut-start floor) comes from"),
    ("43.5% (20.9-66.8%)", "42.2% (20.0-65.3%)"),
    ("49.5% (27.1-70.7%)", "48.4% (26.0-69.5%)"),
    ("the smaller part of the 44%", "the smaller part of the 43%"),
    ("The 44% is the whole cut", "The 43% is the whole cut"),
    (
        "grid-20261209-cc616859-all lines 131613-131615 (match_ndaa10323), 145683-145685 (svcpod), 271827-271829 (ndaa_fy27_final); identical in grid-20261209-1857fdc1-realloc (the A10 caption's source)",
        "grid-20261209-bb59b233 grid/GRID.csv lines 132618-132620 (match_ndaa10323), 150708-150710 (svcpod), 277859-277861 (ndaa_fy27_final) (the A10 caption's source)",
    ),
    ("run qa_a3-q3 seeds 1-5 x 2000, model d9c68a4a", "run qa_a3-q3 seeds 1-5 x 2000, model code bb59b233 (grid outputs committed at 57576bbe)"),
    ("cut_share_nonAI_y2 44% (21-67%)", "cut_share_nonAI_y2 43% (20-66%)"),
    ("~/match_wt/artfig2/validation/restructure/artfig2/src/addendum6.py", "validation/restructure/rgnum/src/addendum6.py"),
    ("match_ndaa10323_fold_allies.yaml:13-25 (at 2e160aaf)", "match_ndaa10323_fold_allies.yaml:13-25 (at bb59b233; unchanged since 2e160aaf)"),
]
MD = COMMON + [
    (
        "Code at integration d9c68a4a. Its cells are bit-identical to cc616859's. Reruns use 10,000 draws on the grid's seeds, and the fold rerun reproduces the grid's export to 0.0.",
        "Regenerated for BLOB-A5 on the final model code bb59b233 (grid outputs committed at 57576bbe; cov239 + CUTSTART + LAGFIX-06; levers start no earlier than enactment + 150 days, 2027Q3-2028Q2) and its grid grid-20261209-bb59b233. Reruns use 10,000 draws on the grid's seeds, and the fold and fold_allies reruns reproduce the grid's export to 0.0.",
    ),
    (
        "The rerun scripts are in `data_A3/qa3/`.",
        "The rerun scripts are in `data_A3/qa3/` (as run: validation/restructure/rgnum/src/qa3/ on restructure/combo-a5).",
    ),
    ("Most of the 44% is tools and parts", "Most of the 43% (44% before the cut-start floor) is tools and parts"),
    ("in those runs it adds 0.69 (0.18-1.51).", "in those runs it adds 0.70 (0.16-1.48)."),
    (
        "(a per-run Shapley split of the fold's remaining 7.66-month median)",
        "(a per-run Shapley split of the fold's mean delay, 7.35 months; means add, medians do not)",
    ),
    ("| Allied mirror rules still on (NL / JP / KR / SG) | 3.9 |", "| Allied mirror rules still on (NL / JP / KR / SG) | 3.99 |"),
    ("| US gives back only part (30% of goods, 60% of servicing) | 1.2 |", "| US gives back only part (30% of goods, 60% of servicing) | 1.37 |"),
    ("| No fold in 52% of runs | 1.2 |", "| No fold in 52% of runs | 1.93 |"),
    ("| Fold timing | ~0 |", "| Fold timing | 0.06 |"),
    ("move the allied share from 7.2 to 0.", "move the allied share from 6.6 to 0."),
    ("The per-run gap to the US-only fold is median 0, mean 0.64.", "The per-run gap to the US-only fold is median 0, mean 0.60."),
    (
        "- The registered state match_ndaa10323_fold_allies (fill238) replaces this once its grid cells exist.",
        "- The registered state match_ndaa10323_fold_allies has grid cells now and equals this draw for draw.",
    ),
    (
        "(registered state match_ndaa10323_fold_allies, integration 2e160aaf; the rerun matches grid-20261209-50709811 to 0.0): max absolute error 3.6e-15.",
        "(registered state match_ndaa10323_fold_allies; the rerun matches grid-20261209-bb59b233 to 0.0): max absolute error 3.6e-15.",
    ),
    ("| Allied rules still on | 4.32 | 3.98 |", "| Allied rules still on | 3.986 | 3.664 |"),
    ("| Fold probability (no fold in 52% of runs) | 2.06 | 2.33 |", "| Fold probability (no fold in 52% of runs) | 1.928 | 2.171 |"),
    ("| US gives back only part | 1.52 | 1.47 |", "| US gives back only part | 1.372 | 1.325 |"),
    ("| Fold timing | 0.07 | 0.07 |", "| Fold timing | 0.063 | 0.064 |"),
    ("| Allies following | n/a | −0.51 |", "| Allies following | n/a | −0.477 |"),
    ("| **Total = mean delay** | **7.97** | **7.33** |", "| **Total = mean delay** | **7.349** | **6.747** |"),
    ("the four medians sum to 6.34, against a 7.66 median delay.", "the four medians sum to 5.77, against a 7.05 median delay."),
]

# named states (fold, fold with allies, _svcpod, pinned denial) give ranges, plus means where parts add; no internal note ids
POST = [
    (
        "# MODEL_QA_A3: answers to BLOB-A3b (mini lead, 9 Dec 2026, from lane qa_a3)",
        "# MODEL_QA_A3: answers to the lead's model questions (9 Dec 2026, lane qa_a3)",
    ),
    ("Regenerated for BLOB-A5 on the final model code", "Regenerated on the final model code"),
    ("| Servicing assumption | Median (5-95%) |", "| Servicing assumption | Median (5-95%); named states 5-95% only |"),
    ("| Denial pinned at the central 0.5 | 42.2% (20.0-65.3) |", "| Denial pinned at the central 0.5 | 20.0-65.3% |"),
    ("| _svcpod (presumption of denial) | 48.4% (26.0-69.5) |", "| _svcpod (presumption of denial) | 26.0-69.5% |"),
    ("| _svcpod | $7.5-26.2bn | $14.8bn |", "| _svcpod | $7.5-26.2bn | (named state: range only) |"),
    ("| Case | Median (5-95%) |", "| Case | Median (5-95%); named states 5-95% and mean |"),
    ("| US fold | 7.05 (1.84-14.02) |", "| US fold | 1.84-14.02 (mean 7.35) |"),
    ("- 0 at the median from the fold itself (mean 0.36).", "- a mean 0.36 from the fold itself."),
    (
        "gives 6.36 (1.54-13.58). The per-run gap to the US-only fold is median 0, mean 0.60.",
        "gives 1.54-13.58 (mean 6.75). The per-run gap to the US-only fold is mean 0.60 (5th-95th percentile 0.00-3.20).",
    ),
    (
        "The fold with the allies following has a median of 6.36 (1.54-13.58).",
        "The fold with the allies following: 1.54-13.58 months (5th-95th percentile; mean 6.75).",
    ),
    ("Medians don't: the four medians sum to 5.77, against a 7.05 median delay.", "Medians don't add."),
    ("even at 0.1 denial the cut takes 37.2%.", "even at 0.1 denial the cut takes 14.5-62.2% (5th-95th percentile)."),
    ("the cut takes 42.2% (20.0-65.3%) of non-AI output", "the cut takes 20.0-65.3% of non-AI output"),
    ("Under _svcpod it takes 48.4% (26.0-69.5%)", "Under _svcpod it takes 26.0-69.5%"),
    ("$7.5-26.2bn (median $14.8bn)", "$7.5-26.2bn"),
    ("the cut takes 37.2%, mostly", "the cut takes 14.5-62.2%, mostly"),
    (
        "median (5-95): cbc drawn 42.5% (19.7-65.6); cbc pinned 0.5 42.2% (20.0-65.3); cbc 0.1 37.2% (14.5-62.2); cbc 1.0 48.4% (26.0-69.5); svcpod 48.4% (26.0-69.5).",
        "cbc drawn (as published) median 42.5% (19.7-65.6); named states, 5-95 only: cbc pinned 0.5 20.0-65.3%; cbc 0.1 14.5-62.2%; cbc 1.0 26.0-69.5%; svcpod 26.0-69.5%.",
    ),
    ("svcpod 2028 0.4 / 3.9 / 11.0, 2030 7.5 / 14.8 / 26.2", "svcpod (5-95 only) 2028 0.4-11.0, 2030 7.5-26.2"),
    ("US fold 7.05 (1.84-14.02)", "US fold 1.84-14.02 (mean 7.35)"),
    ("fold_allies (registered) 6.36 (1.54-13.58), mean 6.75", "fold_allies (registered) 1.54-13.58, mean 6.75"),
    (
        "matches my indicative run: 6.36 (1.54-13.58) months against 7.05 (1.84-14.02) for the US-only fold. Per run the gap is median 0, mean 0.60, 95th 3.20.",
        "matches my indicative run: 1.54-13.58 months (mean 6.75) against 1.84-14.02 (mean 7.35) for the US-only fold. Per run the gap is mean 0.60 (5th-95th percentile 0.00-3.20).",
    ),
    (
        "fold_allies (indicative) end-2030 median 6.36 (1.54-13.58); per-run US fold - fold_allies: median 0.00, mean 0.60, p95 3.20",
        "fold_allies (indicative) end-2030 1.54-13.58 (mean 6.75); per-run US fold - fold_allies: mean 0.60, p05-p95 0.00-3.20",
    ),
    ("(6.36, 1.54-13.58)", "(1.54-13.58, mean 6.75)"),
    ("Medians do not add (5.77 vs 7.05).", "Medians do not add."),
    ("anywhere from 6.63 to 0 at the median", "anywhere from 6.63 to 0 (medians; not for quotation)"),
    (
        "**Per run, the package minus the fold is 1.23 (0.37-2.69).**",
        "**Per run, the package minus the fold is 0.37-2.69 months (5th-95th percentile; mean 1.34).**",
    ),
    ("in those runs it adds 0.70 (0.16-1.48).", "in those runs it adds 0.16-1.48 (mean 0.75)."),
    ("per run package - fold 1.23 (0.37-2.69)", "per run package - fold 0.37-2.69 (mean 1.34)"),
]


HITS: dict[str, int] = {}  # old string -> hits over every text it was applied to (D-RS-RELCLEAN-02c)
# pairs whose text an earlier pair always rewrites first (they hit nothing, in the .md or the .csv); kept as the record of the edit
SHADOWED = {
    "grid-20261209-cc616859-all lines",
    "draw for draw (6.92, 1.76-14.61)",
    "(registered state match_ndaa10323_fold_allies, integration 2e160aaf; the rerun matches grid-20261209-50709811 to 0.0): max absolute error 3.6e-15.",
}


def sub(text, pairs, where, must=True):
    """Applies the (old, new) replacements to text, counting each pair's hits (where: which file, for the message)."""
    for a, b in pairs:
        n = text.count(a)
        if must:
            HITS[a] = HITS.get(a, 0) + n
        elif n == 0:
            print(f"{where}: optional replacement not found: {a[:70]}")
        text = text.replace(a, b)
    return text


md = Path(sys.argv[2]).read_text()  # the .md before this update (its _pre_a5 copy)
for a, b in MD:
    if a not in md and a not in [x for x, _ in COMMON]:
        raise SystemExit(f"md: not found: {a[:70]}")
md = sub(md, COMMON, "md")
md = sub(md, MD[len(COMMON) :], "md")
md = md.replace("match_ndaa10323_fold_allies, integration 2e160aaf; the rerun", "match_ndaa10323_fold_allies; the rerun")  # COMMON runs first
# the per-run split of package - fold is quoted in means (they add): chip levers = package - Sec. 10323 alone; fold itself = Sec. 10323 - fold
_Q4 = pd.read_csv(P / "data_A3" / "qa3" / "q4_draws.csv")
_chip, _fold = float((_Q4.qx_pkg - _Q4.qx_10323).mean()), float((_Q4.qx_10323 - _Q4.qx_fold).mean())
_tot = float((_Q4.qx_pkg - _Q4.qx_fold).mean())
assert abs(_chip + _fold - _tot) < 1e-9
md = md.replace(
    "- 0.92 from the chip levers (one-thing-at-a-time: this is not the fold);",
    f"- a mean {_chip:.2f} from the chip levers (one-thing-at-a-time: this is not the fold);",
)
md = sub(md, POST, "md")
(P / "MODEL_QA_A3.md").write_text(md)
C = pd.read_csv(P / "_pre_a5" / "MODEL_QA_A3.csv", dtype=str)
for col in ("answer", "numbers", "caveats", "cites"):
    C[col] = C[col].fillna("").map(lambda t: sub(sub(sub(t, CSV_EXTRA, "csv"), COMMON, "csv"), POST, "csv"))
# the question column keeps the wording as asked; the final values are appended (checked against the answer text: fold 1.84-14.02,
# package 2.96-15.57, fade $3.7-16.8bn, FILL_A2 cut_share_nonAI_y2 43% (20-66%))
C = C.rename(columns={"question_short": "question_as_asked"})
ADD = {"3": " [as asked; final: $3.7-16.8bn and 43% (20-66%)]", "4": " [as asked; final: fold 1.8-14.0, package 3.0-15.6]"}
for qq, t in ADD.items():
    C.loc[C.q == qq, "question_as_asked"] = C.loc[C.q == qq, "question_as_asked"] + t
C.to_csv(P / "MODEL_QA_A3.csv", index=False)
left = [
    s
    for s in ("7.05 (", "6.36 (", "48.4% (", "$14.8bn", "BLOB-", "9.06", "7.66", "6.92", "43.7%", "17.6bn", "7.97", "7.33", "4.32", "50709811", "cc616859")
    if s in md or C.apply(lambda c: c.str.contains(s, regex=False)).any().any()
]
print("old strings still present:", left)
unused = [a for a, _ in MD + CSV_EXTRA + POST if HITS.get(a, 0) == 0 and a not in SHADOWED]
if unused:
    raise SystemExit("replacement(s) that hit nothing in the .md or the .csv (stale pairs):\n  " + "\n  ".join(a[:90] for a in unused))
