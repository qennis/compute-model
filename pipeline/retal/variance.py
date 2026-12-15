"""Variance attribution of the dollar step's headline (analysis_plan.yaml retaliation_cost.judgement_share, D294; main's reply 020;
the S4 gap 9 line "which rows carry the dollar variance"). For each version (v1, v2), method, case and headline output (direct value
added, va_direct, summed over the case's countries: year 1, and cumulative to the end of year 6):

- the judgement share: the share of the output's variance that comes from grade-D rows (evidence/tables/parameter_grades.csv; under
  v2 a mapped row takes its v2 source row's grade, since its values are that row's). The plan asks for it "by the variance-share
  machinery or a grouped Sobol"; this uses the variance-share machinery's joint estimator (pipeline.validation.evppi._joint, stated
  in the output): a lasso on every drawn row the case reads at once (standardised, penalty by an inner 5-fold cross-validation),
  cross-fitted over 5 outer folds; its cross-validated explained variance is split over the rows in proportion to each row's part of
  the held-out prediction, measured as that part's covariance with the output (Pratt's split), so the groups' shares add up to the
  explained share exactly; what the fit leaves is reported as unattributed (curvature, interactions, rows too small to separate).
- the rows that carry the variance: the same split by family, k (rc.k.*), stock (rc.stock.*, rc.stockpile.*, the toolmakers'
  stock_weeks), rerouting (rc.reroute.*, rc.clock.reroute_q.*), depth (rc.depth.*), and the rest.

Flag (the plan): where grade-D rows carry more than half of a headline's variance (of the total, or of the explained part), the
headline text must say so; the column headline_flag says it.

Inputs, all reproducible from the committed code and seed: the run's dollar_draws.parquet (validation/results/retal/<version>/, its
MANIFEST's draws and seed), and the run's parameter draws redrawn exactly as pipeline.retal.dollar.compute drew them (params_retal/,
the headline table, params.apply_version, pipeline.retal.draws.draw at the MANIFEST's draws and seed); the redraw is checked against
the run's stamp (param_version). The rows a case reads come from one structural evaluation of the case on the first draw (its output
discarded). For byte-identical results run single-threaded linear algebra (OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1), as the
pipeline rule does.

Usage: python -m pipeline.retal.variance --version v1|v2 [--results DIR] [--out DIR]
Writes <out>/variance_share.csv (one row per version, method, case and output) and <out>/MANIFEST.csv.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import dollar, params
from .draws import draw

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "validation" / "results" / "retal"
ESTIMATOR = ("joint cross-fitted lasso with Pratt's split (the variance-share machinery's joint estimator, pipeline.validation.evppi "
             "._joint): 5 outer folds (seed 1), penalty by an inner 5-fold cross-validation (seed 2), on the drawn rows the case reads")
FAMILIES = [("k", r"^rc\.k\."), ("stock", r"^rc\.(stock|stockpile)\.|^rc\.tool\.[a-z]+\.stock_weeks$"),
            ("rerouting", r"^rc\.reroute\.|^rc\.clock\.reroute_q\."), ("depth", r"^rc\.depth\."), ("rest", r".")]
OUTPUTS = {"year 1": (1, "cumulative"), "cumulative to year 6": (6, "cumulative")}
LINE = "va_direct"
FLAG = "grade-D rows carry more than half of this headline's variance: the headline text must say so (plan judgement_share)"
COLS = ["version", "correction", "method", "case", "output", "line", "draws", "mean_usd_bn", "var", "explained_share", "unattributed_share",
        "grade_d_share", "grade_d_share_of_explained", "not_d_share", "k_share", "stock_share", "rerouting_share", "depth_share",
        "rest_share", "rows", "rows_grade_d", "headline_flag", "estimator", "label", "note"]


def family(name: str) -> str:
    return next(f for f, rx in FAMILIES if re.search(rx, name))


def pratt_split(X: np.ndarray, y: np.ndarray, seed: int = 1) -> tuple[float, float, np.ndarray]:
    """(variance, cross-validated explained variance, each column's share of that explained variance; the shares add up to 1 when
    anything is explained). evppi._joint's estimator with one column per group."""
    from sklearn.linear_model import LassoCV
    from sklearn.model_selection import KFold
    from sklearn.preprocessing import StandardScaler
    var = float(np.var(y))
    k = X.shape[1]
    if var <= 0 or k == 0:
        return var, 0.0, np.zeros(k)
    pred, part = np.empty_like(y, dtype=float), np.zeros((len(y), k))
    for tr, te in KFold(5, shuffle=True, random_state=seed).split(X):
        sc = StandardScaler().fit(X[tr])
        m = LassoCV(cv=KFold(5, shuffle=True, random_state=seed + 1), alphas=50, max_iter=5000).fit(sc.transform(X[tr]), y[tr])
        Z = sc.transform(X[te])
        pred[te] = m.predict(Z)
        part[te] = Z * m.coef_
    e_tot = max(var - float(np.mean((y - pred) ** 2)), 0.0)
    cov = ((part - part.mean(0)) * (y - y.mean())[:, None]).mean(0)
    c_all = float(cov.sum())
    return var, e_tot, (cov / c_all if c_all > 0 else np.zeros(k))


def grades(full: pd.DataFrame, version: str) -> dict[str, str]:
    """Each row's grade; under v2 a mapped row takes its v2 source's."""
    g = params.grades().get("grade", pd.Series(dtype=str)).to_dict()
    out = {r: str(g.get(r, "")) for r in full.index}
    if version == "v2":
        for row, src in params.s6_mapping().items():
            out[row] = str(g.get(src, ""))
    return out


def manifest(res_dir: Path) -> dict:
    text = (res_dir / "MANIFEST.csv").read_text()
    files = list(csv.DictReader(io.StringIO(text.split("\n\n", 1)[0])))
    meta = list(csv.DictReader(io.StringIO(text.split("\n\n", 1)[1])))[0]
    return dict(meta, files={f["file"]: f["sha256"] for f in files})


def redraw(version: str, n: int, seed: int):
    full = params.load(params.PARAMS_DIR)
    t, _ = params.apply_version(params.headline_table(full), full, version)
    return full, draw(t, n=n, seed=seed)


def case_reads(P, sp, case: str, method: str, correction: str = "") -> set[str]:
    sw: dict = dollar.CORRECTIONS[correction] if correction else {}
    return set(dollar.run(case, P.rows(0, 1), sp, dollar.Opts(method=method, chunk=1, **sw)).read)


def headline(D: pd.DataFrame, method: str, case: str, year: int, basis: str, n: int, correction: str = "") -> np.ndarray:
    d = D[(D.method == method) & (D.case == case) & (D.line == LINE) & (D.year == year) & (D.basis == basis)]
    if correction and "correction" in d:
        d = d[d.correction == correction]
    y = d.groupby("draw")["usd_bn"].sum().reindex(range(n), fill_value=0.0)
    return y.to_numpy(dtype=float)


def attribute(y: np.ndarray, X: pd.DataFrame, grade: dict[str, str]) -> dict:
    var, e_tot, share = pratt_split(X.to_numpy(dtype=float), y)
    expl = e_tot / var if var > 0 else 0.0
    cols = list(X.columns)
    d = np.array([grade.get(c, "") == "D" for c in cols])
    fam = np.array([family(c) for c in cols])
    out: dict = dict(var=var, explained_share=expl, unattributed_share=(1 - expl) if var > 0 else 0.0,
               grade_d_share=float(share[d].sum()) * expl, not_d_share=float(share[~d].sum()) * expl,
               grade_d_share_of_explained=float(share[d].sum()) if e_tot > 0 else 0.0, rows=len(cols), rows_grade_d=int(d.sum()))
    for f, _ in FAMILIES:
        out[f"{f}_share"] = float(share[fam == f].sum()) * expl
    out["headline_flag"] = FLAG if (out["grade_d_share"] > 0.5 or out["grade_d_share_of_explained"] > 0.5) else ""
    return out


def compute(version: str, res_dir: Path | None = None) -> pd.DataFrame:
    res_dir = res_dir or RESULTS / version
    meta = manifest(res_dir)
    if meta.get("version") != version:
        raise ValueError(f"{res_dir} holds version {meta.get('version')!r}, not {version!r}")
    n, seed = int(meta["draws"]), int(meta["seed"])
    sp = params.spec()
    full, P = redraw(version, n, seed)
    corrs = [x for x in meta.get("corrections", "").split(";") if x]
    st = dollar.stamp(params.PARAMS_DIR, sp, n, seed, meta["cases"].split(";"), meta["route"], tuple(meta["methods"].split(";")), version,
                      tuple(corrs))
    if st["param_version"] != meta["param_version"]:
        raise ValueError("params_retal/ is not the one the run read (param_version differs)")
    cols = ["method", "case", "line", "year", "basis", "draw", "usd_bn"] + (["correction"] if corrs else [])
    D = pd.read_parquet(res_dir / "dollar_draws.parquet", columns=cols)
    grade = grades(full, version)
    ranged = list(P.names)
    rows = []
    for corr in (corrs or [""]):
        for method in meta["methods"].split(";"):
            label = dollar.METHOD_LABEL[method] if corrs else method
            for case in meta["cases"].split(";"):
                read = case_reads(P, sp, case, method, corr)
                xc = [c for c in ranged if c in read and np.ptp(P[c]) > 0]
                X = pd.DataFrame({c: P[c] for c in xc})
                for oname, (year, basis) in OUTPUTS.items():
                    y = headline(D, label, case, year, basis, n, corr)
                    a = attribute(y, X, grade)
                    rows.append(dict(version=version, correction=corr, method=label, case=case, output=oname, line=LINE, draws=n,
                                     mean_usd_bn=float(np.mean(y)), estimator=ESTIMATOR, label=params.LABEL, note=params.NOTE, **a))
    return pd.DataFrame(rows)[COLS]


def _fmt(df: pd.DataFrame) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(df.columns)
    for r in df.itertuples(index=False):
        w.writerow([f"{x:.6g}" if isinstance(x, float) else x for x in r])
    return buf.getvalue()


def write(df: pd.DataFrame, out: Path, res_dir: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    text = _fmt(df)
    (out / "variance_share.csv").write_text(text)
    meta = manifest(res_dir)
    code = hashlib.sha256((Path(__file__)).read_bytes()).hexdigest()[:12]
    man = ("file,sha256\n" + f"variance_share.csv,{hashlib.sha256(text.encode()).hexdigest()}\n\n"
           + "input_run,input_dollar_draws_sha256,variance_code_hash,draws,seed,version\n"
           + f"{meta['retal_id']},{meta['files'].get('dollar_draws.parquet', '')},{code},{meta['draws']},{meta['seed']},{meta['version']}\n")
    (out / "MANIFEST.csv").write_text(man)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", choices=params.VERSIONS, required=True)
    ap.add_argument("--results", default=None, help="the dollar run's folder (default validation/results/retal/<version>)")
    ap.add_argument("--out", default=None, help="default validation/results/retal/variance/<version>")
    a = ap.parse_args(argv)
    res = Path(a.results) if a.results else RESULTS / a.version
    out = Path(a.out) if a.out else RESULTS / "variance" / a.version
    df = compute(a.version, res)
    write(df, out, res)
    flagged = df[df.headline_flag != ""]
    print(f"variance ({a.version}): {len(df)} rows -> {out}; {len(flagged)} headline(s) where grade-D rows carry over half")
    return 0


if __name__ == "__main__":
    sys.exit(main())
