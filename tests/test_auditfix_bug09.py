"""BUG-09 (audit 2026-12-08; D-RS-AUD-01): derivations cite superseded evidence ids. Grades already read a superseded id in force
(pipeline.evidence.inforce, render_grades); since BUG-09b value reads do too (Context.fields: a superseded id with one in-force row
reads that row's fields; a split reads the cited row). The pin: every parameter's low / central / high is the same as under the
rule before (each cited row's own fields), so the change moved no value."""

from __future__ import annotations

import copy
import json

from pipeline.derivations import generate as G
from pipeline.derivations.methods import Context, adopt_claim


def test_following_supersession_moves_no_value():
    rows, der, ctx = G.load()
    assert ctx.follow_supersession
    step = G.steps_from((k, v["fields"]) for k, v in ctx.evidence.items() if isinstance(v.get("fields"), dict))
    cited = {i for ids in der.evidence_ids for i in ids.split(";") if i in step}
    assert cited, "no derivation cites a superseded id: this test no longer checks anything"
    own = copy.deepcopy(ctx)
    own.follow_supersession = False
    cols = ["value_low", "value_central", "value_high"]
    a = G.evaluate(rows, der, ctx).set_index("param_id")[cols]
    b = G.evaluate(rows, der, own).set_index("param_id")[cols]
    diff = a.index[(a != b).any(axis=1)].tolist()
    assert not diff, f"derivations whose value differs between the in-force read and the cited row's own fields: {diff}"


def _ev(eid, value, supersedes=""):
    return {"fields": {"low": "", "value": value, "high": "", "supersedes": supersedes}, "grade": "B"}


def test_a_superseded_citation_reads_its_successor():
    ctx = Context(evidence={"A": _ev("A", "1"), "A-c1": _ev("A-c1", "2", "A"), "A-c2": _ev("A-c2", "3", "A-c1")})
    assert ctx.in_force_id("A") == "A-c2" and ctx.in_force_id("A-c1") == "A-c2" and ctx.in_force_id("A-c2") == "A-c2"
    assert adopt_claim(ctx, ["A"], {}) == ("", "3", "")  # a chain of corrections is followed
    ctx.follow_supersession = False
    assert adopt_claim(ctx, ["A"], {}) == ("", "1", "")  # the rule before: the cited row's own value


def test_a_split_reads_the_cited_row_and_an_unsuperseded_row_itself():
    ctx = Context(evidence={"B": _ev("B", "5"), "B-l1": _ev("B-l1", "6", "B"), "B-l1b": _ev("B-l1b", "7", "B"), "C": _ev("C", "8")})
    assert adopt_claim(ctx, ["B"], {}) == ("", "5", "")  # a split is a declared set: cite its part
    assert adopt_claim(ctx, ["B-l1b"], {}) == ("", "7", "")
    assert adopt_claim(ctx, ["C"], {}) == ("", "8", "")


def test_rows_added_after_the_first_read_are_seen():
    ctx = Context(evidence={"D": _ev("D", "1")})
    assert adopt_claim(ctx, ["D"], {}) == ("", "1", "")
    ctx.evidence["D-rq1"] = json.loads(json.dumps(_ev("D-rq1", "1.5", "D")))
    assert adopt_claim(ctx, ["D"], {}) == ("", "1.5", "")
