"""Lane COV239 (D-RS-COV239-01, the owner's ruling of 9 Dec): servicing / licence coverage under reallocation. Against a fixture made
with 2e160aaf's code (the decision commit f65d5966 changes no code), China's outputs for the headline and fold pairs under realloc
none / mix / floor / full (and floor / full with idle_tools, and with service_local) are checked:
  - realloc none and mix: bit-identical under the new default;
  - floor / full under realloc_coverage_free: bit-identical to the old code (the variant is the rule before);
  - floor / full under the default (realloc_coverage lost): differ, and only through the tools channel's effect (and, under
    service_local, the service channel): the inputs the channels read are unchanged;
  - the draws of every key are unchanged.
The fixture is made by running `snapshot` in a `git archive 2e160aaf` tree:
    cd <archive> && PYTHONPATH=. python <this file> <out.npz>
"""

import sys
from pathlib import Path

import numpy as np
import pytest

FIXTURE = Path(__file__).parent / "fixtures" / "cov239_pre_2e160aaf.npz"
N, SEED = 16, 7
PAIRS = ("match_s4281", "match_fold")
RESP = {
    "none": ["realloc_none"],
    "mix": ["realloc_mix"],
    "floor": ["realloc_floor"],
    "full": ["realloc_full"],
    "floor_idle": ["realloc_floor", "idle_tools"],
    "full_idle": ["realloc_full", "idle_tools"],
    "mix_idle": ["realloc_mix", "idle_tools"],
}
LOCAL = ("floor", "full", "mix")  # also run with model.service_local true (the OEM local staff in the cover)


def _combos():
    out = []
    for pol in PAIRS:
        for k, resp in RESP.items():
            out.append((f"{pol}|{k}", pol, resp, {}))
        for k in LOCAL:
            out.append((f"{pol}|{k}|local", pol, RESP[k], {"service_local": True}))
    return out


def snapshot(extra_model=None):
    """{"keys": sampled row keys, "P:<key>": draws, "C:<combo>" / "NZ:<combo>" / "RA:<combo>" / "RR:<combo>": China's outputs}."""
    from grid import build as gb
    from model import bchina, bseries
    from pipeline.validation.a3_responses import combine

    cfg0, table, grid, lib = gb.setup()
    # D-RS-CUTSTART-01b: the fixture predates the statutory cut-start floor, so its draws are the draw before
    # the fixture predates the PILZ merge's default flips (D-PILZ-MERGE-INTEG-05): it runs in the state it was taken in
    from pipeline.runs.replicate import PRE_PILZ_MERGE

    cfg0 = dict(cfg0, model=dict(cfg0["model"], cut_start_floor="none", **PRE_PILZ_MERGE))
    P = gb.batch_P(table, cfg0, SEED, N)
    flat = {}

    def walk(x, key):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, f"{key}/{k}")
        else:
            a = np.asarray(x)
            if a.dtype.kind in "biuf":
                flat[key] = a.astype(float)

    for k, v in P.items():
        walk(v, str(k))
    combos = _combos()
    out = {"keys": np.array(sorted(flat)), "combos": np.array([c[0] for c in combos])}
    for k in out["keys"]:
        out[f"P:{k}"] = flat[str(k)]
    for cid, pol, resp, over in combos:
        mi = gb._mi(lib, pol)
        c_A, fl = combine(lib, dict(mi.c_A), resp)
        # D-PILZ-MERGE-SMUGGLING-01: the fixture predates the smuggled_anchor flip (2e160aaf ran the rule before, fab)
        # D-PILZ-MERGE-SMUGGLING-03: and its response without the one-for-one bound (share)
        base_model = dict(cfg0["model"], smuggled_anchor="fab", smuggled_response="share") if "smuggled_anchor" in cfg0["model"] else cfg0["model"]
        cfg = dict(cfg0, model=dict(base_model, **mi.cfg_model, **fl, **over, **(extra_model or {})))
        Pd = bseries.derived(P, cfg)
        base = bchina.simulate(Pd, cfg, grid)
        r = bchina.simulate(Pd, cfg, grid, c_A, base=base)
        out[f"C:{cid}"], out[f"NZ:{cid}"] = np.asarray(r["C"], float), np.asarray(r["N_Z"], float)
    return out


@pytest.fixture(scope="module")
def old():
    return np.load(FIXTURE, allow_pickle=False)


def _diff(old, new, kind):
    return [
        str(c)
        for c in old["combos"]
        if str(c).split("|")[1].startswith(kind) and not all(np.array_equal(old[f"{v}:{c}"], new[f"{v}:{c}"], equal_nan=True) for v in ("C", "NZ"))
    ]


def test_default_none_and_mix_bit_identical_and_floor_full_move(old):
    new = snapshot()
    keys = [str(k) for k in old["keys"]]
    assert set(keys) <= {str(k) for k in new["keys"]}
    bad = [k for k in keys if not np.array_equal(old[f"P:{k}"], new[f"P:{k}"])]
    assert not bad, f"{len(bad)} of {len(keys)} keys draw differently: {bad[:5]}"
    assert not _diff(old, new, "none"), "realloc none changed"
    assert not _diff(old, new, "mix"), "realloc mix changed"
    moved = set(_diff(old, new, "floor")) | set(_diff(old, new, "full"))
    for pol in PAIRS:
        assert f"{pol}|full" in moved and f"{pol}|floor" in moved, f"the ruling moved nothing for {pol}: {sorted(moved)}"


def test_realloc_coverage_free_reproduces_the_old_rule(old):
    new = snapshot({"realloc_coverage": "free"})
    bad = [str(c) for c in old["combos"] if not all(np.array_equal(old[f"{v}:{c}"], new[f"{v}:{c}"], equal_nan=True) for v in ("C", "NZ"))]
    assert not bad, f"realloc_coverage_free differs from the code before: {bad}"


def test_realloc_coverage_free_is_a_library_variant():
    import yaml

    toy = yaml.safe_load((Path(__file__).parents[1] / "configs" / "toy.yaml").read_text())
    assert toy["model"]["realloc_coverage"] == "lost"
    assert toy["variants"]["realloc_coverage_free"] == {"realloc_coverage": "free"}


if __name__ == "__main__":
    np.savez_compressed(sys.argv[1], **snapshot())


def _setup6():
    import yaml

    from model.core import apply_overrides, load_params, make_grid

    cfg = yaml.safe_load(open(Path(__file__).parents[1] / "configs" / "toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


@pytest.mark.parametrize("variant", ["default", "mechanisms_all", "realloc_coverage_free"])
def test_batch_equals_per_draw_under_the_ruling(variant, monkeypatch):
    """bchina (the kernel and the numpy path) = china under the new default, with service_local and idle_tools (mechanisms_all), and
    under the variant."""
    from model import batch, bchina_jit, phase2
    from model.core import sample, sampling_args
    from model.scenarios import variant_cfg
    from tests.test_batch_china import _check

    cfg, table, grid = _setup6()
    c = dict(variant_cfg(cfg, variant), phase2=cfg["phase6"])
    names, X = sample(table, 6, 11, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    sp = phase2.specs(c)[0]
    sunset = dict(sp["M-full"], sunset=True)  # D-RS-COV239-01b (7): a sunset state (the service lever's window ends)
    sc = [None, "M", "M-mix", "M-floor", "M-full", "M-full-fold", "M-floor-fold", sunset]
    assert sp["M-full"]["realloc"] == "full"
    assert _check(c, grid, P, sc) == []
    if variant == "default":
        monkeypatch.setattr(bchina_jit, "ON", False)
        assert _check(c, grid, P, ["M-floor", "M-full", "M-full-fold", sunset]) == []


def _capture(mod, monkeypatch):
    """Wrap mod._groups so a run's groups can be read (the last call's)."""
    seen = {}
    orig = mod._groups

    def wrap(*a, **k):
        seen["g"] = orig(*a, **k)
        return seen["g"]

    monkeypatch.setattr(mod, "_groups", wrap)
    return seen


def test_floor_full_change_only_through_the_moved_tools_and_mix_is_unchanged(monkeypatch):
    """Per draw, at the centrals: lost against free. none and mix: every output equal. floor / full: the groups' service and fade are
    equal (the ruling moves no input); a moved scanner's multiplier u is strictly below the AI subfleet's own inside the service
    window and equal to it outside (D-RS-COV239-01c (5)); China's output changes."""
    from model import china, phase2
    from model.core import values
    from model.scenarios import variant_cfg

    cfg, table, grid = _setup6()
    p = values(table)
    sp = phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]
    free = variant_cfg(cfg, "realloc_coverage_free")
    base_l, base_f = china.simulate(p, cfg, grid), china.simulate(p, free, grid)
    assert np.array_equal(base_l["C"], base_f["C"])
    for name in ("M", "M-mix"):
        a, b = china.simulate(p, cfg, grid, sp[name], base=base_l), china.simulate(p, free, grid, sp[name], base=base_f)
        assert np.array_equal(a["C"], b["C"]) and np.array_equal(a["N_Z"], b["N_Z"])
        for k in a["realloc"]:
            for g in a["realloc"][k]:
                assert np.array_equal(a["realloc"][k][g], b["realloc"][k][g])
    lg = cfg["china"]["litho_group"]
    seen = _capture(china, monkeypatch)
    changed = False
    for name in ("M-floor", "M-full"):
        a = china.simulate(p, cfg, grid, sp[name], base=base_l)
        ga = seen["g"]
        b = china.simulate(p, free, grid, sp[name], base=base_f)
        gb_ = seen["g"]
        for g in ga:
            for w in ("ai", "rest"):
                assert np.array_equal(ga[g]["svc"][w], gb_[g]["svc"][w])
            assert np.array_equal(ga[g]["fade"], gb_[g]["fade"])
            assert gb_[g]["svc_un"] is None
        u, sa = ga[lg]["svc_un"], ga[lg]["svc"]["ai"]
        inside = sa < 1.0  # D-RS-COV239-01c: inside the window strictly below the native tools'; outside exactly equal
        assert u is not None and inside.any() and np.all(u[inside] < sa[inside]) and np.all(u[~inside] == sa[~inside])
        changed = changed or not np.array_equal(a["C"], b["C"])
    assert changed


def test_moved_scanners_are_covered_again_after_a_sunset(monkeypatch):
    """D-RS-COV239-01b (2), -01c (5): under M-full with a sunset, u < s_ai strictly while the lever cuts and u == s_ai == 1 exactly
    once the sunset restores servicing."""
    from model import china, phase2
    from model.core import values

    cfg, table, grid = _setup6()
    p = values(table)
    sp = phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]
    seen = _capture(china, monkeypatch)
    china.simulate(p, cfg, grid, dict(sp["M-full"], sunset=True), base=china.simulate(p, cfg, grid))
    g = seen["g"][cfg["china"]["litho_group"]]
    u, sa = g["svc_un"], g["svc"]["ai"]
    inside = sa < 1.0
    last = int(np.flatnonzero(inside)[-1])
    assert last < grid.n - 1 and np.all(sa[last + 1 :] == 1.0) and np.all(u[last + 1 :] == 1.0)
    assert np.all(u[inside] < sa[inside]) and np.all(u[~inside] == sa[~inside])


def test_the_moved_tools_clock_stops_with_the_service_window():
    """D-RS-COV239-01b (2): a service cut on steps 4-9 only: u is one outside the window's effect (before step 4, and once the cut
    is lifted), below one inside it."""
    from model import china, phase2
    from model.core import values

    cfg, table, grid = _setup6()
    p = values(table)
    sp = phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]
    t = np.arange(grid.n)
    win = np.where((t >= 4) & (t < 10), 1.0, 0.0)
    g = china._groups(p, cfg, grid, lambda *a, **k: win, c_A=sp["M-full"], first=4)
    lg = cfg["china"]["litho_group"]
    u = g[lg]["svc_un"]
    assert np.all(u[:4] == 1.0) and np.all(u[10:] == 1.0) and np.all(u[5:10] < 1.0)
    assert np.all(u <= g[lg]["svc"]["ai"] + 1e-12)


def _low_cover(p):
    q = dict(p)
    for k in list(q):
        if k.startswith("service.") and k.endswith(".cover"):
            q[k] = 0.02
        if k.startswith("service.") and (k.endswith(".cover_growth_q") or k.endswith(".cover_max")):
            q[k] = 0.0
    q["service.local_cover"], q["service.local_lag_q"] = 0.5, 0.0
    return q


def test_service_local_oem_staff_move_only_within_the_ai_fabs():
    """D-RS-COV239-01 (3), -01b (5): with service_local and a low Chinese cover (0.02; the OEMs' local staff 0.5 from the cut), the AI
    side's service multiplier under full is never above free's and strictly below it somewhere; without service_local exactly equal."""
    from model import china, phase2
    from model.core import values
    from model.scenarios import variant_cfg

    cfg, table, grid = _setup6()
    p = _low_cover(values(table))
    sp = phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]
    t = np.arange(grid.n)
    cut = lambda *a, **k: np.where(t >= 2, 1.0, 0.0)
    for local in (False, True):
        c = variant_cfg(cfg, "service_local") if local else cfg
        f = dict(c, model={**c["model"], "realloc_coverage": "free"})
        ga = china._groups(p, c, grid, cut, c_A=sp["M-full"], first=2)
        gf = china._groups(p, f, grid, cut, c_A=sp["M-full"], first=2)
        moved = False
        for g in ga:
            a, b = ga[g]["svc"]["ai"], gf[g]["svc"]["ai"]
            if not local:
                assert np.array_equal(a, b), g
            else:
                assert np.all(a <= b + 1e-12), g
                moved = moved or bool(np.any(a < b - 1e-9))
        assert moved or not local


def test_discrete_fade_form_in_the_batch_engine(monkeypatch):
    """D-RS-COV239-01b (4): under fade_form discrete (batch only; the grid's fade_discrete response), none and mix equal free's;
    floor / full run; each group's moved-tool loss is at least the AI subfleet's own (the same discrete term on the full share)."""
    from grid import build as gb
    from model import bchina, bseries
    from pipeline.validation.a3_responses import combine

    cfg0, table, grid, lib = gb.setup()
    P = gb.batch_P(table, cfg0, SEED, 8)
    mi = gb._mi(lib, "match_s4281")
    seen = _capture(bchina, monkeypatch)
    for r in ("realloc_none", "realloc_mix", "realloc_floor", "realloc_full"):
        c_A, fl = combine(lib, dict(mi.c_A), [r, "fade_discrete"])
        out = {}
        for cov in ("lost", "free"):
            cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **fl, realloc_coverage=cov))
            assert cfg["model"]["fade_form"] == "discrete"
            Pd = bseries.derived(P, cfg)
            out[cov] = bchina.simulate(Pd, cfg, grid, c_A, base=bchina.simulate(Pd, cfg, grid))
            if cov == "lost" and r in ("realloc_floor", "realloc_full"):
                us = [gs for gs in seen["g"].values() if gs.get("svc_un") is not None]
                assert us
                for gs in us:
                    assert np.all(1 - gs["svc_un"] >= (1 - gs["svc"]["ai"]) - 1e-12)
                lgs = seen["g"][cfg["china"]["litho_group"]]
                inside = lgs["svc"]["ai"] < 1.0  # D-RS-COV239-01c (5): strict inside the window
                assert inside.any() and np.all(lgs["svc_un"][inside] < lgs["svc"]["ai"][inside])
        if r in ("realloc_none", "realloc_mix"):
            assert np.array_equal(out["lost"]["C"], out["free"]["C"]) and np.array_equal(out["lost"]["N_Z"], out["free"]["N_Z"])
        else:
            assert np.all(np.isfinite(out["lost"]["C"]))


@pytest.mark.snapshot
def test_realloc_coverage_free_reproduces_the_default_snapshot_before_the_ruling():
    """D-RS-COV239-01a: the default replicate snapshot was re-taken (replicate_headline_40_cov239.csv; every moved row a floor / full
    state); the variant realloc_coverage_free equals the default's snapshot before (60dad58fc87f), kept, and byte-copied as the variant's.
    D-RS-CUTSTART-01a / D-RS-A5COMBO-01: that state predates the floor and LAGFIX-06 too (pin pre_lagfix06 sets both off)."""
    import hashlib
    import subprocess

    root = Path(__file__).parents[1]
    snaps = root / "tests" / "snapshots"
    a, b = snaps / "replicate_headline_40_60dad58fc87f.csv", snaps / "replicate_headline_40_realloc_coverage_free.csv"
    assert hashlib.sha256(a.read_bytes()).hexdigest() == hashlib.sha256(b.read_bytes()).hexdigest()
    # D-RS-LAGFIX-06c: the snapshot predates LAGFIX-06's delay lookup, so the check pins the lookup before (pre_lagfix06, which also sets the cut-start floor off: D-RS-A5COMBO-01)
    r = subprocess.run(
        [sys.executable, "-m", "pipeline.runs.replicate", "--check", "--variant", "realloc_coverage_free", "--pin", "pre_lagfix06"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]


def test_pre_0a0b_pin_predates_the_ruling():
    import yaml

    from pipeline.runs import pins

    cfg = yaml.safe_load((Path(__file__).parents[1] / "configs" / "toy.yaml").read_text())
    assert pins.apply_cfg(cfg, "pre_0a0b")["model"]["realloc_coverage"] == "free"


def _two_zero_levers():
    """A synthetic case (D-RS-COV239-01d): etch's two service levers (service_vendors share) each with a zero native cut and a full
    moved cut from step 2, under service_fade single with service_loss 1 and a short tau, so the summed moved loss nears two."""
    from model import phase2
    from model.core import values

    cfg, table, grid = _setup6()
    c = dict(cfg, model={**cfg["model"], "service_vendors": "share", "service_fade": "single"})
    p = dict(values(table))
    for k in list(p):
        if k.endswith("service_loss"):
            p[k] = 1.0
        if k.endswith("service_tau_q"):
            p[k] = 0.25
    sp = phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]
    t = np.arange(grid.n)
    on = np.where(t >= 2, 1.0, 0.0)
    cut = lambda lever, item, kind=None: on if kind == "moved" else np.zeros(grid.n)
    return c, p, grid, sp["M-full"], cut


def test_u_is_clipped_where_two_zero_native_cut_levers_sum_past_one():
    from model import china

    c, p, grid, c_A, cut = _two_zero_levers()
    g = china._groups(p, c, grid, cut, c_A=c_A, first=2)["etch"]
    assert len(c["china"]["groups"]["etch"]["service_levers"]) == 2
    u = g["svc_un"]
    assert np.all((u >= 0.0) & (u <= 1.0)) and np.any(u == 0.0)  # unclipped: 1 - 2 x (1 - exp(-since / 0.25)) < 0
    assert np.all(u[:2] == 1.0)


def test_u_is_clipped_in_the_batch_engine(monkeypatch):
    from model import batch, bchina
    from model.core import sample, sampling_args

    c, p, grid, c_A, cut = _two_zero_levers()
    cfg, table, _ = _setup6()
    names, X = sample(table, 3, 11, *sampling_args(dict(c, phase2=cfg["phase6"])))
    P = batch.values_batch(table, names, X)
    for k in list(P):
        if k.endswith("service_loss"):
            P[k] = np.ones_like(np.asarray(P[k], dtype=float))
        if k.endswith("service_tau_q"):
            P[k] = np.full_like(np.asarray(P[k], dtype=float), 0.25)
    T = grid.n
    on = np.where(np.arange(T) >= 2, 1.0, 0.0)
    monkeypatch.setattr(bchina._Cuts, "cut", lambda self, lever, item, kind=None: np.broadcast_to(on if kind == "moved" else np.zeros(T), (self.N, T)).copy())
    seen = _capture(bchina, monkeypatch)
    bchina.simulate(P, c, grid, c_A, base=bchina.simulate(P, c, grid))
    u = seen["g"]["etch"]["svc_un"]
    assert np.all((u >= 0.0) & (u <= 1.0)) and np.any(u == 0.0)
