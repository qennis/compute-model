"""D331 and D332's new rows, as a harvest for register_new (evidence/provenance/hillclimb/rederive/S6/harvest_c1.csv). As filed
(analysis_plan/deviations.yaml D331, D332; S6_CORRECTIONS_PREREG.md):

- rc.depth.c1.art4: Ann. 61 art. 4's denial or delay on the Ann. 18/57 rare-earth inputs to the art. 4 buyers, grade D 0.2 | 0.5 | 0.9
  (no quantified 2025 record of case-by-case denial; central the 2025 general-licence non-issue rate, P1a-015; low: case by case is
  not presumed denial, P2a-001; high: near presumed denial, arts. 2-3). Mirrored on the months side as retal.C1.depth.art4 (D333).
- rc.art4.share.<input>.<country>: the share of the input's use that the art. 4 buyers hold, = the sum of its S3 end-use shares
  (centrals) in the industries of spec/case_art4_industries.csv, read through dollar.users_of / dollar.magnet_users on the central
  row values. NL, KR, TW (ICIO): C26's share x 334413's share of the US C26 gross output plus C28's x 333242's share of the US C28
  gross output, from the registered rc.go.us rows grouped by RT2b's BEA-to-ICIO prefixes (flagged US_PATTERN). 334413 holds legacy
  fabs too (no split on record): an upper bound, flagged. Grade D.
- rc.dc.share.<input>.<country> for the switch variant's inputs that TAI lacks (cases.yaml switch_extra_inputs): D325's end-use-sum
  rule (build_dc_rows END_USE) over spec/case_dc_industries.csv. Grade D.
Usage: python -m pipeline.retal.build_c1_rows [--check]
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np

from . import build_backtest_spec as B
from . import build_kint, dollar, params
from .draws import central

HARVEST = B.bt.ROOT / "evidence" / "provenance" / "hillclimb" / "rederive" / "S6" / "harvest_c1.csv"
TAG = " [new row, retaliation build S6, D331/D332 (filed at 5f9a7a4), L8]"
DEPTH = ("0.2", "0.5", "0.9")
ICIO_PATTERN = {"C26": "334413", "C28": "333242"}       # the art. 4 buyers inside each ICIO industry, at the US pattern


def _users(R, i: str, c: str) -> dict[str, float]:
    role = R.sp.inputs["magnet_pool_role"].to_dict()
    if role.get(i) == "magnet":
        users, _ = dollar.magnet_users(R, c)
    else:
        users, _ = dollar.users_of(R, i, c, element=role.get(i) == "element", services="record")
    return {j: float(np.mean(u)) for j, u in sorted(users.items()) if j != dollar.POOL}


def us_pattern(full) -> dict[str, tuple[float, float]]:
    """{ICIO industry: (US gross output of its art. 4 detail row, US gross output of the ICIO industry)}, registered rc.go.us rows."""
    to_icio = build_kint.bea_to_icio()
    go = {k.split(".")[3].upper(): float(full.loc[k, "value_central"]) for k in full.index if k.startswith("rc.go.us.")}
    out = {}
    for J, s in ICIO_PATTERN.items():
        out[J] = (go[s], sum(v for k, v in go.items() if to_icio(k) == J))
    return out


def _sum_rule(parts: dict[str, float], pattern: dict[str, tuple[float, float]] | None, why: str) -> tuple[dict, float, str]:
    inputs, terms, text = {}, [], []
    for n, (j, x) in enumerate(parts.items()):
        inputs[f"u{n}"] = round(x, 6)
        if pattern is not None:
            g, t = pattern[j]
            inputs[f"g{n}"], inputs[f"t{n}"] = g, t
            terms.append(f"u{n} * g{n} / t{n}")
            text.append(f"{j} {x:.4g} x {ICIO_PATTERN[j]} {g:g} / {t:g}")
        else:
            terms.append(f"u{n}")
            text.append(f"{j} {x:.4g}")
    if pattern is not None:
        v = round(sum(inputs[f"u{n}"] * inputs[f"g{n}"] / inputs[f"t{n}"] for n in range(len(parts))), 6)
    else:
        v = round(sum(inputs.values()), 6)
    formula = " + ".join(terms)
    d = dict(method="transformation", function="pipeline.derivations.methods:stated_rule", evidence_ids="",
             args=json.dumps(dict(inputs=inputs, formula=dict(low="", central=f"round({formula}, 6)" if inputs else "0", high=""),
                                  grade_cap=dict(grade="D", reason=why))))
    return d, v, ", ".join(text) or "none"


def rows() -> list[dict]:
    sp = params.spec()
    full = params.load(params.PARAMS_DIR)
    P = central(params.headline_table(full))
    R = dollar.Rows(P, sp)
    art4 = dollar.scope_sets("art4")
    dc = dollar.scope_sets("dc")
    pat = us_pattern(full)
    out = []

    def add(pid, unit, d, reason, note):
        out.append(dict(param_id=pid, name="", context="main", file="params_retal/retal_cost.csv", block="retal_cost", unit=unit,
                        placeholder="n", ledger_id="", note=note, source="direct", method=d["method"], function=d["function"],
                        evidence_ids=d["evidence_ids"], args=d["args"], reason=reason + TAG))
    lo, ce, hi = DEPTH
    add("rc.depth.c1.art4", "share",
        dict(method="judgement", function="pipeline.derivations.methods:judgement", evidence_ids="RSC-017; P2a-001; P1a-015",
             args=json.dumps(dict(value_low=lo, value_central=ce, value_high=hi))),
        f"New row; D331 (grade D, stated openly): no quantified 2025 record of case-by-case denial for art. 4 buyers (searched RSC-017, "
        f"P2a-001, RT9, RT1-007, RT1-026, MAG-001/002, P1a-015). Central {ce}: the 2025 non-issue rate of general licensing (P1a-015 (B): "
        f"0.5-0.6 of EU auto suppliers' magnet licences issued by 2 Jul 2025); low {lo}: case by case is not presumed denial "
        f"(P2a-001); high {hi}: near presumed denial (arts. 2-3).",
        "D331 (case 1): Ann. 61 art. 4 (RSC-017 / P2a-001, case-by-case review for <=14 nm logic, >=256-layer memory and their "
        "equipment and materials): share of the art. 4 buyers' normal flow of the Ann. 18/57 rare-earth inputs missing at China's "
        "border. Grade D. Months-side mirror retal.C1.depth.art4 (D333). Own tornado entry.")
    for i in sp.cases["instruments"]["art4"]["inputs"]:
        for c in params.COUNTRIES:
            tbl = params.table_of(c)
            users = _users(R, i, c)
            parts = {j: x for j, x in users.items() if j in art4.get(tbl, set())}
            icio = tbl == "ICIO2023"
            d, v, text = _sum_rule(parts, pat if icio else None,
                                   "an end-use split read as the art. 4 buyers' share (D331); an upper bound (334413 holds legacy fabs)")
            flags = " Flagged US_PATTERN." if icio else ""
            add(f"rc.art4.share.{i}.{c.lower()}", "share", d,
                f"New row; D331 (grade D, stated openly): n = the sum of {i}'s S3 end-use shares (centrals) in the art. 4 buyer "
                f"industries of {tbl} (spec/case_art4_industries.csv)"
                + (", each ICIO industry at the US pattern (the art. 4 detail row's share of the industry's US 2017 gross output, "
                   "registered rc.go.us rows)" if icio else "") + f": {text} = {v:g}.",
                f"D331 (case 1, Ann. 61 art. 4): the share of {i}'s use in {c} held by the advanced-fab and toolmaker buyers, the only "
                f"use art. 4 cuts (scoped rationing over spec/case_art4_industries.csv). An upper bound: 334413 holds legacy fabs as well "
                f"as <=14 nm ones, no split on record.{flags} Grade D.")
    for i in sp.cases["switch_extra_inputs"]:
        for c in params.COUNTRIES:
            tbl = params.table_of(c)
            users = _users(R, i, c)
            parts = {j: x for j, x in users.items() if j in dc.get(tbl, set())}
            d, v, text = _sum_rule(parts, None, "an end-use split read as the AI build-out's share (main's 079, choice 1; D332 switch)")
            add(f"rc.dc.share.{i}.{c.lower()}", "share", d,
                f"New row; D332 switch variant (D325's rule, main's 079 choice 1, grade D, stated openly): no data-centre share row "
                f"exists for {i}; n = the sum of its S3 end-use shares (centrals) in the AI build-out industries of {tbl} ({text}) "
                f"= {v:g}.",
                f"D332 (switch variant): the AI/data-centre share of {i}'s use in {c}, the only use the switch cuts (scoped rationing "
                "over spec/case_dc_industries.csv). Grade D.")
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
        print("harvest_c1.csv: " + ("same" if same else "DIFFERS"))
        return 0 if same else 1
    HARVEST.parent.mkdir(parents=True, exist_ok=True)
    HARVEST.write_text(text)
    print(f"harvest_c1.csv: {len(rs)} rows")
    for k, v in vals.items():
        if v[1] not in (0, 0.0, "0"):
            print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
