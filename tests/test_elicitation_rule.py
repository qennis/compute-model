"""The range rule's replacement branches (CONVENTIONS.md section 2 (b), (c); D-RS-RULE-01, D-RS-RULE-03, -03b).

Every case the rule lists, on synthetic answers only (no elicitation has run; no parameter value is read or changed):
dropped expert; registration after the first answer; shared employer; shared source; missing class -> widen only; quantile
averaging refused; both width floors; ineligible row refused; self-authored C row eligible; a grade lowered after adoption is not
eligible; direction symmetry; a slice never drawn; p_one never retired. Plus the fixes of D-RS-RULE-03b (CHECK_RULE2_FABLE.csv):
the range rule grants (b) / (c) only on a qualifying result with the row's true incumbent (R2-01); (b) independence by source id,
testimony and class from the evidence record (R2-02, R2-03); (c) any two experts sharing a key caps at D (R2-04); the share floor
on min(p, 1 - p) (R2-05); the pool-to-slices path (R2-06); the D caps, the stretch and the low items (T-02, R2-07..12).
"""

from __future__ import annotations

import hashlib
import json
import math

import pytest

from pipeline.derivations import elicitation as E
from pipeline.derivations import fade_map as F
from pipeline.derivations import grades as G
from pipeline.derivations import methods as M
from pipeline.derivations.apply_rederive import LABEL_A_AB, LABEL_A_WIDEN, range_rule, range_rule_branch
from pipeline.evidence.proposals import range_rule_alone, replacement_branch
from pipeline.evkit import hillclimb as H
from pipeline.evkit.ledger import Ledger

AFTER = "2026-12-10T00:00:00Z"  # a registration after the adoption commit
CONTACTED = "2026-12-10T12:00:00Z"  # first contact after it
ANSWERED = "2026-12-11T00:00:00Z"  # answers after that
INC = (0.2, 0.33, 0.8)  # a synthetic incumbent; its central is NOT the median mode (0.40) of three()
ELIGIBLE = "svc.scanner_q1.setup.p_low"  # eligible (b) at the anchor via the self-authored B13b_subsystems-015.2-c1
IDENTITY = "pipeline.derivations.elicitation:identity"


@pytest.fixture(autouse=True)
def _test_questions(monkeypatch):
    """Synthetic registered questions for the synthetic rows (identity maps); the fade questions stay as they are."""
    monkeypatch.setattr(
        F,
        "QUESTIONS",
        {
            **F.QUESTIONS,
            "TQ0": ("conv.cap0", IDENTITY),
            "TQ1": ("svc.scanner_q1.setup.p_one", IDENTITY),
            "TQ2": ("stock.cover_months", IDENTITY),
            "TQX": ("x.p", IDENTITY),
        },
    )


def row(i: int, cls: str, low: float, mode: float, high: float, **kw) -> dict:
    r = dict(
        elicitation_id=f"EL-{i:03d}",
        param_id="x.p",
        expert_key=f"X{i}",
        **{"class": cls},
        employer_keys=f"employer {i}",
        source_keys="",
        first_hand="y",
        prereg_sha="abc123",
        blind="y",
        shown_before="",
        q_low=str(low),
        q_mode=str(mode),
        q_high=str(high),
        seed_hits="4/5",
        map_fn=IDENTITY,
        status="answered",
        answered_at=ANSWERED,
        stance="recorded: neutral",
        prior_contact="",
        contacted_at=CONTACTED,
        question_id="TQX",
    )
    r.update({k: str(v) for k, v in kw.items()})
    return r


def three(**over) -> list[dict]:
    rows = [row(1, "oem", 0.30, 0.40, 0.55), row(2, "servicer", 0.35, 0.45, 0.60), row(3, "fab", 0.25, 0.38, 0.50)]
    for i, kw in over.items():
        rows[int(i)].update({k: str(v) for k, v in kw.items()})
    return rows


def pool(rows, eligible=True, registered_at=AFTER, inc=INC, **kw):
    return E.pool(rows, "x.p", "abc123", inc, eligible=eligible, registered_at=registered_at, **kw)


def widened(r, inc=INC):
    """A widen-only result: the incumbent's central kept (not the median mode), no end narrowed."""
    return not r.qualifies and r.central == inc[1] and r.central != 0.40 and r.low <= inc[0] and r.high >= inc[2]


def registry(tmp_path, param="conv.cap0"):
    led = Ledger(tmp_path / "camp" / "ledger.jsonl", registry=tmp_path / "plans.jsonl")
    h = led.plan(param, {}, "n", "w", ["x: y"], ["practitioners"], "stop")
    return h, json.loads((tmp_path / "plans.jsonl").read_text())["t"]


# --- the pool -------------------------------------------------------------------------------------------------------------------


def test_pert_fit_reads_the_5_95_as_a_10_90():
    a, m, b = E.fit_pert(0.3, 0.4, 0.55)
    assert a < 0.3 and b > 0.55 and m == 0.4
    assert math.isclose(E._pert_cdf(0.3, a, m, b), 0.10, abs_tol=1e-6)
    assert math.isclose(E._pert_cdf(0.55, a, m, b), 0.90, abs_tol=1e-6)


def test_a_clean_pool_is_grade_c_with_the_c_label():
    r = pool(three())
    assert r.grade == "C" and r.label == E.LABEL_C and r.qualifies and not r.missing
    fits = [E.fit_pert(0.30, 0.40, 0.55), E.fit_pert(0.35, 0.45, 0.60), E.fit_pert(0.25, 0.38, 0.50)]
    assert r.central == 0.40 != INC[1]  # the median of the modes, not the incumbent's
    assert r.low <= min(f[0] for f in fits) + 1e-12 and r.high >= max(f[2] for f in fits) - 1e-12  # the union of the supports


def test_seed_stretch_is_1_5_below_half_and_not_at_half():
    r = pool(three(**{"0": dict(seed_hits="2/5")}))
    a = r.answers[0]
    assert a.stretched and all(math.isclose(x, y) for x, y in zip(a.interval, (0.25, 0.4, 0.625)))  # 1.5x about the mode
    assert a.fitted == pytest.approx(E.fit_pert(0.25, 0.4, 0.625), rel=1e-9)
    assert E.STRETCH == 1.5
    assert not pool(three(**{"0": dict(seed_hits="3/5")})).answers[0].stretched
    four = three(**{"0": dict(seed_hits="2/4"), "1": dict(seed_hits="2/4"), "2": dict(seed_hits="2/4")})
    assert not any(a.stretched for a in pool(four).answers)  # exactly half: no stretch
    four[0]["seed_hits"] = "1/4"
    assert pool(four).answers[0].stretched


def test_second_hand_answers_only_widen():
    rows = three() + [row(4, "fab", 0.05, 0.9, 0.95, first_hand="n", employer_keys="employer 4")]
    r, base = pool(rows), pool(three())
    assert r.central == base.central and r.low < base.low and r.high > base.high and r.label == E.LABEL_C
    # a second-hand answer is no expert and no class: two first-hand experts plus a second-hand one are not three
    two = three()[:2] + [row(3, "fab", 0.25, 0.38, 0.50, first_hand="n")]
    r = pool(two)
    assert r.grade == "D" and any("first-hand" in m for m in r.missing) and widened(r)
    # three first-hand experts (oem, oem, servicer) and a second-hand fab user: the fab class is missing, so widen only
    rows = three()[:2] + [row(4, "oem", 0.3, 0.41, 0.5), row(3, "fab", 0.25, 0.38, 0.50, first_hand="n")]
    r = pool(rows)
    assert r.grade == "C" and "fab" in r.label and widened(r)


# --- the rule's cases ------------------------------------------------------------------------------------------------------------


def test_dropped_expert():
    with pytest.raises(ValueError, match="no expert is dropped"):
        pool(three(**{"2": dict(status="dropped")}))
    with pytest.raises(ValueError, match="none is dropped"):
        pool(three(), include=["EL-001", "EL-002"])
    dec = row(4, "fab", 0, 0, 0, status="declined", q_low="", q_mode="", q_high="")
    assert pool(three() + [dec]).qualifies
    with pytest.raises(ValueError, match="declined row carries numbers"):
        pool(three() + [row(4, "fab", 0.1, 0.2, 0.3, status="declined")])
    with pytest.raises(ValueError, match="more than once"):  # double weight refused
        pool(three() + [row(4, "fab", 0.3, 0.42, 0.5, expert_key="X1")])


def test_registration_after_the_first_answer(tmp_path):
    r = pool(three(), registered_at="2026-12-12T00:00:00Z")  # registered after the answers of 11 Dec
    assert r.grade == "D" and any(m.startswith("5:") for m in r.missing) and widened(r)
    assert pool(three(), registered_at=None).grade == "D"  # not in the registry at all
    with pytest.raises(ValueError, match="after the adoption commit"):
        pool(three(), registered_at="2026-12-01T00:00:00Z")
    with pytest.raises(ValueError, match="after the adoption commit"):  # 02:00Z on 6 Dec, before the anchor (03:03:17Z)
        pool(three(), registered_at="2026-12-06T10:00:00+08:00")
    # an answer at 21:00Z on 9 Dec, written with an offset, is before a registration at 00:00Z on 10 Dec
    r = pool(three(**{"0": dict(answered_at="2026-12-10T05:00:00+08:00", contacted_at="2026-12-10T04:00:00+08:00")}))
    assert r.grade == "D" and any("contacted before" in m for m in r.missing)
    # first contact before the registration, or not recorded, caps at D even if the answer is after it
    assert pool(three(**{"1": dict(contacted_at="2026-12-09T00:00:00Z")})).grade == "D"
    assert pool(three(**{"1": dict(contacted_at="")})).grade == "D"
    assert pool(three(**{"1": dict(answered_at="2026-12-11T00:00:00")})).grade == "D"  # a time without a zone
    with pytest.raises(ValueError, match="zone"):
        E.utc("2026-12-11T00:00:00")
    # through the method, with a real plan registry (ledger.plan registers now; answers dated before now fail)
    h, t = registry(tmp_path)
    rows = [
        dict(x, param_id="conv.cap0", question_id="TQ0", prereg_sha=h, contacted_at="2026-12-06T00:00:00Z", answered_at="2026-12-06T00:00:00Z") for x in three()
    ]
    r = E.pool(rows, "conv.cap0", h, INC, eligible=True, registered_at=t)
    assert r.grade == "D"
    assert M.elicited_pool(M.Context({}, elicitations=rows), [], {**_pool_args(h, tmp_path, rows, "conv.cap0"), **_values(r)}) == _strs(r)


def test_shared_employer():
    r = pool(three(**{"1": dict(employer_keys="Employer-1")}))  # experts 1 and 2: one employer, spelled two ways
    assert r.grade == "D" and any(m.startswith("2: experts share") for m in r.missing) and widened(r)
    # four experts (oem, oem, servicer, fab) whose servicer and fab share an employer: the classes rest on two sources
    four = three() + [row(4, "oem", 0.3, 0.41, 0.5)]
    four[2]["employer_keys"] = "employer 2"
    r = pool(four)
    assert r.grade == "D" and any("X2" in m and "X3" in m for m in r.missing) and not r.qualifies
    # a near-prefix employer is not the same employer (exact keys, no name-prefix matching)
    assert pool(three(**{"1": dict(employer_keys="employer 1 subsidiary")})).grade == "C"


def test_shared_source():
    for a, b in (
        ("FT, Olcott, 19 Dec 2025", "Financial Times report"),
        ("ft_olcott_2025", "Olcott2025"),
        ("FinancialTimes", "the FT piece"),
        ("note by CTS", "cts_fade_note"),
    ):
        r = pool(three(**{"0": dict(source_keys=a), "2": dict(source_keys=b)}))
        assert r.grade == "D" and any(m.startswith("2: experts share") for m in r.missing), (a, b)
        assert E.source_key(a) == E.source_key(b) in E.CANONICAL_SOURCES
    four = three() + [row(4, "oem", 0.3, 0.41, 0.5)]
    four[1]["source_keys"], four[2]["source_keys"] = "FT 19 Dec 2025", "Olcott (FT)"
    assert pool(four).grade == "D"
    assert pool(three(**{"0": dict(source_keys="own logs"), "1": dict(source_keys="own logs at another fab")})).grade == "C"
    assert E.source_key("software") == "software" and E.source_key("craft report") == "craft report"
    assert E.source_key("FTC ruling") == "ftc ruling" and E.source_key("ctrl logs") == "ctrl logs"  # whole words only


def test_missing_class_widen_only():
    r = pool(three(**{"2": dict(**{"class": "oem"})}))  # no fab user
    assert r.grade == "C" and "fab" in r.label and r.label.startswith(E.LABEL_WIDEN) and widened(r)


def test_quantile_averaging_refused(tmp_path):
    for how in ("quantile", "quantile_average", "vincent", "log"):
        with pytest.raises(ValueError, match="quantile averaging is never used"):
            E.linear_pool([(0, 1, 2)], how)
        with pytest.raises(ValueError, match="refused"):
            pool(three(), how=how)
    with pytest.raises(ValueError, match="refused"):
        M.elicited_pool(M.Context({}, elicitations=three()), [], {**_pool_args("abc123", tmp_path, three(), "x.p"), "pool": "quantile"})


def test_both_width_floors():
    tight = [row(1, "oem", 0.40, 0.41, 0.42), row(2, "servicer", 0.405, 0.41, 0.415), row(3, "fab", 0.40, 0.41, 0.42)]
    r = pool(tight, inc=(0.1, 0.4, 2.1))  # (ii) half the incumbent's width binds
    assert math.isclose(r.high - r.low, 1.0, rel_tol=1e-9) and E.wide_enough(r.low, r.central, r.high)
    r = pool(tight, inc=(0.40, 0.41, 0.42))  # (i) the grade-C width rule binds
    assert math.isclose(r.high - r.low, 0.41, rel_tol=1e-9) and E.wide_enough(r.low, r.central, r.high)
    for inc in ((0.1, 0.4, 2.1), (0.40, 0.41, 0.42), (0.39, 0.41, 0.43)):
        r = pool(tight, inc=inc)
        assert r.high - r.low >= (inc[2] - inc[0]) / 2 - 1e-12 and E.wide_enough(r.low, r.central, r.high)
        assert all(r.low <= a.mode <= r.high for a in r.answers)
    lo, hi = E.width_floor(0.001, 0.01, 0.012, (0.0, 0.01, 0.1), bounds=(0.0, 1.0))
    assert lo == 0.0 and math.isclose(hi, 0.05, rel_tol=1e-9)
    assert E.width_floor(2030, 2031, 2032, (2030, 2031, 2032), unit="year") == (2029.0, 2033.0)


def test_ineligible_row_refused(tmp_path):
    r = pool(three(), eligible=False)
    assert "not eligible" in r.label and widened(r)
    narrow = (("0.1", "0.4", "0.9"), ("0.3", "0.5", "0.6"))
    # a context-only row the D-RS-CROWS-01 ruling finds not eligible is refused for (c); before the ruling every such row was
    # (the old expectation used drift_q, which the ruling finds eligible: D-RS-CROWS-01, test expectation changed)
    for pid in ("svc.scanner_q1.setup.p_one", "stock.cover_months", "reach.cur.us_firm", "no.such.param"):
        why = range_rule(*narrow, [], {}, {}, pid, "pipeline.derivations.methods:elicited_pool", {}, M.Context({}))
        assert "refused" in why and "not eligible" in why, pid
    e = G.eligible_incumbent("reach.cur.us_firm")
    assert e.context_proposed and not e.eligible_c and not e.eligible_b and e.ruling.startswith("not eligible")
    e = G.eligible_incumbent("svc.scanner_q1.setup.drift_q")
    assert e.context_proposed and e.eligible_c == e.ruling.startswith("eligible") and not e.eligible_b
    # (b) on an ineligible row, through the method: widen only
    ctx, args = _b_ctx(), _b_args("svc.scanner_q1.setup.p_one")
    r = M.judgement_replacement_result(ctx, list(args["sources"]), args)
    assert widened(r) and "not eligible" in r.label
    # (b) through hillclimb on an ineligible row, with claims that replace an eligible one: (a) applies (m45)
    # typed documents (D-RS-R2D-01: an untyped claim no longer counts as a document under (b))
    c1 = H.GradedClaim("c1", "C", 0.5, 0.7, "dom:a.com", kind="range", mode=0.6, source_type="report")
    c2 = H.GradedClaim("c2", "C", 0.55, 0.9, "dom:b.com", kind="range", mode=0.65, source_type="report")
    assert E.LABEL_B in H.range_rule(0.2, 0.4, 0.8, [c1, c2], branch="b", param_id=ELIGIBLE, registered_at=AFTER).note
    for pid in ("svc.scanner_q1.setup.p_one", "stock.cover_months", "conv.idle_usable"):
        rp = H.range_rule(0.2, 0.4, 0.8, [c1, c2], branch="b", param_id=pid, registered_at=AFTER)
        assert E.LABEL_B not in rp.note and rp.low <= 0.2 and rp.high >= 0.8 and rp.mode == 0.4, pid
    # (b) through proposals on an ineligible row, with a plan registered for it
    h, _ = registry(tmp_path, "svc.scanner_q1.setup.p_one")
    p = dict(
        param="svc.scanner_q1.setup.p_one",
        rule_branch="b",
        prereg_sha=h,
        registry=str(tmp_path / "plans.jsonl"),
        sources=[dict(id="FT196-001", low=0.1, central=0.2, high=0.3), dict(id="Q3-I-046", low=0.1, central=0.2, high=0.3)],
    )
    assert "not eligible" in replacement_branch(p)[1]


def test_self_authored_c_row_eligible():
    for s in ("low", "central", "high"):
        e = G.eligible_incumbent(f"svc.scanner_q1.setup.p_{s}")
        assert e.eligible_b and e.eligible_c and e.path == "b" and e.grade == "D"
    # through the method: the self-authored row counts as D, so with one other C source it only widens
    ctx = _b_ctx({"B13b_subsystems-015.2-c1": ("S-own", "report", "", 0.1, 0.2, 0.3), "DOC-1": ("S-1", "report", "", 0.15, 0.25, 0.35)})
    args = _b_args(ELIGIBLE, {"B13b_subsystems-015.2-c1": (0.1, 0.2, 0.3), "DOC-1": (0.15, 0.25, 0.35)})
    r = M.judgement_replacement_result(ctx, list(args["sources"]), args)
    assert widened(r) and "one independent grade-C source only" in r.label


def test_a_grade_lowered_after_adoption_is_not_eligible(tmp_path, monkeypatch):
    assert not G.eligible_incumbent("conv.idle_usable").eligible_b
    import pandas as pd

    from pipeline.restructure import rule_eligibility as R

    real = R.self_authored()
    extra = pd.DataFrame(dict(evidence_id=["B13-009"], reason="test: lowered after the anchor", decided_by="test"))
    monkeypatch.setattr(R, "self_authored", lambda: pd.concat([real, extra], ignore_index=True))
    live = R.snapshot(G.ANCHOR_PARENT).set_index("param_id").loc["conv.idle_usable"]
    assert bool(live.eligible_b) and live.path == "b"
    assert not G.eligible_incumbent("conv.idle_usable").eligible_b
    snap = tmp_path / "snap.csv"
    snap.write_text(
        "param_id,adoption_sha,method,ab_evidence_ids,self_authored_ids,grade_as_is,grade_self_authored_as_d,eligible_b,"
        f"path,reason\nx.p,{G.ANCHOR_PARENT},judgement,,,C,C,False,none,grade C\n"
        f"y.p,{G.ANCHOR_PARENT},judgement,,,D,D,True,b,judgement; no A/B id; grade D\n"
    )
    sha = hashlib.sha256(snap.read_bytes()).hexdigest()
    assert not G.eligible_incumbent("x.p", snap, sha).eligible_b and G.eligible_incumbent("y.p", snap, sha).eligible_b
    assert not G.eligible_incumbent("z.p", snap, sha).eligible_b
    snap.write_text(snap.read_text().replace("C,C,False,none", "D,D,True,b"))
    with pytest.raises(ValueError, match="not the one frozen at the anchor"):
        G.eligible_incumbent("x.p", snap, sha)


def test_direction_symmetry():
    """The branches are direction-neutral: mirrored answers and incumbent give the mirrored result, with the same label."""
    up = [row(1, "oem", 0.5, 0.7, 0.9), row(2, "servicer", 0.6, 0.75, 1.0), row(3, "fab", 0.55, 0.8, 0.95)]
    neg = lambda r: dict(r, q_low=str(-float(r["q_high"])), q_mode=str(-float(r["q_mode"])), q_high=str(-float(r["q_low"])))  # noqa: E731
    a = pool(up, inc=(0.2, 0.4, 0.8))
    b = pool([neg(r) for r in up], inc=(-0.8, -0.4, -0.2))
    assert a.label == b.label == E.LABEL_C and a.grade == b.grade
    for x, y in ((a.low, -b.high), (a.central, -b.central), (a.high, -b.low)):
        assert math.isclose(x, y, rel_tol=1e-6, abs_tol=1e-9)
    down = [
        row(i, c, 0.4 - (float(r["q_high"]) - 0.4), 0.4 - (float(r["q_mode"]) - 0.4), 0.4 - (float(r["q_low"]) - 0.4))
        for i, c, r in ((1, "oem", up[0]), (2, "servicer", up[1]), (3, "fab", up[2]))
    ]
    hi, lo = pool(up), pool(down)
    assert hi.label == lo.label == E.LABEL_C and hi.central > INC[1] and lo.central < 0.4
    assert math.isclose(hi.central - 0.4, 0.4 - lo.central, rel_tol=1e-9)

    def s(k):
        return [
            E.Source("A1", "C", min(k * 0.2, k * 0.7), k * 0.6, max(k * 0.2, k * 0.7), "S-A"),
            E.Source("B1", "C", min(k * 0.3, k * 0.9), k * 0.65, max(k * 0.3, k * 0.9), "S-B"),
        ]

    p = E.replace_b(s(1), (0.2, 0.4, 0.8), eligible=True, registered_at=AFTER)
    n = E.replace_b(s(-1), (-0.8, -0.4, -0.2), eligible=True, registered_at=AFTER)
    assert p.label == n.label == E.LABEL_B
    for x, y in ((p.low, -n.high), (p.central, -n.central), (p.high, -n.low)):
        assert math.isclose(x, y, rel_tol=1e-9)


def test_share_floor_is_mirror_symmetric():
    """The ruling on R2-05: on a [0, 1] row the floor is taken on min(p, 1 - p) and mirrored, so 'fade larger'
    (tight answers near 0.97) and its mirror 'fade smaller' (near 0.03) give mirror-image ranges."""
    hi_rows = [row(1, "oem", 0.96, 0.97, 0.98), row(2, "servicer", 0.965, 0.97, 0.975), row(3, "fab", 0.96, 0.97, 0.98)]
    mirror = lambda r: dict(
        r,
        q_low=f"{1 - float(r['q_high']):.12g}",
        q_mode=f"{1 - float(r['q_mode']):.12g}",  # noqa: E731
        q_high=f"{1 - float(r['q_low']):.12g}",
    )
    inc = (0.3, 0.4, 0.5)
    a = pool(hi_rows, inc=inc, bounds=(0.0, 1.0))
    b = pool([mirror(r) for r in hi_rows], inc=(1 - inc[2], 1 - inc[1], 1 - inc[0]), bounds=(0.0, 1.0))
    assert a.label == b.label == E.LABEL_C
    for x, y in ((a.low, 1 - b.high), (a.central, 1 - b.central), (a.high, 1 - b.low)):
        assert math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-12)
    assert math.isclose(a.high - a.low, b.high - b.low, rel_tol=1e-9)
    assert a.high <= 1.0 and b.low >= 0.0 and E.wide_enough(1 - a.high, 1 - a.central, 1 - a.low)
    # without bounds the RANGE_AUDIT floor stays as it is (not mirrored): the two cases differ, as before the ruling
    a0 = pool(hi_rows, inc=inc)
    b0 = pool([mirror(r) for r in hi_rows], inc=(1 - inc[2], 1 - inc[1], 1 - inc[0]))
    assert not math.isclose(a0.high - a0.low, b0.high - b0.low, rel_tol=1e-3)


def test_slice_never_drawn():
    r = pool(three())
    slices = {"p_low": 0.1, "p_central": 0.3, "p_high": 0.6, "p_one": 1.0}
    for op in ("draw", "average", "sample", "mix"):
        with pytest.raises(ValueError, match="never drawn or averaged"):
            E.slice_update(op, slices, r)
    out, w = E.slice_update("re-anchor", slices, r)
    assert out == {"p_low": r.low, "p_central": r.central, "p_high": r.high, "p_one": 1.0} and w is None
    full = {f"svc.scanner_q1.setup.{k}": v for k, v in slices.items()}
    out, _ = E.slice_update("re-anchor", full, r)  # full ids too
    assert out["svc.scanner_q1.setup.p_low"] == r.low and out["svc.scanner_q1.setup.p_one"] == 1.0
    with pytest.raises(ValueError, match="no slice named"):
        E.slice_update("re-anchor", {"x": 1.0}, r)
    out, w = E.slice_update("re-weight", slices, r, weights={"p_low": 0.25, "p_central": 0.5, "p_high": 0.25})
    assert out == slices and w == {"p_low": 0.25, "p_central": 0.5, "p_high": 0.25}
    out, _ = E.slice_update("add", slices, r, name="p_mid", value=0.42)
    assert out["p_mid"] == 0.42
    with pytest.raises(ValueError, match="only under \\(c\\)"):
        E.slice_update("re-anchor", slices, pool(three(), eligible=False))
    b = E.replace_b([E.Source("A1", "C", 0.5, 0.6, 0.7, "S-A"), E.Source("B1", "C", 0.5, 0.6, 0.9, "S-B")], INC, eligible=True, registered_at=AFTER)
    with pytest.raises(ValueError, match="only under \\(c\\)"):  # a (b) result never moves slices
        E.slice_update("retire", slices, b, name="p_low")


def test_p_one_never_retired():
    r = pool(three())
    for name, sl in (("p_one", {"p_one": 1.0, "p_low": 0.1}), ("svc.scanner_q1.setup.p_one", {"svc.scanner_q1.setup.p_one": 1.0})):
        with pytest.raises(ValueError, match="never retired"):
            E.slice_update("retire", sl, r, name=name)
    with pytest.raises(ValueError, match="never retired"):
        E.slice_update("re-weight", {"p_one": 1.0, "p_low": 0.1}, r, weights={"p_one": 0.0, "p_low": 1.0})
    with pytest.raises(ValueError, match="inside the 90% interval"):
        E.slice_update("retire", {"p_central": 0.4}, r, name="p_central")
    out, _ = E.slice_update("retire", {"p_low": 0.05, "p_one": 1.0}, r, name="p_low")
    assert out == {"p_one": 1.0}


# --- the D caps ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "over, step",
    [
        (dict(blind="n"), "4:"),
        (dict(shown_before="the project's range"), "4:"),
        (dict(stance=""), "1: an expert's stance"),
        (dict(seed_hits=""), "6: an expert has no seed"),
        (dict(seed_hits="1/2"), "6: the seed count"),
        (dict(seed_hits="3/6"), "6: the seed count"),
        (dict(employer_keys=""), "2: an expert's employer"),
    ],
)
def test_each_missing_step_caps_at_d(over, step):
    r = pool(three(**{"1": over}))
    assert r.grade == "D" and any(m.startswith(step) for m in r.missing) and widened(r), r.missing


def test_mixed_seed_counts_and_free_judgement_cap_at_d():
    r = pool(three(**{"0": dict(seed_hits="3/4")}))
    assert r.grade == "D" and any(m.startswith("6: the seed count") for m in r.missing)
    r = pool(three(), map_free_judgement=True)
    assert r.grade == "D" and any("free judgement" in m for m in r.missing) and widened(r)


def test_map_fn_must_be_registered():
    with pytest.raises(ValueError, match="not a registered map"):
        pool(three(**{"0": dict(map_fn="my_map.py:whatever")}))
    r = pool(three(**{"0": dict(map_fn="pipeline.derivations.fade_map:map_f1")}))
    assert r.grade == "D" and any("more than one mapping" in m for m in r.missing)


# --- R2-01: the range rule grants (b) / (c) only on a qualifying result with the row's true incumbent ---------------------------------


def test_range_rule_grants_c_only_on_a_qualifying_pool_with_the_true_incumbent(tmp_path):
    h, _ = registry(tmp_path)
    rows = [
        dict(x, param_id="conv.cap0", question_id="TQ0", prereg_sha=h, answered_at="2099-01-01T00:00:00Z", contacted_at="2099-01-01T00:00:00Z") for x in three()
    ]
    ctx = M.Context({}, elicitations=rows)
    args = _pool_args(h, tmp_path, rows, "conv.cap0")
    before = tuple(f"{x:g}" for x in INC)
    r = M.elicited_pool_result(ctx, [], args)
    after = _strs(r)
    fn = "pipeline.derivations.methods:elicited_pool"
    assert r.qualifies and range_rule_branch(before, after, [], {}, {}, "conv.cap0", fn, args, ctx) == (E.LABEL_C, "")
    # the stated incumbent is not the row's before-values: refused
    why = range_rule(("0.1", "0.4", "0.9"), after, [], {}, {}, "conv.cap0", fn, args, ctx)
    assert "refused" in why and "incumbent" in why
    # a grade-D pool (no seed record) on the same eligible row: refused, whatever values it states
    bad = [dict(x, seed_hits="") for x in rows]
    why = range_rule(before, after, [], {}, {}, "conv.cap0", fn, args, M.Context({}, elicitations=bad))
    assert "refused" in why and "does not qualify" in why
    # a missing class: refused
    bad = [dict(x, **{"class": "oem"}) for x in rows]
    assert "does not qualify" in range_rule(before, after, [], {}, {}, "conv.cap0", fn, args, M.Context({}, elicitations=bad))
    # without the args and the evidence the branch is never granted
    assert "refused" in range_rule(before, after, [], {}, {}, "conv.cap0", fn)


def test_range_rule_grants_b_only_on_two_independent_sources():
    ctx = _b_ctx()
    fn = "pipeline.derivations.methods:judgement_replacement"
    args = _b_args(ELIGIBLE)
    r = M.judgement_replacement_result(ctx, list(args["sources"]), args)
    assert r.label == E.LABEL_B
    before = tuple(f"{x:g}" for x in INC)
    assert range_rule_branch(before, _strs(r), list(args["sources"]), {}, {}, ELIGIBLE, fn, args, ctx) == (E.LABEL_B, "")
    one = _b_args(ELIGIBLE, {"DOC-1": (0.5, 0.6, 0.7)})
    assert "does not qualify" in range_rule(before, ("0.5", "0.6", "0.7"), ["DOC-1"], {}, {}, ELIGIBLE, fn, one, ctx)


# --- R2-02 / R2-03: (b) independence from the evidence record --------------------------------------------------------------------


def test_b_two_rows_of_one_source_are_one_source():
    ctx = _b_ctx({"FTX-1": ("S-ft", "news", "", 0.5, 0.6, 0.7), "FTX-2": ("S-ft", "news", "", 0.55, 0.65, 0.9)})
    args = _b_args(ELIGIBLE, {"FTX-1": (0.5, 0.6, 0.7), "FTX-2": (0.55, 0.65, 0.9)})
    r = M.judgement_replacement_result(ctx, list(args["sources"]), args)
    assert widened(r) and "one independent grade-C source only" in r.label
    with pytest.raises(ValueError, match="the rule gives"):
        M.judgement_replacement(ctx, list(args["sources"]), {**args, "value_low": "0.5", "value_central": "0.625", "value_high": "0.9"})
    # stated keys only add merges: they cannot split one source in two
    args["sources"]["FTX-1"]["keys"] = ["dom:a.com"]
    args["sources"]["FTX-2"]["keys"] = ["dom:b.com"]
    assert not M.judgement_replacement_result(ctx, list(args["sources"]), args).qualifies
    # the real FT rows behind the slices: one source
    import pandas as pd

    ev = pd.read_csv(E.ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    assert ev.loc["FT196-001", "source_id"] == ev.loc["FT196-002", "source_id"]


def test_b_testimony_class_comes_from_the_register_and_adds_to_independence(tmp_path, monkeypatch):
    _register(
        tmp_path,
        monkeypatch,
        [("S-1", "k1", "true", "oem"), ("S-2", "k2", "true", "oem"), ("S-3", "k3", "true", "fab"), ("S-4", "k1", "true", "fab"), ("S-6", "k6", "false", "")],
    )
    T = "expert interview (practitioner)"
    ctx = _b_ctx(
        {
            "T1": ("S-1", T, "", 0.5, 0.6, 0.7),
            "T2": ("S-2", T, "", 0.5, 0.6, 0.8),
            "T3": ("S-3", T, "", 0.5, 0.6, 0.8),
            "T4": ("S-4", T, "", 0.5, 0.6, 0.8),
            "T5": ("S-5", T, "incentive class: fab", 0.5, 0.6, 0.8),
            "T6": ("S-6", "other", "", 0.5, 0.6, 0.8),
            "T7": ("S-7", "report", "", 0.5, 0.6, 0.8),
        }
    )

    def run(ids, **upd):
        a = _b_args(ELIGIBLE, {i: (0.5, 0.6, 0.7 if i == "T1" else 0.8) for i in ids})
        for i, u in upd.items():
            a["sources"][i].update(u)
        return M.judgement_replacement_result(ctx, ids, a)

    assert "one incentive class" in run(["T1", "T2"]).label  # two people of one class
    assert run(["T1", "T3"]).label == E.LABEL_B  # two sources, two classes
    assert not run(["T1", "T4"]).qualifies  # one source key, two classes: class does not split a source
    r = run(["T1", "T5"])  # not in the register: refused, whatever the notes say
    assert widened(r) and E.LABEL_UNLISTED in r.label and "T5" in r.label
    assert run(["T6", "T7"]).label == E.LABEL_B  # listed as not testimony, and a document
    # a flag stated in args is ignored: the testimony and class are the register's
    assert not run(["T1", "T2"], T2={"testimony": False, "class": "fab"}).qualifies


def test_b_fouquet_and_podcast_are_testimony_not_documents(tmp_path, monkeypatch):
    """The review's demo (R2-02b): two grade-C rows from two sources typed 'other' (Fouquet's) and 'podcast transcript (expert)', with
    no class recorded, were 'allowed (b)'. Now an unlisted testimony-like source is refused, and the register's Fouquet is OEM."""
    ctx = _b_ctx(
        {
            "FQ": ("S-f2a1b8fd59", "other", "", 0.5, 0.6, 0.7),
            "POD": ("S-pod", "podcast transcript (expert)", "", 0.5, 0.6, 0.8),
            "XL": ("T-149441796a", "expert interview", "", 0.5, 0.6, 0.8),
            "XL2": ("T-4730744743", "expert interview", "", 0.5, 0.6, 0.8),
            "DOC": ("S-doc", "patent", "", 0.5, 0.6, 0.8),
        }
    )
    fn = "pipeline.derivations.methods:judgement_replacement"
    before = tuple(f"{x:g}" for x in INC)

    def run(ids):
        a = _b_args(ELIGIBLE, {i: (0.5, 0.6, 0.7 if i == "FQ" else 0.8) for i in ids})
        return M.judgement_replacement_result(ctx, ids, a), a

    r, a = run(["FQ", "POD"])
    assert widened(r) and E.LABEL_UNLISTED in r.label and "POD" in r.label and "FQ" not in r.label.split(":")[-1]
    assert "refused" in range_rule(before, ("0.5", "0.6", "0.8"), ["FQ", "POD"], {}, {}, ELIGIBLE, fn, a, ctx)
    # Fouquet is an interested party (the register): he only widens, so with Lithos or a document there is one source
    for ids in (["FQ", "XL"], ["FQ", "DOC"]):
        r, _ = run(ids)
        assert widened(r) and "one independent grade-C source only" in r.label, ids
    assert not run(["XL", "XL2"])[0].qualifies  # Lithos's records: one source key
    assert run(["XL", "DOC"])[0].label == E.LABEL_B  # OEM testimony (not interested) and a document
    # with an empty register Fouquet's 'other' rows are testimony-like and refused
    _register(tmp_path, monkeypatch, [])
    assert E.LABEL_UNLISTED in run(["FQ", "DOC"])[0].label
    for t, title in (
        ("", ""),
        ("other", ""),
        ("conversation", ""),
        ("earnings call transcript", ""),
        ("Podcast", ""),
        ("news", "In Conversation With X"),
        ("video", "an interview with Y"),
        ("primary", "a title"),
        ("secondary", "a title"),
        ("secondhand", "a title"),
        ("derivation", "a title"),
        ("company statement", ""),
        ("company filing", "ASML Q2 2026 earnings call transcript"),
        ("news", "Ex-ASML engineer tells Nikkei"),
        ("news", "CEO says spares will last"),
        ("exchange q&a (results briefing)", ""),
        ("newsletter", ""),
        ("news interview", "a title"),
        ("press briefing", "a title"),
        ("podcast (news)", "a title"),
        ("trade press (ceo remarks)", "a title"),
    ):
        assert E.looks_like_testimony(t, title), (t, title)
    for t in (
        "patent",
        "annual report",
        "filing",
        "official statistics",
        "regulation",
        "annual report/10-k",
        "peer-reviewed conference paper (spie)",
        "think-tank report",
        "dataset",
        "master's thesis (not peer-reviewed)",
        "oem press release",
        "company press release",
        "government news release",
    ):
        assert E.is_document(t, "a title") and not E.looks_like_testimony(t, "a title"), t
    # R2-02d (D-RS-R2D-01): a news / trade-press type is no longer a document by its type alone; its row's quantity basis decides
    for t in ("news", "trade press", "news (wire)", "press", "state media", "financial press citing filing", "Korean press"):
        assert E.is_news(t) and not E.is_document(t, "a title"), t


def test_testimony_register_is_checked(tmp_path):
    reg = E.read_testimony()
    assert reg["S-f2a1b8fd59"]["testimony"] and reg["S-f2a1b8fd59"]["incentive_class"] == "oem"
    assert reg["S-f2a1b8fd59"]["interested_party"] == "y"
    assert {reg[k]["source_key"] for k in ("T-b6af7911ac", "T-149441796a", "T-4730744743")} == {"lithos-graphein"}
    bad = tmp_path / "t.csv"
    for body in (
        "source_id,testimony\nS,true\n",
        ",".join(E.TESTIMONY_COLUMNS) + "\nS,k,true,,n,x\n",
        ",".join(E.TESTIMONY_COLUMNS) + "\nS,k,yes,oem,n,x\n",
        ",".join(E.TESTIMONY_COLUMNS) + "\nS,k,true,oem,n,x\nS,k,true,oem,n,x\n",
    ):
        bad.write_text(body)
        with pytest.raises(ValueError):
            E.read_testimony(bad)


def test_b_units_class_adds_to_independence():
    s = [
        E.Source("T1", "C", 0.5, 0.6, 0.7, "S-same", testimony=True, cls="oem"),
        E.Source("T2", "C", 0.5, 0.6, 0.8, "S-other", ["src:id S-same"], testimony=True, cls="fab"),
    ]
    assert not E.replace_b(s, INC, eligible=True, registered_at=AFTER).qualifies  # same key, different classes
    with pytest.raises(ValueError, match="source id"):
        E.b_units([E.Source("A", "C", 0, 0, 1, "")])


def test_b_one_source_ineligible_and_before_the_anchor():
    src = [E.Source("A1", "C", 0.5, 0.6, 0.7, "S-A"), E.Source("B1", "C", 0.55, 0.65, 0.9, "S-B")]
    r = E.replace_b(src, INC, eligible=True, registered_at=AFTER)
    assert r.label == E.LABEL_B and r.central == 0.625 and r.low <= 0.5 and r.high >= 0.9 and E.wide_enough(r.low, r.central, r.high)
    assert widened(E.replace_b(src[:1], INC, eligible=True, registered_at=AFTER))
    assert widened(E.replace_b(src, INC, eligible=False, registered_at=AFTER))
    with pytest.raises(ValueError, match="after the adoption commit"):
        E.replace_b(src, INC, eligible=True, registered_at="2026-12-01T00:00:00Z")


# --- R2-06: the pool-to-slices path ---------------------------------------------------------------------------------------------------


def _f5_rows(h, shares):
    return [
        row(
            i + 1,
            c,
            *s,
            param_id=F.SLICE_SET,
            question_id="F5",
            prereg_sha=h,
            map_fn="pipeline.derivations.fade_map:map_f5",
            answered_at="2099-01-01T00:00:00Z",
            contacted_at="2099-01-01T00:00:00Z",
        )
        for i, (c, s) in enumerate(zip(("oem", "servicer", "fab"), shares))
    ]


def test_elicited_slice_reanchors_the_real_slice_rows(tmp_path):
    h, _ = registry(tmp_path, F.SLICE_SET)
    rows = _f5_rows(h, [(0.5, 0.6, 0.7), (0.45, 0.55, 0.7), (0.5, 0.65, 0.8)])  # share restored -> p = 1 - share
    ctx = M.Context({}, elicitations=rows)
    args = dict(prereg_sha=h, elicitation_ids=[r["elicitation_id"] for r in rows], registry=str(tmp_path / "plans.jsonl"))
    r, _ = M.elicited_slice_result(ctx, [], {**args, "slice": "low"})
    assert r.label == E.LABEL_C and math.isclose(r.central, 0.4) and 0 <= r.low < 0.1 and 0.4 < r.high <= 1
    want = {"low": r.low, "central": r.central, "high": r.high}
    fn = "pipeline.derivations.methods:elicited_slice"
    for s, pid in F.SLICES.items():
        v = f"{round(want[s], 6):g}"
        assert M.elicited_slice(ctx, [], {**args, "slice": s, "value_central": v, "elicitation_grade": "C"}) == ("", v, "")
        before = ("", f"{F.INCUMBENT[s]:g}", "")
        unchanged = v == before[1]  # the central slice: 0.4 before and after
        assert range_rule_branch(before, ("", v, ""), [], {}, {}, pid, fn, {**args, "slice": s}, ctx) == ((LABEL_A_WIDEN if unchanged else E.LABEL_C), "")
        assert "refused" in range_rule(("", "0.25", ""), ("", v, ""), [], {}, {}, pid, fn, {**args, "slice": s}, ctx)
    with pytest.raises(ValueError, match="slice must be"):
        M.elicited_slice_result(ctx, [], {**args, "slice": "one"})
    # a result that does not qualify leaves every slice as it is
    bad = M.Context({}, elicitations=[dict(x, **{"class": "oem"}) for x in rows])
    for s in F.SLICES:
        assert M.elicited_slice_result(bad, [], {**args, "slice": s})[1] == F.INCUMBENT[s]


def test_fade_map_and_seeds():
    assert F.map_f5(0.3, 0.6, 0.9) == pytest.approx((0.1, 0.4, 0.7)) and F.map_f1(2, 4, 8) == (0.5, 1.0, 2.0)
    with pytest.raises(ValueError):
        F.map_f5(0.3, 0.6, 1.2)
    assert all(G.eligible_incumbent(p).eligible_c for p in F.SLICES.values()) and F.P_ONE not in F.SLICES.values()
    for name in (q[1] for q in F.QUESTIONS.values()):
        assert name in E.REGISTERED_MAPS
    assert F.seed_hit(1, 3, 2) and not F.seed_hit(1, 3, 4) and F.seed_hit(1.4, 3, (1.0, 2.0)) and not F.seed_hit(1.6, 3, (1.0, 2.0))
    assert F.seed_hits([(1, 3), (0, 1), (5, 9)], [2, 2, (6, 8)]) == "2/3"
    with pytest.raises(ValueError, match="3-5"):
        F.seed_hits([(1, 3), (0, 1)], [2, 2])


# --- hillclimb and proposals ---------------------------------------------------------------------------------------------------------


def test_apply_rederive_labels_and_a_unchanged():
    ids, g, s = ["A1"], {"A1": "A"}, {"A1": "S1"}
    assert range_rule_branch(("1", "2", "3"), ("0.5", "2", "4"), [], {}, {}) == (LABEL_A_WIDEN, "")
    assert range_rule_branch(("1", "2", "3"), ("1.5", "2", "2.5"), ids, g, s) == (LABEL_A_AB, "")
    assert range_rule(("1", "2", "3"), ("1.5", "2", "2.5"), ["C1"], {"C1": "C"}, {}).startswith("low raised, high lowered")
    assert range_rule(("1", "2", "3"), ("1.5", "2", "2.5"), [], {}, {}, "conv.cap0", "pipeline.derivations.methods:computed")


def test_hillclimb_b_and_c_branches(tmp_path):
    # typed documents (D-RS-R2D-01: an untyped claim no longer counts as a document under (b))
    c1 = H.GradedClaim("c1", "C", 0.5, 0.7, "dom:a.com", kind="range", mode=0.6, source_type="report")
    c2 = H.GradedClaim("c2", "C", 0.55, 0.9, "dom:b.com", kind="range", mode=0.65, source_type="report")
    assert not H._qualifies([c1, c2], H.independence_groups([c1, c2]))
    assert H._qualifies([c1, c2], H.independence_groups([c1, c2]), "b")
    rp = H.range_rule(0.2, 0.4, 0.8, [c1, c2], branch="b", param_id=ELIGIBLE, registered_at=AFTER)
    assert E.LABEL_B in rp.note and rp.mode == 0.625
    base = H.range_rule(0.2, 0.4, 0.8, [c1, c2])
    assert base.mode == 0.4 and "widen only" in base.note
    # a self-authored id graded C, or a claim with no stated central, is not a C source
    own = H.GradedClaim("B13b_subsystems-015.2-c1", "C", 0.55, 0.9, "dom:b.com", kind="range", mode=0.65, source_type="report")
    nomode = H.GradedClaim("c3", "C", 0.55, 0.9, "dom:c.com", kind="range", source_type="report")
    for x in (own, nomode):
        assert E.LABEL_B not in H.range_rule(0.2, 0.4, 0.8, [c1, x], branch="b", param_id=ELIGIBLE, registered_at=AFTER).note
    # a sided claim, or an A/B claim outside the replacement, leaves (a) in charge
    ub = H.GradedClaim("u", "A", 0.0, 0.55, "dom:u.com", kind="upper_bound")
    assert E.LABEL_B not in H.range_rule(0.2, 0.4, 0.8, [c1, c2, ub], branch="b", param_id=ELIGIBLE, registered_at=AFTER).note
    ex = H.GradedClaim("e", "B", 0.05, 0.1, "dom:e.com", kind="range")
    assert E.LABEL_B not in H.range_rule(0.2, 0.4, 0.8, [c1, c2], [ex], branch="b", param_id=ELIGIBLE, registered_at=AFTER).note
    rp = H.range_rule(0.2, 0.4, 0.8, [c1, c2], branch="b", param_id=ELIGIBLE, registered_at=AFTER, bounds=(0.0, 1.0))
    assert rp.high <= 1.0
    # (c) is never granted through hillclimb: it needs the recomputed pool of an elicited_pool / elicited_slice derivation
    with pytest.raises(ValueError, match="only through an elicited_pool"):
        H.range_rule(0.2, 0.4, 0.8, [c1, c2], branch="c", param_id=ELIGIBLE, registered_at=AFTER)
    with pytest.raises(ValueError, match="only through an elicited_pool"):
        H._qualifies([c1, c2], H.independence_groups([c1, c2]), "c")
    with pytest.raises(ValueError, match="after the adoption commit"):  # a plan registered before the anchor
        H.range_rule(0.2, 0.4, 0.8, [c1, c2], branch="b", param_id=ELIGIBLE, registered_at="2026-12-06T02:00:00Z")


def test_proposals_branch_needs_a_registered_plan_and_the_records(tmp_path, monkeypatch):
    h, _ = registry(tmp_path, ELIGIBLE)
    reg = str(tmp_path / "plans.jsonl")
    src = [dict(id="FT196-001", low=0.1, central=0.2, high=0.3), dict(id="Q3-I-046", low=0.1, central=0.2, high=0.3)]
    p = dict(param=ELIGIBLE, rule_branch="b", prereg_sha=h, registry=reg, proposed=[0.3, 0.45, 0.6], grade="C", kind="existing", sources=src)
    # R2-02d (D-RS-R2D-01): FT196-001 (FT, anonymous sources) and Q3-I-046 (trade press) are news rows whose stored quotes name no
    # cited record or data: unknown in evidence/tables/quantity_basis.csv, so testimony with no class, refused
    why = replacement_branch(p)[1]
    assert E.LABEL_NEWS in why and "FT196-001" in why and "Q3-I-046" in why
    # had both quotes cited records or data, they would be two documents from two sources (the expectation before R2-02d)
    _basis(tmp_path, monkeypatch, [("FT196-001", "records"), ("FT196-002", "records"), ("Q3-I-046", "records")])
    assert replacement_branch(p) == (E.LABEL_B, "")
    assert "plan registry" in replacement_branch(dict(p, prereg_sha="nope"))[1]
    # (c) is never granted here, whatever the proposal states
    for g in ("C", "D"):
        assert replacement_branch(dict(p, rule_branch="c", elicitation_grade=g))[0] == ""
    # a plan registered for another parameter, and a plan dated before the anchor (a hand-written registry row): refused
    h2, _ = registry(tmp_path / "other", "conv.cap0")
    assert "does not name" in replacement_branch(dict(p, prereg_sha=h2, registry=str(tmp_path / "other" / "plans.jsonl")))[1]
    old = tmp_path / "old.jsonl"
    old.write_text(json.dumps(dict(type="plan", plan_hash="old1", campaign="c", t="2026-12-06T02:00:00Z", parameter=ELIGIBLE)) + "\n")
    assert "after the adoption commit" in replacement_branch(dict(p, prereg_sha="old1", registry=str(old)))[1]
    # grades and sources from evidence.csv: the two FT rows are one source; a self-authored row is D
    b = dict(p, sources=[dict(id="FT196-001", low=0.1, central=0.2, high=0.3), dict(id="FT196-002", low=0.1, central=0.2, high=0.3)])
    assert "one independent grade-C source only" in replacement_branch(b)[1]
    b["sources"] = [dict(id="B13b_subsystems-015.2-c1", low=0.1, central=0.2, high=0.3), dict(id="FT196-001", low=0.1, central=0.2, high=0.3)]
    assert "one independent grade-C source only" in replacement_branch(b)[1]
    # testimony from the register: Fouquet (FQ1130-001, type 'other') is an interested party and only widens; Lithos
    # (B3-L-005, not interested) and a document are two sources
    for other in ("B3-L-005", "Q3-I-046"):
        b["sources"] = [dict(id="FQ1130-001", low=0.1, central=0.2, high=0.3), dict(id=other, low=0.1, central=0.2, high=0.3)]
        assert "one independent grade-C source only" in replacement_branch(b)[1], other
    b["sources"] = [dict(id="B3-L-005", low=0.1, central=0.2, high=0.3), dict(id="Q3-I-046", low=0.1, central=0.2, high=0.3)]
    assert replacement_branch(b) == (E.LABEL_B, "")
    _register(tmp_path, monkeypatch, [])  # not in the register: testimony-like, refused
    assert E.LABEL_UNLISTED in replacement_branch(b)[1]
    q = {k: v for k, v in p.items() if k != "rule_branch"}
    assert range_rule_alone(q, ("0.2", "0.4", "0.8"), False).startswith("narrows or moves")
    assert range_rule_alone(dict(p, rule_branch="c", elicitation_grade="C"), ("0.2", "0.4", "0.8"), False).startswith("(c) refused")


def test_grade_of_elicitation_only_for_the_elicitation_functions():
    for fn in ("pipeline.derivations.methods:elicited_pool", "pipeline.derivations.methods:elicited_slice"):
        assert G.grade_of("elicitation", "", {}, "", {"elicitation_grade": "C"}, fn) == "C"
        assert G.grade_of("elicitation", "", {}, "", {"elicitation_grade": "D"}, fn) == "D"
        assert G.grade_of("elicitation", "", {}, "", {"elicitation_grade": "A"}, fn) == "none"
    assert G.grade_of("elicitation", "", {}, "", {"elicitation_grade": "C"}) == "none"
    assert G.grade_of("elicitation", "", {}, "", {"elicitation_grade": "C"}, "pipeline.derivations.methods:judgement") == "none"
    assert G.grade_of("judgement", "", {}, "", {"elicitation_grade": "C"}, "pipeline.derivations.methods:elicited_pool") == "none"


def test_elicited_pool_method_checks_its_values(tmp_path):
    h, t = registry(tmp_path)
    rows = [
        dict(x, param_id="conv.cap0", question_id="TQ0", prereg_sha=h, answered_at="2099-01-01T00:00:00Z", contacted_at="2099-01-01T00:00:00Z") for x in three()
    ]
    args = _pool_args(h, tmp_path, rows, "conv.cap0")
    r = E.pool(rows, "conv.cap0", h, INC, eligible=True, registered_at=t)
    assert r.label == E.LABEL_C
    assert M.elicited_pool(M.Context({}, elicitations=rows), [], {**args, **_values(r)}) == _strs(r)
    with pytest.raises(ValueError, match="the rule gives"):
        M.elicited_pool(M.Context({}, elicitations=rows), [], {**args, **_values(r), "value_central": "0.5"})
    with pytest.raises(ValueError, match="grade"):
        M.elicited_pool(M.Context({}, elicitations=rows), [], {**args, **_values(r), "elicitation_grade": "D"})
    rows2 = [dict(x, param_id="svc.scanner_q1.setup.p_one", question_id="TQ1") for x in rows]
    r2 = E.pool(rows2, "svc.scanner_q1.setup.p_one", h, INC, eligible=False, registered_at=None)  # the plan names conv.cap0
    out = M.elicited_pool(M.Context({}, elicitations=rows2), [], {**args, "param": "svc.scanner_q1.setup.p_one", **_values(r2)})
    assert out[1] == "0.33" and widened(r2)


def test_the_table_is_header_only_with_the_columns():
    assert E.read_table() == []
    assert E.COLUMNS[:16] == [
        "elicitation_id",
        "param_id",
        "expert_key",
        "class",
        "employer_keys",
        "source_keys",
        "first_hand",
        "prereg_sha",
        "blind",
        "shown_before",
        "q_low",
        "q_mode",
        "q_high",
        "seed_hits",
        "map_fn",
        "status",
    ]
    assert E.COLUMNS[16:] == ["answered_at", "stance", "prior_contact", "contacted_at", "question_id"]


# --- T-03: the gaps of the re-check -----------------------------------------------------------------------------------------------


def test_share_floor_at_a_central_of_one_half():
    """R2-05b: at exactly 0.5 the floor is the union of the direct and the mirrored floors, so the mirror pair agrees."""
    a = E.width_floor(0.2, 0.5, 0.62, (0.1, 0.4, 0.7), bounds=(0.0, 1.0))
    b = E.width_floor(0.38, 0.5, 0.8, (0.3, 0.6, 0.9), bounds=(0.0, 1.0))
    assert math.isclose(a[0], 1 - b[1], abs_tol=1e-12) and math.isclose(a[1], 1 - b[0], abs_tol=1e-12)
    assert a[0] <= 0.2 and a[1] >= 0.62 and E.wide_enough(*(a[0], 0.5, a[1])) and E.wide_enough(1 - a[1], 0.5, 1 - a[0])
    assert a == (pytest.approx(0.16), pytest.approx(0.66))
    # off 0.5 nothing changed: the mirror rule of R2-05
    lo, hi = E.width_floor(0.2, 0.45, 0.62, (0.1, 0.4, 0.7), bounds=(0.0, 1.0))
    mlo, mhi = E.width_floor(0.38, 0.55, 0.8, (0.3, 0.6, 0.9), bounds=(0.0, 1.0))
    assert math.isclose(lo, 1 - mhi, abs_tol=1e-12) and math.isclose(hi, 1 - mlo, abs_tol=1e-12)


def test_supports_are_clipped_to_the_bounds():
    wide = [row(1, "oem", 0.80, 0.90, 0.99), row(2, "servicer", 0.85, 0.92, 0.99), row(3, "fab", 0.82, 0.91, 0.99)]
    free = pool(wide, inc=(0.5, 0.6, 0.7))
    assert free.high > 1.0  # the fitted PERTs pass 1 without bounds
    r = pool(wide, inc=(0.5, 0.6, 0.7), bounds=(0.0, 1.0))
    assert r.label == E.LABEL_C and r.high <= 1.0 and all(a.fitted[2] <= 1.0 for a in r.answers)
    lo = [row(1, "oem", 0.01, 0.05, 0.2), row(2, "servicer", 0.01, 0.06, 0.2), row(3, "fab", 0.01, 0.05, 0.15)]
    r = pool(lo, inc=(0.5, 0.6, 0.7), bounds=(0.0, 1.0))
    assert r.low >= 0.0 and all(a.fitted[0] >= 0.0 for a in r.answers)


def test_an_out_of_bounds_answer_is_refused_before_the_fit():
    """m55: a mapped mode outside the bounds is a clean refusal, so the mode-containment guard cannot be reached."""
    with pytest.raises(ValueError, match="refused before the fit"):
        pool(three(**{"0": dict(q_low="0.9", q_mode="1.2", q_high="1.3")}), bounds=(0.0, 1.0))
    with pytest.raises(ValueError, match="refused before the fit"):
        pool(three(**{"0": dict(q_low="-0.1", q_mode="0.2", q_high="0.3")}), bounds=(0.0, 1.0))
    with pytest.raises(ValueError, match="refused before the fit"):
        pool(three(**{"0": dict(q_low="0.5", q_mode="0.4", q_high="0.6")}))
    assert pool(three(), bounds=(0.0, 1.0)).qualifies


def test_an_answer_before_its_contact_caps_at_d():
    r = pool(three(**{"2": dict(contacted_at="2026-12-11T06:00:00Z", answered_at="2026-12-11T00:00:00Z")}))
    assert r.grade == "D" and any("before" in m and m.startswith("5:") for m in r.missing) and widened(r)


def test_a_seed_count_outside_3_to_5_caps_at_d():
    for n in ("1/2", "2/6", "0/1"):
        r = pool([dict(x, seed_hits=n) for x in three()])
        assert r.grade == "D" and any(m.startswith("6: the seed count") for m in r.missing), n
    assert pool([dict(x, seed_hits="2/3") for x in three()]).grade == "C"


def test_the_registered_plan_must_name_the_row_and_be_after_the_anchor(tmp_path):
    h, _ = registry(tmp_path, "conv.other")
    rows = [
        dict(x, param_id="conv.cap0", question_id="TQ0", prereg_sha=h, answered_at="2099-01-01T00:00:00Z", contacted_at="2099-01-01T00:00:00Z") for x in three()
    ]
    r = M.elicited_pool_result(M.Context({}, elicitations=rows), [], _pool_args(h, tmp_path, rows, "conv.cap0"))
    assert r.grade == "D" and widened(r)  # a plan for another parameter is no pre-registration
    old = tmp_path / "old.jsonl"
    old.write_text(json.dumps(dict(type="plan", plan_hash="old1", campaign="c", t="2026-12-06T02:00:00Z", parameter="conv.cap0")) + "\n")
    rows = [dict(x, prereg_sha="old1") for x in rows]
    with pytest.raises(ValueError, match="after the adoption commit"):
        M.elicited_pool_result(M.Context({}, elicitations=rows), [], {**_pool_args("old1", tmp_path, rows, "conv.cap0"), "registry": str(old)})
    # the slice set: a plan naming the three slice rows but not the set is not its pre-registration
    hs, _ = registry(tmp_path / "s", ",".join(F.SLICES.values()))
    srows = _f5_rows(hs, [(0.5, 0.6, 0.7), (0.45, 0.55, 0.7), (0.5, 0.65, 0.8)])
    args = dict(prereg_sha=hs, elicitation_ids=[x["elicitation_id"] for x in srows], registry=str(tmp_path / "s" / "plans.jsonl"), slice="low")
    r, v = M.elicited_slice_result(M.Context({}, elicitations=srows), [], args)
    assert r.grade == "D" and v == F.INCUMBENT["low"]


def test_elicited_slice_reads_bounds_and_eligibility_from_code(tmp_path, monkeypatch):
    h, _ = registry(tmp_path, F.SLICE_SET)
    rows = _f5_rows(h, [(0.01, 0.05, 0.2), (0.01, 0.06, 0.2), (0.01, 0.05, 0.15)])  # share near 0: p near 1, PERTs pass 1
    ctx = M.Context({}, elicitations=rows)
    args = dict(prereg_sha=h, elicitation_ids=[x["elicitation_id"] for x in rows], registry=str(tmp_path / "plans.jsonl"), slice="high", bounds=[None, None])
    r, v = M.elicited_slice_result(ctx, [], args)  # stated bounds are ignored: fade_map's 0-1 apply
    assert r.label == E.LABEL_C and r.high <= 1.0 and v <= 1.0
    real = G.eligible_incumbent
    monkeypatch.setattr(G, "eligible_incumbent", lambda p: real("svc.scanner_q1.setup.p_one") if p == F.SLICES["central"] else real(p))
    r, v = M.elicited_slice_result(ctx, [], args)
    assert not r.qualifies and "not eligible" in r.label and v == F.INCUMBENT["high"]


# --- the third check (D-RS-RULE-03h) -------------------------------------------------------------------------------------------


def test_rows_must_answer_their_registered_question(tmp_path):
    """R3-01: the review's demo, F5 answers typed with the identity map, would have pooled p = share; now refused. So is a
    recorded-only F7 row on the slice set, an unregistered question, and a question pooled into another target."""
    h, _ = registry(tmp_path, F.SLICE_SET)
    good = _f5_rows(h, [(0.75, 0.8, 0.85), (0.7, 0.75, 0.8), (0.8, 0.85, 0.9)])
    args = dict(prereg_sha=h, elicitation_ids=[x["elicitation_id"] for x in good], registry=str(tmp_path / "plans.jsonl"), slice="central")
    r, v = M.elicited_slice_result(M.Context({}, elicitations=good), [], args)
    assert r.label == E.LABEL_C and math.isclose(v, 0.2)
    for change, msg in (
        (dict(map_fn=IDENTITY), "is mapped by"),
        (dict(question_id="F7"), "recorded only"),
        (dict(question_id="F1", map_fn="pipeline.derivations.fade_map:map_f1"), "targets"),
        (dict(question_id="F9"), "not a registered question"),
        (dict(question_id=""), "not a registered question"),
    ):
        bad = [dict(good[0], **change)] + good[1:]
        with pytest.raises(ValueError, match=msg):
            M.elicited_slice_result(M.Context({}, elicitations=bad), [], args)
    # through elicited_pool too: F5 answers pooled into lambda_q (F1's target) are refused
    f1 = [dict(x, param_id=F.LAMBDA_Q) for x in good]
    with pytest.raises(ValueError, match="targets"):
        M.elicited_pool_result(M.Context({}, elicitations=f1), [], {**_pool_args(h, tmp_path, f1, F.LAMBDA_Q)})
    assert set(F.RECORDED_ONLY).isdisjoint(F.QUESTIONS) and "F7" in F.RECORDED_ONLY


def test_a_plan_registered_as_the_readme_says_qualifies(tmp_path):
    """R3-02: the README's step 3 parameter string, verbatim, is a pre-registration of the slice set."""
    import re as _re

    text = (E.ROOT / "docs" / "elicitation" / "fade" / "README.txt").read_text()
    param = _re.search(r'plan\(parameter="([^"]+)"', text).group(1)
    assert param.split(";")[0] == F.SLICE_SET and set(F.SLICES.values()) <= set(param.split(";"))
    led = Ledger(tmp_path / "camp" / "ledger.jsonl", registry=tmp_path / "plans.jsonl")
    h = led.plan(param, {}, "n", "w", ["elicitation: F5"], ["oem", "servicer", "fab"], "stop")
    rows = _f5_rows(h, [(0.5, 0.6, 0.7), (0.45, 0.55, 0.7), (0.5, 0.65, 0.8)])
    args = dict(prereg_sha=h, elicitation_ids=[x["elicitation_id"] for x in rows], registry=str(tmp_path / "plans.jsonl"), slice="low")
    r, v = M.elicited_slice_result(M.Context({}, elicitations=rows), [], args)
    assert r.label == E.LABEL_C and r.grade == "C" and v != F.INCUMBENT["low"]


def test_elicited_pool_on_an_ineligible_row_only_widens(tmp_path):
    """T-03b (m52): an ineligible row through methods.elicited_pool, with a registered plan and question: widen only."""
    h, _ = registry(tmp_path, "stock.cover_months")
    rows = [
        dict(x, param_id="stock.cover_months", question_id="TQ2", prereg_sha=h, answered_at="2099-01-01T00:00:00Z", contacted_at="2099-01-01T00:00:00Z")
        for x in three()
    ]
    r = M.elicited_pool_result(M.Context({}, elicitations=rows), [], _pool_args(h, tmp_path, rows, "stock.cover_months"))
    assert r.grade == "C" and widened(r) and "not eligible" in r.label


def test_interested_party_testimony_only_widens():
    doc = E.Source("D1", "C", 0.5, 0.6, 0.7, "S-d")
    lit = E.Source("L1", "C", 0.55, 0.65, 0.8, "S-l", testimony=True, cls="oem")
    fq = E.Source("F1", "C", 0.3, 0.6, 0.95, "S-f", testimony=True, cls="fab", interested=True)
    r = E.replace_b([doc, lit, fq], INC, eligible=True, registered_at=AFTER)
    base = E.replace_b([doc, lit], INC, eligible=True, registered_at=AFTER)
    assert r.label == base.label == E.LABEL_B and r.central == base.central  # it does not count and does not move the central
    assert r.low <= 0.3 and r.high >= 0.95  # but it widens
    assert not E.replace_b([doc, fq], INC, eligible=True, registered_at=AFTER).qualifies


def test_r2_02c_unlisted_titles_and_types_are_refused(tmp_path, monkeypatch):
    """The review's two edge demos and an earnings-call transcript: refused for (b) unless in the register."""
    _register(tmp_path, monkeypatch, [])
    ctx = _b_ctx(
        {
            "N": ("S-n", "news", "", 0.5, 0.6, 0.7),
            "R": ("S-r", "secondary", "", 0.5, 0.6, 0.8),
            "EC": ("S-ec", "company filing", "", 0.5, 0.6, 0.8),
            "P": ("S-p", "patent", "", 0.5, 0.6, 0.8),
        }
    )
    ctx.evidence["N"]["source_title"] = "Ex-ASML engineer tells Nikkei"
    ctx.evidence["R"]["source_title"] = "Remarks by a former field engineer"
    ctx.evidence["EC"]["source_title"] = "ASML Q2 2026 earnings call transcript"
    ctx.evidence["P"]["source_title"] = "US 2025/0321508 A1"

    def run(ids):
        return M.judgement_replacement_result(ctx, ids, _b_args(ELIGIBLE, {i: (0.5, 0.6, 0.7 if i == "N" else 0.8) for i in ids}))

    for ids in (["N", "R"], ["EC", "P"]):
        r = run(ids)
        assert widened(r) and E.LABEL_UNLISTED in r.label, ids
    # R2-02d (D-RS-R2D-01): the news row N is testimony unless its quantity basis is records, whatever its title; before the
    # ruling it was refused for its title alone and a document under a neutral title (both expectations changed)
    _basis(tmp_path, monkeypatch, [])
    r = run(["N", "P"])
    assert widened(r) and E.LABEL_NEWS in r.label and "N" in r.label.split(":")[-1]
    ctx.evidence["N"]["source_title"] = "Nikkei: scanner servicing in China"
    assert E.LABEL_NEWS in run(["N", "P"]).label
    _basis(tmp_path, monkeypatch, [("N", "records")])
    assert run(["N", "P"]).label == E.LABEL_B
    ctx.evidence["N"]["source_title"] = "Ex-ASML engineer tells Nikkei"  # the title no longer decides a news row
    assert run(["N", "P"]).label == E.LABEL_B


# --- R2-02d: news / trade-press rows by what the quantity rests on (D-RS-R2D-01) ----------------------------------------------------

NEWS_ROWS = {
    "NS1": ("S-reuters", "news", "", 0.5, 0.6, 0.7),
    "NS2": ("S-nikkei", "trade press", "", 0.55, 0.65, 0.9),
    "NS3": ("S-ft", "news (anonymous sources)", "", 0.5, 0.6, 0.8),
    "NR1": ("S-bloomberg", "news (wire)", "", 0.5, 0.6, 0.7),
    "NR2": ("S-digitimes", "trade press citing customs", "", 0.55, 0.65, 0.9),
    "DOC": ("S-doc", "patent", "", 0.5, 0.6, 0.8),
}


def _news_run(ids, rows=None):
    ctx = _b_ctx(rows or NEWS_ROWS)
    srcs = {i: (rows or NEWS_ROWS)[i][3:] for i in ids}
    return M.judgement_replacement_result(ctx, ids, _b_args(ELIGIBLE, srcs))


def test_r2d_testimony_relayed_in_news_is_testimony(tmp_path, monkeypatch):
    """A news row whose quantity rests on what people said is testimony, whatever the outlet or title: with no class it is refused;
    with a class it counts as testimony of that class (two classes are needed); one speaker quoted by two outlets is one source."""
    _register(tmp_path, monkeypatch, [])
    _basis(tmp_path, monkeypatch, [("NS1", "said"), ("NS2", "said")])
    r = _news_run(["NS1", "NS2"])
    assert widened(r) and E.LABEL_NEWS in r.label and "NS1" in r.label and "NS2" in r.label
    r = _news_run(["NS1", "DOC"])  # relayed testimony beside a document: refused
    assert widened(r) and E.LABEL_NEWS in r.label
    # with recorded classes: one class only widens, two classes (and two sources) qualify
    _basis(tmp_path, monkeypatch, [("NS1", "said", "oem", "n", "eng-a"), ("NS2", "said", "oem", "n", "eng-b"), ("NS3", "said", "fab", "n", "eng-c")])
    assert "one incentive class" in _news_run(["NS1", "NS2"]).label
    assert _news_run(["NS1", "NS3"]).label == E.LABEL_B
    # the same person quoted by two outlets (one speaker key) is one source, whatever the classes recorded
    _basis(tmp_path, monkeypatch, [("NS1", "said", "oem", "n", "eng-a"), ("NS3", "said", "fab", "n", "eng-a")])
    assert not _news_run(["NS1", "NS3"]).qualifies
    # an interested party relayed in news only widens
    _basis(tmp_path, monkeypatch, [("NS1", "said", "oem", "y", "ceo-x"), ("NS3", "said", "fab", "n", "eng-c")])
    r = _news_run(["NS1", "NS3"])
    assert not r.qualifies and "one independent grade-C source only" in r.label
    # the register's testimony = false for the outlet does not make relayed testimony a document (the ruling is per row)
    _register(tmp_path, monkeypatch, [("S-reuters", "reuters", "false", ""), ("S-nikkei", "nikkei", "false", "")])
    _basis(tmp_path, monkeypatch, [("NS1", "said"), ("NS2", "said")])
    assert E.LABEL_NEWS in _news_run(["NS1", "NS2"]).label
    # through hillclimb: a news claim said, with no class, is refused; with two classes it counts
    c = lambda i, k, b, cls="": H.GradedClaim(
        i,
        "C",
        0.5,
        0.7,
        k,
        kind="range",
        mode=0.6,
        source_type="news",
        basis=b,  # noqa: E731
        incentive_class=cls,
    )
    assert (
        E.LABEL_B
        not in H.range_rule(0.2, 0.4, 0.8, [c("a", "dom:a.com", "said"), c("b", "dom:b.com", "said")], branch="b", param_id=ELIGIBLE, registered_at=AFTER).note
    )
    assert (
        E.LABEL_B
        in H.range_rule(
            0.2, 0.4, 0.8, [c("a", "dom:a.com", "said", "oem"), c("b", "dom:b.com", "said", "fab")], branch="b", param_id=ELIGIBLE, registered_at=AFTER
        ).note
    )


def test_r2d_news_on_cited_records_is_a_document(tmp_path, monkeypatch):
    """A news row whose quantity comes from records or data the article cites is a document, whatever its title."""
    _register(tmp_path, monkeypatch, [])
    _basis(tmp_path, monkeypatch, [("NR1", "records"), ("NR2", "records")])
    assert _news_run(["NR1", "NR2"]).label == E.LABEL_B
    assert _news_run(["NR1", "DOC"]).label == E.LABEL_B
    s = E.b_source("NR1", "C", 0.5, 0.6, 0.7, "S-x", "news", "Engineer says", register={}, basis=E.read_quantity_basis())
    assert not s.testimony and not s.unlisted and s.news == "records"
    ctx = _b_ctx(NEWS_ROWS)
    ctx.evidence["NR1"]["source_title"] = "Analyst says China customs data show a surge"
    r = M.judgement_replacement_result(ctx, ["NR1", "DOC"], _b_args(ELIGIBLE, {"NR1": (0.5, 0.6, 0.7), "DOC": (0.5, 0.6, 0.8)}))
    assert r.label == E.LABEL_B  # the title does not decide a news row
    # two records rows of one outlet are still one source
    _basis(tmp_path, monkeypatch, [("NR1", "records"), ("NS1", "records")])
    one = {"NR1": NEWS_ROWS["NR1"], "NS1": ("S-bloomberg", "news", "", 0.55, 0.65, 0.9)}
    assert "one independent grade-C source only" in _news_run(["NR1", "NS1"], one).label
    # through hillclimb
    c = lambda i, k: H.GradedClaim(i, "C", 0.5, 0.7, k, kind="range", mode=0.6, source_type="trade press", basis="records")  # noqa: E731
    assert E.LABEL_B in H.range_rule(0.2, 0.4, 0.8, [c("a", "dom:a.com"), c("b", "dom:b.com")], branch="b", param_id=ELIGIBLE, registered_at=AFTER).note
    # scope: a press / news release is the issuer's own document, not news; mixed types with news terms are news
    for t in ("oem press release", "company press release", "government news release", "press-release"):
        assert not E.is_news(t), t
    for t in (
        "news",
        "press (wire relay)",
        "company release / trade press",
        "state media",
        "newspaper",
        "Korean business press",
        "press release republished by news media",
        "industry tracker / press",
    ):
        assert E.is_news(t), t
    assert not E.is_news("analyst newsletter") and not E.is_document("analyst newsletter")  # refused as before


def test_r2d_unknown_basis_is_testimony(tmp_path, monkeypatch):
    """The unknown rule: a news row with no basis row, or marked unknown (not classifiable from its stored quote), is testimony
    with no class: refused for (b), conservatively."""
    _register(tmp_path, monkeypatch, [])
    _basis(tmp_path, monkeypatch, [("NR2", "records")])
    r = _news_run(["NR1", "NR2"])  # NR1 has no basis row
    assert widened(r) and E.LABEL_NEWS in r.label and "NR1" in r.label and "NR2" not in r.label.split(E.LABEL_NEWS)[-1]
    _basis(tmp_path, monkeypatch, [("NR1", "unknown"), ("NR2", "records")])
    assert E.LABEL_NEWS in _news_run(["NR1", "NR2"]).label
    s = E.b_source("NR1", "C", 0.5, 0.6, 0.7, "S-x", "news", "", register={}, basis={})
    assert s.testimony and not s.cls and s.news == "unknown" and not s.unlisted
    # hillclimb: a news claim without a basis, and an untyped claim, are refused
    for kw in (dict(source_type="news"), dict(source_type="news", basis="unknown"), dict(), dict(source_type="other")):
        cl = [H.GradedClaim(i, "C", 0.5, 0.7, f"dom:{i}.com", kind="range", mode=0.6, **kw) for i in ("a", "b")]
        assert E.LABEL_B not in H.range_rule(0.2, 0.4, 0.8, cl, branch="b", param_id=ELIGIBLE, registered_at=AFTER).note, kw
    # the real table: FT196-001 / -002 (FT, anonymous sources; quotes name no record) are unknown
    real = E.read_quantity_basis(E.ROOT / "evidence" / "tables" / "quantity_basis.csv")
    assert real["FT196-001"]["basis"] == real["FT196-002"]["basis"] == "unknown"
    assert all(r["decision"] for r in real.values()) and {r["basis"] for r in real.values()} <= set(E.BASES)


def test_r2d_quantity_basis_table_is_checked_and_append_only(tmp_path, monkeypatch):
    cols = ",".join(E.QUANTITY_BASIS_COLUMNS) + "\n"
    f = tmp_path / "q.csv"
    ok = "QB-1,NR1,unknown,,,,r,,d,\n"
    for body in (
        "basis_id,evidence_id\nQB-1,NR1\n",  # columns
        cols + "QB-1,NR1,maybe,,,,r,w,d,\n",  # basis
        cols + "QB-1,NR1,records,oem,,,r,w,d,\n",  # a class only on said
        cols + "QB-1,NR1,said,,x,,r,w,d,\n",  # interested y/n/empty
        cols + "QB-1,NR1,said,,,,r,,d,\n",  # said needs the quote's words
        cols + "QB-1,NR1,records,,,,,w,d,\n",  # a reason
        cols + ok + "QB-1,NR2,unknown,,,,r,,d,\n",  # basis id twice
        cols + ok + "QB-2,NR1,records,,,,r,w,d,\n",  # two in-force rows for one evidence id
        cols + ok + "QB-2,NR2,records,,,,r,w,d,QB-1\n",  # supersedes another evidence id's row
        cols + "QB-2,NR1,records,,,,r,w,d,QB-1\n" + ok,
    ):  # supersedes a later row
        f.write_text(body)
        with pytest.raises(ValueError):
            E.read_quantity_basis(f)
    # a correction: a new row superseding the old one
    f.write_text(cols + ok + "QB-2,NR1,records,,,,r,customs data show,d,QB-1\n")
    assert E.read_quantity_basis(f)["NR1"]["basis"] == "records"
    _register(tmp_path, monkeypatch, [])
    monkeypatch.setattr(E, "QUANTITY_BASIS_TABLE", f)
    assert _news_run(["NR1", "DOC"]).label == E.LABEL_B  # the in-force (correcting) row is the one read


def test_r2d_b_hyphenated_wire_and_outlet_types_are_news():
    """D-RS-R2D-01b (R2D-F01): hyphenated / underscored, wire and outlet-named types are news, never documents by a 'report' word."""
    for t in (
        "trade-press",
        "trade_press",
        "trade-press citing broker report",
        "official-press",
        "wire report",
        "wire report of a rating agency's report",
        "newswire report",
        "wire service citing consultancy",
        "Reuters report",
        "TV report",
        "Bloomberg report",
        "investigative journalism",
        "news-analysis",
        "self-media",
        "wire relay",
    ):
        assert E.is_news(t) and not E.is_document(t, "a title"), t
    for t in ("BloombergNEF report", "press-release", "oem press release", "analyst report", "market research"):
        assert not E.is_news(t), t
    # RNDM-014 and PW-GATE-008 (the review's demo): no longer two documents
    import pandas as pd

    ev = pd.read_csv(E.ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    for i in ("RNDM-014", "PW-GATE-008", "PW-GATE-009", "PW-GATE-010"):
        assert E.is_news(ev.loc[i, "source_type"]), i


def test_r2d_b_reader_refuses_unknown_or_non_news_ids_and_an_empty_decision(tmp_path):
    cols = ",".join(E.QUANTITY_BASIS_COLUMNS) + "\n"
    f = tmp_path / "q.csv"
    types = {"N1": "news", "P1": "patent"}
    for body in (cols + "QB-1,NX,unknown,,,,r,,d,\n", cols + "QB-1,P1,unknown,,,,r,,d,\n"):
        f.write_text(body)
        with pytest.raises(ValueError, match="not an evidence row, or not news-scoped"):
            E.read_quantity_basis(f, types)
    f.write_text(cols + "QB-1,N1,unknown,,,,r,,,\n")
    with pytest.raises(ValueError, match="decision"):
        E.read_quantity_basis(f)
    f.write_text(cols + "QB-1,N1,said,analyst,n,firm:x,r,w,d,\n")
    assert E.read_quantity_basis(f, types)["N1"]["incentive_class"] == "analyst"
    E.read_quantity_basis()  # the project's table: every id exists in evidence.csv and is news-scoped


def test_r2d_b_quantity_basis_is_append_only_against_git_history():
    """Every committed version of quantity_basis.csv is a byte prefix of the current file (corrections are superseding rows)."""
    import subprocess

    rel = "evidence/tables/quantity_basis.csv"
    try:
        shas = subprocess.run(["git", "-C", str(E.ROOT), "log", "--format=%H", "--", rel], capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("no git history")
    if not shas:
        pytest.skip("quantity_basis.csv not yet committed")
    from pipeline.evidence.eol import is_append_only

    now = (E.ROOT / rel).read_bytes()
    for sha in shas:
        old = subprocess.run(["git", "-C", str(E.ROOT), "show", f"{sha}:{rel}"], capture_output=True, check=True).stdout
        # D-RS-EOL-01: byte prefix with record ends (CRLF vs LF, outside quoted fields) not distinguished; every field byte compared
        assert is_append_only(old, now), f"quantity_basis.csv at {sha[:8]} is not a prefix of the current file: a row was edited"


def test_r2d_c_analyst_firms_are_analyst_testimony_and_never_c_experts(tmp_path, monkeypatch):
    """Main's ruling on R2D-U01 (D-RS-R2D-01c): an analyst firm's forecast is testimony in the class analyst; two analyst forecasts
    (two firms) are one class and only widen; with practitioner testimony of another class it counts; one report holding a
    records row and an analyst row is one source; an interested analyst only widens; an analyst is never a (c) expert."""
    _register(tmp_path, monkeypatch, [])
    rows = {
        "TF": ("S-tf", "news", "", 0.5, 0.6, 0.7),
        "SA": ("S-sa", "trade press", "", 0.55, 0.65, 0.9),
        "FAB": ("S-fab", "news", "", 0.5, 0.6, 0.8),
        "TFR": ("S-tf", "news", "", 0.5, 0.6, 0.8),
        "DOC": ("S-doc", "patent", "", 0.5, 0.6, 0.8),
    }
    _basis(
        tmp_path,
        monkeypatch,
        [
            ("TF", "said", "analyst", "n", "firm:trendforce"),
            ("SA", "said", "analyst", "n", "firm:semianalysis"),
            ("FAB", "said", "fab", "n", "eng-f"),
            ("TFR", "records"),
        ],
    )
    r = _news_run(["TF", "SA"], rows)
    assert widened(r) and "one incentive class" in r.label  # two analyst forecasts: same class, only widen
    assert _news_run(["TF", "FAB"], rows).label == E.LABEL_B  # analyst + a fab practitioner: two classes
    assert _news_run(["TF", "DOC"], rows).label == E.LABEL_B  # analyst testimony + a document
    r = _news_run(["TF", "TFR"], rows)  # per quantity: one report, a testimony and a records row
    assert not r.qualifies and "one independent grade-C source only" in r.label
    _basis(tmp_path, monkeypatch, [("TF", "said", "analyst", "y", "firm:trendforce"), ("FAB", "said", "fab", "n", "eng-f")])
    r = _news_run(["TF", "FAB"], rows)  # a vendor-commissioned (interested) analyst only widens
    assert not r.qualifies and "one independent grade-C source only" in r.label
    # (c): an analyst-class expert is a missing step, capping the pool at D (a D result does not qualify)
    r = pool(three(**{"2": {"class": "analyst"}}))
    assert r.grade == "D" and not r.qualifies and any("not a practitioner class" in m for m in r.missing)
    assert "analyst" not in E.CLASSES and E.ANALYST in E.B_CLASSES
    # the real table: the review's eleven analyst-forecast rows are said / analyst
    real = E.read_quantity_basis(E.ROOT / "evidence" / "tables" / "quantity_basis.csv")
    for i in ("RVOL-003", "CM1-011", "RWSR-105", "PW-BAT-041", "RWSR-102", "PW-YTT-057", "RT6b-001", "RT6b-004", "RT6b-005", "PW-TRF-020", "Q7-A-090"):
        assert real[i]["basis"] == "said" and real[i]["incentive_class"] == "analyst", i
    assert real["PW-PV-035"]["basis"] == real["N1-032"]["basis"] == "unknown"


def test_r2d_f_one_firm_is_one_source_on_records_rows_too(tmp_path, monkeypatch):
    """Main's ruling on R-U01 (D-RS-R2D-01f): a firm's tracked data (records) and its forecast (said / analyst) are one source:
    the firm key on a records row merges through the union-find like a said row's."""
    import pandas as pd

    ev = pd.read_csv(E.ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    basis = E.read_quantity_basis(E.ROOT / "evidence" / "tables" / "quantity_basis.csv")
    reg = E.read_testimony()

    def src(i, lo=0.5, c=0.6, hi=0.7):
        r = ev.loc[i]
        return E.b_source(i, "C", lo, c, hi, r["source_id"] or i, r["source_type"], r["source_title"], [], reg, basis)

    for rec, fc in (("RWSR-106", "RWSR-105"), ("RWSR-101", "PW-TRF-020")):  # BNEF; Wood Mackenzie
        a, b = src(rec), src(fc, 0.55, 0.65, 0.9)
        assert a.news == "records" and not a.testimony and b.cls == E.ANALYST, (rec, fc)
        assert a.source_id != b.source_id  # two articles
        why = E.b_problems([a, b])
        assert "one independent grade-C source only" in "; ".join(why), (rec, fc)
        assert not E.replace_b([a, b], INC, eligible=True, registered_at=AFTER).qualifies
    # PW-GATE-034 (Cleanview): said / analyst until its tracker page is captured
    assert basis["PW-GATE-034"]["basis"] == "said" and basis["PW-GATE-034"]["incentive_class"] == E.ANALYST
    assert "candidate to re-tag as records" in basis["PW-GATE-034"]["reason"]
    # ICRA / UBS: analyst, not interested, the reason recording why
    for i in ("RNDM-014", "RAIU-E04"):
        assert basis[i]["incentive_class"] == E.ANALYST and basis[i]["interested_party"] == "n" and "interested n:" in basis[i]["reason"]
    # synthetic: a records row with a firm key merges with that firm's said row; without the key they are two sources
    _register(tmp_path, monkeypatch, [])
    rows = {"R": ("S-a1", "news", "", 0.5, 0.6, 0.7), "F": ("S-a2", "trade press", "", 0.55, 0.65, 0.9), "FAB": ("S-f", "news", "", 0.5, 0.6, 0.8)}
    _basis(tmp_path, monkeypatch, [("R", "records", "", "", "firm:x"), ("F", "said", "analyst", "n", "firm:x")])
    assert "one independent grade-C source only" in _news_run(["R", "F"], rows).label
    _basis(tmp_path, monkeypatch, [("R", "records", "", "", "firm:x"), ("F", "said", "analyst", "n", "firm:y")])
    assert _news_run(["R", "F"], rows).label == E.LABEL_B


def test_r2d_e_placeholder_and_ap():
    """D-RS-R2D-01e: AP is news; the evidence types are cached for the project's table."""
    for t in ("AP report", "Associated Press", "AP (wire)"):
        assert E.is_news(t) and not E.is_document(t, "a title"), t
    assert E.evidence_types() is E.evidence_types()


# --- helpers --------------------------------------------------------------------------------------------------------------------------


def _pool_args(h, tmp_path, rows, param):
    return dict(
        param=param,
        prereg_sha=h,
        incumbent=list(INC),
        elicitation_ids=[r["elicitation_id"] for r in rows],
        registry=str(tmp_path / "plans.jsonl"),
        value_low="",
        value_central="",
        value_high="",
        elicitation_grade="C",
    )


def _values(r):
    s = _strs(r)
    return dict(value_low=s[0], value_central=s[1], value_high=s[2], elicitation_grade=r.grade)


def _strs(r):
    return tuple(f"{round(x, 6):g}" for x in (r.low, r.central, r.high))


DEFAULT_B = {"DOC-1": ("S-1", "report", "", 0.5, 0.6, 0.7), "DOC-2": ("S-2", "report", "", 0.55, 0.65, 0.9)}


def _b_ctx(rows: dict | None = None) -> M.Context:
    """Synthetic evidence rows: id -> (source id, source type, notes, low, value, high), grade C."""
    out = {}
    for eid, (sid, stype, notes, lo, v, hi) in (rows or DEFAULT_B).items():
        out[eid] = dict(fields=dict(low=str(lo), value=str(v), high=str(hi), notes=notes, source_type=stype), grade="C", source_id=sid, source_type=stype)
    return M.Context(out)


def _register(tmp_path, monkeypatch, rows):
    """A synthetic testimony register: (source id, source key, testimony, class)."""
    f = tmp_path / "testimony_sources.csv"
    f.write_text(",".join(E.TESTIMONY_COLUMNS) + "\n" + "".join(f"{a},{k},{t},{c},n,test\n" for a, k, t, c in rows))
    monkeypatch.setattr(E, "TESTIMONY_TABLE", f)


def _basis(tmp_path, monkeypatch, rows):
    """A synthetic quantity_basis.csv (R2-02d): (evidence id, basis[, class, interested, speaker key])."""
    f = tmp_path / "quantity_basis.csv"
    lines = []
    for i, r in enumerate(rows):
        eid, b, cls, inter, spk = (*r, "", "", "")[:5]
        lines.append(f"QBT-{i},{eid},{b},{cls},{inter},{spk},test,{'' if b == 'unknown' else 'words'},test,\n")
    f.write_text(",".join(E.QUANTITY_BASIS_COLUMNS) + "\n" + "".join(lines))
    monkeypatch.setattr(E, "QUANTITY_BASIS_TABLE", f)


def _b_args(param: str, srcs: dict | None = None) -> dict:
    srcs = srcs or {k: v[3:] for k, v in DEFAULT_B.items()}
    return dict(
        param=param,
        incumbent=list(INC),
        registered_at=AFTER,
        sources={k: dict(low=lo, central=c, high=hi) for k, (lo, c, hi) in srcs.items()},
        value_low="",
        value_central="",
        value_high="",
    )


# --- D-RS-CROWS-01: the per-row ruling on the context-only rows, pinned beside the frozen snapshot ---------------------------------


def test_context_ruling_is_pinned_and_covers_exactly_the_context_rows(tmp_path):
    import csv

    from pipeline.restructure import crows as C

    snap = G._snapshot(str(G.SNAPSHOT), G.SNAPSHOT_SHA256)
    assert hashlib.sha256(G.SNAPSHOT.read_bytes()).hexdigest() == G.SNAPSHOT_SHA256  # the snapshot's bytes are untouched
    ruled = G._ruling(str(G.CONTEXT_RULING), G.CONTEXT_RULING_SHA256, snap)
    ctx = {k for k, v in snap.items() if v["path"] == G.CONTEXT_PROPOSED}
    assert set(ruled) == ctx and len(ctx) == 150
    assert G.CONTEXT_RULING.read_text() == C.build()  # the file is what the module builds
    rows = list(csv.DictReader(G.CONTEXT_RULING.read_text().splitlines()))
    assert all(r["decision"] in G.RULING_DECISIONS and r["reason"] for r in rows)
    # an edited ruling is refused
    bad = tmp_path / "ruling.csv"
    bad.write_text(G.CONTEXT_RULING.read_text().replace(",not eligible,", ",eligible,", 1))
    with pytest.raises(ValueError, match="not the one pinned"):
        G.eligible_incumbent("reach.cur.us_firm", ruling=bad, snapshot=G.SNAPSHOT)
    # a ruling that misses a context row, rules a row twice, names another row or has another decision is refused
    lines = G.CONTEXT_RULING.read_text().splitlines()
    for text, msg in (
        ("\n".join(lines[:-1]) + "\n", "exactly"),
        ("\n".join(lines + [lines[-1]]) + "\n", "twice"),
        ("\n".join(lines + [lines[-1].replace(lines[-1].split(",")[0], "stock.cover_months", 1)]) + "\n", "exactly"),
        ("\n".join(lines[:-1] + [lines[-1].replace(",not eligible,", ",maybe,")]) + "\n", "decision"),
    ):
        bad.write_text(text)
        with pytest.raises(ValueError, match=msg):
            G.eligible_incumbent("reach.cur.us_firm", snapshot=G.SNAPSHOT, ruling=bad, ruling_sha256=hashlib.sha256(bad.read_bytes()).hexdigest())


def test_context_ruling_changes_only_the_context_rows():
    import csv

    snap = G._snapshot(str(G.SNAPSHOT), G.SNAPSHOT_SHA256)
    decision = {r["row"]: r["decision"] for r in csv.DictReader(G.CONTEXT_RULING.read_text().splitlines())}
    for p, r in snap.items():
        e = G.eligible_incumbent(p)
        frozen_b = r["eligible_b"] == "True" and r["path"] == "b"
        assert e.eligible_b == frozen_b, p  # (b) never changes
        if r["path"] == G.CONTEXT_PROPOSED:
            assert not e.eligible_b and e.eligible_c == (decision[p] == "eligible") and e.ruling, p
        else:
            assert e.eligible_c == frozen_b and e.ruling == "", p  # every other row as at the anchor
    # a test snapshot is read without the ruling unless one is given
    assert G.eligible_incumbent("svc.scanner_q1.setup.drift_q", G.SNAPSHOT, G.SNAPSHOT_SHA256).eligible_c is False


def test_an_eligible_context_row_is_accepted_through_range_rule_c(tmp_path, monkeypatch):
    """CK-12 (D-RS-CROWS-01b): a context-only row the ruling finds eligible (track.tau_D_rel) is granted (c) by range_rule on a
    qualifying synthetic registered pool; the same pool on a context row ruled not eligible (reach.cur.us_firm) is refused."""
    assert G.eligible_incumbent("track.tau_D_rel").eligible_c and not G.eligible_incumbent("reach.cur.us_firm").eligible_c
    fn = "pipeline.derivations.methods:elicited_pool"
    before = tuple(f"{x:g}" for x in INC)
    for pid, ok in (("track.tau_D_rel", True), ("reach.cur.us_firm", False)):
        monkeypatch.setattr(F, "QUESTIONS", {**F.QUESTIONS, "TQC": (pid, IDENTITY)})
        h, _ = registry(tmp_path / pid, pid)
        rows = [
            dict(x, param_id=pid, question_id="TQC", prereg_sha=h, answered_at="2099-01-01T00:00:00Z", contacted_at="2099-01-01T00:00:00Z") for x in three()
        ]
        ctx = M.Context({}, elicitations=rows)
        args = _pool_args(h, tmp_path / pid, rows, pid)
        r = M.elicited_pool_result(ctx, [], args)
        if ok:
            narrowed = _strs(r)
            assert r.qualifies and range_rule_branch(before, narrowed, [], {}, {}, pid, fn, args, ctx) == (E.LABEL_C, "")
        else:  # the pool only widens here; the eligible row's narrowed values are refused on this row
            assert not r.qualifies and "not eligible" in r.label
            got = range_rule_branch(before, narrowed, [], {}, {}, pid, fn, args, ctx)
            assert got[0] == "" and "not eligible" in got[1], got
