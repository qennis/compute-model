"""Outputs of the p8bheadline and p8bcounsel steps (config block phase8b; items 6.3 and 6.4 of docs/prompts/TOY_MODEL_PHASE8B_Q8.md),
at the lead slice (p central, defect-limited), on the canonical run's draws (common random numbers: every parameter has its own
random stream, so a setting moves a draw only through what it changes).

`headline` (step p8bheadline, cert_headline8b.csv): the S. 4281 pair (phase8b.headline_pairs: hold and fold, by reallocation policy)
under each of the five certification scenarios x each BIS response that goes with it (model.reach.combinations: an incoherent pair is
left out, a response that has nothing to act on under C-A or C-none is reported once, as unspecified), the relative delay on installed
compute and on compute in use (both use-share readings) with the all-chips stock beside it, 5th / 50th / 95th percentiles at
phase8b.quarters. The rows under the unspecified response are the certification report's rows of headline_grid6.csv
(phase6.cert_report, the same draws) where the run folder has that file; the other responses are run here. C-B-fast and C-A are marked
as the bounding pair (cert.BOUNDING; research/Q8/model_handoff.md section 1). The combinations and what was done with each:
cert_headline8b_combinations.csv.

`counsel` (step p8bcounsel, counsel_readings8b.csv and counsel_spread8b.csv): for each counsel question Q1-Q12, each of its readings as
a model setting (docs/phase8b/counsel_readings.yaml: switches, and tagged parameters held at the end of their range the reading points
to), the S. 4281 pair's (phase8b.counsel_pairs) relative delay on installed compute at phase8b.quarters under each reading, and the
spread between the readings: the difference between the largest and the smallest median, and the median over the draws of the paired
spread (each draw's largest less its smallest value over the readings). Questions ranked by the spread at 16 quarters. Readings are
settings, never weights: nothing is drawn over them and no row averages them."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import cert, phase2, reach
from .core import apply_overrides
from .p6out import LEAD, slice_cfg

ROOT = Path(__file__).resolve().parents[1]
H = phase2.HEAD
SERIES = [f"relative_{m}" for m in phase2.MEASURES] + [f"relative_{H}_all"]  # installed, in use (trend, flat); the all-chips stock
REL = f"relative_{H}"


def mark(what):
    """Print a timestamped progress line."""
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {what}", flush=True)


def regime_policy(allied):
    """('hold' | 'fold', reallocation policy) of an S. 4281 mirror pair's allied text (M, M-full, M-fold, M-full-fold, ...)."""
    fold = allied.endswith("-fold")
    pol = allied[2:-5] if fold else allied[2:]
    return ("fold" if fold else "hold"), (pol or "none")


def combinations():
    """(cert, response, status, reported): every certification scenario x BIS response, and how the headline reports it: rows
    (coherent: run), as unspecified (ignored: no (c)(3) rules for the response to act on, so its numbers are the unspecified rows),
    left out (incoherent: model.reach.combinations)."""
    out = []
    for c, r, status in reach.combinations():
        out.append(dict(cert=c, response=r, status=status, reported={"coherent": "rows", "ignored": "as unspecified", "incoherent": "left out"}[status]))
    return pd.DataFrame(out)


def coherent(resp):
    """The certification scenarios a response is reported with (coherent pairs), in the scenarios' order."""
    return [c for c, r, s in reach.combinations() if r == resp and s == "coherent"]


def _base(cfg, pairs, report_key="headline"):
    return slice_cfg(dict(cfg, phase2=dict(cfg[cfg["phase8b"].get("block", "phase6")], report={report_key: [list(p) for p in pairs]})), *LEAD)


def response_cfg(cfg, resp, scenarios, pairs):
    """The config that runs `pairs` under the BIS response `resp` and each certification scenario in `scenarios`: the config's own
    model.cert_scenario where it is among them (its rows are the pairs themselves), else the first of them; each other scenario as the
    certification report's allied texts <pair>~<scenario> (phase2.cert_pairs), on the same draws."""
    model = dict(cfg["model"], bis_response=resp)
    if phase2.cert_default(dict(cfg, model=model)) not in scenarios:
        model["cert_scenario"] = scenarios[0]
    c = _base(dict(cfg, model=model), pairs)
    return dict(c, phase2=dict(c["phase2"], cert_report={"scenarios": list(scenarios), "pairs": [list(p) for p in pairs]}))


def _rows(stack, c, pairs, scenarios, resp, qs, source):
    own = phase2.cert_default(c)
    rows = []
    for s in scenarios:
        for a, r in pairs:
            key = (a if s == own else f"{a}~{s}", r)
            regime, pol = regime_policy(a)
            for name in SERIES:
                if name not in stack[key]:
                    continue
                q = np.quantile(stack[key][name], (0.05, 0.5, 0.95), axis=0)
                for k in qs:
                    rows.append(
                        dict(
                            response=resp,
                            cert=s,
                            cert_bounding=s in cert.BOUNDING,
                            regime=regime,
                            policy=pol,
                            allied=a,
                            retaliation=r,
                            series=name,
                            q_since_cut=k,
                            p05=q[0, k],
                            p50=q[1, k],
                            p95=q[2, k],
                            source=source,
                        )
                    )
    return rows


def from_grid(grid6, cfg, pairs, qs):
    """The unspecified response's rows from the run's headline_grid6.csv (the certification report at the lead slice), or
    None where the file lacks any of them."""
    G = pd.read_csv(grid6)
    G = G[(G.p == LEAD[0]) & (G.smic_op == LEAD[1]) & G.q_since_cut.isin(qs) & G.series.isin(SERIES)]
    own = phase2.cert_default(cfg)
    rows = []
    for s in cert.SCENARIOS:
        for a, r in pairs:
            g = G[(G.allied == (a if s == own else f"{a}~{s}")) & (G.retaliation == r) & (G.cert == s)]
            if g.empty:
                return None
            regime, pol = regime_policy(a)
            for x in g.itertuples():
                rows.append(
                    dict(
                        response="unspecified",
                        cert=s,
                        cert_bounding=s in cert.BOUNDING,
                        regime=regime,
                        policy=pol,
                        allied=a,
                        retaliation=r,
                        series=x.series,
                        q_since_cut=x.q_since_cut,
                        p05=x.p05,
                        p50=x.p50,
                        p95=x.p95,
                        source="headline_grid6.csv",
                    )
                )
    return rows


def headline(table, cfg, grid, out):
    """cert_headline8b.csv and cert_headline8b_combinations.csv: the certification scenarios x the BIS responses."""
    pc = cfg["phase8b"]
    pairs = [tuple(p) for p in pc["headline_pairs"]]
    qs = list(pc["quarters"])
    rows = []
    grid6 = Path(out) / "headline_grid6.csv"
    for resp in reach.RESPONSES:
        scen = coherent(resp)
        if resp == "unspecified" and grid6.exists():
            got = from_grid(grid6, cfg, pairs, qs)
            if got is not None:
                mark("p8bheadline: unspecified from headline_grid6.csv")
                rows += got
                continue
        mark(f"p8bheadline: response {resp} x {', '.join(scen)}")
        c = response_cfg(cfg, resp, scen, pairs)
        _, _, stack, _ = phase2.ensemble(table, c, grid, keep=SERIES)  # the series _rows reads (docs/perf/PERF_LOG.md)
        rows += _rows(stack, c, pairs, scen, resp, qs, "computed")
    res = pd.DataFrame(rows)
    rank = dict(
        cert={s: i for i, s in enumerate(cert.SCENARIOS)},
        response={r: i for i, r in enumerate(reach.RESPONSES)},
        series={s: i for i, s in enumerate(SERIES)},
        regime={"hold": 0, "fold": 1},
    )
    keys = res.assign(**{f"_{k}": res[k].map(v) for k, v in rank.items()})
    res = res.loc[keys.sort_values(["_series", "_regime", "policy", "q_since_cut", "_cert", "_response"], kind="stable").index].reset_index(drop=True)
    res.to_csv(Path(out) / "cert_headline8b.csv", index=False)
    combinations().to_csv(Path(out) / "cert_headline8b_combinations.csv", index=False)
    show = res[(res.series == REL) & (res.policy == "none") & (res.q_since_cut == 16)]
    print(show.pivot_table(index=["regime", "cert"], columns="response", values="p50", sort=False).round(2).to_string())
    return res


# --- the headline between each counsel question's readings ------------------------------------------------------------------


def load_readings(cfg):
    """The counsel questions and their readings (phase8b.counsel_readings)."""
    return yaml.safe_load((ROOT / cfg["phase8b"]["counsel_readings"]).read_text())["questions"]


def _merge(base, extra):
    out = dict(base)
    for k, v in (extra or {}).items():
        out[k] = v
    return out


def held_values(table, hold):
    """{param: number} for a reading's `hold` (low | central | high: the row's own value; a missing bound is the central)."""
    out = {}
    for name, end in (hold or {}).items():
        row = table.loc[name]
        v = row[f"value_{end}"] if row[f"value_{end}"] != "" else row.value_central
        out[name] = float(v)
    return out


def reading_setting(table, cfg, q, rd):
    """(model settings, held values) of one reading: the question's base, then the reading's own switches; its held parameters."""
    return _merge(q.get("base") or {}, rd.get("set")), held_values(table, rd.get("hold"))


def counsel(table, cfg, grid, out):
    """counsel_readings8b.csv and counsel_spread8b.csv: the S. 4281 pair under each counsel reading, and the spread between them."""
    pc = cfg["phase8b"]
    pairs = [tuple(p) for p in pc["counsel_pairs"]]
    qs = list(pc["quarters"])
    Q = load_readings(cfg)
    cache: dict = {}
    rows, draws = [], {}
    for qid, q in Q.items():
        for rd in q["readings"]:
            model, held = reading_setting(table, cfg, q, rd)
            key = json.dumps([model, held], sort_keys=True)
            if key not in cache:
                mark(f"p8bcounsel: {qid}, {rd['reading']}")
                c = _base(dict(cfg, model=_merge(cfg["model"], model)), pairs, "counsel")
                _, _, stack, _ = phase2.ensemble(apply_overrides(table, held), c, grid, keep=(REL,))
                cache[key] = {p: stack[p][REL] for p in pairs}
            for a, r in pairs:
                x = cache[key][a, r]
                draws.setdefault((qid, a, r), []).append(x)
                regime, pol = regime_policy(a)
                for k in qs:
                    rows.append(
                        dict(
                            question=qid,
                            title=q["title"],
                            reading=rd["reading"],
                            source=",".join(str(s) for s in rd["source"]),
                            settings=json.dumps(model, sort_keys=True) if model else "default",
                            held="; ".join(f"{n}={v:g}" for n, v in held.items()),
                            regime=regime,
                            policy=pol,
                            allied=a,
                            retaliation=r,
                            series=REL,
                            q_since_cut=k,
                            p05=float(np.quantile(x[:, k], 0.05)),
                            p50=float(np.median(x[:, k])),
                            p95=float(np.quantile(x[:, k], 0.95)),
                        )
                    )
    R = pd.DataFrame(rows)
    R.to_csv(Path(out) / "counsel_readings8b.csv", index=False)
    S = spread(R, draws, Q, qs)
    S.to_csv(Path(out) / "counsel_spread8b.csv", index=False)
    print(S[S.q_since_cut == 16].to_string(index=False, float_format="{:.2f}".format))
    return R, S


def spread(R, draws, Q, qs):
    """Per question, pair and quarter: the spread between the readings' medians and the median paired spread; whether the readings
    move any setting; the questions ranked by the larger of the pairs' spreads at 16 quarters (or the middle quarter)."""
    rows = []
    for (qid, a, r), xs in draws.items():
        X = np.stack(xs)  # readings x draws x quarters
        moves = len({(x.settings, x.held) for x in R[(R.question == qid) & (R.allied == a) & (R.retaliation == r)].drop_duplicates("reading").itertuples()}) > 1
        regime, pol = regime_policy(a)
        for k in qs:
            med = np.median(X[:, :, k], axis=1)
            rows.append(
                dict(
                    question=qid,
                    title=Q[qid]["title"],
                    regime=regime,
                    policy=pol,
                    allied=a,
                    retaliation=r,
                    q_since_cut=k,
                    readings=len(xs),
                    moves_a_setting=moves,
                    low_reading=Q[qid]["readings"][int(np.argmin(med))]["reading"],
                    high_reading=Q[qid]["readings"][int(np.argmax(med))]["reading"],
                    median_low=float(med.min()),
                    median_high=float(med.max()),
                    spread=float(med.max() - med.min()),
                    paired_spread_p50=float(np.median(X[:, :, k].max(axis=0) - X[:, :, k].min(axis=0))),
                    base=json.dumps(Q[qid].get("base") or {}, sort_keys=True) if Q[qid].get("base") else "default",
                )
            )
    S = pd.DataFrame(rows)
    k0 = 16 if 16 in qs else qs[len(qs) // 2]
    rank = S[S.q_since_cut == k0].groupby("question").spread.max().rank(ascending=False, method="min").astype(int)
    S["rank"] = S.question.map(rank)
    return S.sort_values(["rank", "question", "q_since_cut", "regime"], kind="stable").reset_index(drop=True)
