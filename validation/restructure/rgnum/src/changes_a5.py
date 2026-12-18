"""CHANGES_A5.csv: one row per pack file the final-grid update changed. Usage: python changes_a5.py PACK_DIR"""

import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rgids import GRID_NOTE, GRID_RUN, model_checkout  # noqa: E402

P = Path(sys.argv[1])
D = pd.read_csv(P / "FINAL_NUMBERS_DIFF.csv")


def n(f):  # noqa: E302
    """How many of file f's keys changed, with the count per main driver."""
    d = D[D.file == f]
    return (
        f"{(d.changed == 'y').sum()} of {len(d)} keys changed (drivers: "
        + ", ".join(f"{k} {v}" for k, v in d[d.changed == "y"].main_driver.value_counts().items())
        + ")"
    )


R = f"final {model_checkout()} / {GRID_RUN} ({GRID_NOTE})"  # packenv / rgids; default = the 9 Dec text
rows = [
    (
        "ARTICLE_NUMBERS.csv",
        f"Rebuilt: lane figA's rows (each export / GRID row re-derived and matched), grid / export rows figA no longer emits recomputed here (status says which), cut_start_share_q0/q1 retired (share 0), side files merged; status column added. {n('ARTICLE_NUMBERS.csv')}",
        f"BLOB-A5: every number moves to the {R}; lever start now 2027Q3-2028Q2",
    ),
    (
        "ARTICLE_NUMBERS_A2_A4_A7_A23_A27.csv",
        f"Regenerated (numbers_a2_a4_a7_a23_a27.py) from lane artfig2's final runs (a23, a27, a2a4a7) and the final GRID.csv realloc_cost cells; allied_share_mix / delay_pkg_mix / delay_usonly_mix rows now carried here. {n('ARTICLE_NUMBERS_A2_A4_A7_A23_A27.csv')}",
        "BLOB-A5 final regeneration",
    ),
    (
        "ARTICLE_NUMBERS_A5_A6_A16.csv",
        f"Regenerated (numbers_a5_a6_a16.py) from lane artfig2's final a16 / a56 runs; tornado / VOI ranks reordered, so some rank keys are new or dropped. {n('ARTICLE_NUMBERS_A5_A6_A16.csv')}",
        "BLOB-A5 final regeneration",
    ),
    (
        "FILL_A2.csv",
        f"Values recomputed: counts (fill_a2_static.py), h200_uplift_2027 redefined as the modelled net add (h200_uplift.py; the nominal ratio kept as h200_nominal_ratio_2027) and OVERWATCH headroom from the final exports, rental (fill_a2.py rental, this lane), realloc keys (lane artfig2's final fill run), fold_h200 / west targeted (fill_a2b exports), HBM/logic (fill_a2b hbm). suite_result left 'not final' with reason if the confirmation suite had not finished. {n('FILL_A2.csv')}",
        "BLOB-A5",
    ),
    (
        "FILL_A2_runs.csv",
        "Same keys as FILL_A2.csv, updated to the final values; earlier cannot_exist / not-run rows marked superseded (filled since)",
        "BLOB-A5",
    ),
    ("FILL_A2_runs2.csv", "Same keys as FILL_A2.csv (fold_h200, west targeted, HBM/logic), final values", "BLOB-A5"),
    (
        "FILL_A3.csv",
        f"Recomputed from the final exports (fill_a3.py = grid_a3.py + realloc rows); matches lane artfig2's A3G series exactly; the named-state differences (diff_*) are range + mean only (A6-ATK-12). {n('FILL_A3.csv')}",
        "BLOB-A5",
    ),
    (
        "NUMBERS_ADD6.txt",
        f"Regenerated (addendum6.py a4mix / a27b / rental at the final code, numbers_add6.py); text states the cut window; (b) layers range only with the mean identity 7.71 = 2.14 + 3.89 + 1.81 - 0.13 (A6-ATK-07). {n('NUMBERS_ADD6.txt')}",
        "BLOB-A5",
    ),
    (
        "MODEL_QA_A3.csv",
        "q3 / q4 / q4b answer, numbers, caveats and cites moved to the reruns (q3, q4, q4s, q4fa) and the final GRID fade_loss cells; questions left as asked",
        "BLOB-A5 task 2",
    ),
    (
        "MODEL_QA_A3.md",
        "Text numbers updated to the reruns on the final code; header names the final code and grid; Shapley sums re-checked (US fold 7.349 = 3.986+1.928+1.372+0.063; fold_allies 6.747 = 3.664+2.171+1.325+0.064-0.477); the fold split table now shows means (A6-ATK-11)",
        "BLOB-A5 task 2",
    ),
    (
        "MODEL_QA_A3_Q4_decomp.csv",
        f"Rebuilt by make_q4_decomp.py from the reruns; parity to the final export 0.0; per-run Shapley sum error <= 7.1e-15. {n('MODEL_QA_A3_Q4_decomp.csv')}",
        "BLOB-A5 task 2",
    ),
    (
        "data_A3/qa3/",
        "Scripts replaced by the final-code versions (paths to the final export) + their outputs (q3_draws, q4_draws, q4_shapley, q4fa_shapley, logs); the earlier files kept in data_A3/qa3/old_d9c68a4a/",
        "BLOB-A5 task 2",
    ),
    (
        "data_ADD6/",
        "Final-code addendum-6 run outputs (keys, draws, meta, logs, NUMBERS_ADD6_keys.csv); the cc616859 files kept in data_ADD6/old_cc616859/",
        "BLOB-A5",
    ),
    (
        "data_FILL_A5/ (new)",
        "This lane's run outputs and scripts: FILL_RENTAL_*, EXPORT_KEYS, HBM_LOGIC (+draws), FILL_A2_static.json, A3G series, lagfix_attr.csv (LAGFIX-06 driver check), a copy of lane artfig2's FILL_REALLOC_*, src/ (all scripts, also committed on restructure/combo-a5)",
        "Every run id cited resolves in the pack",
    ),
    (
        "FINAL_NUMBERS_DIFF.csv (new)",
        f"Every article key old (_pre_a5) -> new, changed y/n, abs / relative change (numeric rows: largest change across p05-p95; text rows: not computed, sorted last), change_basis, old_basis (which old run the old value is from), main_driver with its evidence, status; sorted by |relative change|. {len(D)} rows, {(D.changed == 'y').sum()} changed",
        "BLOB-A5 task 3",
    ),
    (
        "NDAA_PROVISIONS.csv",
        "Delay columns recomputed on the final grid; Sec. 10322 and package channel text corrected (the Sec. 10322(a) penalty counts inside the package, A6-ATK-10); q16 caveat in delay_basis (A6-ATK-22)",
        "BLOB-A5",
    ),
    ("STATUS_A5_A6_A16.txt", "rental_per_tenth_2028 marked as produced (FILL_A2.csv); only rental_evasion_threshold is not produced (A6-ATK-09)", "A6-ATK-09"),
    ("CHANGES_A3.md", "SUPERSEDED banner on line 1 (A6-ATK-14)", "A6-ATK-14"),
    (
        "footnotes_cutstart.txt (new)",
        "A3.6 methods line: params/scenario.csv's scenario.cut_start_q row is the draw before the statutory floor; under D-RS-CUTSTART-01 starts are 2027Q3-2028Q2, about 25% each (export counts 2,484 / 2,542 / 2,535 / 2,439)",
        "A6-ATK-23: RESOLVED in the pack. The note edit to params/scenario.csv is registered for the next code change (it is in params_hash, so editing it now would force a grid re-run for a note-only change)",
    ),
    (
        "CHANGES_A5.csv (new)",
        "This file. Pass 3: decisions_total 812 and the model-scale facts read from figures/A17_data.csv at checkout fddc657e (A7-ATK-03); package label 'all modelled provisions' (A7-ATK-05); no BLOB ids in the NUMBERS_ADD6 / MODEL_QA headers (A7-ATK-06); MODEL_QA_A3 named states as ranges (+ means) (A7-ATK-07); FILL_A2_runs2 stat follows FILL_A2 (A7-ATK-08)",
        "BLOB-A5 task 4",
    ),
]
pd.DataFrame(rows, columns=["file", "what_changed", "why"]).to_csv(P / "CHANGES_A5.csv", index=False)
print(pd.DataFrame(rows)[[0]].to_string())
