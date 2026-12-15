"""S3 price rows (to_main 019 item 7; D295, plan retaliation_cost.method.prices): rc.price.* rows that restate table-year values at 2025
prices, from RT12 (without its held-out Taiwan rows RT12-071..078) and RT12b (Taiwan's GDP deflator, IMF WEO).

Route A (headline): a table-year value in national currency x the country's own deflator ratio 2025 / table year, then / the 2025
average exchange rate (Federal Reserve H.10). Value added: the manufacturing value-added deflator where it is published for both years
(US BEA; KR and NL OECD), else the GDP deflator, flagged (JP: OECD's manufacturing deflator stops before 2025; TW: IMF WEO GDP
deflator). Gross output: the US manufacturing gross-output price index for the US; elsewhere the value-added deflator stands in,
flagged. Route B (sensitivity): / the table year's exchange rate, then x the US GDP deflator ratio 2025 / table year.

Table years (the I-O tables the harvest reads): US BEA 2017 detail; JP MIC 2020; NL, KR, TW ICIO 2019.
Writes docs/hillclimb/rederive/S3/harvest_prices.csv only (register_new's columns; file params_retal/retal_cost.csv). No lead claims
are needed: every input is an ingested RT12 / RT12b claim. Usage (repo root):
PYTHONPATH=. .venv-uv/bin/python docs/hillclimb/rederive/S3/build_prices.py [--check]
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "docs" / "hillclimb" / "rederive" / "S3"
M = "pipeline.derivations.methods:"
HCOLS = ["param_id", "name", "context", "file", "block", "unit", "placeholder", "ledger_id", "note", "source", "method", "function",
         "evidence_ids", "args", "reason"]
YEAR = {"US": "2017", "JP": "2020", "NL": "2019", "KR": "2019", "TW": "2019"}
TABLE = {"US": "BEA 2017 detail", "JP": "MIC 2020", "NL": "ICIO 2019", "KR": "ICIO 2019", "TW": "ICIO 2019"}
CUR = {"US": "USD", "JP": "JPY", "NL": "EUR", "KR": "KRW", "TW": "TWD"}

# claim ids by series and year (RT12 / RT12b, verified and ingested; RT12-071..078 held out)
GDP = {"US": {"2017": "RT12-001", "2019": "RT12-002", "2020": "RT12-003", "2025": "RT12-004"},          # BEA, 2017=100
       "JP": {"2017": "RT12-033", "2019": "RT12-034", "2020": "RT12-035", "2025": "RT12-036"},          # OECD, 2020=100
       "KR": {"2017": "RT12-037", "2019": "RT12-038", "2020": "RT12-039", "2025": "RT12-040"},
       "NL": {"2017": "RT12-041", "2019": "RT12-042", "2020": "RT12-043", "2025": "RT12-044"},
       "TW": {"2017": "RT12b-001", "2019": "RT12b-002", "2020": "RT12b-003", "2025": "RT12b-004"}}   # IMF WEO, 2021=100
MFG_VA = {"US": {"2017": "RT12-021", "2019": "RT12-022", "2020": "RT12-023", "2025": "RT12-024"},       # BEA GDP by industry
          "KR": {"2017": "RT12-051", "2019": "RT12-052", "2020": "RT12-053", "2025": "RT12-054"},       # OECD, ISIC C
          "NL": {"2017": "RT12-055", "2019": "RT12-056", "2020": "RT12-057", "2025": "RT12-058"}}
US_GO = {"2017": "RT12-025", "2019": "RT12-026", "2020": "RT12-027", "2025": "RT12-028"}               # BEA manufacturing gross output
FX = {"JP": {"2017": "RT12-005", "2019": "RT12-006", "2020": "RT12-007", "2025": "RT12-008"},          # H.10, NC per USD
      "KR": {"2017": "RT12-009", "2019": "RT12-010", "2020": "RT12-011", "2025": "RT12-012"},
      "NL": {"2017": "RT12-013", "2019": "RT12-014", "2020": "RT12-015", "2025": "RT12-016"},          # H.10 quotes USD per EUR
      "TW": {"2017": "RT12-017", "2019": "RT12-018", "2020": "RT12-019", "2025": "RT12-020"}}


def ctx_values() -> dict[str, str]:
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False, usecols=["evidence_id", "value"])
    v = dict(zip(E.evidence_id, E.value))
    for t in ("RT12", "RT12b"):              # not yet ingested ids fall back to the verified claim file (for --check before ingest)
        C = pd.read_csv(ROOT / "docs" / "hillclimb" / "rederive" / t / "claims_verified.csv", dtype=str, keep_default_na=False)
        for r in C.itertuples():
            v.setdefault(r.claim_id, r.value)
    return v


def g(x: float) -> str:
    return f"{x:g}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    from pipeline.derivations.methods import formula_value
    V = ctx_values()
    rows = []

    def computed(pid, unit, note, inputs: dict, central: str, reason: str, cap: str | None = None):
        names = {k: float(V[e]) for k, e in inputs.items()}
        val = formula_value(central, names)
        args = {"inputs": {k: [e, V[e]] for k, e in inputs.items()}, "formula": {"low": "", "central": central, "high": ""},
                "value_low": "", "value_central": f"{val:.12g}", "value_high": "", "display": ["", f"{val:.12g}", ""]}
        if cap:
            args["grade_cap"] = {"grade": "B", "reason": cap}
        rows.append(dict(param_id=pid, unit=unit, note=note, source="direct", method="transformation", function=M + "computed",
                         evidence_ids=";".join(dict.fromkeys(inputs.values())), args=json.dumps(args), reason=reason
                         + f" Formula: {central} = {val:.12g} (inputs as the cited claims write them)."))

    for c in ("US", "JP", "NL", "KR", "TW"):
        y, cl = YEAR[c], c.lower()
        # value added deflator ratio
        if c in MFG_VA:
            ser, lab, flag, cap = MFG_VA[c], "manufacturing value-added deflator", "", None
        else:
            ser = GDP[c]
            lab = "GDP deflator (stands in for the manufacturing value-added deflator: " + (
                "OECD's Japanese ISIC C deflator has no 2025 value in the record, RT12-048..050" if c == "JP" else
                "Taiwan's manufacturing deflator (DGBAS, RT12-075..078) is held out of the evidence; the IMF WEO gives the GDP "
                "deflator only, RT12b") + ")"
            flag, cap = " FLAG: GDP_DEFLATOR_FOR_MFG.", "the GDP deflator stands in for the manufacturing value-added deflator"
        computed(f"rc.price.va_defl.{cl}", f"ratio ({CUR[c]}, 2025 / {y})",
                 f"route A: value-added deflator ratio 2025 / {y} ({TABLE[c]}), {lab}.{flag}",
                 {"d25": ser["2025"], "dty": ser[y]}, "round(d25 / dty, 6)",
                 f"New row; D295 (plan method.prices, route A): a value added of the {TABLE[c]} table in {CUR[c]} at {y} prices is "
                 f"restated at 2025 prices by the country's own deflator ratio, here the {lab}: 2025 {V[ser['2025']]} ({ser['2025']}) "
                 f"over {y} {V[ser[y]]} ({ser[y]}).", cap)
        # gross output deflator ratio
        if c == "US":
            computed("rc.price.go_defl.us", "ratio (USD, 2025 / 2017)", "route A: gross-output price ratio 2025 / 2017, BEA "
                     "manufacturing gross-output chain-type price index.", {"p25": US_GO["2025"], "pty": US_GO[y]},
                     "round(p25 / pty, 6)",
                     "New row; D295 (route A): US gross output at 2017 prices is restated at 2025 prices by the US output price "
                     f"index for manufacturing (BEA GDP by industry): 2025 {V[US_GO['2025']]} (RT12-028) over 2017 {V[US_GO[y]]} "
                     "(RT12-025).")
        else:
            computed(f"rc.price.go_defl.{cl}", f"ratio ({CUR[c]}, 2025 / {y})",
                     f"route A: gross-output price ratio 2025 / {y}; the value-added deflator stands in for an output price index "
                     f"({lab}). FLAG: VA_DEFLATOR_FOR_OUTPUT.{flag}", {"d25": ser["2025"], "dty": ser[y]}, "round(d25 / dty, 6)",
                     f"New row; D295 (route A): no output price index is in the record for {c}, so gross output takes the "
                     f"value-added deflator ratio ({lab}), flagged: 2025 {V[ser['2025']]} ({ser['2025']}) over {y} {V[ser[y]]} "
                     f"({ser[y]}).", "the value-added deflator stands in for an output price index"
                     + ("; and the GDP deflator for the manufacturing deflator" if flag else ""))
        if c == "US":
            continue
        # exchange rates (national currency per USD), H.10
        for yr, tag, route in (("2025", "fx2025", "route A (headline)"),
                               (y, "fx_table", "route B (sensitivity); for NL, KR and TW also route A, which brings the ICIO "
                                "table's 2019 US dollars back to national currency before the national deflator (delta audit D-E4; "
                                "ICIO's own conversion rate is not H.10's, a small difference)" if c in ("NL", "KR", "TW") else
                                "route B (sensitivity)")):
            e = FX[c][yr]
            if c == "NL":
                computed(f"rc.price.{tag}.nl", f"EUR per USD, {yr}", f"{route}: EUR per USD, {yr} annual average (H.10 quotes "
                         "USD per EUR; inverted).", {"x": e}, "round(1 / x, 6)",
                         f"New row; D295 ({route}): the {yr} average exchange rate, Federal Reserve H.10, USD {V[e]} per EUR "
                         f"({e}), inverted to EUR per USD.")
            else:
                computed(f"rc.price.{tag}.{cl}", f"{CUR[c]} per USD, {yr}", f"{route}: {CUR[c]} per USD, {yr} annual average "
                         "(Federal Reserve H.10).", {"x": e}, "x",
                         f"New row; D295 ({route}): the {yr} average exchange rate, Federal Reserve H.10, {V[e]} {CUR[c]} per "
                         f"USD ({e}).")
    # route B: the US GDP deflator ratio 2025 / table year, per table year
    for y in sorted(set(YEAR.values())):
        computed(f"rc.price.routeb_us_defl.y{y}", f"ratio (USD, 2025 / {y})", f"route B (sensitivity): US GDP deflator ratio "
                 f"2025 / {y}, applied after conversion at the {y} exchange rate (tables of {y}: "
                 + ", ".join(c for c in YEAR if YEAR[c] == y) + ").", {"d25": GDP["US"]["2025"], "dty": GDP["US"][y]},
                 "round(d25 / dty, 6)",
                 f"New row; D295 (route B, the sensitivity): a table-year value converted to USD at the {y} rate is restated at "
                 f"2025 prices by the US GDP implicit price deflator (BEA NIPA Table 1.1.9): 2025 {V[GDP['US']['2025']]} "
                 f"(RT12-004) over {y} {V[GDP['US'][y]]} ({GDP['US'][y]}).")
    H = pd.DataFrame(rows)
    H["name"], H["context"], H["file"], H["block"], H["placeholder"], H["ledger_id"] = "", "main", "params_retal/retal_cost.csv", \
        "retal_cost", "n", ""
    H[HCOLS].to_csv(OUT / "harvest_prices.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    print(f"{len(H)} price rows")
    for r in rows:
        print(" ", r["param_id"], json.loads(r["args"])["value_central"])
    if a.check:
        from pipeline.derivations.generate import load
        from pipeline.derivations.grades import grade_cap
        from pipeline.derivations.methods import call
        _, _, ctx = load()
        fails = 0
        for r in rows:
            ids = r["evidence_ids"].split(";")
            for i in ids:
                if i not in ctx.evidence:
                    ctx.evidence[i] = dict(fields={"value": V[i]}, grade="A")
            try:
                grade_cap(r["args"])
                call(r["function"], ctx, ids, r["args"])
            except Exception as e:  # noqa: BLE001
                fails += 1
                print("FAIL", r["param_id"], e)
        print(f"check: {len(rows) - fails} rows evaluate, {fails} fail")


if __name__ == "__main__":
    main()
