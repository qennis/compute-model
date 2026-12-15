"""The shock-file schema and validator (library/; SPEC_v1 section 1)."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
import yaml

from library import LibraryError, default_context, load_library, to_model_inputs, validate_file
from library import vocab as vocab_mod
from library.schema import check_entry

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures" / "library"


@pytest.fixture(scope="module")
def ctx():
    return default_context()


def write(root: Path, kind_dir: str, d: dict) -> Path:
    (root / kind_dir).mkdir(parents=True, exist_ok=True)
    p = root / kind_dir / f"{d['id']}.yaml"
    p.write_text(yaml.safe_dump(d, sort_keys=False))
    return p


def base_entry(**kw) -> dict:
    d = {"id": "p_test", "kind": "policy", "label": "test", "status": "stub", "sources": ["D-HC-50"], "hits": {"china": {"US": "scenario.service_denial"}}}
    d.update(kw)
    return d


def errors_of(tmp_path: Path, ctx, *entries: tuple[str, dict]) -> list[str]:
    for kind_dir, d in entries:
        write(tmp_path, kind_dir, d)
    try:
        load_library(tmp_path, ctx)
    except LibraryError as e:
        return e.errors
    return []


def test_fixture_library_loads(ctx):
    lib = load_library(FIX, ctx)
    assert set(lib.ids()) == {"match_s4281", "fold_concession", "retal_tc", "retal_tcf", "realloc_none", "realloc_mix"}
    assert lib.ids(kind="response") == ["realloc_mix", "realloc_none"]


def test_unsourced_literal_rejected(tmp_path, ctx):
    errs = errors_of(tmp_path, ctx, ("policies", base_entry(hits={"china": {"US": 1}})))
    assert any("hits.china.US" in e and "unsourced literal" in e for e in errs), errs


def test_literal_sourced_inline_or_by_path(tmp_path, ctx):
    assert errors_of(tmp_path, ctx, ("policies", base_entry(hits={"china": {"US": {"value": 1, "source": "P1S-026"}}}))) == []
    assert errors_of(tmp_path, ctx, ("policies", base_entry(id="p2", hits={"china": {"NL": 1, "JP": 0.5}}, field_sources={"hits.china": "P1S-026"}))) == []


def test_unsourced_literal_in_timing_trigger_and_list(tmp_path, ctx):
    errs = errors_of(
        tmp_path,
        ctx,
        ("policies", base_entry(timing={"start": 2}, triggers=[{"entry": "p_test", "when": "p=0.3"}])),
        (
            "retaliations",
            {"id": "r", "kind": "retaliation", "label": "r", "status": "stub", "sources": ["D-HC-50"], "hits": {"west": {"gallium": [0.5, "retal.TC.depth"]}}},
        ),
    )
    for path in ("timing.start", "triggers[0].when", "hits.west.gallium[0]"):
        assert any(path in e and "unsourced literal" in e for e in errs), (path, errs)


def test_inherited_literal_keeps_its_source(tmp_path, ctx):
    parent = base_entry(id="parent", hits={"china": {"US": 1}}, field_sources={"hits.china.US": "P1S-026"})
    child = base_entry(id="child", base="parent", hits={"china": {"NL": "scenario.service_denial"}})
    assert errors_of(tmp_path, ctx, ("policies", parent), ("policies", child)) == []


def test_overriding_literal_needs_its_own_source(tmp_path, ctx):
    """A child that changes an inherited literal does not borrow the base's source for the new number."""
    parent = base_entry(id="parent", hits={"china": {"US": 1}}, field_sources={"hits.china.US": "P1S-026"})
    child = base_entry(id="child", base="parent", hits={"china": {"US": 0.5}})
    errs = errors_of(tmp_path, ctx, ("policies", parent), ("policies", child))
    assert any("child" in e and "hits.china.US" in e and "unsourced literal" in e for e in errs), errs


def test_row_names_must_exist(tmp_path, ctx):
    errs = errors_of(tmp_path, ctx, ("policies", base_entry(hits={"china": {"US": "scenario.no_such_row", "lag:NL": "scenario.waiver_q+nope.row"}})))
    assert any("scenario.no_such_row" in e for e in errs) and any("nope.row" in e for e in errs), errs


def test_number_written_as_string_rejected(tmp_path, ctx):
    errs = errors_of(tmp_path, ctx, ("policies", base_entry(hits={"china": {"US": "1.0"}})))
    assert any("number written as a string" in e for e in errs), errs


@pytest.mark.parametrize(
    "hits,needle",
    [
        ({"china": {"XX": "scenario.service_denial"}}, "unknown China key"),
        ({"china": {"lag:FR": "scenario.waiver_q"}}, "not a China lever"),
        ({"china": {"relief:tools": "fold.relief_goods"}}, "relief takes"),
        ({"china": {"realloc": "maximal"}}, "realloc"),
        ({"west": {"unobtainium": "retal.TC.depth"}}, "unknown West key"),
        ({"west": {"node:XX": "retal.R3.depth"}}, "not a West node"),
        ({"east": {}}, "unknown side"),
        ({"west_econ": {"state": "S4_policed", "tc": "Tc0"}}, "allowed keys"),
    ],
)
def test_bad_hits_rejected(tmp_path, ctx, hits, needle):
    errs = errors_of(tmp_path, ctx, ("policies", base_entry(hits=hits)))
    assert any(needle in e for e in errs), errs


@pytest.mark.parametrize(
    "over,needle",
    [
        ({"kind": "treaty"}, "kind"),
        ({"status": "live"}, "status"),
        ({"label": None}, "label: required"),
        ({"sources": []}, "sources: required"),
        ({"sources": ["NO-SUCH-ID-123"]}, "unknown source id"),
        ({"colour": "red"}, "unknown field"),
        ({"timing": {"begin": "scenario.cut_start_q"}}, "unknown key"),
        ({"leakage": {"chips": "scenario.cut_effectiveness.tool"}}, "unknown key"),
        ({"model_flags": {"no_such_flag": True}}, "neither a config model flag"),
        ({"triggers": [{"entry": "p_test", "when": "sometimes"}]}, "'always' or 'p="),
        ({"field_sources": {"hits.west": "D-HC-50"}}, "covers no literal"),
    ],
)
def test_bad_fields_rejected(tmp_path, ctx, over, needle):
    errs = errors_of(tmp_path, ctx, ("policies", base_entry(**over)))
    assert any(needle in e for e in errs), errs


def test_file_layout_rules(tmp_path, ctx):
    write(tmp_path, "policies", base_entry())
    p = tmp_path / "policies" / "p_test.yaml"
    p.rename(tmp_path / "policies" / "other_name.yaml")
    errs = errors_of(tmp_path, ctx, ("retaliations", base_entry(id="pol_in_wrong_dir")))
    assert any("differs from the file name" in e for e in errs) and any("in the retaliations/ directory" in e for e in errs), errs


def test_base_and_trigger_resolution(tmp_path, ctx):
    errs = errors_of(
        tmp_path,
        ctx,
        ("policies", base_entry(id="a", base="b")),
        ("policies", base_entry(id="b", base="a")),
        ("policies", base_entry(id="c", base="missing")),
        ("responses", {**base_entry(id="d", kind="response"), "base": "e"}),
        ("policies", base_entry(id="e")),
        ("policies", base_entry(id="f", triggers=[{"entry": "ghost", "when": "always"}])),
    )
    for needle in ("inheritance cycle", "base 'missing' is not in the library", "base 'e' is a policy, not a response", "trigger entry 'ghost'"):
        assert any(needle in e for e in errs), (needle, errs)


def test_inheritance_merge_and_removal(ctx):
    lib = load_library(FIX, ctx)
    tcf = lib.get("retal_tcf")
    assert "battery" not in tcf["hits"]["west"] and tcf["hits"]["west"]["end_q"] == "fold.q"
    assert tcf["hits"]["west"]["cascade"] == 1.0 and tcf["field_sources"] == {"hits.west.cascade": "D-HC-50"}
    mi = to_model_inputs(tcf)
    assert mi.c_Z["gallium"] == "retal.TC.depth" and mi.c_A == {}


def test_validate_file_reports_only_that_file(tmp_path, ctx):
    shutil.copytree(FIX, tmp_path / "lib")
    assert validate_file(tmp_path / "lib" / "policies" / "match_s4281.yaml", ctx) == []
    bad = write(tmp_path / "lib", "policies", base_entry(id="bad_one", hits={"china": {"US": 2}}))
    errs = validate_file(bad, ctx)
    assert errs and all("bad_one" in e for e in errs) and any("unsourced literal" in e for e in errs)


def test_every_toy_scenario_is_valid_under_the_vocabulary(ctx):
    """Every allied (c_A) and retaliation (c_Z) text in configs/toy.yaml passes the key and row checks: the vocabulary is the model's."""
    cfg = yaml.safe_load((ROOT / "configs/toy.yaml").read_text())
    errs, n = [], 0
    for block in ("scenarios", "phase2", "phase4", "phase5", "phase6"):
        for kind, side in (("allied", "china"), ("retaliation", "west")):
            for name, s in cfg[block][kind].items():
                s = {k: v for k, v in s.items() if k not in ("label", "base")}
                c = check_entry({"id": "x", "kind": "policy", "label": "x", "status": "stub", "sources": ["D-HC-50"], "hits": {side: s}}, ctx)
                errs += [f"{block}.{kind}.{name}: {e}" for e in c.errors]
                n += 1
    assert n > 100 and not errs, errs[:20]


def test_vocabulary_tokens_are_read_by_the_model():
    """Every key token in library/vocab.py appears in model/*.py (as a quoted key or an f-string prefix)."""
    src = "\n".join(p.read_text() for p in (ROOT / "model").glob("*.py"))
    tokens = (
        vocab_mod.CHINA_LEVER_PREFIXES
        + vocab_mod.CHINA_ITEM_PREFIXES
        + vocab_mod.CHINA_NUMERIC
        + vocab_mod.CHINA_CATEGORICAL
        + vocab_mod.WEST_NUMERIC
        + vocab_mod.WEST_CATEGORICAL
        + (vocab_mod.WEST_NODE_PREFIX,)
        + vocab_mod.CHINA_RELIEF_CHANNELS
    )
    aliases = {"ease_goods": "ease_{k}:", "ease_service": "ease_{k}:", "relief2": 'f"relief{k}"', "end2_q": 'f"end{k}_q"'}
    missing = [t for t in tokens if not re.search(rf"[\"'{{]{re.escape(t)}[:\"'}}]", src) and aliases.get(t, "\0") not in src]
    assert not missing, missing
    assert set(vocab_mod.REALLOC) <= set(re.findall(r'"(\w+)": ', src.split("def realloc_policy", 1)[1].split("return", 1)[0]))


# --- second-model review findings, each pinned ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "over,needle",
    [
        ({"model_flags": {"draws": [0.5]}}, "unsourced literal"),
        ({"model_flags": {"draws": "0.4"}}, "number written as a string"),
        ({"hits": {"west": {"gallium": "retal.TC.depth+retal.R3.depth"}}}, "the model reads only '*'"),
        ({"hits": {"china": {"US": "scenario.service_denial*scenario.cut_start_q"}}}, "a single row"),
        ({"hits": {"china": {"US": "scenario.service_denial+scenario.cut_start_q"}}}, "a single row"),
        ({"hits": {"china": {"cert_scenario": ["C-A"]}}}, "a name"),
        ({"hits": {"west": {"sunset": "false"}}}, "sunset: a boolean"),
        ({"hits": {"china": {"US": {"value": float("nan"), "source": "D-HC-50"}}}}, "inline value"),
        ({"triggers": [{"entry": "p_test", "when": "always"}]}, "cannot trigger itself"),
    ],
)
def test_review_holes_closed(tmp_path, ctx, over, needle):
    errs = errors_of(tmp_path, ctx, ("policies", base_entry(**over)))
    assert any(needle in e for e in errs), errs


def test_review_accepts_what_the_model_reads(tmp_path, ctx):
    ok = base_entry(
        hits={
            "china": {"cert_fixed": "NL,JP", "lag:JP": "scenario.waiver_q+scenario.impose_lag_q", "off:part:sic_ring": True},
            "west": {"gallium": "retal.TC.depth*retal.cascade"},
        },
        model_flags={"sunset": True, "cert_scenario": {"NL": "C-A", "JP": "C-B-slow", "rest": "as_NL"}},
    )
    assert errors_of(tmp_path, ctx, ("policies", ok)) == []
    mi = to_model_inputs(load_library(tmp_path, ctx).get("p_test"))
    assert mi.cfg_model == {"sunset": True, "cert_scenario": {"NL": "C-A", "JP": "C-B-slow", "rest": "as_NL"}} and "sunset" not in mi.c_A


def test_null_without_base_is_dropped(tmp_path, ctx):
    write(tmp_path, "policies", base_entry(hits={"china": {"US": "scenario.service_denial", "NL": None}}))
    assert to_model_inputs(load_library(tmp_path, ctx).get("p_test")).c_A == {"US": "scenario.service_denial"}


def test_validate_file_ignores_other_files_errors_and_stray_files(tmp_path, ctx):
    good = write(tmp_path, "policies", base_entry(id="good"))
    write(tmp_path, "policies", base_entry(id="bad", hits={"china": {"US": 3}}))
    assert validate_file(good, ctx) == []
    (tmp_path / "policies" / "stray.yml").write_text("id: stray\n")
    (tmp_path / "misc").mkdir()
    (tmp_path / "misc" / "x.yaml").write_text("id: x\n")
    errs = errors_of(tmp_path, ctx)
    assert sum("not read" in e for e in errs) == 2, errs


# --- checker (CHECK_a0.csv, 3abf8aa): names the model never reads ----------------------------------------------------------


@pytest.mark.parametrize(
    "over,needle",
    [
        ({"hits": {"china": {"tool:not_a_tool_group": "scenario.service_denial"}}}, "is not a tool group"),
        ({"hits": {"china": {"part:zzz": "scenario.service_denial"}}}, "is not a tool group"),
        ({"hits": {"china": {"off:zzz": True}}}, "is not a tool group"),
        ({"hits": {"china": {"reach:US": "scenario.service_denial"}}}, "only for the CHIPS levers"),
        ({"hits": {"west": {"case": "NOT_A_CASE"}}}, "case 'NOT_A_CASE' not in"),
        ({"hits": {"west": {"target": "nowhere"}}}, "target 'nowhere' not in"),
        ({"model_flags": {"draws": "garbage_setting"}}, "not among the settings"),
    ],
)
def test_unread_names_rejected(tmp_path, ctx, over, needle):
    errs = errors_of(tmp_path, ctx, ("policies", base_entry(**over)))
    assert any(needle in e for e in errs), errs


def test_known_items_cases_and_settings_accepted(tmp_path, ctx):
    ok = base_entry(
        hits={
            "china": {
                "tool:litho": "scenario.service_denial",
                "part:sic_ring": "scenario.service_denial",
                "off:tool:etch": True,
                "reach:CHIPS_rented": "nonfab.rented.rule_reach",
            },
            "west": {"case": "TCB", "target": "dc"},
        },
        model_flags={"draws": "uniform", "west_case_texts": "on"},
    )
    assert errors_of(tmp_path, ctx, ("policies", ok)) == []


def test_west_econ_state_strict_when_states_present_else_warning(tmp_path, ctx):
    from dataclasses import replace

    e = base_entry(hits={"west_econ": {"state": "NOT_A_STATE"}})
    write(tmp_path, "policies", e)
    strict = replace(ctx, west_econ_states=frozenset({"S4_policed"}))
    with pytest.raises(LibraryError, match="is not a v2 state"):
        load_library(tmp_path, strict)
    with pytest.warns(UserWarning, match="not checked"):
        load_library(tmp_path, replace(ctx, west_econ_states=None))


def test_duplicate_keys_and_missing_hits_rejected(tmp_path, ctx):
    (tmp_path / "policies").mkdir()
    (tmp_path / "policies" / "dup.yaml").write_text(
        "id: dup\nkind: policy\nlabel: d\nstatus: stub\nsources: [D-HC-50]\nhits:\n  china:\n    US: scenario.service_denial\n    US: fold.q\n"
    )
    errs = errors_of(tmp_path, ctx)
    assert any("duplicate key" in e for e in errs), errs
    (tmp_path / "policies" / "dup.yaml").unlink()
    nohits = {k: v for k, v in base_entry(status="example").items() if k != "hits"}
    assert any("hits: required" in e for e in errors_of(tmp_path, ctx, ("policies", nohits)))
    assert errors_of(tmp_path / "b", ctx, ("policies", {**nohits, "status": "stub"})) == []
    assert errors_of(tmp_path / "c", ctx, ("retaliations", {**base_entry(id="r0", kind="retaliation", status="example"), "hits": {}})) == []
