"""Shared hooks for the single final re-run (L9, 2026-11-18; coordinator's FINALRUN brief; D352, D354, D355, D356; main's 040, 041,
138-reply). Imported by c12_runner.py, c2b_runner.py, owner_runner.py and LU/lu_runner.py. Changes no default.

1. West perf passes (138-reply, D356), by env, appended LAST to every basis's settings so no variant overrides them:
   WEST_PERF        fleet | embodied | embodied2  -> model.west_perf (refused unless the commit's configs/toy.yaml registers a variant
                    that is exactly {west_perf: <value>}, e.g. west_perf_embodied2, and the model code names the value; the model reads any
                    other value silently as fleet, so an unregistered value would be a fleet run under another name)
   WEST_PERF_GROWTH 0 | 1                        -> model.west_perf_growth (0: perf-off, the outer bound)
   The pass tag (perf_fleet, perf_embodied2, perf_off, ...) goes into every output name and meta record.
2. Dummy mode (main's 108 rule: a code smoke uses a dummy input that cannot be read as a result): FINAL_DUMMY=1 sets every
   west.*.china_share* and west.*.owned_offshore_share* row to 0 | 0 | 1e-9 (in memory; drawn, ~0), zeroes the allied levers of text M (so M-mix and M-full,
   which take M as base, cut nothing), sets every retaliation text's depths to 0 (and the retal.*depth* rows to ~0), and adds
   rented_rule none to every basis (the rule is not drawn). Every reported delay should
   then be 0; the runners print the largest |value| and tag the outputs _DUMMY."""
import os, re
from pathlib import Path

DUMMY = bool(os.environ.get("FINAL_DUMMY"))
ZERO_LEVERS = {"US": 0, "NL": 0, "JP": 0, "KR": 0, "SG": 0, "service:US": 0.0}
_SHARE = re.compile(r"^(west\..*\.(china_share|owned_offshore_share)(\..*)?|retal\..*depth.*)$")


def west_settings(cfg0):
    """([settings dict] or [], the dict, the pass tag), from WEST_PERF / WEST_PERF_GROWTH; refuses an unregistered west_perf value."""
    s = {}
    wp = os.environ.get("WEST_PERF", "").strip()
    if wp:
        reg = [n for n, v in (cfg0.get("variants") or {}).items() if v == {"west_perf": wp}]
        src = "".join(Path(f).read_text() for f in ("model/phase2.py", "model/bseries.py"))
        if wp != "fleet" and (not reg or f'"{wp}"' not in src):
            raise SystemExit(f"WEST_PERF={wp}: this commit registers no variant {{west_perf: {wp}}} or its code does not name it "
                             f"(variants found: {reg}); refused, since the model would read it silently as fleet")
        s["west_perf"] = wp
    g = os.environ.get("WEST_PERF_GROWTH", "").strip()
    if g:
        if g not in ("0", "1"):
            raise SystemExit(f"WEST_PERF_GROWTH={g}: 0 or 1")
        s["west_perf_growth"] = g == "1"
    if not s:
        return [], s, "perf_default"
    tag = "perf_off" if s.get("west_perf_growth") is False else f"perf_{s.get('west_perf', 'default')}"
    if s.get("west_perf_growth") is False and "west_perf" in s:
        tag = f"perf_off_{s['west_perf']}"
    return [s], s, tag


def check_settings(cfg, s):
    for k, v in s.items():
        assert cfg["model"].get(k) == v, f"settings override {k}={v!r} lost: the run's config has {cfg['model'].get(k)!r}"


_META = ("label", "base", "case", "target", "cascade")


def _zero_text(t):
    return {k: (v if k in _META else 0) for k, v in t.items()}


def dummy_cfg(cfg0):
    """FINAL_DUMMY: text M (the base of M-mix and M-full) with no allied lever; every retaliation text (phase6.retaliation and
    .retaliation_c) with every input's depth at 0 (the case attachments read retal.*depth* rows, zeroed by dummy_table)."""
    if DUMMY:
        p6 = dict(cfg0["phase6"])
        p6["allied"] = {**p6["allied"], "M": {**p6["allied"]["M"], **ZERO_LEVERS}}
        for key in ("retaliation", "retaliation_c"):
            if key in p6:
                p6[key] = {n: _zero_text(t) for n, t in p6[key].items()}
        cfg0["phase6"] = p6
    return cfg0


def dummy_table(table):
    """FINAL_DUMMY: every West Chinese share (and owned offshore share) at 0, in memory."""
    if not DUMMY:
        return table
    t = table.copy()
    rows = [n for n in t.index if _SHARE.match(n)]
    t.loc[rows, ["value_low", "value_central", "value_high"]] = ["0", "0", "1e-9"]   # ~0 but drawn (an array): core.subtier_rows breaks on a point share where node shares are drawn
    return t


def dummy_basis():
    return [{"rented_rule": "none"}] if DUMMY else []


def dtag():
    return "_DUMMY" if DUMMY else ""
