"""The variance share: the share of a headline output's variance that a parameter would explain if it were known,
Var(E[Y | x]) / Var(Y), a first-order sensitivity index. It is the value of information only for the decision "estimate Y under
squared-error loss", which no claim of the analysis plan makes, so it is not called EVPPI here; the decision-based EVPPI is
pipeline.validation.voi.

Regressions: penalised cubic regression splines (scikit-learn SplineTransformer + RidgeCV), cross-fitted over 5 folds so noise does
not inflate the estimate; a noise floor from the same estimator on 40 random permutations. Groups use additive splines over their
members and gradient boosting as a check on interactions, each scored as the cross-validated explained variance
Var(Y) - mean((Y - g_hat)^2) (FIX-002). Beside them, one joint fit on every row at once (_joint: share_joint), whose groups' shares
add up to its own explained variance, with what it leaves unattributed: the table to read for how the whole splits. Every drawn row
is in a group (GROUP_RULES; groups() fails on a row no rule matches).
Data: the per-draw outputs of a run (default: the canonical run, pipeline.runs.roles), lead slice (p central, defect-limited).

Tied rows (D228): a row the run's config draws at another row's quantile (model.core.tied_rows) is one uncertainty with that
anchor, whose own share already covers the group; variance_share.csv gives the tied row zero and names the anchor (tied_to);
variance_share_detail.csv keeps its own estimate.
Unread rows: a row the run's config draws but does not read (model.core.unread_rows) is given zero too, with why in a column
unread; variance_share_detail.csv keeps its own estimate.

Usage: python -m pipeline.validation.evppi [--run runs/<id>]   (writes validation/results/variance_share*.csv)
For byte-identical results from run to run, give the linear algebra one thread, as the pipeline does:
OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 (Apple Accelerate otherwise threads on its own and the group estimates vary in the
15th digit).
"""
from __future__ import annotations

import argparse
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer

from pipeline.runs.roles import current

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / current("canonical") / "outputs"
RESULTS = ROOT / "validation" / "results"
SLICE = "p-central_op-defect"
OUTPUTS = {  # name -> (allied, retaliation, series, quarter): the headline claims of the analysis plan (H1, H3)
    "fade+hold, none, 16q": ("M", "TC", "relative_installed", 16),
    "fade+hold, none, 28q": ("M", "TC", "relative_installed", 28),
    "fade+hold, full priority, 16q": ("M-full", "TC", "relative_installed", 16),
    "fade+fold, none, 16q": ("M-fold", "TCf", "relative_installed", 16),
    "China's own delay, bill alone, 16q": ("M", "R0", "delay_china_installed", 16),
}
ALPHAS = np.logspace(-3, 3, 13)


def _cv_predict(X: np.ndarray, y: np.ndarray, model_fn, folds: int = 5, seed: int = 1) -> np.ndarray:
    pred = np.empty_like(y, dtype=float)
    for tr, te in KFold(folds, shuffle=True, random_state=seed).split(X):
        m = model_fn()
        m.fit(X[tr], y[tr])
        pred[te] = m.predict(X[te])
    return pred


def spline_model(n_features: int):
    return make_pipeline(SplineTransformer(n_knots=5, degree=3, include_bias=False), RidgeCV(alphas=ALPHAS))


def evppi_estimation(x: np.ndarray, y: np.ndarray) -> float:
    g = _cv_predict(x.reshape(len(x), -1), y, lambda: spline_model(1))
    return float(max(np.var(g), 0.0))


GROUP_RULES = [  # name, pattern (first match wins); every drawn row falls in one
    ("retaliation cost rows (dollar step, params_retal/; not drawn by the model)", r"^rc\."),
    ("domestic toolmakers' imported subsystems: stocks and localisation (D334/D348)", r"^dom_imp\."),
    ("scanner drift rows (Q1, 22)", r"^svc\.scanner_q1\.\w+\.drift_q$"), ("scanner set-up event and coupling", r"^svc\.scanner_q1\.(setup|coupling)\."),
    ("Chinese recalibration shares", r"^svc\.\w+\.\w+\.recal$"), ("process-tool drift rows", r"^svc\.(etch|tsv|bond|hbm_other)\.\w+\.drift_q$"),
    ("yield curves (Q2)", r"^curve\."), ("non-fab compute streams", r"^nonfab\."), ("chip stock and retirement", r"^conv\.(rho|N_Z0_quarters|keep_share|life_max_q)$"),
    ("baseline growth", r"(chip_growth_q|growth_late_share|growth_break_yr|^hbm\.growth_q)"), ("reallocation channels", r"^realloc\."),
    ("fold and concession", r"^(fold|allyfold|concession|deal)\."), ("ally leakage and certification", r"^(ally|scenario\.(eff|service_denial|waiver|impose))"),
    ("domestic response", r"(\.alpha|\.alpha_tool|\.delta_q|\.delta_tool_q|dom_share|A_rel|A_scale)"), ("West adjustment and supply", r"^(west|node)\."),
    ("retaliation depth", r"^retal\."), ("fleet split and inflow", r"^fleet\."), ("HBM block", r"^(hbm|hbm_\w+|mem)\."), ("litho tools and parts", r"^litho\."),
    ("etch tools and parts", r"^etch\."), ("sampling factors and correlations", r"^sample\."),
    ("the cut's leakage, start and scope", r"^scenario\."), ("allied rules' timing (certification, rules, measures)", r"^(cert|t)\."),
    ("allied rules' reach", r"^(reach|JP|NL)\."), ("enforcement and relief", r"^enf\."), ("Chinese service cover", r"^(service|default)\."),
    ("other service rows (deviations, severities, other tables)", r"^svc\."), ("track tools", r"^track\."),
    ("chip conversion, use and imports", r"^(conv|logic)\."), ("stockpiles, surge orders and idle tools", r"^(stock|surge|import|idle)\.")]


def groups(params: list[str]) -> dict[str, list[str]]:
    """Each row's group (GROUP_RULES, first match wins). A row no rule matches is an error, not a row left out of every group."""
    out: dict[str, list[str]] = {}
    left = []
    for p in params:
        name = next((n for n, rx in GROUP_RULES if re.search(rx, p)), None)
        if name is None:
            left.append(p)
        else:
            out.setdefault(name, []).append(p)
    assert not left, f"rows in no group (add a rule to GROUP_RULES): {left}"
    return out


_V: dict = {}


def _init(P: pd.DataFrame, Y: dict) -> None:
    _V.update(P=P, Y=Y)


def _one(p: str) -> list[tuple[str, str, float]]:
    return [(name, p, evppi_estimation(_V["P"][p].to_numpy(), y)) for name, y in _V["Y"].items()]


def _null(task: tuple) -> float:
    """One permutation of the noise floor: the estimator on a permuted parameter (the permutation drawn in the parent, in order)."""
    name, x = task
    return evppi_estimation(x, _V["Y"][name])


def _group(task: tuple) -> dict:
    """A group's cross-validated explained variance for one output, additive splines and gradient boosting (FIX-002)."""
    name, gname, members = task
    y, X = _V["Y"][name], _V["P"][members].to_numpy()
    var = float(np.var(y))
    add = _cv_predict(X, y, lambda: make_pipeline(SplineTransformer(n_knots=4, degree=3, include_bias=False), RidgeCV(alphas=ALPHAS)))
    gbm = _cv_predict(X, y, lambda: HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, random_state=1))
    # cross-validated explained variance (FIX-002): noise in the predictions lowers the estimate instead of raising it
    e_add, e_gbm = max(var - float(np.mean((y - add) ** 2)), 0.0), max(var - float(np.mean((y - gbm) ** 2)), 0.0)
    return dict(output=name, group=gname, members=len(members), explained_additive=e_add, explained_boosting=e_gbm,
                share_additive=e_add / var if var else 0.0, share_boosting=e_gbm / var if var else 0.0)


JOINT_TOTAL, JOINT_REST = "all inputs (joint linear fit)", "not attributed by the joint fit"


def _joint(task: tuple) -> list[dict]:
    """One output's joint fit: a lasso on every drawn row at once (standardised; its penalty chosen by an inner 5-fold
    cross-validation), cross-fitted over the same 5 folds as the rest. Its cross-validated explained variance (JOINT_TOTAL) is split
    among the groups in proportion to each group's part of the held-out prediction, measured as that part's covariance with the
    output (Pratt's split of a linear fit; the parts' covariances add up to the prediction's), so the groups' shares add up to the
    total exactly; JOINT_REST is what the fit does not attribute: curvature, interactions, and rows too small for the draws to
    separate. Each group's own fit (share_additive) fits a large group's hundreds of rows on 800 draws, which its penalty takes to
    zero; the joint fit is the one to read for how the whole splits."""
    from sklearn.linear_model import LassoCV
    from sklearn.preprocessing import StandardScaler
    name, G = task
    y, P = _V["Y"][name], _V["P"]
    cols = list(P.columns)
    X = P.to_numpy(dtype=float)
    var = float(np.var(y))
    pred, part = np.empty_like(y, dtype=float), {g: np.empty_like(y, dtype=float) for g in G}
    idx = {g: [cols.index(p) for p in ms] for g, ms in G.items()}
    for tr, te in KFold(5, shuffle=True, random_state=1).split(X):
        sc = StandardScaler().fit(X[tr])
        m = LassoCV(cv=KFold(5, shuffle=True, random_state=2), alphas=50, max_iter=5000).fit(sc.transform(X[tr]), y[tr])
        Z = sc.transform(X[te])
        pred[te] = m.predict(Z)
        for g, j in idx.items():
            part[g][te] = Z[:, j] @ m.coef_[j]
    e_tot = max(var - float(np.mean((y - pred) ** 2)), 0.0)
    cov = {g: float(np.mean((x - x.mean()) * (y - y.mean()))) for g, x in part.items()}
    c_all = sum(cov.values())
    rows = [dict(output=name, group=g, explained_joint=e_tot * c / c_all if c_all > 0 else 0.0,
                 share_joint=(e_tot * c / c_all) / var if c_all > 0 and var else 0.0) for g, c in cov.items()]
    rows.append(dict(output=name, group=JOINT_TOTAL, members=len(cols), explained_joint=e_tot, share_joint=e_tot / var if var else 0.0))
    rows.append(dict(output=name, group=JOINT_REST, explained_joint=var - e_tot, share_joint=1 - e_tot / var if var else 0.0))
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(RUN.parent), help="run folder whose outputs/ (pipeline.runs.outputs) are analysed")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    run = Path(args.run) / "outputs"
    o = pd.read_parquet(run / "draws.parquet")
    o = o[o.slice == SLICE]
    P = pd.read_parquet(run / "draw_parameters.parquet")
    P = P[P.slice == SLICE].sort_values("draw").reset_index(drop=True)
    params = [c for c in P.columns if c not in ("draw", "run_id", "slice") and P[c].nunique() > 2]
    Y = {}
    for name, (a, r, s, q) in OUTPUTS.items():
        g = o[(o.allied == a) & (o.retaliation == r) & (o.series == s) & (o.q_since_cut == q)].sort_values("draw")
        Y[name] = g.value.to_numpy()
    # the noise floor's permutations, drawn in the parent in a fixed order; every fit runs in the pool
    rng = np.random.default_rng(7)
    perms = [(name, rng.permutation(P[params[0]].to_numpy())) for name in Y for _ in range(40)]
    G = groups(params)
    with ProcessPoolExecutor(args.workers, initializer=_init, initargs=(P[params], Y)) as ex:
        joint_f = ex.map(_joint, [(name, G) for name in Y])      # the longest fits first
        grows_f = ex.map(_group, [(name, gname, members) for name in Y for gname, members in G.items()])
        nulls = list(ex.map(_null, perms, chunksize=4))
        res = [x for xs in ex.map(_one, params, chunksize=8) for x in xs]
        grows = list(grows_f)
        joint = [r for rs in joint_f for r in rs]
    null = {name: float(np.quantile(nulls[40 * i:40 * (i + 1)], 0.95)) for i, name in enumerate(Y)}
    rows = [dict(output=name, param=p, first_order_variance=e, variance_share=e / float(np.var(Y[name])) if np.var(Y[name]) > 0 else 0.0,
                 noise_floor_95=null[name], above_noise=e > null[name]) for name, p, e in res]
    RESULTS.mkdir(parents=True, exist_ok=True)
    R = pd.DataFrame(rows)
    R.to_csv(RESULTS / "variance_share_detail.csv", index=False)
    # each group's own fits beside its part of the joint fit, then the joint fit's total and what it leaves unattributed
    J = pd.DataFrame(joint)
    GR = pd.DataFrame(grows).merge(J[~J.group.isin([JOINT_TOTAL, JOINT_REST])].drop(columns="members"), on=["output", "group"], how="left")
    GR = pd.concat([GR, J[J.group.isin([JOINT_TOTAL, JOINT_REST])]], ignore_index=True)
    GR["output"] = pd.Categorical(GR.output, list(Y))
    GR = GR.sort_values("output", kind="stable").assign(output=lambda d: d.output.astype(str))
    GR.to_csv(RESULTS / "variance_share_groups.csv", index=False)
    grows = GR
    # every drawn parameter by its variance share for the main output, with the full-priority one beside it
    par = pd.read_csv(ROOT / "build" / "parameters.csv", dtype=str, keep_default_na=False)
    par = par[par.context == "main"].set_index("name")
    der = pd.read_csv(ROOT / "build" / "derivations_evaluated.csv", dtype=str, keep_default_na=False).set_index("param_id")
    main_ = R[R.output == "fade+hold, none, 16q"].set_index("param")
    full = R[R.output == "fade+hold, full priority, 16q"].set_index("param")
    W = pd.DataFrame(dict(first_order_variance_months2=main_.first_order_variance, variance_share=main_.variance_share, above_noise=main_.above_noise,
                          variance_share_full_priority=full.variance_share))
    W["grade"] = [par.loc[p, "grade"] if p in par.index else "" for p in W.index]
    W["method"] = [der.loc[p, "method"] if p in der.index else "" for p in W.index]
    W["traceable"] = [der.loc[p, "traceable"] if p in der.index else "" for p in W.index]
    W["uncertainty_class"] = [par.loc[p, "uncertainty_class"] if p in par.index else "" for p in W.index]
    from pipeline.reports.unread import tied_to
    from pipeline.validation.voi import run_config
    tied = tied_to(run_config(run.parent), params)
    W["tied_to"] = [tied.get(p, "") for p in W.index]
    W.loc[W.tied_to != "", ["first_order_variance_months2", "variance_share", "variance_share_full_priority"]] = 0.0
    W.loc[W.tied_to != "", "above_noise"] = False
    from pipeline.reports.unread import unread_rows  # a row the config does not read: zero, with why
    not_read = unread_rows(run_config(run.parent), params)
    W["unread"] = [not_read.get(p, "") for p in W.index]
    W.loc[W.unread != "", ["first_order_variance_months2", "variance_share", "variance_share_full_priority"]] = 0.0
    W.loc[W.unread != "", "above_noise"] = False
    W["rank_variance"] = W.variance_share.rank(ascending=False, method="min").astype(int)
    W = W.sort_values("variance_share", ascending=False)
    W.index.name = "param"
    W.to_csv(RESULTS / "variance_share.csv")
    print(W.head(20)[["variance_share", "variance_share_full_priority", "grade", "method", "traceable"]].to_string())
    print(grows[grows.output == "fade+hold, none, 16q"].sort_values("share_joint", ascending=False).head(15).to_string())


if __name__ == "__main__":
    main()
