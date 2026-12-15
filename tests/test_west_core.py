"""Lane C2: the West compute stock-and-flow core (model/west_core.py; D-RS-C2-01..05).

- off: the flag absent (the default) never reaches the core, and phase2.west_perf is the rule before;
- batch = per draw: under the flag, draw i of bwest.simulate equals west.simulate on draw i, leaf by leaf, bit for bit (baseline, a
  retaliation text, a chain text), as tests/test_batch_west.py holds for the build-out;
- stock accounting, the chain gates, the merit order of power, the share bounds' 80% claim, and the end-2026 gate against CTS."""

import re
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bwest, core, phase2, west, west_core
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

ROOT = Path(__file__).resolve().parents[1]
N = 6


@pytest.fixture(scope="module")
def setup():
    from model.scenarios import variant_cfg

    toy = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    assert west_core.on(toy)  # D-RS-C2-14: the West core is the default
    cfg0 = variant_cfg(toy, "west_core_buildout")  # the core off: the build-out alone, the rule before
    cfg0["params_dir"] = str(ROOT / cfg0["params_dir"])
    cfg = west_core.config(cfg0)
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg0, cfg, table, make_grid(cfg["horizon"])


def _draws(table, cfg, n=N, seed=7):
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def test_off_never_reaches_the_core(setup, monkeypatch):
    cfg0, _, table, grid = setup
    assert cfg0["model"]["west_core"] == "buildout" and not west_core.on(cfg0)
    called = []
    monkeypatch.setattr(west_core, "simulate_batch", lambda *a, **k: called.append(1))
    monkeypatch.setattr(west_core, "simulate_one", lambda *a, **k: called.append(1))
    t0 = apply_overrides(load_params(cfg0["params_dir"]), cfg0.get("overrides"))
    # D-RS-C2-14: the core's rows are in params/, unread under buildout
    core_rows = [k for k in t0.index if k.startswith("west_core.")]
    assert core_rows and set(core_rows) <= set(core.unread_rows(cfg0, t0.index))
    P = _draws(t0, cfg0, 3)
    bb = bwest.simulate(P, cfg0, grid)
    west.simulate(batch.draw(P, 0), cfg0, grid)
    assert not called and "west_core" not in bb
    x = np.arange(1.0, 9.0).reshape(2, 4)
    perf = 1.05 ** np.arange(4)
    # fleet rule: x x perf. The default is embodied2 (D309 / D356; D-RS-INT-02); on a rising level it equals embodied: each
    # quarter's additions at that quarter's perf, cumulated
    assert np.array_equal(phase2.west_perf(x, perf, dict(cfg0, model=dict(cfg0["model"], west_perf="fleet"))), x * perf)
    rising = np.cumsum(np.concatenate((x[:, :1] * perf[:1], np.diff(x, axis=1) * perf[1:]), axis=1), axis=1)
    assert cfg0["model"].get("west_perf", "fleet") == "embodied2"
    assert np.allclose(phase2.west_perf(x, perf, cfg0), rising, rtol=0, atol=1e-12)
    assert np.array_equal(phase2.west_perf(x, perf, west_core.config(cfg0)), x)


def _leaves(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from _leaves(v, f"{path}/{k}")
    else:
        yield path, x


@pytest.mark.parametrize("text", ["R4", "chain"])
def test_batch_equals_per_draw(setup, text):
    _, cfg, table, grid = setup
    P = _draws(table, cfg)
    _, R, _ = phase2.specs(cfg)
    cz = R[text] if text != "chain" else {"cowos": 0.3, "hbm:skhynix": 1.0, "wafer:n3": "west_core.n3_share"}
    bb = bwest.simulate(P, cfg, grid)
    sb = bwest.simulate(P, cfg, grid, cz, base=bb)
    for i in range(N):
        b1 = west.simulate(batch.draw(P, i), cfg, grid)
        s1 = west.simulate(batch.draw(P, i), cfg, grid, cz, base=b1)
        for whole, one in ((bb, b1), (sb, s1)):
            for key in ("C", "C_used", "N_W", "B_W"):
                assert np.array_equal(np.asarray(whole[key])[i], np.asarray(one[key])), key
            for (pa, a), (pb, b) in zip(_leaves(whole["west_core"]), _leaves(one["west_core"])):
                assert pa == pb and np.array_equal(np.asarray(a)[i], np.asarray(b)), pa


def test_lean_keeps_what_runs_read(setup):
    _, cfg, table, grid = setup
    P = _draws(table, cfg)
    _, R, _ = phase2.specs(cfg)
    full_b = bwest.simulate(P, cfg, grid)
    lean_b = bwest.simulate(P, cfg, grid, lean=True)
    full_s = bwest.simulate(P, cfg, grid, R["R4"], base=full_b)
    lean_s = bwest.simulate(P, cfg, grid, R["R4"], base=lean_b, lean=True)
    for k in ("C", "C_used"):
        assert np.array_equal(full_s[k], lean_s[k]) and np.array_equal(full_b[k], lean_b[k])


def _central(table, cfg, **fix):
    P = core.values(table)
    P.update(fix)
    P["_N"] = 1
    return P


def test_stock_accounting(setup):
    """With no retirement inside the run, the installed stock rises by exactly each quarter's installs; with the build-out's own life,
    by no more, and by less in some quarter (no build-out here: power held at GW0)."""
    _, cfg, table, grid = setup
    P = _central(table, cfg, **{"west.hw_life_q": 1000.0})
    d = west_core.levels(P, cfg, grid)["us"]
    inst, add = d["installed"][0], d["added_q"][0]
    assert np.allclose(np.diff(inst), add[1:], rtol=1e-12)
    assert np.isclose(inst[0] - d["installed_end2026"][0], add[0], rtol=1e-12)
    d2 = west_core.levels(_central(table, cfg), cfg, grid)["us"]  # the build-out's own life: cohorts leave
    inst2, add2 = d2["installed"][0], d2["added_q"][0]
    assert (np.diff(inst2) <= add2[1:] + 1e-9 * inst2[1:]).all() and (np.diff(inst2) < add2[1:] * (1 - 1e-6)).any()


def test_install_lag_reproduces_cts_65pct(setup):
    """A one-quarter lag at the sales path's own growth puts about CTS's 65% of 2026's sales in by its end (2026's sales read from
    the table: D-RS-PX1-02 re-derived them from NVIDIA's revenue)."""
    _, cfg, table, grid = setup
    P = _central(table, cfg, **{"west_core.install_lag_q": 1.0, "west_core.sales_scale": 1.0})
    S0, _, _, years, c0 = west_core.shipments(P, cfg, grid, {}, 1)
    s26 = S0[0, years == 2026]
    assert np.isclose(s26.sum(), P["west_core.sales.2026"], rtol=1e-12)  # the year's sales (17e6 until D-RS-PX1-02)
    share = s26[:3].sum() / s26.sum()  # a one-quarter lag: 2026Q1-Q3 sales are installed by the year's end
    assert 0.60 < share < 0.70, share


def test_chain_gates(setup):
    _, cfg, table, grid = setup
    P = _central(table, cfg)
    S0, S, _, years, c0 = west_core.shipments(P, cfg, grid, {}, 1)
    assert np.array_equal(S, S0)
    start = int(round(P["scenario.cut_start_q"]))
    _, S, _, _, _ = west_core.shipments(P, cfg, grid, {"cowos": 0.5}, 1)
    w = np.zeros(S0.shape[1], bool)
    end = c0 + start + int(round(P["scenario.sunset_q"])) if cfg["model"].get("sunset") else S0.shape[1]
    w[c0 + start : end] = True  # the cut window (core.cut_window: to the sunset where the controls lapse)
    assert np.allclose(S[0, w], 0.5 * S0[0, w], rtol=1e-12) and np.array_equal(S[0, ~w], S0[0, ~w])
    _, S, _, _, _ = west_core.shipments(P, cfg, grid, {"hbm:skhynix": 1.0}, 1)
    h, sh = P["west_core.hbm_spare"], np.array([P[f"west_core.hbm_share.{v}"] for v in west_core.VENDORS])
    assert np.allclose(S[0, w], S0[0, w] * min(1.0, (1 + h) * (1 - sh[0] / sh.sum())), rtol=1e-12)
    _, S, _, _, _ = west_core.shipments(P, cfg, grid, {"wafer:n4": 0.01}, 1)  # within the wafer headroom: no loss
    assert np.array_equal(S, S0)


def test_power_merit_order(setup):
    _, cfg, table, grid = setup
    H = np.array([[1.0, 2.0, 3.0]])  # cohorts, oldest first
    kw = np.array([[3.0, 2.0, 1.0]])  # the newest needs the least
    assert np.isclose(west_core._powered(H, kw, np.array([100.0]))[0], 6.0)  # all powered
    assert np.isclose(west_core._powered(H, kw, np.array([3.0]))[0], 3.0)  # the newest only
    assert np.isclose(west_core._powered(H, kw, np.array([5.0]))[0], 3.0 + 1.0)  # newest, then half the middle
    P = _draws(table, cfg, 20)
    d = west_core.levels(P, cfg, grid)
    for r in west_core.REGIONS:
        assert (d[r]["powered"] <= d[r]["installed"] * (1 + 1e-12)).all()
        assert np.allclose(d[r]["unpowered_gw"], np.maximum(d[r]["need_gw"] - d[r]["gw"], 0))
        assert (d[r]["power_short"] == 0).all()  # a baseline loses no power to a shock
        # min (default): in use = min(supply path, power path), and the binding side is the smaller
        assert np.allclose(d[r]["powered"], np.minimum(d[r]["installed"], d[r]["power_capacity"]), rtol=1e-12)
        pb = d[r]["power_bound"]
        assert (d[r]["power_capacity"][pb] <= d[r]["installed"][pb] * (1 + 1e-12)).all()
        assert (d[r]["power_capacity"][~pb] >= d[r]["installed"][~pb] * (1 - 1e-12)).all()
    pw = west_core.levels(P, west_core.config(cfg, paths="power"), grid)  # diagnostic: the D-RS-C2-03 cap
    m = 1 + P["west.chip_margin"][:, None]
    for r in west_core.REGIONS:
        assert (pw[r]["need_gw"] <= m * pw[r]["gw"] * (1 + 1e-9)).all()


def test_paths_diagnostics(setup):
    """min installs every chip shipped (as the supply diagnostic, whose power follows demand: all powered); the power diagnostic
    installs no more than min."""
    _, cfg, table, grid = setup
    P = _draws(table, cfg, 20)
    d = west_core.levels(P, cfg, grid)
    s = west_core.levels(P, west_core.config(cfg, paths="supply"), grid)
    p = west_core.levels(P, west_core.config(cfg, paths="power"), grid)
    for r in west_core.REGIONS:
        assert np.array_equal(d[r]["inflow"], s[r]["inflow"]) and np.array_equal(d[r]["installed"], s[r]["installed"])
        assert np.allclose(s[r]["powered"], s[r]["installed"], rtol=1e-9)
        assert (p[r]["inflow"] <= d[r]["inflow"] * (1 + 1e-12)).all()
        assert np.array_equal(d[r]["installed_end2026"], p[r]["installed_end2026"])


def test_chain_cut_variant_power_bites_below_the_cap(setup):
    _, cfg0, table, grid = setup
    cfg = west_core.config(cfg0, paths="power")
    P = _draws(table, cfg, 40)
    b = west_core.levels(P, cfg, grid)
    s = west_core.levels(P, cfg, grid, {"cowos": 0.5}, base=b)
    for r in west_core.REGIONS:
        assert (s[r]["inflow"] <= b[r]["inflow"] * (1 + 1e-12)).all()
        assert (s[r]["installed"] <= b[r]["installed"] * (1 + 1e-12)).all()
        assert np.array_equal(s[r]["gw"], b[r]["gw"]) and (s[r]["power_short"] == 0).all()
        lost = (b[r]["installed"] - s[r]["installed"])[:, -1] > 0
        assert lost.any()  # a half cut on CoWoS binds somewhere


def test_share_bounds_hold_cts_80pct(setup):
    """The share rows widen CTS's p10-p90 to bounds; the PERT draw puts close to 80% of draws back inside the stated p10-p90."""
    _, cfg, table, grid = setup
    u = (np.arange(200000) + 0.5) / 200000
    r = core.ranged(table)
    for row, lo, hi in (("west_core.us_share", 0.67, 0.80),):
        fam = core.judged(sampling_args(cfg)[0], row, *r[row])
        x = core._from_quantile(u, *r[row], fam)
        inside = ((x >= lo) & (x <= hi)).mean()
        assert 0.72 < inside < 0.88, (row, inside)


# D-RS-EUNDO-01 (ruling 0b): the frozen level anchor of D-RS-PX1-DEV-02 (FROZEN_SOLD_2022Q4_2025 /
# FROZEN_SOLD_2026Q1_Q3 / FROZEN_CN_2022Q4_2026Q3 and the frozen shares: PX1's own sales numbers, hard-coded) is gone: its constants
# were the level E undoes. Its role (an edit to a sales or share row trips a test) is held by the live-table value registry below
# (_cts_a38_registry / test_sales_rows_are_cts_a38_points, D-RS-RRTRIAGE-06), which checks every row exactly against the evidence
# quotes; the table anchor below still catches a broken lag or unit.
Q4_SHARE_2026 = 0.309  # calendar Q4's share of 2026 sales in B300e (the same derivation: NVIDIA 2,584,581 of
#                                         8,183,270, each quarter at its own mix; the others at NVIDIA's revenue share): replaces the
#                                         fiscal-revenue 0.29 of D-RS-PX1-DEV-01


def _end2026_anchor(table, region):
    """The same derivation from the table's own rows (sales and cn_sales, the region's central share), computed apart from the model's
    shapes and lag: a one-quarter lag installs 2022Q4 .. 2026Q3 (a quarter of 2022, 2023-25 whole, 2026 less its calendar Q4).
    Catches a broken lag or unit even after a deliberate edit to the rows; the value registry (_cts_a38_registry) catches the level.
    B300e."""
    c = lambda k: float(table.loc[k, "value_central"])  # noqa: E731
    sold = sum(
        c(f"west_core.{r}.2022") / 4 + sum(c(f"west_core.{r}.{y}") for y in (2023, 2024, 2025)) + (1 - Q4_SHARE_2026) * c(f"west_core.{r}.2026")
        for r in ("sales", "cn_sales")
    )
    share = c("west_core.us_share") + (c("west_core.allies_share") if region == "west" else 0.0)
    return share * sold


def _end2026_gate(d, P, table):
    """(ok, rows): the core's end-2026 stock against the table's own derivation (D-RS-EUNDO-01: the frozen half removed), the old
    bar's tightness: median within 15%, the anchor inside p10-p90, US and West."""
    ok, rows = True, []
    for r in ("us", "west"):
        b = d[r]["installed_end2026"] / P["west_core.h100e_per_b300e"]
        p10, p50, p90 = np.percentile(b, [10, 50, 90])
        for kind, a in (("table", _end2026_anchor(table, r)),):
            ok &= bool(abs(p50 / a - 1) < 0.15 and p10 < a < p90)
            rows.append((r, kind, round(a), round(p10), round(p50), round(p90)))
    return ok, rows


def _gate_draws(table, cfg, grid, **fix):
    names, X = sample(table, 2000, 1, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    P.update({k: np.full(len(X), v) for k, v in fix.items()})
    return west_core.levels(P, cfg, grid), P


def _sales_times(table, f):
    """The table with every west_core.sales.<y> row (low, central, high) multiplied by f."""
    t = table.copy()
    for k in t.index:
        if k.startswith("west_core.sales.") and k != "west_core.sales_scale":
            for col in ("value_low", "value_central", "value_high"):
                if str(t.loc[k, col]) != "":
                    t.loc[k, col] = repr(float(t.loc[k, col]) * f)
    return t


def test_end2026_gate(setup):
    """The core's end-2026 US and West stocks sit on the table's own sales derivation (D-RS-PX1-DEV-01; the frozen half of
    D-RS-PX1-DEV-02 replaced by the value registry, D-RS-EUNDO-01). The ratio to CTS is printed, not asserted
    (test_end2026_cts_ratio_diagnostic)."""
    _, cfg, table, grid = setup
    d, P = _gate_draws(table, cfg, grid)
    ok, rows = _end2026_gate(d, P, table)
    assert ok, rows


def _cts_a38_registry(table):
    """The failures of the value registry (D-RS-RRTRIAGE-06, FB-RR-02; D-RS-EUNDO-01): the in-force west_core.sales.2022..2026
    centrals equal CTS Table A38's points as the evidence rows state them (USC1-CTS-011..-014-g1), 2027's central is CTS's 47M
    (USC1-CTS-015-g1), and us_share's central is 0.75. Empty when all hold."""
    import pandas as pd

    ev = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    # year: (evidence row, US designers B300e, Chinese designers B300e): A38's first two cells after the year (D-RS-EUNDO-02 adds cn)
    rows = {
        2022: ("USC1-CTS-011-g1", 250_000, 11_000),
        2023: ("USC1-CTS-011-g1", 590_000, 15_000),
        2024: ("USC1-CTS-012-g1", 2_200_000, 68_000),
        2025: ("USC1-CTS-013-g1", 6_300_000, 220_000),
        2026: ("USC1-CTS-014-g1", 17_000_000, 450_000),
        2027: ("USC1-CTS-015-g1", 47_000_000, 1_100_000),
    }
    bad = []
    for y, (eid, x, cn) in rows.items():
        if float(table.loc[f"west_core.sales.{y}", "value_central"]) != x:
            bad.append((y, "table", table.loc[f"west_core.sales.{y}", "value_central"], x))
        if float(table.loc[f"west_core.cn_sales.{y}", "value_central"]) != cn:  # D-RS-EUNDO-02 (FB-EU-03)
            bad.append((y, "cn_table", table.loc[f"west_core.cn_sales.{y}", "value_central"], cn))
        stated = ev.loc[eid, "quote"].replace(",", "")
        if not re.search(rf"(?<!\d){y} (\(forecast\) )?{x}(?!\d)", stated):  # bounded, no prefix match (D-RS-EUNDO-01b)
            bad.append((y, "evidence", eid, x))
        if not re.search(rf"(?<!\d){y} (\(forecast\) )?{x} {cn}(?!\d)", stated):  # the Chinese-designers cell right after it
            bad.append((y, "cn_evidence", eid, cn))
    if float(table.loc["west_core.us_share", "value_central"]) != 0.75:
        bad.append(("us_share", table.loc["west_core.us_share", "value_central"], 0.75))
    if float(table.loc["west_core.allies_share", "value_central"]) != 0.097:  # D-RS-EUNDO-02: 0.847 - 0.75
        bad.append(("allies_share", table.loc["west_core.allies_share", "value_central"], 0.097))
    if not re.search(r"United States and US allies .*(?<![\d.])84\.7%", ev.loc["USC1-CTS-004", "quote"]):
        bad.append(("allies_share", "evidence", "USC1-CTS-004", "84.7%"))
    return bad


def test_sales_rows_are_cts_a38_points(setup):
    """Value registry (FB-RR-02, D-RS-RRTRIAGE-06; D-RS-EUNDO-01, -02): the in-force west_core.sales.2022..2026 centrals equal
    CTS Table A38's points as the evidence rows state them (USC1-CTS-011..-014-g1), 2027's central is CTS's 47M (USC1-CTS-015-g1),
    west_core.cn_sales.2022..2027 equal A38's Chinese-designers cells, us_share's central is 0.75 and allies_share's 0.097 (USC1-CTS-004's
    84.7% less 0.75): an edit to the level must change this test visibly."""
    _, cfg, table, grid = setup
    bad = _cts_a38_registry(table)
    assert not bad, bad


def test_end2026_gate_catches_a_broken_lag_or_units(setup):
    """The gate still catches what the CTS bar caught: an install lag of a year, or installs left in H100e."""
    _, cfg, table, grid = setup
    d, P = _gate_draws(table, cfg, grid, **{"west_core.install_lag_q": 4.0})
    assert not _end2026_gate(d, P, table)[0]
    d, P = _gate_draws(table, cfg, grid)
    P1 = dict(P)
    P1["west_core.h100e_per_b300e"] = np.ones_like(np.asarray(P["west_core.h100e_per_b300e"], dtype=float))
    assert not _end2026_gate(d, P1, table)[0]


@pytest.mark.parametrize("f", [0.5, 2.0, 3.0])
def test_end2026_gate_catches_a_level_change(setup, f):
    """D-RS-PX1-DEV-02 / D-RS-EUNDO-01: every sales row x 0.5, x 2 or x 3 fails (the value registry sees the level; the table
    anchor moves with it)."""
    _, cfg, table, grid = setup
    t = _sales_times(table, f)
    bad = _cts_a38_registry(t)
    assert {b[0] for b in bad if b[1] == "table"} == set(range(2022, 2028)), bad


def test_end2026_gate_catches_a_share_change(setup):
    """D-RS-PX1-DEV-02: us_share fixed at 0.4 fails."""
    _, cfg, table, grid = setup
    d, P = _gate_draws(table, cfg, grid, **{"west_core.us_share": 0.4})
    assert not _end2026_gate(d, P, table)[0]


def test_end2026_cts_ratio_diagnostic(setup):
    """Diagnostic, never failing: the core's end-2026 medians over CTS's 16M (US) and 18M (US + allies) B300e (USC1-CTS-001/-004)."""
    _, cfg, table, grid = setup
    d, P = _gate_draws(table, cfg, grid)
    for r, cts in (("us", 16e6), ("west", 18e6)):
        p50 = float(np.median(d[r]["installed_end2026"] / P["west_core.h100e_per_b300e"]))
        print(f"end-2026 {r}: core p50 {p50 / 1e6:.2f}M B300e, CTS {cts / 1e6:.0f}M, ratio {p50 / cts:.3f}")


def test_timing_end_of_quarter_and_start_fill(setup):
    """west._sites records P_W[t] at the start of step t (P_W[0] = P_W0); the core reads the end of quarter t as P_W[t + 1]. Without
    the start fill the build-out energises nothing in step 0 (P_W[1] = P_W0: the dead first quarter); under the core it does."""
    cfg0, cfg, table, grid = setup
    P = _draws(table, cfg, 8)
    off = bwest.simulate(P, cfg0, grid)
    assert np.allclose(off["P_W"][:, :2], P["west.P_W0"], rtol=1e-12, atol=0)  # the dead first quarter (to rounding)
    on = bwest.simulate(P, cfg, grid)
    pw = on["_bo"]["P_W"]
    assert np.allclose(pw[:, 0], P["west.P_W0"], rtol=1e-12, atol=0) and (pw[:, 1] > P["west.P_W0"] * 1.01).all()
    g = on["west_core"]["us"]
    assert np.allclose(g["gw"][:, :-1], g["gw0"][:, None] * pw[:, 1:] / P["west.P_W0"], rtol=1e-12)
    assert (g["added_q"][:, :2] > 0).all()  # 2027Q1-Q2 install


def test_anchored_power(setup):
    """anchored: GW0 is the evidence row (x the share ratio for the West) and the end-2026 stock needs (1 + margin) x GW0."""
    _, cfg, table, grid = setup
    P = _draws(table, cfg, 30)
    d = west_core.levels(P, cfg, grid)
    m = 1 + P["west.chip_margin"]
    for r in west_core.REGIONS:
        assert np.allclose(d[r]["need_gw_end2026_rated"] * d[r]["kw_scale"], m * d[r]["gw0"], rtol=1e-12)
    assert np.allclose(d["us"]["gw0"], P["west_core.gw0.us"], rtol=0)


def test_min_passes_a_chain_cut_to_the_supply_path(setup):
    """min (default): a chain cut lowers the supply path by the cut's supply ratio in every draw; compute follows it in full where
    supply binds (the stock needs no more than the power) and by no more than the cut where power binds."""
    _, cfg, table, grid = setup
    P = _draws(table, cfg, 60)
    b = west_core.levels(P, cfg, grid)
    s = west_core.levels(P, cfg, grid, {"cowos": 0.3}, base=b)
    r, late = "west", -1
    ratio_inst = s[r]["installed"][:, late] / b[r]["installed"][:, late]
    ratio_pow = s[r]["powered"][:, late] / b[r]["powered"][:, late]
    assert (ratio_inst < 1).all() and np.array_equal(s[r]["gw"], b[r]["gw"])
    sup = ~s[r]["power_bound"][:, late] & ~b[r]["power_bound"][:, late]
    assert np.allclose(ratio_pow[sup], ratio_inst[sup], rtol=1e-9)  # supply binds in both runs: the cut reaches compute in full
    assert (ratio_pow >= ratio_inst - 1e-12).all()  # never more than the cut


def test_us_never_above_west(setup):
    """D-RS-C2-07 (CHECK_c2 FAIL): the West's share is the US share plus the allies' own row, so US installs, stock and power are at
    most the West's in every draw (here 10,000: seeds 1-5 x 2,000), and the West's share keeps CTS's 84.7% central."""
    _, cfg, table, grid = setup
    for seed in (1, 2, 3, 4, 5):
        names, X = sample(table, 2000, seed, *sampling_args(cfg))
        P = batch.values_batch(table, names, X)
        d = west_core.levels(P, cfg, grid)
        assert (d["us"]["installed_end2026"] <= d["west"]["installed_end2026"]).all()
        assert (d["us"]["installed"] <= d["west"]["installed"] * (1 + 1e-12)).all()
        assert (d["us"]["gw0"] <= d["west"]["gw0"]).all()
        w = P["west_core.us_share"] + P["west_core.allies_share"]
        assert 0.82 < np.median(w) < 0.87
