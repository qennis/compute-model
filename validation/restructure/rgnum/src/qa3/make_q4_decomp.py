"""MODEL_QA_A3_Q4_decomp.csv from the q4 / q4s / q4fa reruns on the final code (57576bbe, grid-20261209-bb59b233).
Usage: python make_q4_decomp.py QA3_DIR OUT_CSV"""

import sys
import numpy as np
import pandas as pd
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # rgnum/src
from rgids import GRID_NOTE, GRID_RUN, model_checkout  # noqa: E402  (packenv run identity; defaults = the 9 Dec text)

MC = model_checkout()  # 'model code bb59b233 (checkout 57576bbe)'
d, out = sys.argv[1], sys.argv[2]
D = pd.read_csv(f"{d}/q4_draws.csv")
S = pd.read_csv(f"{d}/q4_shapley.csv")
F = pd.read_csv(f"{d}/q4fa_shapley.csv")
q = lambda x: (np.median(x), np.quantile(x, 0.05), np.quantile(x, 0.95), np.mean(x))  # noqa: E731
r2 = lambda v: f"{v:.2f}"  # noqa: E731
rng = lambda a, b: f"{a:.2f}-{b:.2f}"  # noqa: E731
RUN = (
    f"run qa_a3-q4 seeds 1-5 x 2000 (grid.build.batch_P, = grid's 10,000 draws), {MC} (final: {GRID_NOTE}), "
    f"match_ndaa10323_fold, realloc_none, R0, China only; fold reproduces qexport {GRID_RUN} match_ndaa10323_fold+retal_tcf "
    "delay_china_installed[:,16] to 0.0 on every seed; scripts validation/restructure/rgnum/src/qa3/ (branch restructure/combo-a5)"
)
RUNFA = (
    f"run qa_a3-q4fa seeds 1-5 x 2000, {MC}, match_ndaa10323_fold_allies, realloc_none, R0, China only; 32 states; "
    "per-run sum check max abs err {e:.1e}; parity to qexport " + GRID_RUN + " fold_allies and fold 0.0"
)
rows = []


def row(sec, lever, x, method, mean=None):  # noqa: E302
    """One decomposition row: median, 5-95 range and mean of a lever's per-run contribution."""
    m, a, b, mu = q(x)
    rows.append(
        dict(
            section=sec,
            lever=lever,
            end2030_median_contribution_months=r2(m),
            p05_p95=rng(a, b),
            method=method,
            end2030_mean_contribution_months=r2(mu if mean is None else mean),
        )
    )


fold, pkg, s10323 = D.fold, D.qx_pkg, D.qx_10323
x = pkg - fold
row(
    "us_fold",
    "package - US fold, total (ndaa_fy27_final+retal_tc minus match_ndaa10323_fold+retal_tcf)",
    x,
    f"per-run difference of qexport delay_china_installed[:,16], {GRID_RUN}, 10,000 runs (mean {x.mean():.2f}); " + RUN,
)
x = pkg - s10323
row(
    "us_fold",
    "Sec. 10321 licensed + 1758A(e) remote + CSA smuggled levers: in the package, absent from the fold combo",
    x,
    f"per run, ndaa_fy27_final minus match_ndaa10323 (qexport); mean {x.mean():.2f}; " + RUN,
)
x = s10323 - fold
nz = np.abs(x) >= 1e-9
f = q(x[nz])
row(
    "us_fold",
    "the US fold itself (Sec. 10323 alone minus its fold)",
    x,
    f"per run, match_ndaa10323 minus match_ndaa10323_fold (qexport); mean {x.mean():.2f}; {100 * (1 - nz.mean()):.0f}% of runs have no fold "
    f"(zero); in fold runs {f[0]:.2f} ({f[1]:.2f}-{f[2]:.2f}); " + RUN,
)
row("us_fold", "REMAINING fold delay to explain (US fold, end-2030)", fold, "qexport match_ndaa10323_fold+retal_tcf, reproduced to 0.0 by the rerun; " + RUN)
seq = lambda a, b: q(D[a] - D[b])  # noqa: E731
fA, rA = seq("f_prob1_q0_relief1", "f_prob1_q0_relief1_allies"), q(D.fold - D.r_allies)
row(
    "us_fold",
    "allied mirror rules stay on (NL/JP/KR/SG under US jurisdiction; relief_levers US)",
    S.phi_A,
    f"per-run Shapley over 4 switches (16 states, same draws); switch = relief_levers dropped (allies relieved at the US fold's fractions); "
    f"mean {S.phi_A.mean():.2f}; forward sequential order {fA[0]:.2f} ({fA[1]:.2f}-{fA[2]:.2f}), reverse order {rA[0]:.2f} ({rA[1]:.2f}-{rA[2]:.2f}); " + RUN,
)
fR, rR = seq("f_prob1_q0", "f_prob1_q0_relief1"), seq("r_allies", "r_allies_relief1")
row(
    "us_fold",
    "US-only relief fractions (goods 0.3, service 0.6 given back, not 1)",
    S.phi_R,
    f"Shapley; switch = relief:goods and relief:service 1.0; mean {S.phi_R.mean():.2f}; forward {fR[0]:.2f}, reverse {rR[0]:.2f} (mean {rR[3]:.2f}); " + RUN,
)
fP, rP = q(D.fold - D.f_prob1), q(D.r_allies_relief1_q0)
pf = float(np.mean(D.fold_u < D.fold_prob))
row(
    "us_fold",
    f"fold probability (fold.prob 0.2|0.44|0.9: no fold in {100 * (1 - pf):.0f}% of runs)",
    S.phi_P,
    f"Shapley; switch = concession_prob 1.0; mean {S.phi_P.mean():.2f}; forward {fP[0]:.2f} (mean {fP[3]:.2f}), reverse {rP[0]:.2f} ({rP[1]:.0f}-{rP[2]:.2f}); "
    + RUN,
)
row(
    "us_fold",
    "fold timing (fold.q after the cut: median 0.53 q in fold runs; mixture fast share 0.5)",
    S.phi_T,
    f"Shapley; switch = concession_q 0; mean {S.phi_T.mean():.2f}; " + RUN,
)
row(
    "us_fold",
    "tools / parts already lost before the fold (residual)",
    S.V_PTRA,
    f"delay with all four switches on (fold at the cut in every run, full relief on every lever) = {S.V_PTRA.abs().max():.2f} in every run; " + RUN,
)
x = D.fold - D.fold_allies_ind
fa = q(D.fold_allies_ind)
row(
    "us_fold",
    "INDICATIVE: allies following (match_fold_allies ease keys NL/JP added to the Sec. 10323 fold)",
    x,
    f"per run, US fold minus fold_allies (in-memory c_A, not the registered state); mean {x.mean():.2f}; fold_allies {fa[0]:.2f} ({fa[1]:.2f}-{fa[2]:.2f}); "
    + RUN,
)
ph = [S[f"phi_{i}"] for i in "PTRA"]
err = float(np.max(np.abs(sum(ph) - (S.V_none - S.V_PTRA))))
par = float(np.max(np.abs(S.V_none - fold)))
meds = sum(np.median(p) for p in ph)
rows.append(
    dict(
        section="us_fold",
        lever="CHECK: sum of the 4 Shapley values = run's fold delay",
        end2030_median_contribution_months="",
        p05_p95="",
        method=f"max abs error {err:.1e} over 10,000 runs; Shapley base state = qexport fold to {par:.1e}; mean of fold delay {fold.mean():.3f} = sum of means "
        f"{S.phi_A.mean():.3f}+{S.phi_R.mean():.3f}+{S.phi_P.mean():.3f}+{S.phi_T.mean():.3f} = {sum(p.mean() for p in ph):.3f}; medians do not add "
        f"({meds:.2f} vs {np.median(fold):.2f}): quote means; " + RUN,
        end2030_mean_contribution_months=r2(fold.mean()),
    )
)
pf_ = [F[f"phi_{i}"] for i in "PTRAE"]
efa = float(np.max(np.abs(sum(pf_) - F.fold_allies)))
RF = RUNFA.format(e=efa)
row(
    "fold_allies",
    "REMAINING fold_allies delay to explain (registered match_ndaa10323_fold_allies, end-2030)",
    F.fold_allies,
    f"qexport {GRID_RUN} match_ndaa10323_fold_allies+retal_tcf, reproduced to 0.0; " + RF,
)
row("fold_allies", "allied mirror rules stay on (relief_levers US)", F.phi_A, "Shapley over 5 switches; switch = relief_levers dropped; " + RF)
row(
    "fold_allies",
    f"fold probability (US fold in {100 * pf:.0f}% of runs; allies follow only where the US folded)",
    F.phi_P,
    "Shapley; switch = concession_prob 1.0; " + RF,
)
row("fold_allies", "US-only relief fractions (goods 0.3, service 0.6)", F.phi_R, "Shapley; switch = relief:goods and relief:service 1.0; " + RF)
row("fold_allies", "fold timing (US concession_q; ally ease timing left at its own rows)", F.phi_T, "Shapley; switch = concession_q 0; " + RF)
g = F.fold - F.fold_allies
gq = q(g)
row(
    "fold_allies",
    "allies follow (NL/JP ease keys; negative = months the following removes)",
    F.phi_E,
    f"Shapley; switch = every ease_* key removed (= the US-only fold); per run US fold minus fold_allies: median {gq[0]:.2f}, mean {gq[3]:.2f}, p95 {gq[2]:.2f}; "
    + RF,
)
row("fold_allies", "tools / parts already lost (residual)", F.all_on, f"all five switches on: {F.all_on.abs().max():.2f} in every run; " + RF)
rows[-1]["end2030_mean_contribution_months"] = ""
rows.append(
    dict(
        section="fold_allies",
        lever="CHECK: sum of the 5 Shapley values = run's fold_allies delay",
        end2030_median_contribution_months="",
        p05_p95="",
        method=f"max abs error {efa:.1e} over 10,000 runs; mean fold_allies {F.fold_allies.mean():.3f} = {F.phi_A.mean():.3f}+{F.phi_P.mean():.3f}+"
        f"{F.phi_R.mean():.3f}+{F.phi_T.mean():.3f}{F.phi_E.mean():+.3f} = {sum(p.mean() for p in pf_):.3f}; quote means (they add), not medians; " + RF,
        end2030_mean_contribution_months=r2(F.fold_allies.mean()),
    )
)
T = pd.DataFrame(rows)
T.to_csv(out, index=False)
print(T.drop(columns="method").to_string())
print(rows[11]["method"][:300])
print(rows[-1]["method"][:200])
