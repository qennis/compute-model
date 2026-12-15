"""One-off bootstrap of the parameter registry from the legacy params files.

Moves every value typed into params*/*.csv and into the backtest configs' `overrides` into a derivation, so that the params files
become generated outputs:

- evidence/tables/parameter_rows.csv: what each row is (file and position, block, unit, placeholder flag, ledger id, note)
  - for main rows; and one row per backtest-config override (context smic / ymtc / lightsrc);
- evidence/tables/derivations.csv: how each row's values are obtained (method, function, evidence ids, arguments, reason).

A row gets a computed derivation when a recipe exists in the evidence (the Q1 drift table, the Q2 yield curves, the trade-derived
import-year profile, a sourcing row adopted as it stands, B13b's Chinese correction for p, a backtest's calendar shift, ...);
otherwise an explicit judgement that records the chosen values with the evidence that informed them and the reason.
Run once; afterwards edit derivations.csv (or the derivation code), never the params files. The generator
(pipeline.derivations.generate) checks that the files it writes are byte-identical to the committed ones.

Usage: python -m pipeline.derivations.bootstrap
"""

from __future__ import annotations

import csv
import glob
import json
import re
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "evidence" / "tables"
PARAM_COLUMNS = ["param", "block", "value_low", "value_central", "value_high", "unit", "placeholder", "ledger_id", "note"]
LEDGER = re.compile(r"\bP[1-4][AS]-\d{3}\b")
CLAIM = re.compile(r"\b(?:W\d-\d{3}|Q\d-(?:[A-Z]{1,2}\d?|\d)-\d{3}|Q\d-R\d-\d{3})\b")
BFILE = re.compile(r"\bB\d{1,2}[a-c]?\b")
F = "pipeline.derivations.methods:"

# The map from the model's Q1 scanner rows to research/Q1/drift_estimates.csv (row prefix, uptime or yield columns)
Q1_SUBS = {
    "light_source": ("light source: chamber", "uptime"),
    "bandwidth": ("light source: line narrowing", "yield"),
    "dose": ("illumination and dose", "yield"),
    "lens_ageing": ("projection lens: ageing", "yield"),
    "lens_heating_up": ("projection lens: heating", "uptime"),
    "lens_heating": ("projection lens: heating", "yield"),
    "welle_up": ("projection lens: contamination", "uptime"),
    "welle": ("projection lens: contamination", "yield"),
    "grid": ("wafer stage: grid", "yield"),
    "table": ("wafer stage: wafer table", "yield"),
    "clamp": ("wafer stage: clamp ancillaries", "yield"),
    "reticle": ("reticle stage", "yield"),
    "level": ("level sensor", "yield"),
    "alignment": ("alignment sensor", "yield"),
    "immersion_up": ("immersion hood", "uptime"),
    "immersion": ("immersion hood", "yield"),
    "handling": ("wafer and reticle handling", "uptime"),
    "setup_up": ("software: set-up calibration", "uptime"),
    "setup": ("software: set-up calibration", "yield"),
    "matching_up": ("software: fleet matching", "uptime"),
    "matching": ("software: fleet matching", "yield"),
    "diagnostics": ("software: remote diagnostics", "uptime"),
}
Q2_NODES = {"n28": "28nm", "n16": "16/14nm", "n2": "SMIC N+2", "n3": "SMIC N+3", "g4": "CXMT G4"}
Q2_CH = {"overlay_rss": "dOV50_rss", "overlay_lin": "dOV50_linear", "focus": "dF50", "cd": "dCD50"}
OP = {"defect": (2.0, 2.75), "litho": (4.1, 4.5)}
SHIFT = {"smic": 4.25, "ymtc": 4.25, "lightsrc": 2.75}  # years from the replay's start to the model's 2027Q1


def _read(p: str | Path) -> pd.DataFrame:
    return pd.read_csv(p, dtype=str, keep_default_na=False)


def legacy_rows() -> list[dict]:
    """Every row of params*/*.csv, plus every override in the backtest configs."""
    out = []
    for f in sorted(glob.glob(str(ROOT / "params*" / "*.csv"))):
        rel = str(Path(f).relative_to(ROOT))
        with open(f, newline="") as fh:
            rows = list(csv.reader(fh))
        assert rows[0] == PARAM_COLUMNS, f
        for i, r in enumerate(rows[1:], start=1):
            d = dict(zip(PARAM_COLUMNS, r))
            out.append(
                dict(
                    param_id=d["param"],
                    name=d["param"],
                    context="main" if rel.startswith("params/") else rel.split("/")[0].replace("params_", ""),
                    file=rel,
                    row=i,
                    **{k: d[k] for k in PARAM_COLUMNS[1:]},
                )
            )
    for cfgname, ctx in (("smic", "smic"), ("ymtc", "ymtc"), ("lightsrc", "lightsrc")):
        path = ROOT / "configs" / f"{cfgname}.yaml"
        text = path.read_text().splitlines()
        cfg = yaml.safe_load(path.read_text())
        start = text.index("overrides:")
        comments: list[str] = []
        order = 0
        for line in text[start + 1 :]:
            if line and not line.startswith(" "):
                break
            s = line.strip()
            if s.startswith("#"):
                comments.append(s.lstrip("# ").strip())
                continue
            if not s or ":" not in s:
                continue
            name, rest = s.split(":", 1)
            token, _, inline = rest.partition("#")
            order += 1
            v = cfg["overrides"][name]
            lo, c, hi = [str(x) for x in v] if isinstance(v, list) else ["", str(v), ""]
            note = " ".join(comments + ([inline.strip()] if inline.strip() else []))
            comments = []
            out.append(
                dict(
                    param_id=f"{name}@{ctx}",
                    name=name,
                    context=ctx,
                    file=f"config:configs/{cfgname}.yaml",
                    row=order,
                    block="override",
                    value_low=lo,
                    value_central=c,
                    value_high=hi,
                    unit="",
                    placeholder="",
                    ledger_id="",
                    note=note,
                    yaml_token=token.strip(),
                )
            )
    return out


def evidence_index() -> tuple[pd.DataFrame, dict[str, list[str]]]:
    """The evidence table and its sourcing-table rows by quantity."""
    E = _read(TABLES / "evidence.csv")
    by_quantity: dict[str, list[str]] = {}
    for r in E[E.origin == "sourcing table"].itertuples():
        by_quantity.setdefault(r.quantity, []).append(r.evidence_id)
    return E, by_quantity


def _num(x: str) -> float | None:
    try:
        return float(x)
    except ValueError:
        return None


def _same(a: str, b: str) -> bool:
    x, y = _num(a), _num(b)
    return (a == "" and b == "") or (x is not None and y is not None and abs(x - y) < 1e-12)


def linked_evidence(row: dict, E_ids: set[str], by_q: dict[str, list[str]]) -> list[str]:
    """Evidence ids a row cites in its ledger id or note, plus the sourcing rows for its quantity."""
    text = f"{row['ledger_id']} {row['note']}"
    ids = [i for i in LEDGER.findall(text) + CLAIM.findall(text) if i in E_ids]
    if "trade:A3" in row["ledger_id"]:
        ids += sorted(i for i in E_ids if i.startswith("TRADE-A3-"))
    ids += by_q.get(row["name"], [])
    return list(dict.fromkeys(ids))


def derive(row: dict, E: pd.DataFrame, by_q: dict[str, list[str]], fields: dict[str, dict]) -> dict:
    """The derivation of one row: computed where a recipe exists, else judgement."""
    name, ctx = row["name"], row["context"]
    lo, c, hi = row["value_low"], row["value_central"], row["value_high"]
    vals = dict(value_low=lo, value_central=c, value_high=hi)
    E_ids = set(fields)
    linked = linked_evidence(row, E_ids, by_q)

    def out(method, function, ids, args, reason):
        return dict(
            param_id=row["param_id"], method=method, function=F + function, evidence_ids=";".join(ids), args=json.dumps(args, ensure_ascii=False), reason=reason
        )

    # --- Q1 drift, Q2 curves, set-up p
    m = re.fullmatch(r"svc\.scanner_q1\.(\w+)\.drift_q", name)
    if m and m.group(1) in Q1_SUBS:
        prefix, kind = Q1_SUBS[m.group(1)]
        eid = next(e for e, f in fields.items() if e.startswith("Q1-DRIFT-") and f["subsystem"].startswith(prefix))
        return out(
            "transformation",
            "table_columns",
            [eid],
            {"columns": [f"{kind}_low", f"{kind}_central", f"{kind}_high"]},
            f"Q1's {kind} drift for '{fields[eid]['subsystem']}' (research/Q1/drift_estimates.csv), gross, as mk6.py read it (phase 6, R2).",
        )
    m = re.fullmatch(r"curve\.(\w+)\.(overlay_rss|overlay_lin|focus|cd)(?:_(defect|litho))?\.(beta|d50)", name)
    if m:
        key, ch, op, what = m.groups()
        node, col = Q2_NODES[key], Q2_CH[ch]
        if op:
            ids = [e for e, f in fields.items() if e.startswith("Q2-OPSWEEP-") and f["node"] == node]
            return out(
                "transformation",
                "operating_point_interval",
                ids,
                {"column": col, "interval": list(OP[op])},
                f"{node} {ch} D50 under the {op}-limited reading of SMIC's operating point (OPO {OP[op][0]}-{OP[op][1]} nm), from Q2's sweep: "
                "lowest P10, P50 at the midpoint, highest P90 (phase 6, R1.5).",
            )
        eid = next(e for e, f in fields.items() if e.startswith("Q2-CLIFF-") and f["node"] == node)
        cols = [f"{col}_beta_{k}" for k in ("P10", "P50", "P90")] if what == "beta" else [f"{col}_{k}" for k in ("P10", "P50", "P90")]
        return out(
            "transformation",
            "table_columns",
            [eid],
            {"columns": cols, "round": 3},
            f"Q2's {what} for {node}, {ch}: P10/P50/P90 of research/Q2/curves/cliff.csv as low/central/high, rounded to 3 places (phase 6, R1; Quinn: P10-P90).",
        )
    m = re.fullmatch(r"svc\.scanner_q1\.setup\.p_(low|central|high)", name)
    if m:
        eid = next(
            e
            for e in sorted(E_ids)
            if e.startswith("B13b_subsystems-") and e.endswith(".2") and fields[e].get("subsystem", "").startswith("software: calibration routines")
        )
        return out(
            "transformation",
            "complement_reversed",
            [eid],
            {"prefix": "china_recal_", "slice": m.group(1)},
            "p, the chance a post-interruption set-up is not restored without ASML, = 1 - B13b's Chinese correction of the calibration row, "
            "slices reversed (Q1 bracket: 'B13b 0.3/0.6/0.9 -> p 0.7/0.4/0.1'). A scenario slice: never drawn or averaged (phase 6, R3).",
        )
    if name == "svc.scanner_q1.setup.hours_q":
        return out(
            "definitional constant",
            "definitional_constant",
            [],
            {"factors": [91, 24]},
            "Hours in a quarter: 91 days x 24 (converts set-up downtime to an uptime share).",
        )
    if name == "svc.scanner_q1.immersion.node_x":
        return out(
            "transformation",
            "copy_parameter",
            [],
            {"parameter": "svc.scanner.sensors.node_x"},
            "Q1's immersion row has a focus part; its B13b alias had no node_x, so it copies the focus row's (svc.scanner.sensors.node_x). Read only under yield_map node_x.",
        )
    if name == "svc.scanner_q1.setup.p_one":
        return out(
            "scenario definition", "scenario_definition", [], vals, "p = 1: no set-up ever restored without ASML (variant gate_fails, the top slice's check)."
        )
    # --- backtests: SMIC from B20, calendar shifts, the replay's own definitions
    if ctx != "main":
        if name in ("scenario.cut_start_q", "litho.A_scale"):
            return out(
                "scenario definition",
                "scenario_definition",
                [],
                vals,
                {
                    "scenario.cut_start_q": "The replay starts at the controls it replays (quarter 0 of its own horizon).",
                    "litho.A_scale": "No domestic immersion scanners in production in the replay period.",
                }[name],
            )
        if name.endswith(("_start_yr", "_end_yr")) and ctx in SHIFT:
            return out(
                "transformation",
                "calendar_shift",
                [],
                {"parameter": name, "shift_years": SHIFT[ctx]},
                f"The main row's central moved back {SHIFT[ctx]} years: the toy starts in 2027Q1, this replay {'2022Q4' if SHIFT[ctx] == 4.25 else '2024Q2'}.",
            )
        b20 = {"litho.N_W0": "smic.N0", "etch.M0_rel": "smic.etch_inflow_rel"}
        if ctx == "smic" and name in b20:
            eid = by_q[b20[name]][0]
            return out("transformation", "adopt_range", [eid], {}, f"B20's {b20[name]} row, adopted as it stands (phase 5, A3).")
        if ctx == "smic" and name == "litho.M0":
            ids = [by_q["smic.inflow_q"][0], by_q["smic.divert_q"][0], by_q["smic.N0"][0]]
            return out(
                "transformation",
                "smic_inflow",
                ids,
                {"cap_tools": 50, "quarters": 12},
                "B20: new imports plus diversion in place, summed; the high end capped so that the low starting fleet plus 12 quarters of inflow stays within "
                "CTS's upper count for SMIC Shanghai plus the NXT:2050i arrivals (50), rounded down to 0.1 (phase 5, A3).",
            )
    # --- trade-derived import-year profile of the scanner fleet
    m = re.fullmatch(r"litho\.vintage\.(20\d\d)", name)
    if m and m.group(1) != "2026":
        eid = next(e for e, f in fields.items() if e.startswith("TRADE-A3-") and f["year"] == m.group(1))
        return out(
            "transformation",
            "table_value",
            [eid],
            {"column": "implied_immersion_Pi75_Pd12", "round": 1},
            "Implied immersion tools imported in that year from Dutch-origin customs data at the $75M/$12M price split "
            "(trade_data/out/A3_litho_from_NL.csv), rounded to 0.1; used as relative weights on litho.N_W0 (revision 1, item 4).",
        )
    # --- a sourcing row adopted as it stands, or widened by the range rule
    for eid in by_q.get(name, []):
        f = fields[eid]
        if all(_same(a, b) for a, b in ((lo, f["low"]), (c, f["central"]), (hi, f["high"]))):
            if (f["low"], f["central"], f["high"]) == (lo, c, hi):
                args: dict = {}
            elif all(x == ("" if y == "" else f"{float(y):g}") for x, y in ((lo, f["low"]), (c, f["central"]), (hi, f["high"]))):
                args = {"format": "g"}
            else:
                args = {"display": [lo, c, hi]}
            return out(
                "transformation",
                "adopt_range",
                [eid] + [i for i in linked if i != eid],
                args,
                f"The values of sourcing row {eid} ({f.get('source', '')[:120]}), adopted as they stand.",
            )
    for eid in by_q.get(name, []):
        f = fields[eid]
        flo, fhi, fc = _num(f["low"]), _num(f["high"]), _num(f["central"])
        plo, phi = _num(lo), _num(hi)
        if (
            plo is not None
            and phi is not None
            and flo is not None
            and fhi is not None
            and plo <= flo + 1e-12
            and phi >= fhi - 1e-12
            and (fc is None or _same(c, f["central"]))
        ):
            return out(
                "bounding",
                "widened_range",
                [eid] + [i for i in linked if i != eid],
                vals,
                f"Sourcing row {eid} ({f['low']}|{f['central']}|{f['high']}) widened to the project's width rule for grade C/unsourced ranges "
                "(the central kept; the row's note records the change).",
            )
    # --- everything else: explicit judgement
    cited = sorted(set(BFILE.findall(row["note"])))
    named = sorted(set(re.findall(r"\b(CTS|Epoch|SemiAnalysis|USGS|TrendForce|CSIS|ASML|SMIC|BIS|IEA)\b", row["note"])))
    self_gap = bool(re.search(r"placeholder|unsourced|no source|my assumption|my bracket|no evidence", row["note"], re.I))
    parts = [f"Explicit judgement by {owner_hint(row)}."]
    parts.append(f"Informed by evidence rows {', '.join(linked)}." if linked else "No evidence row supports the values.")
    if cited or named:
        parts.append("Cited without a row-level link: " + ", ".join(cited + named) + ".")
    if self_gap:
        parts.append("The row calls itself a placeholder or an assumption.")
    if row.get("value_central") and _num(row["value_central"]) is None:
        parts.append("Categorical value (a lever or a name), not a quantity.")
    return out("judgement", "judgement", linked, vals, " ".join(parts))


def owner_hint(row: dict) -> str:
    """Who set a judgement row, from its note's change tags or its leading "Phase N" label."""
    tags = re.findall(r"\[([^\[\]:]+?): range was", row["note"])
    if tags:
        return f"the session that last changed it ({tags[-1].strip()})"
    m = re.match(r"(Phase \d[^.(:]*)", row["note"])
    return f"{m.group(1).strip()}" if m else "the model sessions (see parameter_history.csv)"


def main() -> None:
    """Write parameter_rows.csv and derivations.csv from the legacy params files and the evidence table."""
    rows = legacy_rows()
    E, by_q = evidence_index()
    fields = {r.evidence_id: json.loads(r.legacy_fields) for r in E.itertuples()}
    derivs = [derive(r, E, by_q, fields) for r in rows]
    meta_cols = ["param_id", "name", "context", "file", "row", "block", "unit", "placeholder", "ledger_id", "note", "yaml_token"]
    pd.DataFrame(rows).reindex(columns=meta_cols).fillna("").to_csv(TABLES / "parameter_rows.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)
    D = pd.DataFrame(derivs)
    D.to_csv(TABLES / "derivations.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)
    print(len(rows), "parameter rows;", D.method.value_counts().to_dict())
    print("functions:", D.function.str.split(":").str[1].value_counts().to_dict())
    print("traceable (any evidence id):", int((D.evidence_ids != "").sum()), "of", len(D))


if __name__ == "__main__":
    main()
