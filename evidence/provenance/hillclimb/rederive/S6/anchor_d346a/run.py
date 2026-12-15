"""D346a: class multiples per missing dollar (PLAN.md, hashed before this ran). Writes per_input.csv, CLASS_MULTIPLES_D346A.csv,
tai_bulk_cells.csv. Usage: python evidence/provenance/hillclimb/rederive/S6/anchor_d346a/run.py"""
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.retal import decomp, dollar, params
from pipeline.retal.draws import draw

OUT = Path(__file__).resolve().parent
ESSENTIAL = {"chips", "legacy_chips", "memory", "backend", "magnet", "mlcc", "pcb", "power_supply", "optics_module", "optics", "lasers",
             "tool_parts", "vacuum_pumps", "turbine_parts", "compound_wafers", "si_wafer"}
CASES = ("TCB", "C1", "C2", "TAI", "TAI-dc")


def main() -> int:
    sp = params.spec()
    full = params.load(params.PARAMS_DIR)
    rows, cells_out = [], []
    for v in ("v1", "v2"):
        t, _ = params.apply_version(params.headline_table(full), full, v)
        P = draw(t, n=1000, seed=1)
        R = dollar.Rows(P, sp)
        for case in CASES:
            res = dollar.run(case, P, sp, dollar.Opts(method="kint", cells=True, chunk=50, weeks=52, trace=True,
                                                      **dollar.CORRECTIONS["new"]))
            df = decomp.cell_table(case, v, "kint", sp, P, res)
            an = decomp.anchor(df, P)
            for r in an.itertuples():
                key = (r.input, r.country, "not_delivered")
                if not (r.china_imports_bn > 0) or key not in res.trace:
                    continue
                D = np.asarray(res.trace[key], dtype=np.float64)[:, :52].sum(axis=1) / 52.0        # year-1 share of a year's use
                s = np.asarray(R.china_share(r.input, r.country), dtype=np.float64)
                mv = float(np.mean(D * r.china_imports_bn / np.where(s > 0, s, np.nan)))
                rows.append(dict(case=case, version=v, input=r.input, country=r.country,
                                 cls="essential" if r.input in ESSENTIAL else "bulk", loss_bn=r.loss_va_bn_y1,
                                 china_imports_bn=r.china_imports_bn, imports_all_bn=r.imports_all_bn, china_share_use_mean=float(s.mean()),
                                 not_delivered_share_mean=float(D.mean()), missing_value_bn=mv,
                                 missing_value_all_partner_bn=float(D.mean()) * r.imports_all_bn))
            if case == "TAI":
                b = df[~df.input.isin(ESSENTIAL)]
                b = b.merge(an[["input", "country", "china_imports_bn"]], on=["input", "country"])
                b = b[b.china_imports_bn > 0].sort_values("va_bn_mean", ascending=False).head(15)
                cells_out += [dict(version=v, **x) for x in b[["country", "input", "industry", "industry_name", "va_bn_mean", "k",
                                                              "shortfall_share", "use_share", "industry_va_bn"]].to_dict("records")]
            print(case, v, "done", flush=True)
    X = pd.DataFrame(rows)
    X.to_csv(OUT / "per_input.csv", index=False, float_format="%.6g")
    pd.DataFrame(cells_out).to_csv(OUT / "tai_bulk_cells.csv", index=False, float_format="%.6g")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
