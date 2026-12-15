"""China's usd lines realloc_cost and idle_stockpile_cost, per draw, for every response (SPEC_v1 section 3a).

For each response (RESPONSES: today's model, and each response entry's variant of it) the core's ensemble is run at the lead slice
(p central, defect-limited) on the phase-6 block's hold and fold pairs by reallocation policy (none, mix, floor, full), on the shared
draws (the config's seed; --draws, default the config's); then
  realloc_cost         econ.china_econ.rest: the rest's output given up to feed the AI fabs (direct; paired_diagnostic) x the drawn
                       fab-gate value of the rest, per calendar year;
  idle_stockpile_cost  econ.china_econ.idle: buying ahead (tools, parts) and the idle pools (under-used, warehoused), per calendar year.
Writes to --out: china_econ_draws.parquet (per draw), china_econ_summary.csv (per cell: p05, p50, p95, mean, in the grid's
vocabulary: entry, combo, side, axis, level, line, part, horizon, grade, status). No grid wiring here (grid/ maps these rows).

Usage: python -m econ.china_econ.run --out DIR [--draws N] [--responses today,idle_tools,...]
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import idle, params, rest

ROOT = Path(__file__).resolve().parents[2]
# response entry -> the config variant that sets it (None: today's model: realloc by policy, surge and pullforward on, demand response
# on, idle_tools off). Reallocation none / mix / floor / full is the policy dimension of every response.
RESPONSES = {
    "today": None,
    "idle_tools": "idle_tools",
    "idle_tools_net_ai": "idle_tools_net_ai",
    "no_buying_ahead": "no_stockpile",
    "no_demand_response": "demand_response_off",
    "service_local": "service_local",
}
# Response entries of the library with no switch in this code: rows written as not_built (SPEC section 3: never blank). teardown is
# a library stub (no flag); fleet_takeover has no flag in this code. (D-B4-04)
NOT_BUILT = {"teardown": "teardown: a stub in lane A3's library (no flag in this code)", "fleet_takeover": "fleet_takeover: lane E2's flag, not in this code"}
# Library ids (D-B4-04). The regime is the policy and retaliation pair; the policy dimension is the library's realloc_* entry;
# each response its library id(s), today's defaults (buying ahead on, demand response on) named in every combo they are part of.
REGIME_IDS = {"hold": ("match_s4281", "retal_tc"), "fold": ("match_fold", "retal_tcf")}
RESPONSE_IDS = {
    "today": ["buy_ahead", "demand_response"],
    "idle_tools": ["idle_tools", "buy_ahead", "demand_response"],
    "idle_tools_net_ai": ["idle_tools_net_ai", "buy_ahead", "demand_response"],
    "no_buying_ahead": ["buy_ahead_none", "demand_response"],
    "no_demand_response": ["buy_ahead", "demand_response_none"],
    "service_local": ["service_local", "buy_ahead", "demand_response"],
    "teardown": ["teardown", "buy_ahead", "demand_response"],
    "fleet_takeover": ["fleet_takeover", "buy_ahead", "demand_response"],
}
KEEP = ["rest_loss", "rest_loss_cut", "fade_loss_ai", "fade_loss_rest"]
ECON_GRADE_ROWS = {
    "realloc_cost": ["econ.cn.rest_value_usd_bn_yr"],
    "idle_stockpile_cost": [
        "econ.cn.tool_imports_usd_bn_yr",
        "econ.cn.parts_imports_usd_bn_yr",
        "econ.cn.cut_share_tools",
        "econ.cn.cut_share_parts",
        "econ.cn.fin_rate",
        "econ.cn.idle_depr_rate_yr",
        "econ.cn.ahead_idle_q",
        "econ.cn.fleet_value_usd_bn",
        "econ.cn.w_litho",
        "econ.cn.w_etch",
        "econ.cn.cn_owned_share",
    ],
}
# The core's rows on each line's path: idle_stockpile_cost reads the surge and idle rows; realloc_cost reads the core's rest_loss,
# whose path runs through D-graded rows (the core's fleet, fade and reallocation rows), so it is D whatever the econ rows are.
CORE_GRADE_ROWS = {
    "idle_stockpile_cost": [
        "surge.multiple",
        "surge.delivery_cap",
        "surge.parts.multiple",
        "surge.window_q",
        "t.us_rule",
        "idle.logic.share",
        "idle.etch.share",
        "idle.warehoused.share",
    ]
}
CORE_PATH_GRADE = {"realloc_cost": "D"}


def load(config="configs/toy.yaml"):
    """(config, parameter table with the config's overrides, time grid) for a config file."""
    from model.core import apply_overrides, load_params, make_grid

    cfg = yaml.safe_load(open(ROOT / config))
    return cfg, apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides")), make_grid(cfg["horizon"])


def response_cfg(cfg, response, draws=None):
    """The lead-slice config of a response, its report the hold and fold pairs by policy (no other pair is run)."""
    from model.p6out import LEAD, slice_cfg
    from model.scenarios import variant_cfg

    c = variant_cfg(cfg, RESPONSES[response]) if RESPONSES[response] else cfg
    pc = dict(c["phase6"])
    pc["report"] = {"rest": [list(rest.name(r, p)) for r in rest.CASES for p in pc["policies"]]}
    st = dict(c["stochastic"], draws=draws or c["stochastic"]["draws"])
    return slice_cfg(dict(c, phase2=pc, stochastic=st), *LEAD)


def cut_quarters(X, grid):
    """Each draw's cut quarter from the grid's first quarter (grid.cut_step, whole quarters)."""
    return np.array([grid.cut_step({"scenario.cut_start_q": float(x)}) // grid.spq for x in X["scenario.cut_start_q"]], dtype=int)


def worst_grade(names, grades_file=ROOT / "evidence" / "tables" / "parameter_grades.csv"):
    """The worst evidence grade among the named parameter rows (D when none is graded)."""
    g = pd.read_csv(grades_file, dtype=str, keep_default_na=False)
    col = "grade" if "grade" in g.columns else g.columns[-1]
    got = g[g[g.columns[0]].isin(names)][col].tolist()
    return max(got) if got else "D"


def response_draws(table, cfg, grid, response, draws=None):
    """One response: (per-draw long DataFrame, X) for realloc_cost and idle_stockpile_cost."""
    from model import phase2
    from model.core import sampling_args

    c = response_cfg(cfg, response, draws)
    names, Xa, stack, _ = phase2.ensemble(table, c, grid, keep=KEEP)
    X = pd.DataFrame(Xa, columns=names)
    n, seed = len(X), c["stochastic"]["seed"]
    E = params.draws(n, seed, sampling_args(c)[0])
    cut_q = cut_quarters(X, grid)
    start = int(str(c["horizon"]["start"]).split("Q")[0])
    rows = []
    for (regime, pol), readings in rest.realloc_shares(stack, c["phase2"]["policies"]).items():
        for reading, share in readings.items():
            reading = "direct" if reading == "direct" else "paired_diagnostic"  # D-B4-01: the paired reading is a diagnostic
            years, usd, covered = rest.annual_usd(share, E["econ.cn.rest_value_usd_bn_yr"], cut_q, start)
            usd, years = usd[:, covered], years[covered]
            for level, x in (("baseline", np.zeros_like(usd)), ("shocked", usd), ("diff", usd)):
                rows.append(
                    pd.DataFrame(
                        dict(
                            response=response,
                            regime=regime,
                            policy=pol,
                            line="realloc_cost",
                            part=reading,
                            level=level,
                            draw=np.repeat(np.arange(n), len(years)),
                            year=np.tile(years, n),
                            usd_bn=x.reshape(-1),
                        )
                    )
                )
    n_years = len(years)
    comp = idle.components(X, E, c)
    f = idle.frame(idle.annual(comp, cut_q, start, n_years), years, c)
    for regime in rest.CASES:  # the line does not depend on the regime or the policy (the surge is before the cut)
        for pol in c["phase2"]["policies"]:
            rows.append(f.assign(response=response, regime=regime, policy=pol, line="idle_stockpile_cost"))
    return pd.concat(rows, ignore_index=True), X, c


def summarise(d, cfg_by_response, run_id, sha):
    """Per cell (response x regime x policy x line x part x level x year): p05, p50, p95, mean over draws, in the grid's columns."""
    keys = ["response", "regime", "policy", "line", "part", "level", "year"]
    g = d.groupby(keys, sort=False).usd_bn
    s = g.quantile([0.05, 0.5, 0.95]).unstack()
    s.columns = ["p05", "p50", "p95"]
    s["mean"] = g.mean()
    s = s.reset_index()
    grades = {
        line: max([worst_grade(rows + CORE_GRADE_ROWS.get(line, []))] + ([CORE_PATH_GRADE[line]] if line in CORE_PATH_GRADE else []))
        for line, rows in ECON_GRADE_ROWS.items()
    }

    def status(r):
        if r.response in NOT_BUILT:
            return "not_built"
        if r.line == "realloc_cost":
            return "ok" if r.part == "direct" else "provisional"
        return idle.status(r.part, r.level, cfg_by_response[r.response])

    s["status"] = [status(r) for r in s.itertuples()]
    nb = s.status == "not_built"
    s.loc[nb, ["p05", "p50", "p95", "mean"]] = np.nan
    s["entry"] = [REGIME_IDS[r.regime][0] if r.response == "today" else RESPONSE_IDS[r.response][0] for r in s.itertuples()]
    s["combo"] = ["+".join([*REGIME_IDS[r.regime], f"realloc_{r.policy}", *RESPONSE_IDS[r.response]]) for r in s.itertuples()]
    s["side"], s["axis"], s["horizon"] = "china", "usd", s.year
    s["country"], s["sector"], s["firm"] = "", "", ""
    s["share_over_1m"] = s["share_over_3m"] = np.nan
    s["grade"] = s.line.map(grades)
    s["run_id"], s["module_sha"] = run_id, sha
    s["note"] = s.response.map(NOT_BUILT).fillna("")
    cols = [
        "entry",
        "combo",
        "response",
        "side",
        "axis",
        "level",
        "line",
        "part",
        "regime",
        "policy",
        "country",
        "sector",
        "firm",
        "horizon",
        "p05",
        "p50",
        "p95",
        "mean",
        "share_over_1m",
        "share_over_3m",
        "grade",
        "status",
        "note",
        "run_id",
        "module_sha",
    ]
    return s[cols]


def not_built_rows(template, response):
    """A response with no switch in this code: every cell of the template (another response's cells) with no draws (usd NaN)."""
    t = template[["regime", "policy", "line", "part", "level", "year"]].drop_duplicates().copy()
    t["response"], t["draw"], t["usd_bn"] = response, 0, np.nan
    return t


def main() -> None:
    """Command line: run every response and write the per-draw parquet and the per-cell summary."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--draws", type=int, default=None)
    ap.add_argument("--responses", default=",".join(RESPONSES))
    ap.add_argument("--config", default="configs/toy.yaml")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg, table, grid = load(a.config)
    parts, cfgs = [], {}
    for resp in a.responses.split(","):
        d, _, c = response_draws(table, cfg, grid, resp, a.draws)
        parts.append(d)
        cfgs[resp] = c
        print(f"china_econ: {resp} done ({len(d)} rows)", flush=True)
    d = pd.concat(parts, ignore_index=True)
    nb = pd.concat([not_built_rows(parts[0], r) for r in NOT_BUILT], ignore_index=True)
    cfgs.update({r: cfgs[next(iter(cfgs))] for r in NOT_BUILT})
    d.to_parquet(out / "china_econ_draws.parquet", index=False)
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    run_id = hashlib.sha256(f"{sha}|{a.draws}|{a.responses}".encode()).hexdigest()[:12]
    s = summarise(pd.concat([d, nb], ignore_index=True), cfgs, f"china_econ-{run_id}", sha)
    s.to_csv(out / "china_econ_summary.csv", index=False)
    show = s[(s.level == "diff") & (s.horizon.isin([2028, 2030])) & (s.regime == "hold")]
    print(show.pivot_table(index=["line", "part", "response"], columns=["policy", "horizon"], values="p50", sort=False).round(2).to_string())


if __name__ == "__main__":
    main()
