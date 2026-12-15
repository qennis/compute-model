"""S3 addendum for S4 (the S4 gaps; to_main 025, main's reply 026; the lead's log "S4 gaps" in DECISIONS_pending.md while commits are
paused). Builds new rc.* rows in a separate harvest; harvest_rc.csv and harvest_prices.csv (audited) are not touched.

Rows (file params_retal/retal_cost.csv, block retal_cost):
  1. rc.clock.sub_full_q.<input>, rc.clock.sub_delay.<input>, rc.clock.reroute_q.<input>
  2. rc.named.n.<input>.<cty>, rc.named.narrow.<input>.<cty>         (TAI-n, TAI-n-narrow)
  3. rc.own_abroad.<input>.<cty>                                       (TAI-own: optics modules, PCB, power supplies; others 0)
  4. rc.share.memory.<cty>                                             (memory's country share)
  5. rc.upva.<cty>.<industry>                                          (supplier chain: upstream VA per unit of gross output)
  6. rc.capg_level.<good>.<cty>                                        (capital goods: private fixed investment level)
  7. rc.bt.rb2.depth, rc.bt.rb4.depth.<material>, rc.bt.rb3.nexperia_share_of_discretes   (backtests)
Writes, in docs/hillclimb/rederive/S3/: harvest_s4add.csv, lead_claims_s4add.csv (S3L numbering continued after lead_claims.csv),
grade_d_rows_s4add.csv, id_map_s4add.csv, and build/out/upva.csv, build/out/capg_level.csv (the computed tables the S3L claims quote).
Source tables are read from their evkit captures (evidence/evkit/store): BEA 2017 detail use and supply (C-22d497e3957a9afa,
C-63fad0b641701a8b; US EPA flowsa copy), Japan's MIC 2020 basic table (C-3a1a2e33b8d59f88), the OECD ICIO 2023 small-format zip
(C-35e3135d4832cf5c, member 2019_SML.csv): the same bytes RT2b used (checked: cmp identical to RT2b's working copies).
Usage (repo root): PYTHONPATH=. .venv-uv/bin/python docs/hillclimb/rederive/S3/build_s4add.py [--check]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
RD = ROOT / "docs" / "hillclimb" / "rederive"
OUT = RD / "S3"
BUILD = OUT / "build" / "out"
STORE = ROOT / "evidence" / "evkit" / "store"
M = "pipeline.derivations.methods:"
FILE, BLOCK = "params_retal/retal_cost.csv", "retal_cost"
CTYS = ["US", "JP", "NL", "KR", "TW"]
HCOLS = ["param_id", "name", "context", "file", "block", "unit", "placeholder", "ledger_id", "note", "source", "method", "function",
         "evidence_ids", "args", "reason"]
TEMPLATE = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
            "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
            "verifier_notes", "supersedes", "notes", "corpus_sha256", "capture_id"]
CAP = {"bea_use": "C-22d497e3957a9afa", "bea_supply": "C-63fad0b641701a8b", "jp": "C-3a1a2e33b8d59f88", "icio": "C-35e3135d4832cf5c"}
METHOD = {"judgement": "judgement", "scenario_definition": "scenario definition", "adopt_claim": "transformation",
          "adopt_range": "transformation", "computed": "transformation", "covers_evidence": "bounding", "range_of_values": "bounding",
          "census_rule": "transformation", "widened_range": "bounding"}


def rd(p) -> pd.DataFrame:
    return pd.read_csv(p, dtype=str, keep_default_na=False)


def g(x: float) -> str:
    return f"{x:g}"


def payload(cid: str) -> Path:
    d = next(STORE.glob(f"*/{cid}"))
    return next(p for p in d.iterdir() if p.name.startswith("payload"))


AUDITED_ADD = Path("/private/tmp/claude-501/-Users-chinatalk-MATCH/46303091-2052-421b-8882-dd39014389c4/scratchpad/s3/harvest/add_base/lead_claims_s4add.csv")


class Lead:
    """S3L claims after lead_claims.csv. A claim the addendum auditor saw keeps its id (same quantity, locator and value); a new or
    changed claim takes the next id after the audited maximum, so no audited id is reused for a different claim."""

    def __init__(self):
        base = rd(OUT / "lead_claims.csv")
        nxt = max(int(c.split("-")[1]) for c in base.claim_id) + 1
        aud = rd(AUDITED_ADD) if AUDITED_ADD.exists() else pd.DataFrame(columns=["claim_id", "quantity", "page_or_figure", "value"])
        self.known = {(r.quantity, r.page_or_figure, r.value): r.claim_id for r in aud.itertuples()}
        self.next = max([nxt] + [int(c.split("-")[1]) + 1 for c in aud.claim_id])
        self.used = set()
        self.rows = []

    def add(self, **kw):
        cid = self.known.get((kw.get("quantity", ""), kw.get("page_or_figure", ""), kw.get("value", "")))
        if cid is None or cid in self.used:
            cid = f"S3L-{self.next}"
            self.next += 1
        self.used.add(cid)
        r = {k: "" for k in TEMPLATE}
        r.update(claim_id=cid, **kw)
        self.rows.append(r)
        return cid


rows: list[dict] = []
idmap: list[dict] = []


def add(pid, unit, note, fn, ids, args, reason, family, inp="", cty="", item=""):
    rows.append(dict(param_id=pid, name="", context="main", file=FILE, block=BLOCK, unit=unit, placeholder="n", ledger_id="",
                     note=note, source="direct", method=METHOD[fn], function=M + fn, evidence_ids=";".join(dict.fromkeys(ids)),
                     args=json.dumps(args, ensure_ascii=False), reason=reason))
    idmap.append(dict(param_id=pid, family=family, input=inp, country=cty, item=item))


def j(lo, c, hi):
    return {"value_low": str(lo), "value_central": str(c), "value_high": str(hi)}


# ------------------------------------------------------------------------------------------------------------------ inputs
H = rd(OUT / "harvest_rc.csv")
INPUTS = sorted({p.split(".")[2] for p in H.param_id if p.startswith("rc.k.") and ".loo_" not in p})
WEST = {"magnet": "nd_magnet", "re_dy": "dy_magnet", "re_tb": "dy_magnet", "gallium": "gallium", "germanium": "germanium",
        "tungsten": "tungsten", "yttrium": "yttrium", "hf": "hf", "transformer": "transformer", "switchgear": "switchgear",
        "hv_cable": "hvcable", "genset": "genset", "chiller": "chiller", "storage_cell": "battery", "pcb": "electronics",
        "mlcc": "electronics", "ccl": "electronics", "power_supply": "electronics", "glass_fabric": "electronics",
        "optics_module": "optics_module", "compound_wafers": "inp", "turbine_parts": "gtpart",
        "hre": "dy_magnet"}
WEST["pcb"] = "ai_board"      # A-D2 (the lead's call): TAI's PCB is the AI server board: west.ai_board.dc_share and .soften_full_q
NO_DELAY = {"magnet", "hf", "optics_module", "pcb", "mlcc", "ccl", "power_supply", "glass_fabric"}   # A-E2: west.py line 420
CLOCK_INPUTS = sorted(set(INPUTS) | {"hre", "ree"})     # the lead's call: clocks for the hre and ree tokens
DC_JUDGE = {"memory": (0.3, 0.5, 0.7), "chips": (0.2, 0.4, 0.6), "backend": (0.2, 0.4, 0.6), "legacy_chips": (0.05, 0.15, 0.3)}
ABROAD = (0.5, 0.75, 1.0)     # named shares outside the US (the named firms are US firms and their ODMs)
DER = rd(ROOT / "evidence" / "tables" / "derivations.csv").set_index("param_id")


def west_values(pid: str):
    from pipeline.derivations.generate import load
    from pipeline.derivations.methods import call
    global _CTX
    if "_CTX" not in globals():
        _CTX = load()[2]
    d = DER.loc[pid]
    return call(d.function, _CTX, [x for x in d.evidence_ids.split(";") if x], d.args)


def copy_row(pid, west, unit, note, reason, family, inp, item):
    d = DER.loc[west]
    add(pid, unit, note, d.function.split(":")[1], [x for x in d.evidence_ids.split(";") if x], json.loads(d.args or "{}"),
        reason + f" The row carries {west}'s derivation verbatim (method, function, evidence ids, args): register_new evaluates "
        "derivations without derived parameters, so copy_parameter would fail there; the values are the west row's.", family, inp, "",
        item)


# ------------------------------------------------------------------------------------------------------------------ 1. clocks
def clocks():
    gen = west_values("west.soften_full_q")
    for inp in CLOCK_INPUTS:
        w = WEST.get(inp)
        wid = f"west.{w}.soften_full_q" if w else None
        if wid and wid in DER.index:
            copy_row(f"rc.clock.sub_full_q.{inp}", wid, "quarters", f"substitution clock: quarters to full substitution; copies "
                     f"{wid} (the model's row for the same input).", f"New row; S4 gap 1 (to_main 025; main's reply 026): the "
                     f"quarters until non-Chinese supply or substitution fully covers the cut, for {inp}, copied from the model's "
                     f"{wid}, which measures the same clock for the same input.", "clock", inp, 1)
        else:
            add(f"rc.clock.sub_full_q.{inp}", "quarters", "substitution clock, grade-D default (the model's generic "
                "west.soften_full_q values). Grade D. Own tornado entry.", "judgement", [], j(*gen),
                f"New row; S4 gap 1: no west row measures the substitution clock for {inp}, so it takes the model's generic "
                f"west.soften_full_q values ({' | '.join(gen)} quarters) as a grade-D judgement, with its own tornado entry.",
                "clock", inp, "", 1)
        if inp in NO_DELAY:
            add(f"rc.clock.sub_delay.{inp}", "share of sub_full_q", "substitution delay: none (the model gives this input no delay).",
                "scenario_definition", [], j(0, 0, 0),
                f"New row; S4 gap 1, as corrected after the addendum audit (A-E2; the lead's call): the model applies "
                "west.soften_delay only to the inputs in west.sites.soften_delayed (dy_magnet, gallium, germanium, tungsten; "
                f"model/west.py line 420), and {inp}'s substitution clock is copied from a west row with no wait, so its delay is 0, "
                "matching the model.", "clock", inp, "", 1)
        else:
            copy_row(f"rc.clock.sub_delay.{inp}", "west.soften_delay", "share of sub_full_q", "substitution delay as a share of the "
                     "full clock; copies west.soften_delay (the model's one row). Grade D. Own tornado entry.",
                     f"New row; S4 gap 1: the delay before substitution starts, as a share of rc.clock.sub_full_q.{inp}, copied from "
                     "the model's west.soften_delay; grade D (no evidence), own tornado entry.", "clock", inp, 1)
        add(f"rc.clock.reroute_q.{inp}", "quarters", "rerouting clock: quarters until rerouting reaches its level. Grade D. Own "
            "tornado entry.", "judgement", ["RT4-035", "RT4-036"], j(1, 2, 6),
            "New row; S4 gap 1 (main's reply 026): the quarters until rerouting reaches rc.reroute's level, 1 | 2 | 6, grade D: "
            "Japan's yttria rerouting rose over months 2 to 8 of the 2026 cut (about 0 in Feb-Mar, 0.10 in Apr-May, 0.22 in "
            "Jun-Aug; RT4-035, RT4-036). Own tornado entry.", "clock", inp, "", 1)


# ------------------------------------------------------------------------------------------------------------------ 2. TAI-n
def named():
    for inp in sorted(set(INPUTS) | set(DC_JUDGE)):
        w = WEST.get(inp)
        wid = f"west.{w}.dc_share" if w else None
        if inp in DC_JUDGE:
            dc0, src0 = list(DC_JUDGE[inp]), f"the data-centre share of {inp}'s use, a grade-D judgement (the lead's call after the addendum audit)"
        elif wid and wid in DER.index:
            dc0, src0 = [float(x) for x in west_values(wid)], f"the model's {wid}"
        else:
            continue
        for tag, nm, lab in (("n", (0.6, 0.8, 0.95), "TAI-n: Nvidia, AMD, the five US hyperscalers, their tier-1 server ODMs and module "
                              "makers"), ("narrow", (0.3, 0.5, 0.7), "TAI-n-narrow: the chip firms and hyperscalers only")):
            for c in CTYS:
                dc, src = dc0, src0
                if inp == "optics_module" and c == "US":     # A-D4: one US data-centre share, the end-use row's
                    dc, src = [0.4, 0.6, 0.8], "the US end-use row's data-centre share (rc.enduse.optics_module.us.io_518200)"
                ab = ABROAD if c != "US" else (1.0, 1.0, 1.0)
                v = [round(a * b * f, 6) for a, b, f in zip(dc, nm, ab)]
                add(f"rc.named.{tag}.{inp}.{c.lower()}", "share", f"share of the input's use bought by the named buyers ({lab}) "
                    f"= data-centre share x the named firms' share" + (" x 0.5|0.75|1 outside the US" if c != "US" else "")
                    + ". Grade D. Own tornado entry.", "judgement", [], j(*map(g, v)),
                    f"New row; S4 gap 2 (main's reply 026), with the lead's calls after the addendum audit: under "
                    f"{lab.split(':')[0]} the cut lands on the named buyers' use, = {src} ({' | '.join(map(g, dc))}) x the named "
                    f"firms' share of data-centre use ({' | '.join(map(g, nm))}, a case assumption)"
                    + (f" x {' | '.join(map(g, ABROAD))} outside the US (the named firms are US firms and their ODMs; grade D)"
                       if c != "US" else "") + f": end by end {' | '.join(map(g, v))}. Written as a grade-D judgement because a "
                    "computed row cannot read a parameter. Own tornado entry.", "named", inp, c, 2)


# ------------------------------------------------------------------------------------------------------------------ 3. TAI-own
def own_abroad():
    for c in CTYS:
        add(f"rc.own_abroad.optics_module.{c.lower()}", "share", "TAI-own: share of Chinese-owned optical-module supply made in the "
            "parents' plants abroad (Innolight's offshore production share, 2025 to Q1 2026). Grade C at most; TAI-own is a lower "
            "bound.", "range_of_values", ["RT5b-009", "RT5b-010", "RT5b-001"],
            j("0.73", "0.7895", "0.849") | {"measures": ["RT5b-009", "RT5b-010"],
                                            "grade_cap": {"grade": "C", "reason": "one firm (Innolight, the largest Chinese module "
                                                          "maker) stands for every Chinese-owned module maker"}},
            "New row; S4 gap 3 (main's reply 026): the share of Chinese-owned optical-module supply made abroad (Thailand), "
            "reached only by TAI-own: Innolight's overseas share of transceiver production volume, 0.730 in 2025 (RT5b-009) and "
            "0.849 in Q1 2026 (RT5b-010); central the midpoint. One firm stands for all (capped C). TAI-own is a lower bound.",
            "own_abroad", "optics_module", c, 3)
        add(f"rc.own_abroad.pcb.{c.lower()}", "share", "TAI-own: share of Chinese-owned PCB supply made in the parents' plants "
            "abroad (Victory Giant's Thai plant at full ramp). Judgement on A evidence; TAI-own is a lower bound.", "judgement",
            ["RT5-021", "RT5-020", "P2b-B12"], j("0", "0.15", "0.5"),
            "New row; S4 gap 3: the share of Chinese-owned PCB supply made abroad: Victory Giant's Thai plant at full ramp is about "
            "0.15 of the group's capacity (RT5-021, A; the lead's reading 'about 0.15'); low 0 because the AI capacity there is "
            "still in customer certification (P2b-B12); high 0.5 because the majority of its boards are made in Huizhou (RT5-020). "
            "A judgement on A evidence (grade C). TAI-own is a lower bound.", "own_abroad", "pcb", c, 3)
        add(f"rc.own_abroad.power_supply.{c.lower()}", "share", "TAI-own: share of Chinese-owned power-supply supply made abroad. "
            "Grade D. Own tornado entry.", "judgement", [], j("0", "0.1", "0.3"),
            "New row; S4 gap 3: no record gives the share of Chinese-owned power-supply makers' output made abroad; 0 | 0.1 | 0.3 "
            "is the harvest builder's grade-D judgement (main's reply 026: power supplies grade D), with its own tornado entry. "
            "Every other input's TAI-own share is 0 (no row). TAI-own is a lower bound.", "own_abroad", "power_supply", c, 3)


# ------------------------------------------------------------------------------------------------------------------ 4. memory
def memory():
    from pipeline.derivations.register_new import source_derivation
    hh = H.set_index("param_id")

    def vals(pid):
        h = hh.loc[pid]
        d = h if h.source == "direct" else source_derivation(h.source)
        x = json.loads(d["args"] or "{}")
        if "value_central" in x:
            return [float(x["value_low"]), float(x["value_central"]), float(x["value_high"])]
        from pipeline.derivations.methods import call
        return [float(v) for v in west_ctx_call(d)]

    cm = {k: vals(f"rc.mem.china_share.{k}") for k in ("skhynix.dram", "skhynix.nand", "samsung.dram", "samsung.nand")}
    ex = vals("rc.mem.exported_share")
    # world supplier shares (revenue, 2Q26; RT6c-0xx claims as RT6c's verifier recomputed them): DRAM Samsung 0.394, SK hynix 0.249,
    # Micron 0.233, CXMT 0.095 (made wholly in China); NAND Samsung 0.293, SK hynix group 0.181 (Micron, Kioxia, SanDisk: no China fabs;
    # others 0.125, YMTC among them, not split: left out, flagged); market sizes DRAM USD 154.73bn, NAND 78.70bn (implied)
    S = dict(dram=dict(samsung=0.394, skhynix=0.249, cxmt=0.095), nand=dict(samsung=0.293, skhynix=0.181))
    YMTC = (0.0, 0.0625, 0.125)      # inside NAND's 'others (YMTC etc.) about 0.125' (RT6c's vector): 0, half, all of it
    W = dict(dram=154.73, nand=78.70)
    wd, wn = W["dram"] / (W["dram"] + W["nand"]), W["nand"] / (W["dram"] + W["nand"])
    out, parts = [], []
    for e in range(3):
        p = dict(samsung=(wd * S["dram"]["samsung"] * cm["samsung.dram"][e] + wn * S["nand"]["samsung"] * cm["samsung.nand"][e]) * ex[e],
                 skhynix=(wd * S["dram"]["skhynix"] * cm["skhynix.dram"][e] + wn * S["nand"]["skhynix"] * cm["skhynix.nand"][e]) * ex[e],
                 cxmt=wd * S["dram"]["cxmt"] * 1 * ex[e], ymtc=wn * YMTC[e] * 1 * ex[e])
        parts.append(p)
        out.append(round(sum(p.values()), 6))
    pc = parts[1]
    partxt = ", ".join(f"{k} {v:.4f}" for k, v in pc.items())
    ids = [i for i in ("RT6c-037", "RT6b-042", "RT6c-039", "RT6c-040", "RT6b-002", "RT6b-004", "RT6b-008", "RT6b-009", "RT6b-011",
                       "RT6c-008") if i in EVID]     # supplier shares (RT6c-037 notes, RT6b-042), China-made shares, the wafer flow
    for c in CTYS:
        add(f"rc.share.memory.{c.lower()}", "share", "memory's China share of supply = world supplier shares x China-made shares x "
            "exported share, the same for each buyer country. FLAG: WORLD_PATTERN. Grade D. Own tornado entry.", "judgement", ids,
            j(*map(g, out)),
            "New row; S4 gap 4 (main's reply 026): China's share of a country's memory supply = sum over firms of (world supplier "
            "share, revenue 2Q26, RT6c's vectors: DRAM Samsung 0.394, SK hynix 0.249, CXMT 0.095; NAND Samsung 0.293, SK hynix "
            "group 0.181) x (the share of the firm's output made in China: rc.mem.china_share.* rows, CXMT 1) x (the share of "
            "China-made output that leaves China: rc.mem.exported_share), DRAM and NAND weighted by market size (USD 154.73bn "
            f"and 78.70bn). End by end: {' | '.join(map(g, out))}. The same for each buyer country (no buyer split in the record), "
            "flagged. The two Chinese makers are treated alike (the lead's call after the addendum audit): CXMT (DRAM 0.095) and "
            "YMTC (NAND, inside 'others (YMTC etc.) about 0.125' of RT6c's vector: 0 | 0.0625 | 0.125) are wholly China-made and "
            f"exported at the same share as the Korean firms' Chinese plants. Each maker's part of the central: {partxt} (sum "
            f"{out[1]:g}). The central is not a measurement. Written as a grade-D judgement because a computed row cannot read the "
            "rc.mem parameters. Own tornado entry.", "share", "memory", c, 4)


def west_ctx_call(d):
    from pipeline.derivations.generate import load
    from pipeline.derivations.methods import call
    global _CTX
    if "_CTX" not in globals():
        _CTX = load()[2]
    return call(d["function"], _CTX, [x for x in d["evidence_ids"].split(";") if x], d["args"])


# ------------------------------------------------------------------------------------------------------------------ 5. upva
sys.path.insert(0, str(RD / "RT2b" / "build" / "scripts"))


def bea_tables():
    U = pd.read_csv(payload(CAP["bea_use"]), index_col=0)
    V = pd.read_csv(payload(CAP["bea_supply"]), index_col=0)
    U.index, U.columns, V.index, V.columns = U.index.astype(str), U.columns.astype(str), V.index.astype(str), V.columns.astype(str)
    ind = [c for c in U.columns if c in V.columns and not c.startswith(("T0", "F0", "F1", "M", "TRADE", "TRANS", "Tax", "Sub"))]
    ind = ind[:ind.index("T001")] if "T001" in ind else ind
    com = [r for r in U.index if r in V.index and not r.startswith(("T0", "V0", "VA"))]
    com = com[:com.index("T005")] if "T005" in com else com
    return U, V, ind, com


def upva_tables():
    out = []
    # US: BEA 2017 detail, industry-by-industry A = D B (market shares x use coefficients), all origins (no import matrix)
    U, V, ind, com = bea_tables()
    Um = U.loc[com, ind].fillna(0).to_numpy(float)
    Vm = V.loc[com, ind].fillna(0).to_numpy(float)
    gq = U.loc["T018", ind].to_numpy(float)
    va = U.loc["VABAS", ind].to_numpy(float)
    q = Vm.sum(axis=1)
    B = Um / np.where(gq > 0, gq, 1.0)
    D = (Vm / np.where(q > 0, q, 1.0)[:, None]).T
    L = np.linalg.inv(np.eye(len(ind)) - D @ B)
    v = np.where(gq > 0, va / np.where(gq > 0, gq, 1.0), 0.0)
    up = v @ L - v
    for k, c in enumerate(ind):
        out.append(dict(table="BEA2017_detail", year=2017, country="US", industry=c, v=v[k], upva=up[k], l_jj=L[k, k],
                        basis="all origins (no US import matrix in the record): imported inputs counted as US value added, an upper bound"))
    # JP: MIC 2020 basic table, A on 6-digit columns, domestic coefficients (I - M) A with m = imports / domestic demand (row)
    import xlsx_min
    jrows = list(xlsx_min.rows(str(payload(CAP["jp"]))))
    jcodes = jrows[1][2:]
    ncol = jcodes.index("700000")
    jc = jcodes[:ncol]
    body = {r[0]: r for r in jrows[3:] if r and r[0]}

    def jv(code, cols=None):
        r = body[code][2:] + [""] * (len(jcodes) - len(body[code][2:]))
        return np.array([float(x) if x not in ("", None) else 0.0 for x in r])

    endo = [k for k in body if k < "7000000"]
    pos = {c: i for i, c in enumerate(jc)}
    A6 = np.zeros((ncol, ncol))
    imp6, dd6 = np.zeros(ncol), np.zeros(ncol)
    ci, cd = jcodes.index("870000"), jcodes.index("790000")
    X = jv("9700000")[:ncol]
    SPLIT = {"4611001": ["461101", "461102", "461103"], "0172001": ["017201", "017202"]}   # A-E1: rows with no 6-digit column
    for k in endo:
        if k[:6] in pos:
            tg = [(pos[k[:6]], 1.0)]
        elif k in SPLIT:
            xs = np.array([X[pos[c]] for c in SPLIT[k]])
            tg = [(pos[c], w) for c, w in zip(SPLIT[k], xs / xs.sum())]
        else:
            continue
        r = jv(k)
        for p_, w in tg:
            A6[p_] += w * r[:ncol]
            imp6[p_] += -w * r[ci]
            dd6[p_] += w * r[cd]
    VA = jv("9600000")[:ncol]
    A6 = A6 / np.where(X > 0, X, 1.0)
    m = np.clip(np.where(dd6 > 0, imp6 / np.where(dd6 > 0, dd6, 1.0), 0.0), 0, 1)
    L = np.linalg.inv(np.eye(ncol) - (np.eye(ncol) - np.diag(m)) @ A6)
    v = np.where(X > 0, VA / np.where(X > 0, X, 1.0), 0.0)
    up = v @ L - v
    for k, c in enumerate(jc):
        out.append(dict(table="JP2020_basic", year=2020, country="JP", industry=c, v=v[k], upva=up[k], l_jj=L[k, k],
                        basis="domestic: MIC's competitive-import inverse [I - (I - M)A]^-1, m = imports / domestic demand by row; "
                              "row 4611001 (electricity) spread over columns 461101-461103 and 0172001 over 017201-017202 by output"))
    # NL, KR, TW: ICIO 2023, 2019, the country's domestic block
    with zipfile.ZipFile(payload(CAP["icio"])) as z:
        df = pd.read_csv(io.BytesIO(z.read("2019_SML.csv")), index_col=0)
    for c2, c3 in (("NL", "NLD"), ("KR", "KOR"), ("TW", "TWN")):
        ind_ = [r for r in df.index if r.startswith(c3 + "_")]
        Z = df.loc[ind_, ind_].to_numpy(float)
        Xc = df.loc["OUT", ind_].to_numpy(float)
        VAc = df.loc["VA", ind_].to_numpy(float)
        A = Z / np.where(Xc > 0, Xc, 1.0)
        L = np.linalg.inv(np.eye(len(ind_)) - A)
        v = np.where(Xc > 0, VAc / np.where(Xc > 0, Xc, 1.0), 0.0)
        up = v @ L - v
        for k, r in enumerate(ind_):
            out.append(dict(table="ICIO2023", year=2019, country=c2, industry=r.split("_", 1)[1], v=v[k], upva=up[k], l_jj=L[k, k],
                            basis="domestic block of the ICIO (the country's own industries)"))
    # USA block of the ICIO: domestic upva and all-origin upva per ICIO industry, and their ratio (A-E3; the lead's call)
    ind_ = [r for r in df.index if r.startswith("USA_")]
    secs = [r.split("_", 1)[1] for r in ind_]
    allrows = [r for r in df.index if "_" in r and r.split("_", 1)[1] in secs and r not in ("OUT", "VA")]
    Xu = df.loc["OUT", ind_].to_numpy(float)
    VAu = df.loc["VA", ind_].to_numpy(float)
    vu = np.where(Xu > 0, VAu / np.where(Xu > 0, Xu, 1.0), 0.0)
    Zd = df.loc[ind_, ind_].to_numpy(float)
    Za = np.zeros_like(Zd)
    for r in allrows:
        Za[secs.index(r.split("_", 1)[1])] += df.loc[r, ind_].to_numpy(float)
    ud = vu @ np.linalg.inv(np.eye(len(ind_)) - Zd / np.where(Xu > 0, Xu, 1.0)) - vu
    ua = vu @ np.linalg.inv(np.eye(len(ind_)) - Za / np.where(Xu > 0, Xu, 1.0)) - vu
    R = pd.DataFrame(dict(icio_industry=secs, upva_domestic=[f"{x:.6g}" for x in ud], upva_all_origins=[f"{x:.6g}" for x in ua],
                          ratio=[f"{(a / b if b > 0 else 1.0):.6g}" for a, b in zip(ud, ua)]))
    R.to_csv(BUILD / "us_import_ratio.csv", index=False, lineterminator="\n")
    T = pd.DataFrame(out)
    T["v"], T["upva"], T["l_jj"] = T.v.map(lambda x: f"{x:.6g}"), T.upva.map(lambda x: f"{x:.6g}"), T.l_jj.map(lambda x: f"{x:.6g}")
    return T


def upva(lead):
    BUILD.mkdir(parents=True, exist_ok=True)
    T = upva_tables()
    T.to_csv(BUILD / "upva.csv", index=False, lineterminator="\n")
    lines = (BUILD / "upva.csv").read_text().splitlines()
    T["line"] = lines[1:]
    key = {(r.country, r.industry.lower()): r for r in T.itertuples()}
    used = sorted({(p.split(".")[2], p.split(".")[3]) for p in H.param_id if p.startswith("rc.vago.")})
    missing = []
    title = {"BEA2017_detail": "BEA 2017 detail supply and use tables (US EPA flowsa copy; captures C-22d497e3957a9afa, "
                               "C-63fad0b641701a8b)",
             "JP2020_basic": "Japan (MIC) 2020 input-output table, basic classification (capture C-3a1a2e33b8d59f88)",
             "ICIO2023": "OECD Inter-Country Input-Output tables, 2023 edition, small format, 2019 (capture C-35e3135d4832cf5c)"}
    sys.path.insert(0, str(RD / "RT2b" / "build" / "scripts"))
    R = rd(BUILD / "us_import_ratio.csv")
    Rl = (BUILD / "us_import_ratio.csv").read_text().splitlines()[1:]
    ratio_claim = {}

    def bea_to_icio(code):
        src = (RD / "RT2b" / "build" / "scripts" / "rt2b_mapping.py").read_text()
        blk = src[src.index("BEA_ICIO_PREFIX = ["):src.index("def bea_to_icio")]
        ns = {}
        exec(blk, ns)      # the prefix table only (a literal list), not the script
        for p_, c_ in ns["BEA_ICIO_PREFIX"]:
            if code.upper().startswith(p_):
                return c_
        return None

    for cl, ind in used:
        r = key.get((cl.upper(), ind))
        if r is None:
            missing.append((cl, ind))
            continue
        cid = lead.add(quantity=f"Upstream value added per unit of gross output, {r.table} industry {r.industry}, {r.year}",
                       item=f"{r.country}, industry {r.industry}", value=r.upva, unit="share", uncertainty_type="point", as_of=str(r.year),
                       source_title=title[r.table], url="local:docs/hillclimb/rederive/S3/build/out/upva.csv", date="2026-11-17",
                       page_or_figure=f"upva.csv: table {r.table}, country {r.country}, industry {r.industry}; column upva", quote=r.line,
                       source_type="official statistics (computed)", provenance="official", grade="A",
                       derivation=f"upva_j = sum_i v_i L_ij - v_j, v = value added / gross output, L the Leontief inverse of the "
                                  f"{r.table} {r.year} table ({r.basis}); computed by build_s4add.py (upva_tables) from the capture's bytes.",
                       notes="S3L claim for the S4 addendum (S4 gap 5): the supplier-chain line's coefficient.")
        if cl == "us":      # A-E3: scale the all-origin US figure by the ICIO USA block's domestic / all-origin ratio
            ic = bea_to_icio(r.industry)
            k = R.index[R.icio_industry == ic][0]
            rr = R.loc[k]
            if ic not in ratio_claim:
                ratio_claim[ic] = lead.add(
                    quantity=f"Ratio of domestic to all-origin upstream value added per unit of gross output, ICIO 2019 USA block, "
                             f"industry {ic}", item=f"US, ICIO industry {ic}", value=rr.ratio, unit="ratio", uncertainty_type="point",
                    as_of="2019", source_title=title["ICIO2023"], url="local:docs/hillclimb/rederive/S3/build/out/us_import_ratio.csv",
                    date="2026-11-17", page_or_figure=f"us_import_ratio.csv: icio_industry {ic}; column ratio", quote=Rl[k],
                    source_type="official statistics (computed)", provenance="official", grade="A",
                    derivation="ratio = upva_domestic / upva_all_origins for the USA block of the ICIO 2019: domestic uses the USA "
                               "rows only, all-origin sums every origin's rows of the same industry; upva = v L - v with v the USA "
                               "VA/GO ratio; computed by build_s4add.py from the capture's bytes.",
                    notes="S3L claim for the S4 addendum, after its audit (A-E3): scales the BEA all-origin upva to a domestic basis.")
            u_ = float(r.upva)
            val = round(u_ * float(rr.ratio), 6)
            add(f"rc.upva.{cl}.{ind}", "ratio", f"upstream value added per unit of the industry's gross output (BEA 2017 all-origin "
                f"figure x the ICIO USA domestic/all-origin ratio for {ic}). FLAG: SCALED_TO_DOMESTIC. Grade C at most.", "computed",
                [cid, ratio_claim[ic]],
                {"inputs": {"u": [cid, r.upva], "r": [ratio_claim[ic], rr.ratio]},
                 "formula": {"low": "", "central": "round(u * r, 6)", "high": ""}, "value_low": "", "value_central": g(val),
                 "value_high": "", "grade_cap": {"grade": "C", "reason": "the BEA all-origin figure is scaled to a domestic basis by "
                                                 "the ICIO USA block's ratio for the whole ICIO industry, not the BEA industry"}},
                f"New row; S4 gap 5, as corrected after the addendum audit (A-E3; the lead's call): the BEA 2017 all-origin upstream "
                f"value added ({cid}: {r.upva}) counts imported inputs as US value added, so it is scaled by the ICIO 2019 USA "
                f"block's ratio of domestic to all-origin upstream value added for the matching ICIO industry {ic} ({ratio_claim[ic]}: "
                f"{rr.ratio}): {g(val)}. Capped at grade C, flagged. Reported as its own line, never added to the headline.",
                "upva", "", "US", 5)
            continue
        add(f"rc.upva.{cl}.{ind}", "ratio", f"upstream value added per unit of the industry's gross output ({r.table} {r.year}; "
            f"{r.basis.split(':')[0]}).", "adopt_claim", [cid], {},
            f"New row; S4 gap 5 (main's reply 026): the supplier chain's upstream value added lost per unit of the industry's lost "
            f"gross output, sum_i v_i L_ij - v_j from the {r.table} {r.year} Leontief inverse ({r.basis}), as {cid} states it. "
            "Reported as its own line, never added to the headline.", "upva", "", cl.upper(), 5)
    return missing


# ------------------------------------------------------------------------------------------------------------------ 6. capg level
GOODS = {"transformer": ("335311", "3311021", "C27", "RT2b-115"), "switchgear": ("335313", "3311031", "C27", "RT2b-116"),
         "hv_cable": ("335920", "", "C27", "RT2b-117"), "genset": ("335312", "3311011", "C27", "RT2b-118"),
         "turbine": ("333611", "2911021", "C28", "RT2b-119"), "chiller": ("333415", "2914011", "C28", "RT2b-120"),
         "storage_cell": ("335911", "", "C27", "RT2b-121"), "tool": ("333242", "3017011", "C28", "RT2b-122")}


def fmtl(x: float) -> str:
    return f"{x:.0f}" if abs(x) >= 1e5 else f"{x:.6g}"


def capg_level(lead):
    import xlsx_min
    U, V, ind, com = bea_tables()
    f02 = U["F02E00"].fillna(0).astype(float) if "F02E00" in U.columns else None
    jrows = list(xlsx_min.rows(str(payload(CAP["jp"]))))
    jcodes = jrows[1][2:]
    jpriv = jcodes.index("751100")
    body = {r[0]: r for r in jrows[3:] if r and r[0]}
    with zipfile.ZipFile(payload(CAP["icio"])) as z:
        df = pd.read_csv(io.BytesIO(z.read("2019_SML.csv")), index_col=0)
    # US share of each good within its ICIO row, from BEA F02E00 (commodities 335* -> C27, 333* -> C28)
    row_tot = {"C27": float(f02[[c for c in com if c.startswith("335")]].sum()), "C28": float(f02[[c for c in com if c.startswith("333")]].sum())}
    out = []
    for good, (bea, mic, icio, rt2b) in GOODS.items():
        out.append(dict(good=good, country="US", table="BEA2017_detail", year=2017, row=bea, level=fmtl(float(f02[bea])),
                        unit="USD mn", basis="BEA F02E00 (private fixed investment in equipment), the good's commodity row", claim=rt2b))
        if mic:
            r = body[mic]
            val = float(r[2 + jpriv]) if 2 + jpriv < len(r) and r[2 + jpriv] not in ("", None) else 0.0
            out.append(dict(good=good, country="JP", table="JP2020_basic", year=2020, row=mic, level=fmtl(val), unit="JPY mn",
                            basis="MIC column 751100 (domestic gross fixed capital formation, private), the good's row", claim=""))
        share = float(f02[bea]) / row_tot[icio]
        for c2, c3 in (("NL", "NLD"), ("KR", "KOR"), ("TW", "TWN")):
            rws = [r for r in df.index if r.endswith("_" + icio) and "_" in r]
            gf = float(df.loc[rws, f"{c3}_GFCF"].sum())
            out.append(dict(good=good, country=c2, table="ICIO2023", year=2019, row=icio, level=fmtl(gf * share), unit="USD mn",
                            basis=f"ICIO 2019 GFCF of row {icio} from all origins ({gf:.6g}) x the US share of the good in the row's "
                                  f"private equipment investment (BEA 2017 F02E00: {float(f02[bea]):.6g} / {row_tot[icio]:.6g} = "
                                  f"{share:.6g}); FLAG: ROW_WIDER, US_PATTERN; GFCF includes public investment", claim=""))
    T = pd.DataFrame(out)
    T.to_csv(BUILD / "capg_level.csv", index=False, lineterminator="\n")
    lines = (BUILD / "capg_level.csv").read_text().splitlines()
    T["line"] = lines[1:]
    for r in T.itertuples():
        cid = r.claim if r.claim else lead.add(
            quantity=f"Private fixed investment in {r.good} (capital good), {r.country}, {r.table} {r.year}", item=f"{r.country}, {r.good}",
            value=r.level, unit=r.unit, uncertainty_type="point", as_of=str(r.year),
            source_title=("Japan (MIC) 2020 input-output table, basic classification (capture C-3a1a2e33b8d59f88)" if r.country == "JP"
                          else "OECD ICIO 2023, small format, 2019 (C-35e3135d4832cf5c) and BEA 2017 detail use table (C-22d497e3957a9afa)"),
            url="local:docs/hillclimb/rederive/S3/build/out/capg_level.csv", date="2026-11-17",
            page_or_figure=f"capg_level.csv: good {r.good}, country {r.country}; column level", quote=r.line,
            source_type="official statistics (computed)", provenance="official", grade="A" if r.country == "JP" else "C",
            derivation=f"{r.basis}; computed by build_s4add.py (capg_level) from the captures' bytes.",
            notes="S3L claim for the S4 addendum (S4 gap 6).")
        flag = r.country in ("NL", "KR", "TW")
        add(f"rc.capg_level.{r.good}.{r.country.lower()}", f"{r.unit}, {r.year}", f"capital goods: the year's private fixed "
            f"investment in {r.good} ({r.basis.split(';')[0]})" + ("; FLAG ROW_WIDER, US_PATTERN" if flag else ""), "adopt_claim",
            [cid], {"grade_cap": {"grade": "C", "reason": "the ICIO row is wider than the good; the good's part is the US pattern"}}
            if flag else {},
            f"New row; S4 gap 6 (main's reply 026): the level of the year's private fixed investment in the good, from its final-"
            f"demand column ({r.basis}), as {cid} states it; the capg rows allocate it to purchasing sectors, and its delay is "
            "valued as delayed investment on its own line." + (" Grade C: an ICIO row stands in for the good, split by the US pattern."
                                                                if flag else ""), "capg_level", r.good, r.country, 6)


# ------------------------------------------------------------------------------------------------------------------ 7. backtests
def backtests():
    add("rc.bt.rb2.depth", "share", "RB2 replay: depth at China's border, terbium oxide to Japan, Jan-Sep 2026 (RT9).", "adopt_claim",
        ["RT9-022"], {}, "New row; S4 gap 7 (main's reply 026): RB2's own depth for its replay, adopted from RT9-022 (A): the share of "
        "China's terbium-oxide exports to Japan missing in Jan-Sep 2026 against Jan-Nov 2025, 0.95 | 0.997 | 1.", "bt", "re_tb", "JP", 7)
    for mat, cid in (("gallium", "RT9-062"), ("germanium", "RT9-063")):
        add(f"rc.bt.rb4.depth.{mat}", "share", f"RB4 replay: depth at China's border, {mat} exports, all destinations (RT9).",
            "adopt_claim", [cid], {}, f"New row; S4 gap 7: RB4's own depth for its replay, adopted from {cid} (A). RB4's reading of the "
            "bar (main's reply 026, frozen): the zero/ceiling branch on recorded output loss as a share of one year's US gallium use "
            "(ceiling 0.096); arrival depth and prices are reported beside, not counted.", "bt", mat, "", 7)
    add("rc.bt.rb3.nexperia_share_of_discretes", "share", "RB3 replay: Nexperia's share of the users' discrete-chip supply (not on "
        "record). Grade D. Own tornado entry.", "judgement", ["RT9-035"], j("0.2", "0.4", "0.7"),
        "New row; S4 gap 7 (main's reply 026): the replay must not apply the 0.7 of Nexperia's shipments halted (RT9-035) to the "
        "whole Chinese share of the users' discrete supply; Nexperia's share of that supply is not on record, 0.2 | 0.4 | 0.7, "
        "grade D, own tornado entry.", "bt", "legacy_chips", "", 7)


# ------------------------------------------------------------------------------------------------------------------ main
def main():
    global EVID
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    EVID = set(rd(ROOT / "evidence" / "tables" / "evidence.csv").evidence_id)
    lead = Lead()
    clocks()
    named()
    own_abroad()
    memory()
    missing = upva(lead)
    capg_level(lead)
    backtests()
    Hh = pd.DataFrame(rows)[HCOLS]
    assert not Hh.param_id.duplicated().any() and not set(Hh.param_id) & set(H.param_id)
    Hh.to_csv(OUT / "harvest_s4add.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    pd.DataFrame(idmap).to_csv(OUT / "id_map_s4add.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    pd.DataFrame(lead.rows)[TEMPLATE].to_csv(OUT / "lead_claims_s4add.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    # evaluation and grade list
    from pipeline.derivations.apply_rederive import method_label
    from pipeline.derivations.generate import load
    from pipeline.derivations.grades import grade_of
    from pipeline.derivations.methods import call
    _, _, ctx = load()
    for f in ("lead_claims.csv", "lead_claims_s4add.csv"):
        for r in rd(OUT / f).to_dict("records"):
            ctx.evidence.setdefault(r["claim_id"], dict(fields=r, grade=r["grade"]))
    grades = {k: v.get("grade", "") for k, v in ctx.evidence.items()}
    fails, gd = [], []
    IM = pd.DataFrame(idmap).set_index("param_id")
    for h in Hh.to_dict("records"):
        ids = [x for x in h["evidence_ids"].split(";") if x]
        try:
            lo, c, hi = call(h["function"], ctx, ids, h["args"])
        except Exception as e:  # noqa: BLE001
            fails.append((h["param_id"], str(e)[:200]))
            continue
        gr = grade_of(method_label(h["method"], h["function"]), ";".join(ids), grades, h["note"], h["args"])
        if gr in ("D", "none"):
            m = IM.loc[h["param_id"]]
            gd.append(dict(param_id=h["param_id"], family=m.family, input=m.input, country=m.country, low=lo, central=c, high=hi,
                           grade=gr, note=h["note"][:300], tornado_entry=f"own entry: {h['param_id']} from {lo or c} to {hi or c} (central {c})"))
    pd.DataFrame(gd).to_csv(OUT / "grade_d_rows_s4add.csv", index=False, quoting=csv.QUOTE_ALL, lineterminator="\n")
    fam = pd.DataFrame(idmap).family.value_counts().to_dict()
    print(json.dumps(dict(rows=len(Hh), by_family=fam, lead_claims=len(lead.rows), grade_d=len(gd), upva_missing=missing[:10],
                          n_upva_missing=len(missing)), indent=1))
    print(f"check: {len(Hh) - len(fails)} rows evaluate, {len(fails)} fail")
    for f in fails[:20]:
        print("  FAIL", *f)


if __name__ == "__main__":
    main()
