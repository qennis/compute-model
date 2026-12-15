"""The range rule's basis check (CONVENTIONS.md section 2 (a); D-RS-RRFIX-01).

An A/B evidence id counts toward a narrowing or a moved central ONLY when it states a quantity on the row's basis:
- on basis: the evidence row's unit (evidence.csv `unit`, normalized by `dim`) is one of the row's basis units (`basis_units`: the
  registry BASIS_UNITS for rows whose unit text does not name the counted quantity, else the row's unit in parameter_rows.csv);
- a registered conversion (an on-basis row with `depends_on`, or a `computed` derivation's own inputs) counts at the worst grade of
  itself and its inputs, recursively: a dollars -> units conversion through a B price is B, not A.
Off-basis ids count for nothing. Ids sharing a source_id, or whose depends_on closures meet, are one source.

`assess(...)` returns one record per id (unit, grade, on_basis, effective grade, source group, why) and `qualifies(...)` applies
the rule's threshold to them: one A source, or (independent) two or more A/B sources.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PARAMETER_ROWS_CSV = ROOT / "evidence" / "tables" / "parameter_rows.csv"
ORDER = {"A": 0, "B": 1, "C": 2, "D": 3}
NONE = "none"
COLUMNS = ("evidence_id", "grade", "unit", "source_id", "depends_on")  # the evidence.csv columns the check reads

# param-id prefix -> the units on the row's basis, for rows whose unit text ("share") does not say what is counted. Extending this
# registry needs a D-number (D-RS-RRFIX-01): the basis is never read from the mover's own derivation args.
BASIS_UNITS: dict[str, frozenset[str]] = {
    # the in-China stock's split by source: a share of the stock counted in H100e (per-type chip counts are on that basis;
    # H200 = 1.0 H100e, Q4-4-018), D-RS-RRFIX-01
    "levels.stock0_share.": frozenset({"dimensionless", "h100e", "chip"}),
    # the enactment-quarter rows ("quarters after 2027Q1", and .RASA "quarters"): the offset is the row's zero, not its unit; evidence
    # units are pint-validated at ingest and cannot carry it (D-RS-RRTRIAGE-01a)
    "nonfab.rented.rule_enact_q": frozenset({"quarter"}),
}

_DIMLESS = {"dimensionless", "share", "ratio", "fraction", "percent", "%", "probability", "multiple", "multiplier", "pp", "percentage", "percentage point", "1"}
_PLURAL = {
    "chips": "chip",
    "tools": "tool",
    "quarters": "quarter",
    "years": "year",
    "months": "month",
    "weeks": "week",
    "days": "day",
    "units": "unit",
    "wafers": "wafer",
    "hours": "hour",
    "employees": "employee",
    "persons": "person",
    "tonnes": "metric_ton",
    "tons": "metric_ton",
    "gpus": "chip",
    "accelerators": "chip",
}


def dim(unit: str) -> str:
    """The unit with its scale dropped, so that units of one quantity compare equal: '1e9*USD' and 'USD mn, 2017' -> 'usd';
    'chips' -> 'chip'; share / ratio / percent / ... -> 'dimensionless'; '' stays '' (no unit: on no basis)."""
    s = str(unit or "").strip().lower()
    if not s:
        return ""
    s = re.sub(r"\([^)]*\)", "", s)  # "tools (weight)" -> "tools"
    s = re.sub(r",\s*\d{4}\b.*$", "", s)  # "usd mn, 2017" -> "usd mn"
    s = re.sub(r"(^|(?<=[/*\s]))\d+(\.\d+)?e[-+]?\d+\s*\*\s*", "", s)  # "1e9*usd" -> "usd"
    s = re.sub(r"\b(mn|bn|million|billion|thousand|k|m)\b", "", s)
    s = re.sub(r"^(share\s+)?per\s+", "1/", s)  # "per quarter", "share per quarter" -> "1/quarter"
    s = re.sub(r"\s+per\s+", "/", s)
    s = re.sub(r"\s*/\s*", "/", s).strip(" ,")
    if s in _DIMLESS or s.startswith(("share", "ratio", "fraction", "probability", "multiple", "relative weight", "quantile")):
        return "dimensionless"
    s = {"nm": "nanometer", "gw": "gigawatt", "mw": "megawatt", "kg": "kilogram"}.get(s, s)
    parts = [" ".join(_PLURAL.get(w, w) for w in p.split()) for p in s.split("/")]
    return "/".join(parts)


def basis_units(param: str, rows: pd.DataFrame | Path | str | None = None) -> frozenset[str]:
    """The units on `param`'s basis: the registry's entry for its prefix, else dim() of its unit in parameter_rows.csv (empty when
    the row is unknown or has no unit: then no id can be shown on basis)."""
    for prefix, units in BASIS_UNITS.items():
        if param.startswith(prefix):
            return units
    if rows is None:
        rows = PARAMETER_ROWS_CSV
    if not isinstance(rows, pd.DataFrame):
        p = Path(rows)
        if not p.exists():
            return frozenset()
        rows = pd.read_csv(p, dtype=str, keep_default_na=False)
    u = rows.loc[rows.param_id == param, "unit"] if "unit" in rows.columns else pd.Series([], dtype=str)
    d = dim(u.iloc[0]) if len(u) else ""
    return frozenset({d}) if d else frozenset()


def _table(evidence: pd.DataFrame) -> dict[str, dict]:
    cols = [c for c in COLUMNS[1:] if c in evidence.columns]
    e = evidence.drop_duplicates("evidence_id", keep="last").set_index("evidence_id")[cols]
    return e.to_dict("index")


def _deps(row: dict | None) -> list[str]:
    return [x.strip() for x in str((row or {}).get("depends_on", "") or "").split(";") if x.strip()]


def effective_grade(eid: str, E: dict[str, dict], _seen: frozenset[str] = frozenset()) -> str:
    """The worst of the row's own grade and its depends_on inputs' effective grades (a registered conversion is only as good as
    its worst input); 'none' when the row, or an input, is missing or ungraded, or the chain loops."""
    r = E.get(eid)
    g = str((r or {}).get("grade", "") or "")
    if r is None or g not in ORDER or eid in _seen:
        return NONE
    for d in _deps(r):
        gd = effective_grade(d, E, _seen | {eid})
        if gd not in ORDER:
            return NONE
        g = max(g, gd, key=ORDER.__getitem__)
    return g


def closure(eid: str, E: dict[str, dict]) -> set[str]:
    """The id and everything it depends on, recursively."""
    out, todo = set(), [eid]
    while todo:
        x = todo.pop()
        if x in out:
            continue
        out.add(x)
        todo.extend(_deps(E.get(x)))
    return out


def worst(grades: list[str]) -> str:
    """The weakest of the grades, or NONE when the list is empty or holds an unknown grade."""
    if not grades or any(g not in ORDER for g in grades):
        return NONE
    return max(grades, key=ORDER.__getitem__)


def assess(
    param: str, ids: list[str], evidence: pd.DataFrame, rows: pd.DataFrame | Path | str | None = None, function: str = "", args: dict | None = None
) -> list[dict]:
    """One record per id (and, for a `computed` derivation, one for the derivation itself as a conversion onto the row):
    id, unit, grade, on_basis, effective grade ('' when off basis), group (merged source key), why."""
    E = _table(evidence)
    units = basis_units(param, rows)
    recs = []
    for i in dict.fromkeys(x for x in ids if x):
        r = E.get(i)
        u = str((r or {}).get("unit", "") or "")
        g = str((r or {}).get("grade", "") or "")
        d = dim(u)
        if r is None:
            on, why = False, "not in evidence.csv"
        elif not d:
            on, why = False, "no unit stated: cannot be shown on the row's basis"
        elif d in units:
            on, why = True, f"unit {u} is on the row's basis ({', '.join(sorted(units))})"
        else:
            on, why = False, f"unit {u} ({d}) is off the row's basis ({', '.join(sorted(units)) or 'unknown'})"
        eff = effective_grade(i, E) if on else ""
        if on and _deps(r):
            why += f"; a registered conversion of {';'.join(_deps(r))}: counts at its worst input, {eff}"
        recs.append(dict(id=i, unit=u, grade=g, on_basis=on, effective=eff, why=why, closure=closure(i, E), source=str((r or {}).get("source_id", "") or "")))
    if function.split(":")[-1] == "computed" and isinstance(args, dict) and isinstance(args.get("inputs"), dict):
        inputs = list(dict.fromkeys(v[0] for v in args["inputs"].values() if isinstance(v, (list, tuple)) and v))
        eff = worst([effective_grade(x, E) for x in inputs])
        recs.append(
            dict(
                id=f"<computed:{param}>",
                unit="(the row's)",
                grade="",
                on_basis=True,
                effective=eff,
                why=f"the derivation computes the row from {';'.join(inputs)}: a registered conversion at its worst input, {eff}",
                closure=set().union(*(closure(x, E) for x in inputs)) if inputs else set(),
                source="",
            )
        )
    # merge into sources: a shared source_id, or depends_on closures that meet
    parent = list(range(len(recs)))

    def find(k: int) -> int:
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    for a in range(len(recs)):
        for b in range(a + 1, len(recs)):
            ra, rb = recs[a], recs[b]
            if (ra["source"] and ra["source"] == rb["source"]) or (ra["closure"] & rb["closure"]):
                parent[find(a)] = find(b)
    roots: dict[int, list[dict]] = {}
    for k, r in enumerate(recs):
        roots.setdefault(find(k), []).append(r)
    for members in roots.values():  # a source is named by its best-counted member
        on = [m for m in members if m["on_basis"]]
        name = min(on, key=lambda m: ORDER.get(m["effective"], 9))["id"] if on else members[0]["id"]
        for m in members:
            m["group"] = name
    return recs


def counted(recs: list[dict]) -> dict[str, str]:
    """Merged source -> its best effective grade among on-basis members (A/B/C/D/none)."""
    out: dict[str, str] = {}
    for r in recs:
        if not r["on_basis"]:
            continue
        g = r["effective"]
        cur = out.get(r["group"])
        if cur is None or ORDER.get(g, 9) < ORDER.get(cur, 9):
            out[r["group"]] = g
    return out


def qualifies(recs: list[dict], independent: bool) -> bool:
    """The rule's threshold on the counted sources: one A, or (when the derivation records them as independent) two or more A/B."""
    c = counted(recs)
    return "A" in c.values() or (bool(independent) and sum(g in ("A", "B") for g in c.values()) >= 2)


def grades_and_sources(recs: list[dict]) -> tuple[dict[str, str], dict[str, str]]:
    """For apply_rederive's _rule_a: id -> effective grade ('' off basis), id -> merged source key."""
    return ({r["id"]: (r["effective"] if r["on_basis"] else "") for r in recs}, {r["id"]: r["group"] for r in recs})
