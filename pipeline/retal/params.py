"""The dollar step's parameters and fixed spec files (S4 design A).

- load(dir): the retaliation parameter table (params_retal/ once the rows are registered; a development directory written by
  pipeline.retal.devparams until then), through model.core.load_params, so the code runs unchanged on either.
- headline_table(t): the table without the rows whose note starts "SENSITIVITY ONLY" (the basket rows, Japan's yttria rerouting).
- grades(dir): every row's evidence grade (evidence/tables/parameter_grades.csv once registered; dir/grades/parameter_grades.csv for
  a development directory).
- spec(): the fixed files of pipeline/retal/spec/, each checked against its SHA-256 in spec/SHA256SUMS before it is read.
"""
from __future__ import annotations

import csv
import hashlib
import io
import os
from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import pandas as pd
import yaml

from model.core import load_params

ROOT = Path(__file__).resolve().parents[2]
SPEC = Path(__file__).resolve().parent / "spec"
PARAMS_DIR = ROOT / "params_retal"
ENV = "MATCH_RETAL_PARAMS"
SENS = "SENSITIVITY ONLY"
COUNTRIES = ("US", "JP", "NL", "KR", "TW")
TABLE = {"US": "BEA2017_detail", "JP": "JP2020_basic", "NL": "ICIO2023", "KR": "ICIO2023", "TW": "ICIO2023"}
CASE_NAMED_SHA = "505ed7b0f17da8d1ddeb1b954bad848d34bbc211b4ef7b8912d0e426bb481b77"


def default_dir() -> Path | None:
    """params_retal/ where it holds the registered rows, else the development directory named by MATCH_RETAL_PARAMS; None if neither."""
    if (PARAMS_DIR / "retal_cost.csv").exists():
        return PARAMS_DIR
    v = os.environ.get(ENV, "").strip()
    return Path(v) if v and (Path(v) / "retal_cost.csv").exists() else None


def load(dir: str | Path | None = "params_retal") -> pd.DataFrame:
    """The parameter table of a params directory (model.core.load_params: values kept as strings, indexed by param)."""
    d = Path(dir) if dir is not None else default_dir()
    if d is None:
        raise FileNotFoundError("no retaliation params: neither params_retal/retal_cost.csv nor $MATCH_RETAL_PARAMS")
    if not d.is_absolute() and not d.exists():
        d = ROOT / d
    return load_params(d)


# Rows registered but read by no case of the method (main's methods recompute, to_mini 020 item 5; S5 pre-freeze fix): they are not
# drawn. Each is also in spec/unread.csv with its reason. Removing a row from the draw leaves every other row's draws unchanged (one
# stream per row, keyed by its name; checked on the 1,000-draw table).
NOT_DRAWN = {
    "rc.depth.tcb.ann55": "Ann. 55 covers superhard materials; no input of the build is one (cases.yaml ann55 inputs: []; D-HC-72)",
    "rc.depth.tcb.ann56": "Ann. 56 covers rare-earth equipment and raw materials; no input row of the build is one (cases.yaml ann56 "
                          "inputs: []; D-HC-72)",
    "rc.stockpile.us": "a share of the National Defense Stockpile releasable to civilians, 0 in the headline (50 U.S.C. 98f; S4 design "
                       "A step 5); no row gives the stockpile's holdings in weeks of use, so the share has nothing to multiply",
}


# Versions of the dollar step (D323): v1 the registered method; v2 the S5 fixes (D319 (a), D320, rule (ii); frozen by D322), applied
# through the frozen v2 spec's s6_mapping. Every dollar table carries the label and the note (main's 067/070 replies).
VERSIONS = ("v1", "v2")
V2_SPEC = SPEC / "backtest_episodes_v2.yaml"
LABEL = "scenario estimates, bounded but not validated by backtest"
NOTE = ("rerouting is the largest known bias toward overstating short-run losses (S5: realized rerouting 0.05-0.10 against records "
        "of 0.19-0.54)")
VALUE_COLS = ("value_low", "value_central", "value_high")


def s6_mapping() -> dict[str, str]:
    """The frozen v2 spec's S6 mapping {row: v2 row} (spec/backtest_episodes_v2.yaml, checked against SHA256SUMS)."""
    check_spec()
    return dict(yaml.safe_load(V2_SPEC.read_text())["s6_mapping"]["rows"])


def apply_version(table: pd.DataFrame, full: pd.DataFrame, version: str) -> tuple[pd.DataFrame, list[str]]:
    """(the drawn table under the version, the rows changed). v1: unchanged. v2: each row of the S6 mapping keeps its own name, so its
    own random stream (common random numbers with v1, main's 067-reply), and takes its v2 row's values (read from `full`); a mapped
    row the table lacks (a SENSITIVITY ONLY row) is added with the v2 row's values, as the v2 backtests did."""
    if version not in VERSIONS:
        raise ValueError(f"version {version!r}")
    if version == "v1":
        return table, []
    m = s6_mapping()
    t = table.copy()
    add = []
    for row, src in m.items():
        if src not in full.index:
            raise KeyError(f"v2 row {src} is not in the params")
        if row in t.index:
            t.loc[row, list(VALUE_COLS)] = [full.loc[src, c] for c in VALUE_COLS]
        else:
            r = full.loc[src].copy()
            r.name = row
            add.append(r)
    if add:
        t = pd.concat([t, pd.DataFrame(add)])
    return t, sorted(m)


def headline_table(t: pd.DataFrame) -> pd.DataFrame:
    """The drawn table: without SENSITIVITY ONLY rows and without the rows no case reads (NOT_DRAWN)."""
    return t[~t.note.str.startswith(SENS) & ~t.index.isin(list(NOT_DRAWN))]


def grades(dir: str | Path | None = None) -> pd.DataFrame:
    """param_id -> grade. A development directory carries its own grades/parameter_grades.csv; else the evidence table's."""
    cands = ([Path(dir) / "grades" / "parameter_grades.csv"] if dir is not None else []) + [ROOT / "evidence" / "tables" / "parameter_grades.csv"]
    f = next(p for p in cands if p.exists())
    return pd.read_csv(f, dtype=str, keep_default_na=False).set_index("param_id")


# ---------------------------------------------------------------------------------------------------------------- spec files

def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def spec_hashes() -> dict[str, str]:
    out = {}
    for line in (SPEC / "SHA256SUMS").read_text().splitlines():
        if line.strip():
            h, name = line.split(maxsplit=1)
            out[name.strip()] = h
    return out


def check_spec() -> dict[str, str]:
    """Every spec file against SHA256SUMS; raises on a mismatch or an unlisted file. Returns the hashes."""
    want = spec_hashes()
    have = {p.name for p in SPEC.iterdir() if p.is_file() and p.name != "SHA256SUMS"}
    assert have == set(want), f"spec files and SHA256SUMS differ: {sorted(have ^ set(want))}"
    for name, h in want.items():
        got = sha256(SPEC / name)
        assert got == h, f"spec/{name}: SHA-256 {got[:16]} is not the recorded {h[:16]}"
    assert want["case_named_industries.csv"] == CASE_NAMED_SHA, "case_named_industries.csv is not the hashed copy of D293"
    return want


def _csv(name: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO((SPEC / name).read_text(encoding="utf-8-sig"))))


@dataclass
class Spec:
    hashes: dict[str, str]
    cases: dict
    inputs: pd.DataFrame
    concordance: dict[tuple[str, str], dict[str, float]]      # (end_use, table) -> {industry: weight}
    unread: pd.DataFrame
    names: dict[str, dict[str, str]] = field(default_factory=dict)   # table -> {industry: name}


@lru_cache(maxsize=1)
def spec() -> Spec:
    hashes = check_spec()
    cases = yaml.safe_load((SPEC / "cases.yaml").read_text())
    inputs = pd.DataFrame(_csv("inputs.csv")).set_index("input")
    unread = pd.DataFrame(_csv("unread.csv"))
    bea = {r["industry"]: r["industry_name"] for r in _csv("industries_BEA2017_detail.csv")}
    return Spec(hashes=hashes, cases=cases, inputs=inputs, concordance=concordance(), unread=unread, names={"BEA2017_detail": bea})


def concordance() -> dict[tuple[str, str], dict[str, float]]:
    """(end_use, table) -> {industry: weight}, resolved as RT10c's rt10_concordance.py does: a NAICS code split equally over its BEA
    detail codes (spec/naics_to_bea_2017.csv, kept to spec/industries_BEA2017_detail.csv)."""
    bea = {r["industry"] for r in _csv("industries_BEA2017_detail.csv")}
    n2b: dict[str, set] = defaultdict(set)
    for r in _csv("naics_to_bea_2017.csv"):
        if r["BEA_2017_Detail_Code"] in bea:
            n2b[r["NAICS_2012_Code"].strip()].add(r["BEA_2017_Detail_Code"])
    conc: dict[tuple[str, str], dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for r in _csv("concordance.csv"):
        eu, t, code, w = r["end_use"], r["table"], r["code"].strip(), float(r["weight"])
        targets = [(b, w / len(n2b[code])) for b in sorted(n2b[code])] if r["code_type"] == "NAICS" else [(code, w)]
        for c, x in targets:
            conc[(eu, t)][c] += x
    return {k: dict(v) for k, v in conc.items()}


def table_of(cty: str) -> str:
    return TABLE[cty]


def industry_code(cty: str, token: str) -> str:
    """An io_<code> or rc.go.<cty>.<code> token as the table's own industry code (BEA and ICIO codes upper case)."""
    return token if cty == "JP" else token.upper()
