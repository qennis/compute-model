"""D-RS-VER-02 3-4: the failed-verification gate (synthetic rows) and the precision / OCR rules of D-RS-VER-02 1."""

from __future__ import annotations

import pandas as pd
import pytest

from pipeline.derivations.verify_gate import FAILED, LABEL, LABELS, PAYLOAD_LOST, PENDING_DEBATE, basis_gate
from pipeline.evidence.verify_genuine import ocr_found, precision_rule

ST = {"A": "verified", "B": FAILED, "C": FAILED, "D": "unverified", "B2": "unverified"}
STEP = {"B": ["B2"]}  # B is superseded by B2


def test_mixed_basis_is_refused():
    with pytest.raises(ValueError, match="re-cite"):
        basis_gate("p.x", ["A", "C"], ST, {})


def test_all_failed_is_refused_without_a_ruling():
    # D-RS-VER-04 5 (FB-VER2-04): the labelled-judgement fallback needs a registered ruling
    with pytest.raises(ValueError, match="no registered ruling"):
        basis_gate("p.x", ["C"], ST, {})
    assert basis_gate("p.x", ["C"], ST, {}, ruled={"p.x": "D-RS-VER-03"}) == LABEL


def test_ruled_empty_basis_gets_the_label():
    # D-RS-VER-04 5: an empty basis does not skip the gate; a ruled parameter with no basis left is the labelled judgement
    assert basis_gate("west.hf.sub_end_yr", ["A"], ST, {}, empty_basis=True) == LABEL
    from pipeline.derivations.verify_gate import basis_ids

    assert basis_ids([], {"context_ids": ["C"]}) == ["C"] and basis_ids(["A"], {"context_ids": ["C"]}) == ["A"]
    with pytest.raises(ValueError, match="no registered ruling"):  # an unruled one moving every failed row to context
        basis_gate("p.x", basis_ids([], {"context_ids": ["C"]}), ST, {}, empty_basis=True)


def test_failed_row_reached_only_through_depends_on_is_caught():
    # D-RS-VER-04 2 (FB-VER2-02): X is fine itself but depends on C, which failed verification
    st = dict(ST, X="verified", Y="verified")
    dep = {"X": "C", "Y": ""}
    with pytest.raises(ValueError, match="X -> \\['C'\\]"):
        basis_gate("p.x", ["X", "Y"], st, {}, depends=dep)
    assert basis_gate("p.x", ["Y"], st, {}, depends=dep) == ""
    # a superseded dependency is read in force: C superseded by A
    assert basis_gate("p.x", ["X"], st, {"C": ["A"]}, depends=dep) == ""


def test_every_pending_and_ruled_entry_names_a_registered_decision():
    import yaml
    from pathlib import Path
    from pipeline.derivations.verify_gate import RULED_JUDGEMENT

    root = Path(__file__).resolve().parents[1]
    ids = {d["id"] for d in yaml.safe_load((root / "analysis_plan" / "decisions.yaml").read_text())["entries"]}
    for pid, did in {**PENDING_DEBATE, **RULED_JUDGEMENT}.items():
        assert did in ids, (pid, did)


def test_generate_refuses_an_unregistered_decision_id(monkeypatch):
    # D-RS-VER-05 3 (FB-VER3-03): generate itself, not only this test, refuses an unregistered pending / ruled id
    from pipeline.derivations import generate, verify_gate

    verify_gate.check_registered()
    with pytest.raises(ValueError, match="not registered"):
        verify_gate.check_registered(pending={"rc.pline.graphite_synthetic.eaf.jp": "D-RS-VER-99"})
    with pytest.raises(ValueError, match="not registered"):
        verify_gate.check_registered(ruled={"rc.pline.graphite_synthetic.eaf.jp": "D-RS-VER-99"})
    monkeypatch.setitem(verify_gate.RULED_JUDGEMENT, "rc.pline.graphite_synthetic.eaf.jp", "D-RS-VER-99")
    with pytest.raises(ValueError, match="not registered"):
        generate.evaluate(None, generate.pd.DataFrame(columns=["param_id"]), None)


def test_pending_parameters_untouched():
    pid = sorted(PENDING_DEBATE)[0]
    from pipeline.derivations.verify_gate import PENDING_FADE, PENDING_MAIN, PENDING_PAYLOADS

    # D-RS-PAY-04 2: the payloads entries left the pending list when RC-020 was restored (D-RS-PAY-03 3(a)); equality, as before
    assert set(PENDING_PAYLOADS) == set()
    # D-RS-VER-04a 5: the rulings returned; the fade entries stay, each listed for fadedefault
    from pathlib import Path
    from pipeline.derivations.verify_gate import __file__ as f

    listed = Path(f).resolve().parents[2] / "validation" / "restructure" / "verifypass" / "VER_PENDING_MAIN.csv"
    L = pd.read_csv(listed)
    # D-RS-PAP2B-04 1(c): the file is append-only; a later entry for the same (param_id, evidence_id) supersedes an earlier one
    L = L.groupby(["param_id", "evidence_id"], dropna=False, sort=False).tail(1)
    L = L[L.kind == "held"]
    assert set(PENDING_MAIN) == set(L[L.owner == "main"].param_id) and set(PENDING_FADE) == set(L[L.owner == "fadedefault"].param_id)
    assert set(PENDING_DEBATE) == set(PENDING_PAYLOADS) | set(PENDING_MAIN) | set(PENDING_FADE)
    assert basis_gate(pid, ["A", "C"], ST, {}) == ""
    assert basis_gate(pid, ["C"], ST, {}) == ""


# ---- D-RS-PAP2B-05 1 (Fable FB-P2B-20): every release line of VER_PENDING_MAIN names a registered decision and a Fable check --
RELEASE_KIND = __import__("re").compile(r"^lifted \((D-[A-Z0-9-]+?[0-9]+[a-z]*)\)$")
FABLE_REF = __import__("re").compile(r"\bFB-[A-Z0-9]+-\d+")


def _registered_ids() -> set[str]:
    import yaml
    from pathlib import Path
    from pipeline.derivations.verify_gate import DECISIONS

    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return {d["id"] for d in yaml.load(Path(DECISIONS).read_text(), Loader=loader)["entries"]}


def release_problems(L: pd.DataFrame, ids: set[str]) -> list[str]:
    """The release lines of the append-only file (a row after a 'held' row of the same (param_id, evidence_id) with another
    kind, or any row whose kind starts with 'lifted') that lack a registered decision id in kind or a Fable ref in reason."""
    out, held = [], set()
    for r in L.fillna("").itertuples():
        key = (r.param_id, r.evidence_id)
        if r.kind == "held":
            held.add(key)
            continue
        if key in held or str(r.kind).startswith("lifted"):
            m = RELEASE_KIND.match(str(r.kind))
            if not m:
                out.append(f"{key}: release line without a decision id ({r.kind!r})")
            elif m.group(1) not in ids:
                out.append(f"{key}: decision {m.group(1)} not registered")
            if not FABLE_REF.search(str(r.reason)):
                out.append(f"{key}: release line without a Fable ref")
            held.discard(key)
    return out


def _pending_file() -> pd.DataFrame:
    from pathlib import Path
    from pipeline.derivations.verify_gate import __file__ as f

    return pd.read_csv(Path(f).resolve().parents[2] / "validation" / "restructure" / "verifypass" / "VER_PENDING_MAIN.csv", dtype=str, keep_default_na=False)


def test_release_lines_name_a_registered_decision_and_a_fable_check():
    L, ids = _pending_file(), _registered_ids()
    assert release_problems(L, ids) == []
    assert (L.kind.str.startswith("lifted")).sum() >= 2  # the two D-RS-PAP2B-04 lines are read


@pytest.mark.parametrize(
    "kind,reason",
    [
        ("lifted", "basis restored; Fable FB-P2B-18 PASS"),  # no decision id
        ("lifted (D-RS-NOPE-99)", "basis restored; Fable FB-P2B-18 PASS"),  # an unregistered id
        ("lifted (D-RS-PAP2B-04)", "basis restored, checked"),  # no Fable ref
        ("released", "Fable FB-P2B-18 PASS"),  # another kind after 'held', no id
    ],
)
def test_release_line_mutants_fail(kind, reason):
    L, ids = _pending_file(), _registered_ids()
    row = {c: "" for c in L.columns}
    row.update(kind="held", param_id="svc.x", evidence_id="E-1", owner="fadedefault")
    rel = dict(row, kind=kind, reason=reason)
    M = pd.concat([L, pd.DataFrame([row, rel])], ignore_index=True)
    assert release_problems(M, ids)


def test_no_failed_basis_and_read_in_force():
    assert basis_gate("p.x", ["A", "D"], ST, {}) == ""
    assert basis_gate("p.x", ["B"], ST, STEP) == ""  # B failed but is superseded by B2, which did not


def test_context_ids_are_not_a_basis():
    # a derivation that moved its failed row to args context_ids cites only the others
    assert basis_gate("p.x", ["A"], ST, {}) == ""


def test_render_grades_caps_at_d(monkeypatch):
    from pipeline.derivations import generate

    rows = pd.DataFrame(
        [
            dict(param_id="p.x", name="x", context="main", file="params/a.csv", row=1, note=""),
            dict(param_id="p.y", name="y", context="main", file="params/a.csv", row=2, note=""),
        ]
    )
    ev = pd.DataFrame(
        [
            dict(param_id="p.x", method="transformation", evidence_ids="C", args="", function="f"),
            dict(param_id="p.y", method="transformation", evidence_ids="A", args="", function="f"),
        ]
    )
    ev.attrs["failed_basis"] = {"p.x": LABEL}
    from pipeline.derivations.methods import Context

    ctx = Context(evidence={"A": dict(fields={}, grade="A"), "C": dict(fields={}, grade="A")})
    out = generate.render_grades(rows, ev, ctx).splitlines()
    assert out[1].endswith(f"transformation,D,graded D: {LABEL}")  # D-RS-VER-04 5: the label sets grade D
    assert out[2].endswith("transformation,A,")


def test_no_capture_gate_unchanged():
    from pipeline.derivations.generate import no_capture_gate
    from pipeline.derivations.methods import Context
    from pipeline.evidence.schema import NO_CAPTURE

    ctx = Context(evidence={"E1": dict(fields={}, grade="A", verification_status=NO_CAPTURE, depends_on="")})
    with pytest.raises(ValueError, match="no capture"):
        no_capture_gate("p", ["E1"], ctx, {})


def test_precision_rule():
    # D-RS-VER-02 1(b) as restricted by D-RS-VER-02a 6: only the row's declared unit scale or a scale written in the quote
    assert precision_rule("primaryValue: 5737816405.0", [(5737.8, 1)], "USD m (CIF)")
    assert precision_rule("primaryValue: 5737816405.0", [(5737.8, 1)], "USD") == ""  # no declared scale: no rescale
    assert precision_rule("availability of 83%", [(0.83, 2)], "share")
    assert precision_rule("availability of 83%", [(0.9, 1)], "share") == ""
    assert precision_rule("revenue 2,457.5", [(2457.5, 1)], "EUR million")
    assert precision_rule("revenue of 5.66 billion", [(5.7, 1)], "USD bn")
    assert precision_rule("between 10 and 20", [(10.0, 0), (25.0, 0)], "count") == ""
    assert precision_rule("no number here", [(0.0, 0)], "") == ""


def test_ocr_found():
    assert ocr_found("the fleet of 343 im-\nmersion tools", "fleet of 343 immersion tools")
    assert ocr_found("新規 装置 の 売上", "新規装置の売上")
    assert ocr_found("ﬁrst quarter", "first quarter")
    assert not ocr_found("the fleet of 344 immersion tools", "fleet of 343 immersion tools")


def test_status_in_force_reads_failed_verification():
    from pipeline.evidence.inforce import status_in_force
    from pipeline.evidence.schema import NO_CAPTURE
    from pipeline.evidence.verify import row_digest

    E = pd.DataFrame(
        [
            dict(evidence_id=i, source_id="", url="", locator="", quote="q", value="", low="", high="", unit_text="", legacy_fields="{}", verification_status=s)
            for i, s in (("A", "unverified"), ("B", NO_CAPTURE))
        ]
    )
    from pipeline.evidence.verify import VERIFIER

    R = pd.DataFrame(
        [
            dict(
                evidence_id=i, row_sha256=row_digest(E.iloc[k]), status=FAILED, result="FAIL", verifier=VERIFIER, copy_sha256="ab" * 32, decision="D-RS-VER-02"
            )
            for k, i in enumerate("AB")
        ]
    )
    assert status_in_force(E, R) == {"A": FAILED, "B": NO_CAPTURE}


# ---- D-RS-VER-02b: payload-lost rows -----------------------------------------------------------------------------------------
def test_payload_lost_constant():
    assert PAYLOAD_LOST == "unverified: payload lost"


def test_payload_lost_refused_beside_a_good_row():
    st = {"A": "verified", "P": PAYLOAD_LOST}
    with pytest.raises(ValueError, match="re-cite"):
        basis_gate("p.x", ["A", "P"], st, {})


def test_all_payload_lost_is_a_judgement_with_the_payloads_label(monkeypatch):
    st = {"P": PAYLOAD_LOST, "F": FAILED}
    ruled = {"p.x": "D-RS-VER-03", "repl.rent.china.2024H1": "D-RS-VER-02b"}
    assert basis_gate("p.x", ["P"], st, {}, ruled=ruled) == LABEL
    assert basis_gate("p.x", ["P", "F"], st, {}, ruled=ruled) == LABEL
    with pytest.raises(ValueError):
        basis_gate("p.x", ["P"], st, {})
    labelled = "repl.rent.china.2024H1"
    # D-RS-PAY-04a: the live LABELS / PENDING_PAYLOADS were emptied when RC-020 was restored; the label is a fixture now
    with pytest.raises(ValueError):  # live lists: a payload-lost basis without a ruling is refused
        basis_gate(labelled, ["P"], st, {})
    monkeypatch.setitem(LABELS, labelled, "basis lost (bot challenge)")
    assert basis_gate(labelled, ["P"], st, {}, pending={}, ruled=ruled) == LABELS[labelled] == "basis lost (bot challenge)"
    assert basis_gate(labelled, ["P"], st, {}, pending={labelled: "D-RS-VER-02b"}) == ""  # pending: untouched


def test_payload_lost_superseded_row_is_not_a_basis():
    assert basis_gate("p.x", ["P"], {"P": PAYLOAD_LOST, "P2": "verified"}, {"P": ["P2"]}) == ""


def test_every_gate_labelled_parameter_grades_as_parameter_grades_csv():
    """D-RS-GRD-01: the gate's label is the one source of a labelled parameter's grade. For every parameter the gate labels on the
    live tables, the grade rule_eligibility recomputes (grade_of, then gated_grade) equals parameter_grades.csv, and its
    grade_cap_reason carries the label."""
    from pipeline.derivations.generate import TABLES, gate_labels, gated_grade, load
    from pipeline.restructure.rule_eligibility import snapshot

    rows, der, ctx = load()
    labels = gate_labels(der, ctx)
    assert labels, "the gate labels no parameter: the check would be empty"
    pg = pd.read_csv(TABLES / "parameter_grades.csv", dtype=str, keep_default_na=False).set_index("param_id")
    live = snapshot().set_index("param_id")
    for pid, label in labels.items():
        assert gated_grade("none", label) == "D"
        assert live.loc[pid, "grade_as_is"] == pg.loc[pid, "grade"] == "D", pid
        assert f"graded D: {label}" in pg.loc[pid, "grade_cap_reason"], pid
