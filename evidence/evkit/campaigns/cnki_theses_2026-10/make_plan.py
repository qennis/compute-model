"""Builds this campaign's pre-registered plan from the parameter tables (run once, before registration; kept so the plan
can be rebuilt and checked). Writes query_params.json (each query with the parameters it is for and its page cap) and
plan.json (evkit's plan, naming the sha256 of query_params.json and of brief.md, so neither can change after
registration without the run refusing). Reads params/*.csv; changes nothing in them.

  .venv/bin/python evidence/evkit/campaigns/cnki_theses_2026-10/make_plan.py
"""

from __future__ import annotations

import glob
import hashlib
import json
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]

t = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in sorted(glob.glob(str(ROOT / "params" / "*.csv")))], ignore_index=True)
t = t[t.columns.intersection(["param", "value_low", "value_central", "value_high", "unit"])].drop_duplicates("param")
t = t[t.param != ""].set_index("param")


def pick(rx: str) -> list[str]:
    """Rows matching rx that are drawn (low and high given; levers, part counts and fixed values are not researchable)."""
    return [p for p in t.index if re.fullmatch(rx, p) and t.loc[p, "value_low"] not in ("", "-") and t.loc[p, "value_high"] not in ("", "-")]


RECAL = pick(r"svc\.scanner\.[a-z_]+\.recal")
DRIFT = pick(r"svc\.scanner_q1\.[a-z_]+\.drift_q")
LIGHT = pick(r"litho\.light_src\.[a-z_0-9]+")
ESC = pick(r"etch\.esc\.[a-z_0-9]+")
REALLOC = pick(r"realloc\.[a-z_]+\.reach(?:\..+)?")
STOCK = ["stock.cover_months"]
HEAD = pick(r"hbm_(?:tsv|thin|bond|depo|metro)\.headroom") + pick(r"hbm\.backend_headroom")
ALL = RECAL + DRIFT + LIGHT + ESC + REALLOC + STOCK + HEAD


def sub(group: list[str], *names: str) -> list[str]:
    """The parameters in group whose last name part (the one before .recal / .drift_q) is one of names."""
    return [p for p in group if p.split(".")[-2 if p.endswith((".recal", ".drift_q")) else -1] in names]


def light(*names: str) -> list[str]:
    """The litho.light_src.<name> parameters that exist, for the given names."""
    return [f"litho.light_src.{n}" for n in names if f"litho.light_src.{n}" in LIGHT]


def esc(*names: str) -> list[str]:
    """The etch.esc.<name> parameters that exist, for the given names."""
    return [f"etch.esc.{n}" for n in names if f"etch.esc.{n}" in ESC]


# the owner's starting terms (T) and the researcher's plan-time synonyms (R), each with the parameters it is for
TERMS = [
    ("T01", "光刻机 维护", RECAL + DRIFT, True),
    ("T02", "光刻机 保养", RECAL + DRIFT + light("mean_yr", "k"), True),
    ("T03", "光刻机 故障", RECAL + DRIFT + light("mean_yr", "k"), True),
    (
        "T04",
        "套刻 稳定性",
        sub(DRIFT, "alignment", "grid", "table", "matching", "matching_up", "level", "lens_ageing", "lens_heating", "lens_heating_up", "reticle", "clamp")
        + sub(RECAL, "stages", "sensors", "calibration", "lens"),
        True,
    ),
    (
        "T05",
        "焦面 漂移",
        sub(DRIFT, "level", "lens_heating", "lens_heating_up", "lens_ageing", "table", "immersion", "immersion_up")
        + sub(RECAL, "lens", "sensors", "immersion"),
        True,
    ),
    ("T06", "准分子激光 腔体 寿命", LIGHT + sub(DRIFT, "light_source", "bandwidth", "dose") + sub(RECAL, "light_source", "bandwidth"), True),
    (
        "T07",
        "备件 国产化",
        STOCK
        + light("dom_share_end", "dom_start_yr", "dom_end_yr", "alpha", "delta_q", "cover_scale", "r", "r_keep")
        + esc("dom_share0", "dom_share_end", "dom_start_yr", "dom_end_yr", "alpha", "delta_q", "cover_scale", "r", "r_keep"),
        False,
    ),
    ("T08", "设备 MTBF", light("mean_yr", "k") + esc("mean_yr", "k") + DRIFT, False),
    ("T09", "设备 MTTR", light("omega_q", "r") + esc("omega_q", "r") + RECAL, False),
    ("T10", "设备 OEE", DRIFT + HEAD + REALLOC, False),
    ("T11", "静电卡盘 寿命", ESC, True),
    ("T12", "刻蚀机 维护", esc("mean_yr", "k", "r", "omega_q", "pi", "cover_scale", "r_keep") + [p for p in REALLOC if p.endswith(".etch")], True),
    ("T13", "TSV 减薄 键合 产能", HEAD + [p for p in REALLOC if ".b21." in p or p.endswith(".hbm")], True),
]
QUALIFIER = {"T07": "半导体", "T08": "晶圆", "T09": "晶圆", "T10": "晶圆"}  # term-only form of a generic term
RESEARCHER_TERMS = [
    ("R01", "静电吸盘 寿命", ESC),  # the other common name of an ESC
    ("R02", "光刻机 校准", RECAL),
    ("R03", "机台 搬迁 晶圆", REALLOC),
    ("R04", "备件 库存 半导体", STOCK + light("cover_scale", "pi") + esc("cover_scale", "pi")),
    ("R05", "准分子激光器 寿命", LIGHT),
]
FABS = ["中芯国际", "华虹", "华力", "长江存储", "长鑫", "晶合", "鹏新旭", "鹏芯微", "昇维旭", "芯恩", "新凯来"]
ENGINES = ["cnki", "wanfang"]

queries = []
for eng in ENGINES:
    for tid, term, params, _semi in TERMS:
        for fab in FABS:
            queries.append({"engine": eng, "text": f"{term} {fab}", "term_id": tid, "fab": fab, "params": params, "max_pages": 2})
    for tid, term, params, semi in TERMS:
        text = term if semi else f"{term} {QUALIFIER[tid]}"
        queries.append({"engine": eng, "text": text, "term_id": tid, "fab": "", "params": params, "max_pages": 5})
    for tid, term, params in RESEARCHER_TERMS:
        queries.append({"engine": eng, "text": term, "term_id": tid, "fab": "", "params": params, "max_pages": 5})
assert len({(q["engine"], q["text"]) for q in queries}) == len(queries)
assert all(set(q["params"]) <= set(ALL) and q["params"] for q in queries)
qp = json.dumps({"campaign": "cnki_theses_2026-10", "queries": queries}, ensure_ascii=False, indent=1).encode()
(HERE / "query_params.json").write_bytes(qp)
qp_sha = hashlib.sha256(qp).hexdigest()
brief_sha = hashlib.sha256((HERE / "brief.md").read_bytes()).hexdigest()


def cur(p: str) -> str:
    """A parameter's current low | central | high and unit, as one string."""
    r = t.loc[p]
    return f"{r.value_low} | {r.value_central} | {r.value_high} {r.get('unit', '')}".strip()


plan = {
    "parameter": ",".join(ALL),
    "current": {p: cur(p) for p in ALL},
    "narrows_if": (
        "A master's or doctoral thesis (CNKI CMFD/CDFD, Wanfang 学位) by an engineer at SMIC, Hua Hong/Huali, YMTC, CXMT, Nexchip "
        "or a Huawei-linked fab (鹏新旭, 鹏芯微, 昇维旭, 芯恩; 新凯来 as servicer) that reports, from the fab's own records with "
        "dates: (scanner service) the share of drift-related downtime or excursions the fab corrects without the OEM, or "
        "recalibration intervals and what they restore (svc.scanner.*.recal); drift per quarter of overlay, focus, dose, "
        "bandwidth, matching or uptime left uncorrected (svc.scanner_q1.*.drift_q); (light source) excimer chamber or module "
        "life in pulses or months with the fab's pulse rate, failure-time spread, repair share and turnaround, spares held "
        "and pooling, domestic source dates (litho.light_src.*); (ESC) chuck life in RF hours or months, failure modes and "
        "their spread, refurbishment share and turnaround, spares policy, domestic supply (etch.esc.*); months of spares "
        "held, safety-stock rules (stock.cover_months, *.cover_scale); tools, parts or service moved between lines or fabs "
        "and how much (realloc.*.reach); TSV/thinning/bonding/deposition/metrology step capacity or OEE relative to each "
        "other on an HBM or advanced-packaging line (hbm_*.headroom, hbm.backend_headroom). A thesis is the author's own "
        "account of the fab's data (verifier's grade, normally B: method stated, direct access; C if the fab is anonymised "
        "and cannot be placed). Point margins (pre-registered): a single fab's measured part life or repair turnaround stands "
        "for the fleet only roughly, so +/-25% (etch.esc.mean_yr, litho.light_src.mean_yr, etch.esc.omega_q, "
        "litho.light_src.omega_q); one fab's stock cover likewise +/-25% (stock.cover_months). Query -> parameter map: "
        f"query_params.json (sha256 {qp_sha}); protocol, screen and stop rule: brief.md (sha256 {brief_sha})."
    ),
    "widens_if": (
        "The same records showing values outside the current ranges (shorter or longer part lives, faster drift, lower "
        "in-house correction, more or fewer months of spares, a different tightest HBM step), fabs differing widely from "
        "each other, or theses showing the parameter is mis-defined (e.g. recalibration that needs OEM software keys, so "
        "'recal' is not one share; ESCs refurbished, not replaced). Theses from foreign-owned fabs in China (Samsung Xi'an, "
        "SK hynix Wuxi, TSMC Nanjing) and pre-2022 theses give OEM-serviced baselines, not post-cut values: filed with that "
        "difference stated in `quantity`. Absence of any thesis on a term x fab is recorded as a zero-hit query for its "
        "parameters."
    ),
    "queries": [f"{q['engine']}: {q['text']}" for q in queries],
    "source_classes": [
        "CNKI 中国优秀硕士学位论文全文数据库 (CMFD) and 中国博士学位论文全文数据库 (CDFD) only, through Quinn's library login "
        "(persistent browser profile; evkit theses connector)",
        "Wanfang 中国学位论文全文数据库 only, the same way",
        f"protocol: brief.md sha256={brief_sha}",
        f"query map: query_params.json sha256={qp_sha}",
    ],
    "stop_rule": (
        "Run every planned query and every logged added term on both engines to its page cap (2 pages for term x fab, 5 for "
        "term alone), unless halted. Stop the campaign (evkit stop) when (a) all have run, or (b) after at least 80 queries "
        "in total, 40 consecutive queries have brought no new thesis screened A or B (`evkit theses status` counts it), or "
        "(c) 1,600 requests in total (about 7 hours at 10-20 s). Full texts: theses screened A or B only (C only with a "
        "reason logged before the download), at most 10 per run and 60 in all. A CAPTCHA, login wall, rate limit, quota, "
        "robots refusal or unreadable page halts the run (not the campaign) until Quinn acknowledges it."
    ),
    "point_margins": {
        "etch.esc.mean_yr": 0.25,
        "litho.light_src.mean_yr": 0.25,
        "etch.esc.omega_q": 0.25,
        "litho.light_src.omega_q": 0.25,
        "stock.cover_months": 0.25,
    },
}
(HERE / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1))
by_eng = {e: sum(q["engine"] == e for q in queries) for e in ENGINES}
print(
    f"{len(ALL)} parameters ({len(RECAL)} recal, {len(DRIFT)} drift, {len(LIGHT)} light source, {len(ESC)} ESC, "
    f"{len(REALLOC)} reallocation, {len(STOCK)} stock, {len(HEAD)} headroom); {len(queries)} queries {by_eng}; "
    f"query map {qp_sha[:16]}; brief {brief_sha[:16]}"
)
