"""The kint exposure table e (pre-registered before any replay: main's reply 028; DECISIONS_pending "kint"; D296 after RESUME).

kint: f_j = 1 - prod_i (1 - e_ij x min(1, k_i x sh_ij)), e_ij in [0, 1] the exposed share of industry j's output:
    e_ij = (gross output of the detail sub-industries s of j that use i) / (gross output of j).
This script computes e once, for every (input, country, industry) the dollar step can price and for each of tau's three ends, and
writes pipeline/retal/spec/kint_exposure.csv; its SHA-256 goes into spec/SHA256SUMS. Usage (repo root):
    python -m pipeline.retal.build_kint

Tables (read from their evkit captures, the bytes RT2b and S3's build_s4add.py read):
- BEA 2017 detail use table, US EPA flowsa copy (C-22d497e3957a9afa): use_rs (commodity r x industry s) and each industry's gross
  output GO_s (row T018, total industry output).
- Japan's MIC 2020 basic table (C-3a1a2e33b8d59f88): use_rs (7-digit row r x 6-digit column s) and domestic production X_s (row
  9700000).
- The RT10c end-use concordance (spec/concordance.csv, NAICS codes split equally over their BEA detail codes, as RT10c did).
- The BEA-to-ICIO prefix table of RT2b (evidence/provenance/hillclimb/rederive/RT2b/build/scripts/rt2b_mapping.py, the literal list only).

Which industries: the users of each input's split as the dollar step reads them (pipeline.retal.dollar.users_of / magnet_users): the
rc.enduse.<input>.<country>.<category> ids of S3's three harvest files (ids only; no value is read). An io_<code> row names its
industry; a category reaches the industries its concordance row names for the country's table; an element's re_magnets share goes
to the magnet pool, whose users are the magnet split's mag_* categories (input "magnet").

How each case of the formula maps to the tables:
(a) Manufactured inputs (D294; the inputs whose split is their own I-O row's direct use: legacy chips, chips, PCB, MLCC, power
    supplies, optical modules, turbine parts, vacuum pumps, lasers, optics, tool parts; see (3) below for the definitional ones).
    s uses i if a_si = sum over i's product rows r of use_rs / GO_s >= tau. i's product rows are RT2b's (build/out/input_rows.csv,
    all rows of the input in the table, unweighted: the split used the rows' whole direct use), except where S3 split the input on
    another row: CCL and glass fabric on the PCB rows (the lead's call "manufactured inputs on a shared I-O row"), and Japan's optical
    modules on MIC 3299-099 (audit E1). US industry j (a BEA detail row): e = 1 if a_ji >= tau, else 0. Japanese j (a MIC 6-digit
    column): e = 1 if a_ji >= tau, else 0, a_ji on MIC's rows and X_j.
(b) Materials (D292) and every input split by end-use data or by a definitional or judgement mapping (magnets and the magnet pool,
    rare earths, minor metals, graphite, fab chemicals, back-end, memory, Si wafers): no cost share exists in the tables, so s uses i
    if the split maps it. US and Japanese j: e = 1 (j is in the split by construction).
NL, KR, TW (ICIO industries, flagged US_PATTERN): e_iJ = sum of GO_s over the BEA detail rows s inside J (RT2b's prefix table) that
    use i / sum of GO_s over all s inside J, US 2017 gross output as the weights. Under (a) "use" is a_si >= tau on the US rows; under
    (b) s is a US-detail user of i if the concordance maps one of the country's split categories to s (BEA column), or, for an io_J
    row of the country's split, if s is a user of i in the US split (its io_ codes and its categories' BEA codes).
The cases the formula did not settle, as the lead called them before any replay (DECISIONS_pending "kint: the four cases the formula
did not settle"; part of D297):
(1) A drawn tau between the three ends reads e at the largest end at or below it (pipeline.retal.dollar.Exposure).
(2) Japan's compound wafers (no product row): e = 1, flagged NOT_SETTLED_NO_PRODUCT_ROW. An industry column missing from a table
    would read the same way (NOT_SETTLED_NO_COLUMN; none occurs).
(3) Inputs on a definitional mapping, whose I-O row is not the input's (CCL and glass fabric on the PCB rows; fused quartz and compound
    wafers on the semiconductor rows; tool parts in the US, NL, KR and TW, and US lasers and vacuum pumps, on semiconductor machinery;
    Japan's optical modules on MIC 3299-099): e = 1, flagged DEFINITIONAL. Rule (a) applies to the other manufactured inputs only.
(4) An ICIO industry with no US-detail user of the input inside it (the concordance's US and ICIO columns disagree): e = 1 (the
    registered method there), flagged NO_US_DETAIL_USER.
"""
from __future__ import annotations

import csv
import hashlib
import io
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from . import params

ROOT = Path(__file__).resolve().parents[2]
RD = ROOT / "evidence" / "provenance" / "hillclimb" / "rederive"
STORE = ROOT / "evidence" / "evkit" / "store"
CAP = {"bea_use": "C-22d497e3957a9afa", "jp": "C-3a1a2e33b8d59f88"}
HARVESTS = [RD / "S3" / f for f in ("harvest_rc.csv", "harvest_prices.csv", "harvest_s4add.csv")]
OUT = params.SPEC / "kint_exposure.csv"
TAU = (("low", 0.0001), ("central", 0.001), ("high", 0.01))         # rc.kint.tau's three ends
D294 = ("legacy_chips", "chips", "pcb", "ccl", "glass_fabric", "mlcc", "power_supply", "optics_module", "compound_wafers",
        "turbine_parts", "vacuum_pumps", "lasers", "optics", "tool_parts", "fused_quartz")
RT2B = {"discretes": "legacy_chips", "chips": "chips", "pcb": "pcb", "mlcc": "mlcc", "power_supplies": "power_supply",
        "optical_modules": "optics_module", "compound_wafers": "compound_wafers", "turbine_parts": "turbine_parts",
        "vacuum_pumps": "vacuum_pumps", "lasers": "lasers", "optics": "optics", "tool_parts": "tool_parts", "quartzware": "fused_quartz"}
ON_ROW = {("ccl", "*"): "pcb", ("glass_fabric", "*"): "pcb", ("optics_module", "JP"): "mlcc"}   # split on another input's row (S3)
# The lead's calls on the four cases the formula did not settle (DECISIONS_pending "kint: the four cases ..."; part of D297):
# (3) inputs on a definitional mapping (S3 E5 and the shared-row call): the I-O row is not the input's, so a cost share computed from
# another good's row does not measure exposure: e = 1, flagged DEFINITIONAL. Japan's compound wafers keep (2), NOT_SETTLED.
# Tool parts in NL, KR and TW are on the same definitional mapping as the US's (to C28; S3 E5), so they are included.
DEFINITIONAL = {(i, c) for i in ("ccl", "glass_fabric", "fused_quartz", "compound_wafers") for c in ("US", "JP", "NL", "KR", "TW")} \
    | {("tool_parts", c) for c in ("US", "NL", "KR", "TW")} | {("lasers", "US"), ("vacuum_pumps", "US"), ("optics_module", "JP")}
NOT_SETTLED = {("compound_wafers", "JP")}
COLS = ["input", "country", "table", "industry", "tau_end", "tau", "e", "rule", "n_detail", "flags"]


def payload(cid: str) -> Path:
    d = next(STORE.glob(f"*/{cid}"))
    return next(p for p in d.iterdir() if p.name.startswith("payload"))


def bea() -> tuple[pd.DataFrame, pd.Series]:
    U = pd.read_csv(payload(CAP["bea_use"]), index_col=0)
    U.index, U.columns = U.index.astype(str), U.columns.astype(str)
    go = pd.to_numeric(U.loc["T018"], errors="coerce").fillna(0.0)
    return U, go


def mic() -> tuple[dict[str, np.ndarray], dict[str, int], np.ndarray]:
    sys.path.insert(0, str(RD / "RT2b" / "build" / "scripts"))
    import xlsx_min  # type: ignore[import-not-found]
    rows = list(xlsx_min.rows(str(payload(CAP["jp"]))))
    codes = rows[1][2:]
    pos = {c: i for i, c in enumerate(codes)}
    body = {}
    for r in rows[3:]:
        if r and r[0]:
            v = r[2:] + [""] * (len(codes) - len(r[2:]))
            body[r[0]] = np.array([float(x) if x not in ("", None) else 0.0 for x in v])
    return body, pos, body["9700000"]


def bea_to_icio():
    src = (RD / "RT2b" / "build" / "scripts" / "rt2b_mapping.py").read_text()
    ns: dict = {}
    exec(src[src.index("BEA_ICIO_PREFIX = ["):src.index("def bea_to_icio")], ns)    # the literal prefix list only, not the script
    pref = ns["BEA_ICIO_PREFIX"]
    return lambda code: next((c for p, c in pref if code.upper().startswith(p)), None)


def product_rows() -> dict[tuple[str, str], list[str]]:
    """(input, 'US' | 'JP') -> the I-O product rows of the input's split."""
    R = pd.read_csv(RD / "RT2b" / "build" / "out" / "input_rows.csv", dtype=str, keep_default_na=False)
    out: dict[tuple[str, str], list[str]] = defaultdict(list)
    for r in R.itertuples():
        if r.input_id in RT2B and r.table in ("BEA2017_detail", "JP2020_basic"):
            out[(RT2B[r.input_id], "US" if r.table == "BEA2017_detail" else "JP")].append(r.row)
    for (i, c), src in ON_ROW.items():
        for cc in (("US", "JP") if c == "*" else (c,)):
            out[(i, cc)] = list(out[(src, cc)])
    return dict(out)


def splits() -> dict[tuple[str, str], list[str]]:
    """(input, country) -> the categories / io_ tokens of its split (ids of the harvest files)."""
    out: dict[tuple[str, str], list[str]] = defaultdict(list)
    for f in HARVESTS:
        for pid in pd.read_csv(f, dtype=str, keep_default_na=False).param_id:
            p = pid.split(".", 4)
            if p[:2] == ["rc", "enduse"] and len(p) == 5 and p[3] != "all":
                out[(p[2], p[3].upper())].append(p[4])
    return dict(out)


def users(i: str, c: str, cats: list[str], conc, table: str, element: bool) -> dict[str, list[str]]:
    """{industry of the country's table: [the categories that reach it]} as pipeline.retal.dollar reads the split."""
    out: dict[str, list[str]] = defaultdict(list)
    for cat in cats:
        if cat.startswith("io_"):
            out[params.industry_code(c, cat[3:])].append(cat)
        elif cat == "other" or (element and cat == "re_magnets") or (i == "magnet") != cat.startswith("mag_"):
            continue
        else:
            for j in conc.get((cat.replace("_", ":", 1), table), {}):
                out[j].append(cat)
    return dict(out)


def us_detail_users(i: str, cats: list[str], us_cats: list[str], conc, element: bool) -> set[str]:
    """BEA detail rows that use i under rule (b), for a country's split `cats`; io_ rows read the US split's users."""
    s: set[str] = set()
    for cat in cats:
        if cat.startswith("io_"):
            s |= set(users(i, "US", us_cats, conc, "BEA2017_detail", element))
        elif cat == "other" or (element and cat == "re_magnets") or (i == "magnet") != cat.startswith("mag_"):
            continue
        else:
            s |= set(conc.get((cat.replace("_", ":", 1), "BEA2017_detail"), {}))
    return s


def build() -> list[list]:
    sp_inputs = pd.read_csv(params.SPEC / "inputs.csv", dtype=str, keep_default_na=False).set_index("input")
    element = {i for i, r in sp_inputs.iterrows() if r.magnet_pool_role == "element"}
    conc = params.concordance()
    U, go = bea()
    body, pos, X = mic()
    icio = bea_to_icio()
    prow = product_rows()
    S = splits()
    bea_inds = [s for s in go.index if s in U.columns and go[s] > 0 and icio(s)]

    def a_us(i: str, s: str) -> float | None:
        rows = [r for r in prow.get((i, "US"), []) if r in U.index]
        if not rows or s not in U.columns or go.get(s, 0) <= 0:
            return None
        return float(pd.to_numeric(U.loc[rows, s], errors="coerce").fillna(0).sum()) / float(go[s])

    def a_jp(i: str, s: str) -> float | None:
        rows = [r for r in prow.get((i, "JP"), []) if r in body]
        if not rows or s not in pos or X[pos[s]] <= 0:
            return None
        return float(sum(body[r][pos[s]] for r in rows)) / float(X[pos[s]])

    out = []
    for (i, c), cats in sorted(S.items()):
        if i not in sp_inputs.index or sp_inputs.loc[i, "class"] == "capital":
            continue
        tbl = params.table_of(c)
        el = i in element
        rule = "a" if i in D294 else "b"
        js = users(i, c, cats, conc, tbl, el)
        us_set = us_detail_users(i, cats, S.get((i, "US"), []), conc, el) if tbl == "ICIO2023" and rule == "b" else set()
        for j in sorted(js):
            for end, tau in TAU:
                flags, nd = [], 1
                if (i, c) in NOT_SETTLED:                                # call (2)
                    e, flags = 1.0, ["NOT_SETTLED_NO_PRODUCT_ROW"]
                elif (i, c) in DEFINITIONAL:                             # call (3)
                    e, flags = 1.0, ["DEFINITIONAL"]
                elif tbl == "ICIO2023":
                    subs = [s for s in bea_inds if icio(s) == j]
                    nd = len(subs)
                    tot = float(sum(go[s] for s in subs))
                    if rule == "a":
                        avals = {s: a_us(i, s) for s in subs}
                        if all(v is None for v in avals.values()):
                            e, flags = 1.0, ["NOT_SETTLED_NO_PRODUCT_ROW"]
                        else:
                            e = float(sum(go[s] for s, v in avals.items() if v is not None and v >= tau)) / tot if tot > 0 else 1.0
                    else:
                        hit = [s for s in subs if s in us_set]
                        e = float(sum(go[s] for s in hit)) / tot if tot > 0 else 1.0
                        if not hit:                                      # call (4): the registered method there
                            e = 1.0
                            flags.append("NO_US_DETAIL_USER")
                    flags.append("US_PATTERN")
                elif rule == "a":
                    a = a_us(i, j) if c == "US" else a_jp(i, j)
                    if a is None:
                        e, flags = 1.0, ["NOT_SETTLED_NO_PRODUCT_ROW" if not prow.get((i, c)) else "NOT_SETTLED_NO_COLUMN"]
                    else:
                        e = 1.0 if a >= tau else 0.0
                else:
                    e = 1.0
                out.append([i, c, tbl, j, end, f"{tau:g}", f"{e:.6g}", rule, str(nd), ";".join(flags)])
    return out


def main() -> int:
    rows = build()
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLS)
    w.writerows(rows)
    OUT.write_bytes(buf.getvalue().encode())
    h = hashlib.sha256(OUT.read_bytes()).hexdigest()
    sums = params.SPEC / "SHA256SUMS"
    lines = [ln for ln in sums.read_text().splitlines() if ln.strip() and not ln.endswith(" kint_exposure.csv")]
    lines.append(f"{h} kint_exposure.csv")
    sums.write_text("\n".join(sorted(lines, key=lambda x: x.split(maxsplit=1)[1])) + "\n")
    print(f"kint_exposure.csv: {len(rows)} rows, SHA-256 {h}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
