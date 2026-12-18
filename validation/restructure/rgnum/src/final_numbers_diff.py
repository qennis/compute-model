"""FINAL_NUMBERS_DIFF.csv: every key the article uses, old (_pre_a5) -> new (final grid grid-20261209-bb59b233),
with the main driver attributed by evidence:
  cov239: realloc_floor / realloc_full cells only. Every other combo is bit-identical between the pre-cov239 grid 50709811 and the
          cov239-only grid 7cb3c624 (delay_china_installed max |diff| 0.0); floor/full move. Grid-read keys are recomputed on the
          cov239-only run (7cb3c624 exports / grid_outputs/GRID.csv) and split: cov share = |cov-old| / (|cov-old| + |new-cov|).
  lagfix06: the delay lookup. lagfix_attr.csv (same runs at the final code, lag_rule lagfix06 vs lagfix02) moves China delay
          quantiles by <= 0.06 months at any step and 0 at end-2029/2030; so China delay keys are not lagfix06's. Years-behind
          (China vs US lookup) keys are lagfix06 (the old lookup on the same export gives 4.94 vs 3.6).
  cutstart: everything else that moved (levers start 2027Q3-2028Q2 instead of 2027Q1-2028Q2).
Usage: python final_numbers_diff.py PACK_DIR RG_DIR OUT_CSV [--old-pack DIR] [--old-qexport DIR]
  --old-pack    (env MATCH_OLD_PACK)     the OLD side's pack files; default PACK_DIR/_pre_a5 (the 9 Dec run). For the new
                NUMBERS_DIFF.csv: the Dec 9 pack ($MATCH_COMMS_DIR/outbox/article_pack_2026-12-09), PACK_DIR = the new pack.
  --old-qexport (env MATCH_OLD_QEXPORT)  the intermediate per-run export the grid-read keys are recomputed on for the driver split;
                default <data_dir>/qexport/grid-20261209-7cb3c624 (the cov239-only run). The driver labels (cov239 / cutstart /
                lagfix06) and their '7cb3c624' context tests below are the 9 Dec attribution and stay as written."""

import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from pipeline.paths import data_dir

import os  # noqa: E402

_argv = sys.argv[1:]
_opt = {}
for _flag in ("--old-pack", "--old-qexport"):
    if _flag in _argv:
        _i = _argv.index(_flag)
        _opt[_flag] = _argv[_i + 1]
        del _argv[_i : _i + 2]
P, RG, OUT = Path(_argv[0]), Path(_argv[1]), _argv[2]
PRE = Path(_opt.get("--old-pack") or os.environ.get("MATCH_OLD_PACK") or P / "_pre_a5")
COV = Path(_opt.get("--old-qexport") or os.environ.get("MATCH_OLD_QEXPORT") or data_dir() / "qexport/grid-20261209-7cb3c624")
COVID = COV.name.rsplit("-", 1)[-1]  # '7cb3c624' by default: the recomputation run named in the notes
NUMRE = re.compile(r"(?<![\w.])[-−]?\d[\d,]*\.?\d*(?:e[-+]?\d+)?")
QRE = re.compile(r"\b(20\d\d)Q([1-4])\b")
QC = ["p05", "p25", "p50", "p75", "p95"]


def nums(t):
    """The numbers in a text value: quarter labels as quarter indices, then every other number."""
    t = str(t)
    out = [int(y) * 4 + int(q) - 1 for y, q in QRE.findall(t)]
    t2 = QRE.sub(" ", t)
    for m in NUMRE.findall(t2):
        try:
            out.append(float(m.replace(",", "").replace("−", "-")))
        except ValueError:
            pass
    return out


def fmt_row(r):
    """The row's non-empty quantile columns as 'col=value; ...'."""
    v = []
    for c in QC:
        x = r.get(c)
        if pd.notna(x) and str(x) != "":
            try:
                v.append(f"{c}={float(x):.4g}")
            except ValueError:
                v.append(f"{c}={x}")
    return "; ".join(v)


def vec(r):
    """The row's quantile columns as floats: quarter labels as indices, 'not by' as 1e4, NaN where empty."""
    out = []
    for c in QC:
        x = r.get(c)
        if pd.isna(x) or str(x) == "":
            out.append(np.nan)
            continue
        try:
            out.append(float(x))
        except ValueError:
            m = QRE.search(str(x))
            out.append(int(m.group(1)) * 4 + int(m.group(2)) - 1 if m else (1e4 if "not by" in str(x) else np.nan))
    return np.array(out, float)


rows = []


def add(key, file, qty, old, new, ov, nv, ctx="", status="final", numeric=False):
    """One diff row: changed y/n, and on numeric rows the largest absolute and relative change across the quantiles."""
    ov, nv = np.asarray(ov, float), np.asarray(nv, float)
    n = min(len(ov), len(nv))
    if n == 0:
        d, rel = (0.0, 0.0) if str(old) == str(new) else (np.nan, np.nan)
    else:
        a, b = ov[:n], nv[:n]
        ok = ~(np.isnan(a) | np.isnan(b))
        d = float(np.max(np.abs(a[ok] - b[ok]))) if ok.any() else 0.0
        den = float(np.max(np.abs(a[ok]))) if ok.any() else 0.0
        rel = d / den if den > 0 else (0.0 if d == 0 else np.inf)
    changed = "n" if (str(old) == str(new) or (n and d < 1e-9 and len(ov) == len(nv))) else "y"
    # change columns only on numeric (quantile) rows; text rows keep changed y/n only
    rows.append(
        dict(
            key=key,
            file=file,
            quantity=str(qty)[:200],
            old_value=old,
            new_value=new,
            changed=changed,
            abs_change=d if numeric else np.nan,
            rel_change=rel if numeric else np.nan,
            change_basis="largest change across p05-p95" if numeric else "text row: not computed",
            ctx=ctx,
            status=status,
        )
    )


# ---------- ARTICLE_NUMBERS (main + side files)
def an(path):
    """An ARTICLE_NUMBERS file with normalised column names, one row per key."""
    d = pd.read_csv(path).rename(columns={"scenario/state": "scenario_state", "run id": "run_id", "source column": "source_column"})
    return d.loc[:, ~d.columns.duplicated()].drop_duplicates("key")


oldA = {f: an(PRE / f) for f in ("ARTICLE_NUMBERS.csv", "ARTICLE_NUMBERS_A2_A4_A7_A23_A27.csv", "ARTICLE_NUMBERS_A5_A6_A16.csv")}
newA = {f: an(P / f) for f in oldA}
side = {k: f for f in ("ARTICLE_NUMBERS_A2_A4_A7_A23_A27.csv", "ARTICLE_NUMBERS_A5_A6_A16.csv") for k in newA[f].key}
side.update({k: f for f in ("ARTICLE_NUMBERS_A2_A4_A7_A23_A27.csv", "ARTICLE_NUMBERS_A5_A6_A16.csv") for k in oldA[f].key})
O = pd.concat(list(oldA.values())).drop_duplicates("key").set_index("key")
N = pd.concat(list(newA.values())).drop_duplicates("key").set_index("key")
for k in sorted(set(O.index) | set(N.index)):
    o = O.loc[k] if k in O.index else None
    n = N.loc[k] if k in N.index else None
    r = n if n is not None else o
    st = (
        str(n.get("status", "final"))
        if n is not None and "status" in N.columns and pd.notna(n.get("status"))
        else ("final" if n is not None else "dropped in the final pack")
    )
    add(
        k,
        side.get(k, "ARTICLE_NUMBERS.csv"),
        r.get("quantity"),
        fmt_row(o) if o is not None else "(new key)",
        fmt_row(n) if n is not None else "(dropped)",
        vec(o) if o is not None else [],
        vec(n) if n is not None else [],
        ctx=f"{r.get('scenario_state')}|{r.get('source_column')}|{o.get('run_id') if o is not None else ''}",
        status=st,
        numeric=True,
    )
# ---------- FILL_A2 / FILL_A3 / NUMBERS_ADD6 / MODEL_QA_A3
for f in ("FILL_A2.csv", "FILL_A3.csv"):
    o, n = pd.read_csv(PRE / f).set_index("key"), pd.read_csv(P / f).set_index("key")
    for k in n.index:
        ot = o.loc[k, "value_text"] if k in o.index else "(new key)"
        add(
            k,
            f,
            n.loc[k, "unit"],
            ot,
            n.loc[k, "value_text"],
            nums(ot),
            nums(n.loc[k, "value_text"]),
            ctx=f"{n.loc[k, 'unit']}|{o.loc[k, 'source'] if k in o.index else ''}",
            status=str(n.loc[k, "status"]),
        )


def body(t):
    """The lines of a numbers text that carry values: (a) / (b) / (c) items and indented lines."""
    return [ln for ln in t.splitlines() if ln.strip() and (ln.strip()[:3] in ("(a)", "(b)", "(c)") or ln.startswith("    "))]


ob, nb = body((PRE / "NUMBERS_ADD6.txt").read_text()), body((P / "NUMBERS_ADD6.txt").read_text())
for i, (a, b) in enumerate(zip(ob, nb)):
    if a == b and not nums(a):
        continue
    add(f"NUMBERS_ADD6_line{i + 1}", "NUMBERS_ADD6.txt", b.strip()[:120], a.strip(), b.strip(), nums(a), nums(b), ctx=b)
oq, nq = pd.read_csv(PRE / "MODEL_QA_A3.csv", dtype=str).set_index("q"), pd.read_csv(P / "MODEL_QA_A3.csv", dtype=str).set_index("q")
for q in nq.index:
    for col in ("answer", "numbers"):
        if oq.loc[q, col] != nq.loc[q, col]:
            add(
                f"MODEL_QA_A3_q{q}_{col}",
                "MODEL_QA_A3.csv",
                (oq.loc[q, "question_short"] if "question_short" in oq.columns else nq.loc[q, "question_as_asked"]),
                oq.loc[q, col],
                nq.loc[q, col],
                nums(oq.loc[q, col]),
                nums(nq.loc[q, col]),
                ctx="q3" if q == "3" else "q4",
            )
od, nd = pd.read_csv(PRE / "MODEL_QA_A3_Q4_decomp.csv"), pd.read_csv(P / "MODEL_QA_A3_Q4_decomp.csv")
for (i, a), (_, b) in zip(od.iterrows(), nd.iterrows()):
    ov = f"median {a.end2030_median_contribution_months}; 5-95 {a.p05_p95}; mean {a.end2030_mean_contribution_months}"
    nv = f"median {b.end2030_median_contribution_months}; 5-95 {b.p05_p95}; mean {b.end2030_mean_contribution_months}"
    add(f"MODEL_QA_A3_Q4_{b.section}_{i:02d}", "MODEL_QA_A3_Q4_decomp.csv", b.lever, ov, nv, nums(ov.replace("-", " ")), nums(nv.replace("-", " ")), ctx="q4")
# ---------- REALLOC_COVERAGE_A4 (old / cov239-only / final)
rc = pd.read_csv(P / "REALLOC_COVERAGE_A4.csv")
cols = list(rc.columns)
fin = pd.concat([pd.read_csv(P / "FILL_A2.csv"), pd.read_csv(P / "FILL_A3.csv")]).drop_duplicates("key").set_index("key")
FG = pd.read_csv(
    Path(__file__).resolve().parents[4] / "grid" / "GRID.csv", low_memory=False
)  # this checkout's (sha256 f371af13..., the cutstart worktree's bytes; D-RS-RELCLEAN-02)
fcol = next((c for c in cols if "final" in c and "run" not in c), None)
ccol = next((c for c in cols if "cov" in c and "run" not in c), None)


def a10(key):
    """The final GRID.csv 5-95 range of an A10 realloc_cost / fade_loss_rest_fleet usd key; None for any other key."""
    m = re.match(r"A10 (realloc_cost|fade_loss_rest_fleet)_usd_(\d{4})(?:_(\w+))? ", key)
    if not m:
        return None
    line, hz, st = m.groups()
    combo = f"ndaa_fy27_final+retal_tc+realloc_{st}" if line == "realloc_cost" else "ndaa_fy27_final+retal_tc"
    g = FG[
        (FG.combo == combo)
        & (FG.side == "china")
        & (FG.axis == "usd")
        & (FG.horizon.astype(str) == hz)
        & ((FG.line == "realloc_cost") if line == "realloc_cost" else ((FG.line == "fade_loss") & (FG.sector == "rest_fleet")))
    ]
    return f"${g.p05.iloc[0] / 1000:.1f}-{g.p95.iloc[0] / 1000:.1f}bn"


for _, r in rc.iterrows():
    if fcol:
        ov, cv, nv = r.old_value, r[ccol], r[fcol]
    else:  # file not yet rewritten by the figure scripts: old = its old_value, cov239-only = its new_value (7cb3c624), final = the final FILL file
        ov, cv = r.old_value, r.new_value
        nv = fin.loc[r.key, "value_text"] if r.key in fin.index else a10(r.key)
        assert nv is not None, r.key
    add(r.key, "REALLOC_COVERAGE_A4.csv", r.key, ov, nv, nums(ov), nums(nv), ctx=f"COV={cv}")
D = pd.DataFrame(rows)


# ---------- drivers
def cov_val(k, ctx):
    """Value of a grid/export key on the cov239-only run, as the same vector the diff uses; None if not grid-read."""
    sc, src = ctx.split("|")[0], ctx.split("|")[1] if "|" in ctx else ""
    m = re.search(r"delay_china_installed step (\d+)", src)
    if m and (COV / sc).is_dir():
        x = np.concatenate([np.load(COV / sc / f"s{s}.npz")["delay_china_installed"][:, int(m.group(1))] for s in range(1, 6)])
        return np.quantile(np.nan_to_num(x), [0.05, 0.25, 0.5, 0.75, 0.95])
    return None


GC = None
for i, r in D.iterrows():
    k, ctx = r.key, str(r.ctx)
    low = (k + " " + ctx).lower()
    note = ""
    if r.changed == "n":
        drv = "none"
    elif "lead_years" in k or "years behind" in low or "lag(china, us)" in low:
        drv, note = (
            "cutstart",
            (
                "years behind = the lagfix02 lookup (D-ART-A15-YB-01), so LAGFIX-06 does not enter; nnc rows unchanged, the package's "
                "delay is smaller under the later starts (A5-ATK-06). LAGFIX-06's rule would have given 3.6 / 3.8 at end-2030; rejected on review"
            ),
        )
        D.at[i, "status"] = "final"
    elif k.startswith("cut_start"):
        drv, note = "cutstart", "the start-quarter draw itself (statutory floor)"
    elif k == "h200_uplift_2027":
        drv, note = (
            "none",
            "redefined (A5-ATK-07): now the modelled net add by end-2027 (export difference), was the static gross ratio 600,000 / end-2026 stock",
        )
    elif k in ("n_test_functions",) or re.match(r"(param_rows|tests_total|decisions_total|deviations_total|evidence_claims|sources_total|draws_canonical)", k):
        drv, note = "mixed", "rows / tests / decisions added by the cov239, CUTSTART, LAGFIX-06 lanes (and others); not a model output (A5-ATK-06)"
    elif re.match(r"(us_installed|china_installed)", k) and not re.search(r"floor|full", k):
        drv, note = "cutstart", "installed levels (no lag lookup, so LAGFIX-06 cannot enter); state not touched by cov239"
    elif re.match(r"(west_delay|net_gap)", k):
        drv, note = "mixed", "cutstart or LAGFIX-06, not separated: lagfix_attr.csv tabulates China delays only; West delays use the same lag (A5-ATK-06)"
    elif k == "suite_result":
        drv, note = "mixed", "full suite re-run on the final code (tests added by the three lanes)"
    elif k in ("n_judgement_rows",):
        drv, note = "none", "not a model driver: +1 judgement row h200.hk_stock_m (FILL237)"
    elif r.file == "REALLOC_COVERAGE_A4.csv":
        cv = nums(ctx[4:])
        o, n = nums(r.old_value), nums(r.new_value)
        a = np.max(np.abs(np.subtract(cv[: len(o)], o[: len(cv)]))) if cv and o else 0
        b = np.max(np.abs(np.subtract(n[: len(cv)], cv[: len(n)]))) if cv and n else 0
        drv = "cov239" if a > 3 * b else "cutstart" if b > 3 * a else "mixed"
        note = f"old->cov239-only {a:.3g}, cov239-only->final {b:.3g}"
    else:
        head = (k + " " + ctx.split("|")[0]).lower()
        floorfull = bool(re.search(r"floor|full|realloc_cost|nonai|y2_", head))
        old_has_cov = "7cb3c624" in ctx or "coverage ruling" in str(r.status).lower()
        cvv = cov_val(k, ctx) if floorfull else None
        if floorfull and old_has_cov:
            drv, note = "cutstart", "old value already on the cov239-only run 7cb3c624"
        elif cvv is not None:
            o, n = vec(O.loc[k]) if k in O.index else None, vec(N.loc[k]) if k in N.index else None
            ok = ~(np.isnan(o) | np.isnan(n))
            a, b = np.max(np.abs(cvv[ok] - o[ok])), np.max(np.abs(n[ok] - cvv[ok]))
            drv = "cov239" if a > 3 * b else "cutstart" if b > 3 * a else "mixed"
            note = f"recomputed on {COVID}: old->cov239-only {a:.3g}, cov239-only->final {b:.3g}"
        elif floorfull and "realloc_cost_usd" in k and ("_floor" in k or "_full" in k) and k in O.index and k in N.index:
            global_ = None
            if GC is None:
                GC = pd.read_csv(COV / "grid_outputs/GRID.csv", low_memory=False)
            st = "floor" if "floor" in k else "full"
            hz = re.search(r"20(28|30)", k).group(0)
            g = GC[
                (GC.combo == f"ndaa_fy27_final+retal_tc+realloc_{st}")
                & (GC.side == "china")
                & (GC.axis == "usd")
                & (GC.line == "realloc_cost")
                & (GC.horizon.astype(str) == hz)
            ]
            o, n = vec(O.loc[k]), vec(N.loc[k])
            c = np.array([g.p05.iloc[0], np.nan, np.nan, np.nan, g.p95.iloc[0]])
            ok = ~(np.isnan(o) | np.isnan(n) | np.isnan(c))
            a, b = np.max(np.abs(c[ok] - o[ok])), np.max(np.abs(n[ok] - c[ok]))
            drv = "cov239" if a > 3 * b else "cutstart" if b > 3 * a else "mixed"
            note = f"{COVID} GRID.csv cell: old->cov239-only {a:.3g}, cov239-only->final {b:.3g}"
        elif floorfull and re.search(r"floor|full", head):
            drv, note = "mixed", "realloc floor/full state from a pre-cov239 run: cov239 and the cut start both move it (no cov239-only rerun of this key)"
        else:
            drv, note = (
                "cutstart",
                "state not touched by cov239 (bit-identical 50709811 vs 7cb3c624); LAGFIX-06 moves China delay quantiles <= 0.06 months (lagfix_attr.csv)",
            )
    D.at[i, "main_driver"] = drv
    D.at[i, "driver_evidence"] = note


def basis(r):
    """Which earlier run a row's old value comes from."""
    c = str(r.ctx) + " " + str(r.status) + " " + str(r.driver_evidence)
    if r.old_value == "(new key)":
        return "new key"
    if "7cb3c624" in c or "coverage ruling" in c:
        return "cov239-only 7cb3c624"
    if r.file.startswith("ARTICLE_NUMBERS") and r.key in O.index and r.key not in set(oldA[r.file].key):
        return "moved from another ARTICLE_NUMBERS file (_pre_a5)"
    m = re.search(r"(cc616859|1857fdc1|fabf1bc8|50709811|d9c68a4a|2e160aaf|a2-rv2[\w-]*|8722ff98|65052c38|2249cd91)", c)
    return f"pre-cov239 ({m.group(1)})" if m else "pre-A5 pack (_pre_a5)"


D["old_basis"] = D.apply(basis, axis=1)
QK = (
    "a6_litho_spares_bind_quarter_parts_dry",
    "a6_litho_spares_bind_quarter_headline",
    "a6_etch_spares_bind_quarter_headline",
    "a6_etch_spares_bind_quarter_parts_dry",
    "litho_bind_q_ndaa",
    "litho_bind_q_nnc",
)  # quarter-valued: a relative change means nothing
D.loc[D.key.isin(QK), "rel_change"] = np.nan
D.loc[D.key.isin(QK), "change_basis"] = "quarters: largest shift across p05-p95 (abs only)"
D["abs_rel_change"] = D.rel_change.abs()
D["_text"] = D.change_basis.str.startswith("text")
D = D.sort_values(["_text", "abs_rel_change", "abs_change", "changed", "key"], ascending=[True, False, False, False, True], na_position="last")
D[
    [
        "key",
        "file",
        "quantity",
        "old_value",
        "old_basis",
        "new_value",
        "changed",
        "abs_change",
        "rel_change",
        "change_basis",
        "main_driver",
        "driver_evidence",
        "status",
    ]
].to_csv(OUT, index=False)
print(D.groupby(["file", "changed"]).size().to_string())
print(D.main_driver.value_counts().to_string())
print(D[D.changed == "y"].head(25)[["key", "old_value", "new_value", "rel_change", "main_driver"]].to_string(max_colwidth=50))
