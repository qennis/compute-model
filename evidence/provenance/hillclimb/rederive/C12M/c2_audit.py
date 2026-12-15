"""Placeholder audit (main's 101, item (iv)): every row that C1 or C2 reads on the months side and that is ungraded, or an S4
placeholder / judgement with no record, with its first-order variance share of C2's West delay at end-2030, own and given the copula
factor sample.west_adjust.factor (as c2_variance_groups.py). Main's bar: flag every row above 0.02.

Rows C1 or C2 read (method stated; the West block has no per-text read list):
- west.<j>.* (and .v4 twins) for every input j that C1 or C2 cuts: the text keys of both, and the inputs attached by case through
  west.v4_retal.tai_chips (C1: legacy_chips, fabtool; C2: backend, legacy_chips, memory, neon, wf6, fabtool);
- the West's generic rows, west.<x>.* whose second token is no input name (perf_growth_q, chip_margin, hw_life_q, the gate, ...);
- node.*.<j>.* for those inputs (the allied nodes' Chinese upstream);
- retal.TCB.*, retal.C1.*, retal.TAI.* (the cases' depths and cascade), and sample.west_adjust.* (the copula group);
- less the rows core.unread_rows lists for the article basis with west_case_texts on.
"Ungraded or placeholder": parameter_grades.csv grade none or missing; or a judgement whose derivation cites no evidence id; or a row
of block west_retal / retal_s4 whose params note says placeholder or S4 copy. Shares: the 10,000-draw y of c2_decomp.py
(c2_decomp_west.npz, C2 at end-2030) against the run's own draws (core.sample with its seed and sampling args); each row by the
repo's spline estimator, own and on the residual of the factor fit; a noise floor from 20 permutations.
usage (cwd = a clean worktree at 42b6ee8): python -I <this file> NPZ OUTDIR"""
import os, re, sys
from pathlib import Path
import numpy as np, pandas as pd, yaml

sys.path.insert(0, ".")
sys.path.insert(0, os.environ.get("MAIN_TOOLS", str(Path.home() / "match_data/main_tools/runs_framing/tools")))
from model.core import apply_overrides, load_params, sample, sampling_args, ranged, tied_rows, unread_rows   # noqa: E402
from model.scenarios import variant_cfg                                                 # noqa: E402
from pipeline.validation.evppi import _cv_predict, spline_model                        # noqa: E402
from gaprun_t import item_cfg                                                           # noqa: E402


def main():
    npz, out = sys.argv[1], Path(sys.argv[2])
    cfg0 = variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "default")
    N = 10000
    cfg0["stochastic"]["draws"] = N
    table = apply_overrides(apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides")), {"scenario.cut_start_q": 2})
    cfg = item_cfg(cfg0, dict(name="a", pairs=[["M-mix", "R0"]], variant="ndaa_text_measures",
                              variants_also=[{"measures": []}, {"west_case_texts": "on"}], retaliation_extra=cfg0["phase6"]["retaliation_c"]))
    _, rets, _ = __import__("model.phase2", fromlist=["specs"]).specs(cfg)
    meta = {"label", "case", "target", "cascade", "sunset", "end_q", "relief", "relief_u", "relief_prob"}
    tai = cfg0["west"]["v4_retal"]["tai_chips"]["cases"]
    inputs = sorted({k for c in ("C1", "C2") for k in rets[c] if k not in meta} | set(tai["C1"]) | set(tai["C2"]))
    all_inputs = {r.split(".")[1] for r in table.index if r.startswith("west.") and r.count(".") >= 2}
    def reads(r):
        parts = r.split(".")
        if r.startswith("sample.west_adjust."):
            return True
        if re.match(r"^retal\.(TCB|C1|TAI)\.", r):
            return True
        if r.startswith("west.") and len(parts) >= 3:
            return parts[1] in inputs or parts[1] not in all_inputs or parts[1] in ("v2",)
        if r.startswith("west.") and len(parts) == 2:
            return True
        if r.startswith("node.") and len(parts) >= 4:
            return parts[2] in inputs
        return False
    unread = unread_rows(cfg, table.index)
    cand = [r for r in table.index if reads(r) and r not in unread]
    grades = pd.read_csv("evidence/tables/parameter_grades.csv").drop_duplicates("name").set_index("name")
    der = pd.read_csv("evidence/tables/derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
    def status(r):
        g = grades["grade"].get(r, "missing") if r in grades.index else "missing"
        why = []
        if str(g) in ("none", "missing", "nan"):
            why.append(f"grade {g}")
        if r in der.index:
            d = der.loc[r]
            if "judgement" in d["function"] and not d["evidence_ids"].strip():
                why.append("judgement with no evidence id")
        b, note = table.at[r, "block"], str(table.at[r, "note"])
        if b in ("west_retal", "retal_s4") and re.search(r"placeholder|S4 change|copies|mirror", note, re.I):
            why.append(f"S4 block {b}")
        if re.search(r"placeholder", note, re.I):
            why.append("note says placeholder")
        return str(g), "; ".join(why)
    rg = ranged(table)
    params, X = sample(table, N, cfg["stochastic"]["seed"], *sampling_args(cfg))
    Xd = pd.DataFrame(X, columns=params)
    y = np.load(npz)["C2"][:, 13]
    vy = float(np.var(y))
    F = Xd[["sample.west_adjust.factor", "sample.west_adjust.corr"]].to_numpy()
    r_ = y - _cv_predict(F, y, lambda: spline_model(2))
    tied = tied_rows(cfg)
    rows = []
    for r in cand:
        g, why = status(r)
        if not why:
            continue
        drawn = r in rg and r in Xd.columns and Xd[r].std() > 0
        row = dict(row=r, block=table.at[r, "block"], value=f"{table.at[r, 'value_low']}|{table.at[r, 'value_central']}|{table.at[r, 'value_high']}",
                   grade=g, why=why, drawn=drawn, tied_to=tied.get(r, ""))
        if drawn and r not in tied:
            x = Xd[r].to_numpy().reshape(-1, 1)
            row["share_own"] = float(np.var(_cv_predict(x, y, lambda: spline_model(1)))) / vy
            row["share_given_factor"] = float(np.var(_cv_predict(x, r_, lambda: spline_model(1)))) / vy
        rows.append(row)
    A = pd.DataFrame(rows)
    rng = np.random.default_rng(1)
    top = max((r for r in rows if "share_given_factor" in r), key=lambda r: r["share_given_factor"])["row"]
    floor = max(float(np.var(_cv_predict(rng.permutation(Xd[top].to_numpy()).reshape(-1, 1), r_, lambda: spline_model(1)))) / vy
                for _ in range(20))
    # main's bar on the row's own uncertainty: the share given the factor (a west_adjust member's own share carries the factor's
    # signal, about 0.17 for every member, so the own share cannot single a row out); the copula factor flagged on its own share
    A["flag_over_0.02"] = (A["share_given_factor"] > 0.02) | ((A["row"] == "sample.west_adjust.factor") & (A["share_own"] > 0.02))
    A = A.sort_values("share_given_factor", ascending=False, na_position="last")
    A["noise_floor"] = floor
    A.to_csv(out / "c2_placeholder_audit_2030.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400); pd.set_option("display.max_colwidth", 60)
    print(f"inputs C1/C2: {inputs}\ncandidates read {len(cand)}; ungraded/placeholder {len(A)}; drawn {int(A.drawn.sum())}; "
          f"flagged {int(A['flag_over_0.02'].sum())}; floor {floor:.4f}")
    print(A[A["flag_over_0.02"]][["row", "value", "grade", "why", "share_own", "share_given_factor"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
