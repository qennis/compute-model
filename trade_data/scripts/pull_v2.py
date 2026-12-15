"""v2 Comtrade tariff-line pull (corpus agent TR, 2026-10-26): China as reporter for every code family, and the monthly
mirror reporters (Korea, Singapore, Malaysia) against China and Hong Kong.

- Families: codes_v2.families() (the GACC request table + every code in HS_MAPPING.md).
- Nothing already in raw/trade/ (the v1 pull, pull.jobs()) is fetched again: the planner works at the grain
  (freq, reporter, flow, partner, period, code prefix) and skips every cell a stored v1 response covers. The clean table
  reads those v1 files alongside the new ones.
- New responses go to raw/trade_v2/comtrade_tl/ (gzip'd), one manifest row each (raw/manifests/trade_v2.csv).
- Record cap: a response with >= CAP rows is kept (the raw layer is append-only) but marked truncated and its job split
  (periods first, then codes). Quota: on repeated 429/quota replies the run stops, writes where it stopped to
  raw/trade_v2/comtrade_state.json and exits; rerunning resumes (the cache is the checkpoint).

Run from trade_data/scripts:  nice -n 15 python pull_v2.py [plan|run|tidy] [--max-calls N]
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import sys
from dataclasses import dataclass

import codes_v2
import pandas as pd
from common import CLEAN_V2, RAW, RAW_V2, QuotaExhausted, cache_path, cache_path_v2, cached_get_v2, comtrade_key, wait_for_load

API = "comtrade_tl"
TL = "https://comtradeapi.un.org/data/v1/getTariffline/C/{freq}/HS"
DA = "https://comtradeapi.un.org/data/v1/getDATariffline/C/{freq}/HS"
CAP = 100_000
STATE = RAW_V2 / "comtrade_state.json"

CHN, HKG = 156, 344
MIRROR = {"KOR": 410, "SGP": 702, "MYS": 458}
# last monthly period per reporter, from the data-availability endpoint on 2026-10-26 (refreshed by `last_period`)
LAST_FALLBACK = {156: "202412", 410: "202512", 702: "202603", 458: "202608"}
CHINA_MONTHS = ("201901", "202412")
CHINA_YEARS = [str(y) for y in range(2019, 2026)]
MIRROR_START = "201901"
PER_CALL_MONTHS = 12
BATCH = 10             # calls between load checks
MIRROR_GROUP = 40      # partner-restricted mirror calls are small
GROUP = {("M", "M"): 14, ("M", "X"): 9, ("A", "M"): 9, ("A", "X"): 6}   # prefixes per call, by (freq, flow)


@dataclass(frozen=True)
class Job:
    freq: str
    periods: tuple[str, ...]
    reporter: int
    codes: tuple[str, ...]
    flow: str
    partner: str | None    # "156", "156,344" or None (all partners)
    block: str             # e.g. "china_reported", "mirror"

    def params(self) -> dict:
        p = dict(reporterCode=self.reporter, period=",".join(self.periods), cmdCode=",".join(self.codes),
                 flowCode=self.flow, partnerCode=self.partner, includeDesc="true")
        return {k: v for k, v in p.items() if v is not None}

    def cache_params(self) -> dict:
        return {"kind": "tl", "url": f"{self.freq}/HS", **self.params()}

    def path(self):
        return cache_path_v2(API, self.cache_params())


def months(start: str, end: str) -> list[str]:
    out, (y, m) = [], (int(start[:4]), int(start[4:]))
    while f"{y}{m:02d}" <= end:
        out.append(f"{y}{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def chunks(xs, n):
    xs = list(xs)
    return [xs[i:i + n] for i in range(0, len(xs), n)]


# ---------------------------------------------------------------- v1 coverage (read-only use of raw/trade)
def v1_cells() -> tuple[set, dict]:
    """Cells (freq, reporter, flow, partner, period, code) answered by a stored v1 response, and cell -> v1 file."""
    sys.path.insert(0, str(RAW.parents[1] / "trade_data" / "scripts"))
    import pull  # v1 planner; importing it has no network side effects
    cells, files = set(), {}
    for freq, per, rep, codes, flow, partner in pull.jobs():
        p = {k: v for k, v in dict(reporterCode=rep, period=per, cmdCode=codes, flowCode=flow, partnerCode=partner,
                                   includeDesc="true").items() if v is not None}
        f = cache_path("comtrade_tl", {"kind": "tl", "url": f"{freq}/HS", **p})
        if not f.exists():
            continue
        for fl in flow.split(","):
            for period in per.split(","):
                for c in codes.split(","):
                    key = (freq, rep, fl, partner, period, c)
                    cells.add(key)
                    files.setdefault(key, f)
    return cells, files


def covered(cells: set, freq, rep, flow, partner, period, prefix) -> bool:
    """A cell is covered if a v1 response for the same freq/reporter/flow/period, all partners or this partner, asked for
    a code that is a prefix of this one."""
    for part in {None, partner}:
        for k in range(2, len(prefix) + 1):
            if (freq, rep, flow, part, period, prefix[:k]) in cells:
                return True
    return False


# ---------------------------------------------------------------- planning
def last_period(rep: int) -> str:
    """Last monthly tariff-line period for a reporter (data-availability endpoint, cached in raw/trade_v2)."""
    try:
        txt = cached_get_v2("comtrade_da", DA.format(freq="M"), {"reporterCode": rep},
                            cache_params={"kind": "da", "freq": "M", "reporterCode": rep, "asof": dt.date.today().isoformat()},
                            headers={"Ocp-Apim-Subscription-Key": comtrade_key()}, min_gap=1.0,
                            meta={"reporter": str(rep), "doc_type": "data availability"}, secrets=(comtrade_key(),))
        ps = sorted(str(x["period"]) for x in json.loads(txt)["data"])
        return ps[-1]
    except Exception as e:  # noqa: BLE001
        print("DA failed", rep, type(e).__name__)
        return LAST_FALLBACK[rep]


def _plan_block(cells, freq, rep, flow, partners, prefixes, periods, block, per_call, group=None) -> list[Job]:
    """Jobs for the cells not covered by v1, grouped by identical uncovered-period sets."""
    by_key: dict[tuple, list[str]] = {}
    for part in partners:
        for pre in prefixes:
            todo = tuple(p for p in periods if not covered(cells, freq, rep, flow, part, p, pre))
            if todo:
                by_key.setdefault((part, todo), []).append(pre)
    merged: dict[tuple, list] = {}
    for (part, todo), pres in by_key.items():
        for codes in chunks(sorted(pres), group or GROUP[(freq, flow)]):
            for per in chunks(todo, per_call):
                merged.setdefault((tuple(per), tuple(codes)), []).append(part)
    jobs = []
    for (per, codes), parts in merged.items():
        part = None if None in parts else ",".join(str(p) for p in sorted(set(parts)))
        jobs.append(Job(freq, per, rep, codes, flow, part, block))
    return sorted(jobs, key=lambda j: (j.block, j.reporter, j.flow, j.freq, j.periods, j.codes))


def plan(refresh_last: bool = False) -> list[Job]:
    cells, _ = v1_cells()
    fams = codes_v2.families()
    allp = codes_v2.minimal_prefixes(fams)
    jobs: list[Job] = []
    for flow in ("M", "X"):
        jobs += _plan_block(cells, "M", CHN, flow, [None], allp, months(*CHINA_MONTHS), "china_reported", PER_CALL_MONTHS)
        jobs += _plan_block(cells, "A", CHN, flow, [None], allp, CHINA_YEARS, "china_reported", 1)
    imp, exp = codes_v2.side_prefixes("import"), codes_v2.side_prefixes("export")
    for iso, rep in MIRROR.items():
        last = last_period(rep) if refresh_last else LAST_FALLBACK[rep]
        per = months(MIRROR_START, last)
        jobs += _plan_block(cells, "M", rep, "X", [CHN, HKG], imp, per, f"mirror_{iso}_exports_to_cn_hk", PER_CALL_MONTHS,
                            MIRROR_GROUP)
        jobs += _plan_block(cells, "M", rep, "M", [CHN, HKG], exp, per, f"mirror_{iso}_imports_from_cn_hk",
                            PER_CALL_MONTHS, MIRROR_GROUP)
    return jobs


# ---------------------------------------------------------------- running
def split(job: Job) -> list[Job]:
    if len(job.periods) > 1:
        h = len(job.periods) // 2
        return [Job(job.freq, job.periods[:h], *_rest(job)), Job(job.freq, job.periods[h:], *_rest(job))]
    if len(job.codes) > 1:
        h = len(job.codes) // 2
        return [Job(job.freq, job.periods, job.reporter, job.codes[:h], job.flow, job.partner, job.block),
                Job(job.freq, job.periods, job.reporter, job.codes[h:], job.flow, job.partner, job.block)]
    return []


def _rest(job: Job):
    return (job.reporter, job.codes, job.flow, job.partner, job.block)


def fetch(job: Job) -> tuple[int, bool]:
    """(rows, capped). Fetches unless cached."""
    key = comtrade_key()
    txt = cached_get_v2(API, TL.format(freq=job.freq), job.params(), cache_params=job.cache_params(),
                        headers={"Ocp-Apim-Subscription-Key": key}, min_gap=1.2, timeout=300,
                        meta={"reporter": str(job.reporter), "flow": job.flow, "period": ",".join(job.periods),
                              "doc_type": f"comtrade tariffline {job.freq} ({job.block})"}, secrets=(key,))
    if not txt:
        return 0, False
    j = json.loads(txt)
    if j.get("error"):
        raise RuntimeError(f"API error field: {str(j['error'])[:160]}")
    n = len(j.get("data") or [])
    return n, n >= CAP


def run(jobs: list[Job], max_calls: int = 10_000) -> list[dict]:
    """Run jobs (splitting capped ones) until done, quota or max_calls new calls. Returns a log of leaf jobs."""
    log, queue, calls = [], list(jobs), 0
    while queue:
        job = queue.pop(0)
        fresh = not job.path().exists()
        if fresh and calls >= max_calls:
            _state("max_calls", job, len(queue))
            print(f"stopped at max_calls={max_calls}; {len(queue) + 1} jobs left")
            break
        if fresh and calls % BATCH == 0:
            wait_for_load()          # CORPUS_COMMON: load check before each batch of calls
        try:
            n, capped = fetch(job)
        except QuotaExhausted as e:
            _state(str(e), job, len(queue))
            print("QUOTA:", e, f"; {len(queue) + 1} jobs left; state in {STATE}")
            break
        except RuntimeError as e:
            print("FAIL", job.block, job.reporter, job.flow, job.freq, job.periods[0], len(job.codes), str(e)[:160])
            log.append({"job": job, "rows": 0, "status": f"failed: {str(e)[:120]}"})
            calls += fresh
            continue
        calls += fresh
        if capped:
            kids = split(job)
            print(f"capped ({n} rows): split into {len(kids)}")
            log.append({"job": job, "rows": n, "status": "capped (superseded by split)" if kids else "capped"})
            queue = kids + queue
            continue
        log.append({"job": job, "rows": n, "status": "ok" if n else "empty"})
        if fresh:
            print(f"[{calls}] {job.block} {job.reporter} {job.flow} {job.freq} {job.periods[0]}..{job.periods[-1]} "
                  f"{len(job.codes)} codes partner={job.partner}: {n} rows")
    else:
        if STATE.exists():
            STATE.unlink()
    return log


def _state(reason: str, job: Job, left: int) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({"stopped_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
                                 "reason": reason, "next_job": job.cache_params(), "jobs_left": left + 1}, indent=1))


# ---------------------------------------------------------------- tidy
FLOW_FOLD = {"M": "M", "FM": "M", "RM": "M", "X": "X", "DX": "X", "RX": "X"}


def load_rows(path, layer: str, prefixes: tuple[str, ...]) -> pd.DataFrame:
    txt = gzip.decompress(path.read_bytes()).decode() if path.suffix == ".gz" else path.read_text()
    if txt == "__NODATA__":
        return pd.DataFrame()
    rows = json.loads(txt).get("data") or []
    if len(rows) >= CAP:
        return pd.DataFrame()     # truncated: its split children carry the data
    keep = ["reporterISO", "reporterCode", "partnerCode", "partnerISO", "flowCode", "cmdCode", "period", "freqCode",
            "qtyUnitAbbr", "qty", "netWgt", "primaryValue", "cifvalue", "fobvalue", "altQty", "altQtyUnitAbbr"]
    d = pd.DataFrame(rows)
    d = d[[c for c in keep if c in d.columns]]
    d = d[d.cmdCode.astype(str).str.startswith(prefixes)]
    d["raw_layer"] = layer
    d["raw_file"] = str(path.relative_to(RAW.parents[1]))
    return d


def tidy(d: pd.DataFrame) -> pd.DataFrame:
    fams = codes_v2.families()
    d = d.copy()
    d["partner"] = d.partnerISO.where(d.partnerCode != 490, "TWN")
    d.loc[d.partnerCode == 0, "partner"] = "WLD"
    d["flow"] = d.flowCode.map(FLOW_FOLD)
    has_x = d[d.flowCode == "X"][["reporterISO", "period", "freqCode"]].drop_duplicates().assign(_hx=True)
    d = d.merge(has_x, on=["reporterISO", "period", "freqCode"], how="left")
    d = d[~(d.flowCode.isin(["RX", "DX"]) & d._hx.eq(True))]
    d["hs_code"] = d.cmdCode.astype(str)
    for c in ("qty", "netWgt", "primaryValue"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["qty_unit"] = d.qtyUnitAbbr.fillna("N/A")
    g = (d.groupby(["reporterISO", "partner", "flow", "hs_code", "period", "freqCode", "raw_layer"], as_index=False)
         .agg(value_usd=("primaryValue", "sum"), qty=("qty", lambda s: s.sum(min_count=1)),
              qty_unit=("qty_unit", "first"), net_kg=("netWgt", lambda s: s.sum(min_count=1))))
    g = g.rename(columns={"reporterISO": "reporter", "freqCode": "freq"})
    g["period"] = g.period.astype(str)
    g["hs_level"] = g.hs_code.str.len()
    g["family"] = g.hs_code.map(lambda c: codes_v2.family_of(c, fams))
    g["source"] = "comtrade_tariffline"
    return g


def build_clean(jobs: list[Job]) -> pd.DataFrame:
    """Every planned cell, from the v2 files plus the v1 files that cover the cells the plan skipped."""
    cells, v1files = v1_cells()
    fams = codes_v2.families()
    allp = tuple(codes_v2.minimal_prefixes(fams))
    frames, seen = [], set()
    for f in sorted(set(v1files.values())):
        rep = int(f.name.split("_")[2])
        if rep in (CHN, *MIRROR.values()):
            seen.add(f)
            frames.append(load_rows(f, "v1", allp))
    for f in sorted((RAW_V2 / API).glob("*.json.gz")):
        frames.append(load_rows(f, "v2", allp))
    d = pd.concat([x for x in frames if len(x)], ignore_index=True)
    # keep only the blocks of this pull: China-reported (any partner) and mirror reporters vs China/HK
    mirror = d.reporterCode.isin(list(MIRROR.values())) & d.partnerCode.isin([CHN, HKG])
    d = d[(d.reporterCode == CHN) | mirror]
    # a v1 file and a v2 file never answer the same cell by construction; drop exact duplicates defensively
    d = d.drop_duplicates(subset=["reporterCode", "partnerCode", "flowCode", "cmdCode", "period", "freqCode",
                                  "primaryValue", "qty"])
    return tidy(d)


def main(argv: list[str]) -> None:
    cmd = argv[0] if argv else "plan"
    max_calls = int(argv[argv.index("--max-calls") + 1]) if "--max-calls" in argv else 10_000
    jobs = plan(refresh_last=cmd in ("run", "plan-live"))
    todo = [j for j in jobs if not j.path().exists()]
    print(f"{len(jobs)} jobs planned, {len(todo)} not yet fetched")
    for b in sorted({j.block for j in jobs}):
        bj = [j for j in jobs if j.block == b]
        print(f"  {b}: {len(bj)} jobs, {sum(not j.path().exists() for j in bj)} to fetch")
    if cmd == "run":
        run(jobs, max_calls)
    if cmd in ("run", "tidy"):
        CLEAN_V2.mkdir(exist_ok=True)
        t = build_clean(jobs)
        t.to_parquet(CLEAN_V2 / "comtrade_tl_v2.parquet", index=False)
        print(len(t), "tidy rows")
        print(t.groupby(["reporter", "flow", "freq"]).period.agg(["min", "max", "nunique"]).to_string())


if __name__ == "__main__":
    main(sys.argv[1:])
