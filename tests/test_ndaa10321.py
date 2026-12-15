"""D-RS-P2NDAA-01, -01a: FY27 NDAA Sec. 10321 (AI OVERWATCH, new ECRA 1758A) and 1758A(e) (remote access) as library
entries. Pins the text's thresholds and dates (SECTIONS.csv of H.R. 11244 as captured), the chip classes from the
captured specs, the 50% cap against the model's series, the no-double-count against the 19 Nov 2026 rule in the baseline (engine
formula, tied draw, a run), the compliant stream untouched, and that the old entries are unchanged."""

import csv
import functools
import hashlib
from pathlib import Path

import numpy as np
import pytest
import yaml

from library import load_library, to_model_inputs
from model import batch, china
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, tied_rows

ROOT = Path(__file__).resolve().parents[1]
CAP = Path(__file__).resolve().parents[1] / "validation/restructure/cap237/captures_2026-12-09"
CAPS = ROOT / "validation/restructure/p2ndaa/captures_2026-12-09"
OW, OW_T, OW_L, RA, RA_L = ("overwatch_ndaa10321", "overwatch_ndaa10321_tighten", "overwatch_ndaa10321_loosen", "remote_ndaa10321e", "remote_ndaa10321e_lowthr")

# The text (Sec. 10321, new ECRA 1758A): thresholds and dates as encoded
COVERED = dict(tpp=4800, tpp_pd16=2400, pd_a=1.6, tpp_pd32=1600, pd_b=3.2, dram=1400, interconnect=1100, sum_bw=1700)
RESTRICTED = dict(tpp=21000, dram=6500)
CAP_SHARE = 0.50  # (b)(4)(D): PRC + Macau <= 50% of that IC shipped for US end use
NOTICE_DAYS, REMOTE_DAYS, UPDATE_MONTHS, UPDATE_NOTICE_DAYS, CUT_START_DAYS = 15, 60, 18, 30, 150
I_SAME, I_LOWER = 0.10, 0.25  # D-RS-P2NDAA-01a (iii)

# Chip classes: (TPP, DRAM GB/s, designed for data centres) from the captured specs (D-RS-P2NDAA-01 item 2)
CHIPS = {
    "H20": (148e12 * 16 / 1e12, 4000, True),
    "H200": (1979 / 2 * 16, 4800, True),  # NVIDIA page: 1,979 TFLOPS 16-bit 'with sparsity'
    "MI308X": (653.7e12 * 16 / 1e12, 5320, True),  # 5.32 TB/s (two aggregators; Epoch's 10.3 TB/s set aside, open)
    "MI325X": (1307.4e12 * 16 / 1e12, 6000, True),
    "B30A": (72 / 8 / 2 * 1000 * 8 / 2, 4000, True),  # half of B300 (DGX B300 72 PF FP8 sparse / 8 GPUs, dense 1/2), half the HBM
    "B200": (72 / 8 / 2 * 1000 * 8, 8000, True),
    "B300": (72 / 8 / 2 * 1000 * 8, 8000, True),
    "R200": (4e15 * 16 / 1e12, 19200, True),
    "RTX Pro 6000D": (4700, 1398, False),  # just under the 4,800 / 1,400 lines; not marketed for data centres (RCC-028)
}
EXPECT = {
    "H20": "covered",
    "H200": "covered",
    "MI308X": "covered",
    "MI325X": "covered",
    "B30A": "covered",
    "B200": "restricted",
    "B300": "restricted",
    "R200": "restricted",
    "RTX Pro 6000D": "neither",
}


def classify(tpp, dram, dc, pd=None, interconnect=0.0):
    """1758A(f)(4)(A)(ii), (f)(4)(D)(i), (f)(7)(A): neither / covered / restricted (performance density where it is known)."""
    if not dc:
        return "neither"
    c = COVERED
    covered = (
        tpp >= c["tpp"]
        or (pd is not None and ((tpp >= c["tpp_pd16"] and pd >= c["pd_a"]) or (tpp >= c["tpp_pd32"] and pd >= c["pd_b"])))
        or dram >= c["dram"]
        or interconnect >= c["interconnect"]
        or dram + interconnect >= c["sum_bw"]
    )
    if not covered:
        return "neither"
    return "restricted" if tpp >= RESTRICTED["tpp"] or dram >= RESTRICTED["dram"] else "covered"


@functools.cache
def _lib():
    return load_library()


@functools.cache
def _setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    # the grid's PARAM_DIRS: the rows are in params_resp/ (D-RS-FIX237-01), the pinned params/ table stays as it was
    table = apply_overrides(load_params([ROOT / cfg["params_dir"], ROOT / "params_resp"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _row(table, name):
    r = table.loc[name]
    c = float(r.value_central)
    return tuple(float(x) if str(x).strip() not in ("", "nan") else c for x in (r.value_low, r.value_central, r.value_high))


def _sections():
    f = CAP / "SECTIONS.csv"
    if not f.exists():
        pytest.skip("lane CAP's SECTIONS.csv is not on this machine")
    return [r for r in csv.DictReader(open(f)) if r["section"] == "Sec. 10321"]


# --- the text -------------------------------------------------------------------------------------------------------------------


def test_thresholds_and_dates_are_the_texts():
    rows = _sections()
    q = " || ".join(r["quote_short"] for r in rows)
    assert "a total processing performance of 4,800 or more" in q
    assert "a total processing performance of 2,400 or more and a performance density of 1.6 or more" in q
    assert "a total processing performance of 1,600 or more and a performance density of 3.2 or more" in q
    assert "a total DRAM bandwidth of 1,400 gigabytes per second or more, interconnect bandwidth of 1,100 gigabytes per second" in q
    assert "sum of DRAM bandwidth and interconnect bandwidth of 1,700 gigabytes per second" in q
    assert "a total processing performance of 21,000 or more or a total DRAM bandwidth of 6,500 gigabytes per second or more" in q
    assert "will be not more than 50" in q and "of that covered integrated circuit" in q
    assert "Not fewer than 15 days prior to approving any license" in q
    assert "No later than 60 days after the date of the enactment of this section" in q
    assert "Beginning 18 months after the" in q and "not fewer than 30 days before the addition or modification takes effect" in q
    assert "Beginning on the date of the enactment of this section" in q
    assert "at an aggregate compute threshold determined by the Under Secretary" in q
    assert all(r["sha256_of_capture"] == "a540dbf42388d6ed03cf9031f8af3168cb626ac1522b4209c9e2f1f9af2d22a6" for r in rows)
    assert (COVERED["tpp"], COVERED["dram"], RESTRICTED["tpp"], RESTRICTED["dram"], CAP_SHARE) == (4800, 1400, 21000, 6500, 0.5)
    assert (NOTICE_DAYS, REMOTE_DAYS, UPDATE_MONTHS, UPDATE_NOTICE_DAYS) == (15, 60, 18, 30)


def test_captures_match_their_manifest():
    for r in csv.DictReader(open(CAPS / "manifest.csv")):
        if r["file"].startswith("~"):
            continue
        assert hashlib.sha256((CAPS / r["file"]).read_bytes()).hexdigest() == r["sha256"], r["file"]


# --- chip classes -----------------------------------------------------------------------------------------------------------------


def test_chip_classes_from_the_published_specs():
    got = {k: classify(*v) for k, v in CHIPS.items()}
    assert got == EXPECT
    assert round(CHIPS["H20"][0]) == 2368 and CHIPS["H20"][0] < COVERED["tpp_pd16"]  # H20 is covered by DRAM bandwidth only
    assert classify(CHIPS["H20"][0], 1399, True) == "neither"
    assert round(CHIPS["H200"][0]) == 15832 and round(CHIPS["MI325X"][0]) == 20918
    assert 18000 <= CHIPS["B30A"][0] <= 20000 < RESTRICTED["tpp"]  # B30A: covered, 1,000-3,000 TPP margin
    assert classify(*CHIPS["B30A"][:1], 4000, True) == classify(20000, 4000, True) == "covered"
    assert classify(CHIPS["MI308X"][0], 10300, True) == "restricted"  # Epoch's figure (set aside, open)


# --- the entries ------------------------------------------------------------------------------------------------------------------


def test_entries_hit_the_right_channel():
    lib = _lib()
    ow = to_model_inputs(lib.get(OW))
    assert lib.get(OW)["label"] == "FY27 NDAA Sec. 10321 (AI OVERWATCH)"
    assert ow.c_A == {"CHIPS_licensed": 1, "reach:CHIPS_licensed": "nonfab.licensed.reach.NDAA10321", "lag:CHIPS_licensed": 0, "sunset": False}
    assert ow.cfg_model == {"licensed_cap_rise": "none"}
    t = to_model_inputs(lib.get(OW_T)).c_A
    assert t["reach:CHIPS_licensed"] == "nonfab.licensed.reach"
    # D-RS-FIX237-06: the state's date is enactment + 18 months + 30 days on the calendar, counted from the DRAWN cut (it was 4.69 q
    # after the cut, which assumed the cut at day 150)
    # D-RS-RCREG-02: counted from the rounded cut (the start step is round(enact + 6.33), within half a quarter of the date)
    assert t["lag:CHIPS_licensed"] == "ndaa10323.enact_q+ndaa10321.tighten_after_enact_q-round(scenario.cut_start_q)"
    from pipeline.restructure import policy_run as pr

    mt = pr.module_table()
    after = float(mt.loc["ndaa10321.tighten_after_enact_q", "value_central"])
    assert after == pytest.approx((UPDATE_MONTHS * 365.25 / 12 + UPDATE_NOTICE_DAYS) / 91.3125, abs=1e-4)
    enact = float(mt.loc["ndaa10323.enact_q", "value_central"])
    assert enact + after - 2 == pytest.approx(4.22, abs=0.01)  # at the central cut, 2027Q3 (was 4.69 = day 150 assumed)
    assert (enact + after - 2) - ((UPDATE_MONTHS * 365.25 / 12 + UPDATE_NOTICE_DAYS - CUT_START_DAYS) / 91.31) < -0.4
    assert lib.get(OW_L)["status"] == "stub"
    ra = to_model_inputs(lib.get(RA))
    assert lib.get(RA)["label"] == "FY27 NDAA Sec. 10321 §1758A(e) remote access"
    assert ra.c_A == {"CHIPS_rented": 1, "reach:CHIPS_rented": "nonfab.rented.reach.NDAA10321e", "lag:CHIPS_rented": 0, "sunset": False}
    assert to_model_inputs(lib.get(RA_L)).c_A["reach:CHIPS_rented"] == "nonfab.rented.reach.NDAA10321e.lower"
    for i in (OW, OW_T, RA, RA_L):
        keys = to_model_inputs(lib.get(i)).c_A
        assert not any(k in keys for k in ("US", "NL", "JP", "CHIPS", "CHIPS_smuggled", "CHIPS_stockpile")), i
        assert "6040" not in lib.get(i)["label"] and "S.4281" not in lib.get(i)["label"]


def test_rows_and_their_tie():
    cfg, table, _ = _setup()
    assert _row(table, "nonfab.licensed.reach.NDAA10321") == (0.0, 0.0, 0.2)
    b = np.array(_row(table, "nonfab.rented.rule_reach"))
    for suffix, i in (("", I_SAME), (".lower", I_LOWER)):
        name = f"nonfab.rented.reach.NDAA10321e{suffix}"
        assert np.allclose(_row(table, name), i + (1 - i) * b, atol=1e-12), name
        assert tied_rows(cfg)[name] == "nonfab.rented.rule_reach"
    names, X = sample(table, 400, 7, *sampling_args(cfg))
    col = {n: X[:, k] for k, n in enumerate(names)}
    for suffix, i in (("", I_SAME), (".lower", I_LOWER)):
        assert np.allclose(col[f"nonfab.rented.reach.NDAA10321e{suffix}"], i + (1 - i) * col["nonfab.rented.rule_reach"], atol=1e-9)


# --- the 50% cap against the model's series ---------------------------------------------------------------------------------------


def test_the_50pct_cap_is_not_binding_in_aggregate_and_is_the_baselines_per_item():
    _, table, _ = _setup()
    x = _row(table, "nonfab.x_unit_mh100e")[1] * 4  # M H100e a year per unit of share
    fill_c, fill_hi = _row(table, "nonfab.licensed.share_fill")[1] * x, _row(table, "nonfab.licensed.share_fill")[2] * x
    us_c = _row(table, "west_core.sales.2027")[1] * _row(table, "west_core.us_share")[1] / 1e6  # M B300e a year installed in the US
    us_lo = _row(table, "west_core.sales.2027")[0] * _row(table, "west_core.us_share")[0] / 1e6
    # even counting a B300e as one H100e (it is several), China's licensed fill flow is a few percent of the aggregate 50% cap
    assert fill_c < 0.05 * CAP_SHARE * us_c and fill_hi < 0.2 * CAP_SHARE * us_lo
    # per item: the baseline's cap is 50% of ~1.7M US H200 (Q6-2-039), inside the row's range
    lo, c, hi = _row(table, "nonfab.licensed.cap")
    assert lo <= CAP_SHARE * 1.7 <= hi and c == pytest.approx(CAP_SHARE * 1.7)


# --- no double count against the 19 Nov rule ---------------------------------------------------------------------------------------


def _engine_cut(a, b):
    """china.simulate / bchina: a scenario's cut on rented compute relative to the baseline that carries the rule at b."""
    return 1.0 - (1.0 - np.maximum(a, b)) / (1.0 - b)


def test_no_double_count_arithmetic():
    b = np.linspace(0.0, 0.95, 20)
    for i in (I_SAME, I_LOWER):
        a = i + (1 - i) * b
        assert np.allclose(_engine_cut(a, b), i)  # exactly i of what the rule leaves
        assert np.allclose(b + _engine_cut(a, b) * (1 - b), a)  # total removed a, never b + a
    assert np.allclose(_engine_cut(b, b), 0.0)  # the IFR's own reach again: nothing added
    assert 0.55 + I_SAME * 0.45 == pytest.approx(0.595) and 0.55 + I_LOWER * 0.45 == pytest.approx(0.6625)


def _runs(entry, n=3, seed=11, legacy=False):
    cfg, table, grid = _setup()
    if legacy:  # D-RS-A5COMBO-01a: the cut-start draw before the statutory floor
        cfg = dict(cfg, model={**cfg["model"], "cut_start_floor": "none"})
    assert cfg["model"]["rented_rule"] == "drawn" and _row(table, "nonfab.rented.rule_prob") == (1, 1, 1)
    mi = to_model_inputs(_lib().get(entry))
    c = dict(cfg, model={**cfg["model"], **mi.cfg_model})
    import grid.build as gb

    P = gb.batch_P(table, c, seed, n)  # the grid's draws, with the library's module rows (ndaa10323.*, D-RS-FIX237-06)
    for k in range(n):
        p = batch.draw(P, k)
        base = china.simulate(p, c, grid)
        yield p, grid, base, china.simulate(p, c, grid, dict(mi.c_A), base=base)


@pytest.mark.parametrize("entry,i", [(RA, I_SAME), (RA_L, I_LOWER)])
def test_remote_entry_cuts_i_of_what_the_rule_leaves(entry, i):
    for p, grid, base, s in _runs(entry):
        first = grid.cut_step(p)
        r0, r1 = base["nonfab"]["rented"], s["nonfab"]["rented"]
        assert np.allclose(r1[:first], r0[:first], rtol=1e-12)  # nothing before the cut start
        on = np.arange(len(r0)) >= first
        assert np.allclose(r1[on], (1 - i) * r0[on], rtol=1e-9)  # (1 - i) of what the rule leaves
        for k in ("licensed", "smuggled", "stockpile", "compliant"):
            assert np.array_equal(s["nonfab"][k], base["nonfab"][k]), k


def test_overwatch_leaves_the_compliant_and_rented_streams():
    for p, grid, base, s in _runs(OW):
        for k in ("rented", "smuggled", "stockpile", "compliant"):
            assert np.array_equal(s["nonfab"][k], base["nonfab"][k]), k
        assert np.all(s["nonfab"]["licensed"] <= base["nonfab"]["licensed"] * (1 + 1e-12))


def test_tighten_denies_the_licensed_stream_from_month_18():
    # D-RS-A5COMBO-01a: on the draw before the floor (legacy). The engine dates the tighten step as round(cut) + round(enact + 6.33
    # - cut), two roundings, so its distance from the statutory date is bounded by 1 quarter, not the 0.5 D-RS-FIX237-06 states;
    # seed 11's legacy draws happen to sit within 0.5, the floored ones do not (0.72). The bound is kept on those draws; the floored
    # draws are checked below against the engine's own rule and the floor. The 0.5 claim is an open item.
    for p, grid, base, s in _runs(OW_T, legacy=True):
        lag = p["ndaa10323.enact_q"] + p["ndaa10321.tighten_after_enact_q"] - round(p["scenario.cut_start_q"])  # D-RS-RCREG-02
        assert 0.6 < lag < 6.8  # counted from the drawn cut (D-RS-FIX237-06)
        start = grid.cut_step(p) + grid.steps(lag)
        assert abs(start / grid.spq - (p["ndaa10323.enact_q"] + p["ndaa10321.tighten_after_enact_q"])) <= 0.5 + 1e-9
        lic0, lic1 = base["nonfab"]["licensed"], s["nonfab"]["licensed"]
        assert np.allclose(lic1[:start], lic0[:start], rtol=1e-12)
        assert np.allclose(lic1[start:], (1 - p["nonfab.licensed.reach"]) * lic0[start:], rtol=1e-9, atol=1e-12)


def test_tighten_on_the_floored_draws_follows_the_engine_rule_and_the_floor():
    """D-RS-A5COMBO-01a: on the default draws, the tighten starts at the cut step plus the rounded lag (the engine's rule), after the
    statutory floor, and the licensed stream is untouched before it and cut by the reach from it."""
    for p, grid, base, s in _runs(OW_T):
        lag = p["ndaa10323.enact_q"] + p["ndaa10321.tighten_after_enact_q"] - round(p["scenario.cut_start_q"])  # D-RS-RCREG-02
        start = grid.cut_step(p) + grid.steps(lag)
        assert grid.cut_step(p) / grid.spq >= p["ndaa10323.enact_q"] + p["ndaa10323.rule_q"]
        # D-RS-RCREG-02: counted from the rounded cut, the start is within half a quarter of the statutory date (was 1 quarter)
        assert abs(start / grid.spq - (p["ndaa10323.enact_q"] + p["ndaa10321.tighten_after_enact_q"])) <= 0.5 + 1e-9
        lic0, lic1 = base["nonfab"]["licensed"], s["nonfab"]["licensed"]
        assert np.allclose(lic1[:start], lic0[:start], rtol=1e-12)
        assert np.allclose(lic1[start:], (1 - p["nonfab.licensed.reach"]) * lic0[start:], rtol=1e-9, atol=1e-12)


# --- the old entries stay as history ----------------------------------------------------------------------------------------------

# byte-equal to integration 51089fc7: the sha256 of each entry's bytes there (D-RS-NDAA237-REL-02: pinned, so a clone without
# that commit checks the same bytes)
OLD = {
    "match_rasa": "7d6e948ca69f955a0954fc0389771a1856117314a2ddf577ff1b0a411ad768f8",
    "match_measures_all": "73fd266f5261a0b49a7d4ce5b1f93e44159304f16841a724f3a660ce9f4d5acb",
    "match_ndaa6040_all_measures": "a286cf8aef4f2c20731c41d74888d36c7c0d99b71914b9d3c5771b919f91a17a",
    "match_ndaa6040_text_measures": "7a813867b033403bfce93469a95bb5ffdd95250bca8f860249d73133cd93f1f6",
    "match_ndaa6040_text": "da9c0e43b794532469945a29801573f9c2f88ec1dac21308234424b98e75daa1",
    "match_ndaa6040": "770b4a64b9119da00d6d75867cc28ed776765390b179284b2ccf5a06262b1107",
    "text_sa6691": "bcf3ea4cbcd0869d7867432440811f2576521fc439a1309f9d26e39788c3a503",
}


def test_old_entries_unchanged():
    import hashlib

    for name, sha in OLD.items():
        f = f"library/policies/{name}.yaml"
        assert hashlib.sha256((ROOT / f).read_bytes()).hexdigest() == sha, name
    cfg, table, _ = _setup()
    assert cfg["measures"]["OVERWATCH"] == {"CHIPS_licensed": 1, "reach:CHIPS_licensed": "nonfab.licensed.reach.NDAA"}
    assert _row(table, "nonfab.licensed.reach.NDAA") == (0.0, 0.0, 0.1)
    assert cfg["measures"]["RASA"]["reach:CHIPS_rented"] == "nonfab.rented.rule_reach"
