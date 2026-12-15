"""D325's AI/DC use shares, rc.dc.share.<input>.<country>, as a harvest for register_new (evidence/provenance/hillclimb/rederive/S6/
harvest_dc.csv). One rule, the source stated per input (S6_CORRECTIONS_PREREG.md; main's 077 and 079 replies):

- an input with a West data-centre share row takes that row's derivation verbatim (west.<j>.dc_share; the US optical modules take the
  end-use judgement split's data-centre row, rc.enduse.optics_module.us.io_518200);
- back-end, chips, legacy chips and memory take the grade-D judgements already registered in their rc.named derivations;
- the eleven inputs with no such row (ceria, fused quartz, lasers, neon, optics, phosphoric acid, Si wafers, tantalum, tool parts,
  vacuum pumps, WF6) take the sum of their S3 end-use shares (centrals) in the AI build-out industries of spec/case_dc_industries.csv,
  read through dollar.users_of on the central row values; grade D (main's 079: choice 1, stated openly).
The non-US multiplier of TAI-n (named US firms) does not apply. Usage: python -m pipeline.retal.build_dc_rows [--check]
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np
import pandas as pd

from . import build_backtest_spec as B
from . import dollar, params
from .draws import central

HARVEST = B.bt.ROOT / "evidence" / "provenance" / "hillclimb" / "rederive" / "S6" / "harvest_dc.csv"
WEST = {"optics_module": "optics_module", "pcb": "ai_board", "ccl": "electronics", "glass_fabric": "electronics", "mlcc": "electronics",
        "power_supply": "electronics", "compound_wafers": "inp", "gallium": "gallium", "germanium": "germanium", "tungsten": "tungsten",
        "yttrium": "yttrium", "magnet": "nd_magnet", "re_dy": "dy_magnet", "re_tb": "dy_magnet", "hf": "hf", "transformer": "transformer",
        "switchgear": "switchgear", "hv_cable": "hvcable", "genset": "genset", "chiller": "chiller", "storage_cell": "battery",
        "turbine_parts": "gtpart"}
JUDGED = {"backend": ("0.2", "0.4", "0.6"), "chips": ("0.2", "0.4", "0.6"), "legacy_chips": ("0.05", "0.15", "0.3"),
          "memory": ("0.3", "0.5", "0.7")}
END_USE = ("ceria", "fused_quartz", "lasers", "neon", "optics", "phosphoric_acid", "si_wafer", "tantalum", "tool_parts", "vacuum_pumps",
           "wf6")
TAG = " [new row, retaliation build S6, D325 (filed at 76d6b3a), L8]"


def rows() -> list[dict]:
    der = B._rd(B.DER).set_index("param_id")
    sp = params.spec()
    full = params.load(params.PARAMS_DIR)
    P = central(params.headline_table(full))
    R = dollar.Rows(P, sp)
    dc = dollar._spec_lists()[0]
    out = []

    def add(pid, d, reason, note):
        out.append(dict(param_id=pid, name="", context="main", file="params_retal/retal_cost.csv", block="retal_cost", unit="share",
                        placeholder="n", ledger_id="", note=note, source="direct", method=d["method"], function=d["function"],
                        evidence_ids=d["evidence_ids"], args=d["args"], reason=reason + TAG))
    for i in sp.cases["tai_inputs"]:
        for c in params.COUNTRIES:
            lc = c.lower()
            pid = f"rc.dc.share.{i}.{lc}"
            note = (f"D325 (TAI-dc): the AI/data-centre share of {i}'s use in {c}, the only use TAI-dc cuts (scoped rationing over "
                    "spec/case_dc_industries.csv).")
            if i == "optics_module" and c == "US":
                src = "rc.enduse.optics_module.us.io_518200"
                add(pid, der.loc[src], f"New row; D325: the US end-use judgement split's data-centre share ({src}), its derivation "
                    "verbatim.", note + " Grade D.")
            elif i in WEST:
                src = f"west.{WEST[i]}.dc_share"
                add(pid, der.loc[src], f"New row; D325: the model's {src}, which measures the data-centre share of the same input's "
                    "use, its derivation verbatim (as the S4 addendum carried the West clocks).", note + f" Copies {src}.")
            elif i in JUDGED:
                lo, ce, hi = JUDGED[i]
                add(pid, dict(method="judgement", function="pipeline.derivations.methods:judgement", evidence_ids="",
                              args=json.dumps(dict(value_low=lo, value_central=ce, value_high=hi))),
                    f"New row; D325: the data-centre share of {i}'s use, the grade-D judgement already registered in the rc.named.n "
                    f"derivations (S4 addendum audit) ({lo} | {ce} | {hi}), without the named firms' fraction.", note + " Grade D.")
            elif i in END_USE:
                tbl = params.table_of(c)
                users, _ = dollar.users_of(R, i, c, element=False)
                parts = {j: float(np.mean(u)) for j, u in sorted(users.items()) if j in dc.get(tbl, set())}
                v = round(sum(parts.values()), 6)
                inputs = {f"u{n}": round(x, 6) for n, x in enumerate(parts.values())}
                formula = " + ".join(inputs) if inputs else "0"
                d = dict(method="transformation", function="pipeline.derivations.methods:stated_rule", evidence_ids="",
                         args=json.dumps(dict(inputs=inputs, formula=dict(low="", central=f"round({formula}, 6)" if inputs else "0",
                                                                         high=""),
                                              grade_cap=dict(grade="D", reason="an end-use split read as the AI build-out's share "
                                                                               "(main's 079, choice 1)"))))
                add(pid, d, f"New row; D325 (main's 079, choice 1, grade D, stated openly): no data-centre share row exists for {i}; "
                    f"n = the sum of its S3 end-use shares (centrals) in the AI build-out industries of {tbl} "
                    f"({', '.join(f'{j} {x:.4g}' for j, x in parts.items()) or 'none'}) = {v:g}. Quinn's definition covers these "
                    "fab and tool inputs ('plus US and allied tools and chips').", note + " Grade D.")
            else:
                raise KeyError(f"no rule for {i}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    rs = rows()
    from pipeline.retal.devparams import context
    vals = dict(B.check_harvest(rs, context()))
    text = B.harvest_text(rs)
    if a.check:
        same = HARVEST.exists() and HARVEST.read_text() == text
        print("harvest_dc.csv: " + ("same" if same else "DIFFERS"))
        return 0 if same else 1
    HARVEST.parent.mkdir(parents=True, exist_ok=True)
    HARVEST.write_text(text)
    print(f"harvest_dc.csv: {len(rs)} rows")
    print(pd.Series({k: v[1] for k, v in vals.items() if k.endswith(".us")}).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
