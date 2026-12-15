"""Load, validate and resolve the shock library (library/<kind dir>/<id>.yaml; SPEC_v1 section 1). Schema: library/schema.py."""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from .schema import KINDS, Context, check_dangling, check_entry, check_literals, is_number
from .vocab import CHINA_CATEGORICAL, ROOT, load_vocab

LIBRARY = ROOT / "library"
KIND_ORDER = {"policy": 0, "retaliation": 1, "response": 2}
# where the v2 dollar engine's state files may live; the first that exists is read
STATE_DIRS = ("econ/west_econ/states_v2", "econ/west_econ/states", "pipeline/retal/states_v2")


class LibraryError(ValueError):
    """Raised with every error found, one per line."""

    def __init__(self, errors: list[str]):
        super().__init__("\n".join(errors))
        self.errors = errors


@lru_cache(maxsize=2)
def source_ids(root: str | Path = ROOT) -> frozenset[str]:
    """Every id a source may cite: decisions (analysis_plan/decisions.yaml), deviations (deviations.yaml), FIX entries
    (docs/reorg/FIX_LOG.md), evidence and source ids (evidence/tables/evidence.csv, sources.csv) and derivations (keyed by param_id,
    evidence/tables/derivations.csv)."""
    import pandas as pd

    root = Path(root)
    ids: set[str] = set()
    for f in ("analysis_plan/decisions.yaml", "analysis_plan/deviations.yaml"):
        p = root / f
        if p.exists():
            ids |= set(re.findall(r"^- id: *'?([^'\s]+)'?\s*$", p.read_text(), flags=re.M))
    fix = root / "docs/reorg/FIX_LOG.md"
    if fix.exists():
        ids |= set(re.findall(r"^#+ *(FIX-[0-9]+[a-z]?)\b", fix.read_text(), flags=re.M))
    for f, col in (
        ("evidence/tables/evidence.csv", "evidence_id"),
        ("evidence/tables/sources.csv", "source_id"),
        ("evidence/tables/derivations.csv", "param_id"),
    ):
        p = root / f
        if p.exists():
            ids |= set(pd.read_csv(p, usecols=[col], dtype=str)[col].dropna())
    return frozenset(ids)


def state_ids(root: str | Path = ROOT) -> frozenset[str] | None:
    """The v2 state ids (file stems of the first state directory that exists), or None if the engine's states are not in the tree."""
    for d in STATE_DIRS:
        p = Path(root) / d
        if p.is_dir():
            return frozenset(f.stem for f in p.glob("*.yaml"))
    return None


# Module row files (D-RS-INT-03): each module's own params rows that library entries may name, beside configs' params_dir.
# Directories in the params/ format (core.PARAM_COLUMNS, column `param`), and files in the module-row format (column `row`).
MODULE_ROW_DIRS = ("library/params", "params_resp", "params_econ", "params_levels", "params_west_core", "params_china_econ")
MODULE_ROW_FILES = (("econ/west_econ/library_rows.csv", "row"),)


def module_rows(root: str | Path = ROOT) -> frozenset[str]:
    """Every module's own row names (MODULE_ROW_DIRS, MODULE_ROW_FILES) present under `root`."""
    import pandas as pd

    root = Path(root)
    out: set[str] = set()
    for d in MODULE_ROW_DIRS:
        for f in sorted((root / d).glob("*.csv")):
            out |= set(pd.read_csv(f, usecols=["param"], dtype=str, keep_default_na=False)["param"])
    for name, col in MODULE_ROW_FILES:
        if (root / name).exists():
            out |= set(pd.read_csv(root / name, usecols=[col], dtype=str, keep_default_na=False)[col])
    return frozenset(out)


def default_context(root: str | Path = ROOT, strict_sources: bool = True, extra_rows=(), extra_source_ids=()) -> Context:
    """The context of the repository at `root`: its vocabulary, its params rows and every module's own rows (module_rows: A1's
    library/params, A2's econ/west_econ/library_rows.csv, E2's params_resp, ...; plus `extra_rows`), its source ids
    (strict_sources False: pattern check only), and its v2 states where present. One context validates the whole merged library."""
    from model import core

    root = Path(root)
    cfg = yaml.safe_load((root / "configs/toy.yaml").read_text())
    rows = frozenset(core.load_params(root / cfg["params_dir"]).index) | module_rows(root) | frozenset(extra_rows)
    sids = (source_ids(root) | frozenset(extra_source_ids)) if strict_sources else None
    return Context(vocab=load_vocab(root), rows=rows, source_ids=sids, west_econ_states=state_ids(root))


class _UniqueKeyLoader(yaml.SafeLoader):
    """safe_load that refuses a key written twice in one mapping (PyYAML would keep the last silently)."""


def _no_duplicates(loader, node, deep=False):
    keys = [loader.construct_object(k, deep=deep) for k, _ in node.value]
    dup = sorted({str(k) for k in keys if keys.count(k) > 1})
    if dup:
        raise yaml.constructor.ConstructorError(None, None, f"duplicate key(s) {dup}", node.start_mark)
    return yaml.SafeLoader.construct_mapping(loader, node, deep=deep)


_UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_duplicates)


def load_file(path: str | Path) -> dict:
    """One shock file as written (a mapping). A duplicate key is an error."""
    with open(path) as f:
        try:
            d = yaml.load(f, Loader=_UniqueKeyLoader)  # noqa: S506  (a SafeLoader subclass)
        except yaml.YAMLError as e:
            raise LibraryError([f"{path}: {e}"]) from e
    if not isinstance(d, dict):
        raise LibraryError([f"{path}: not a mapping"])
    return d


def merge(base: dict, over: dict) -> dict:
    """`over` on top of `base`: mappings merge key by key (recursively), anything else is replaced; None removes a key inside hits
    and model_flags. id, kind, label, status, base and note are the child's own; sources and field_sources accumulate."""
    out = copy.deepcopy(base)
    for k in ("id", "kind", "label", "status", "base", "note"):
        out.pop(k, None)

    def deep(a: dict, b: dict, remove_none: bool) -> dict:
        r = dict(a)
        for k, v in b.items():
            if v is None and remove_none:
                r.pop(k, None)
            elif isinstance(v, dict) and isinstance(r.get(k), dict):
                r[k] = deep(r[k], v, remove_none)
            else:
                r[k] = copy.deepcopy(v)
        return r

    for k, v in over.items():
        if k == "sources":
            out[k] = list(dict.fromkeys((base.get("sources") or []) + (v or [])))
        elif k in ("hits", "model_flags", "field_sources", "timing", "leakage") and isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep(out[k], v, remove_none=k in ("hits", "model_flags"))
        else:
            out[k] = copy.deepcopy(v)
    return out


@dataclass
class Library:
    """The loaded library: `raw` as written by id, `entries` resolved (base applied) by id, `paths` by id."""

    raw: dict[str, dict] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    entries: dict[str, dict] = field(default_factory=dict)
    paths: dict[str, Path] = field(default_factory=dict)

    def get(self, entry_id: str) -> dict:
        return self.entries[entry_id]

    def ids(self, kind: str | None = None, status: str | None = None) -> list[str]:
        return sorted(i for i, e in self.entries.items() if (kind is None or e["kind"] == kind) and (status is None or e["status"] == status))


def load_library(root: str | Path = LIBRARY, ctx: Context | None = None, extra: dict[str, dict] | None = None) -> Library:
    """Every library/<kind dir>/<id>.yaml under `root`, validated and resolved; raises LibraryError listing every error.

    Checks: each file's schema and values (library/schema.py); file name = id and directory = kind; ids unique; base and trigger
    entries exist; no inheritance cycle; a base of the same kind; every literal sourced in the file that writes it. `extra` adds
    entries not on disk (id -> raw mapping), e.g. in tests."""
    ctx = ctx or default_context()
    lib, errors = Library(), []
    root = Path(root)
    known = set(KINDS.values())
    for f in sorted(root.rglob("*")):
        rel = f.relative_to(root)
        if f.suffix in (".yml", ".yaml") and (f.suffix == ".yml" or len(rel.parts) != 2 or rel.parts[0] not in known):
            errors.append(f"{f}: not read: a shock file is <{'|'.join(sorted(known))}>/<id>.yaml")
    for kind, d in KINDS.items():
        for f in sorted((root / d).glob("*.yaml")):
            try:
                raw = load_file(f)
            except LibraryError as err:
                errors += err.errors
                continue
            if raw.get("id") != f.stem:
                errors.append(f"{f}: id {raw.get('id')!r} differs from the file name {f.stem!r}")
            if raw.get("kind") != kind:
                errors.append(f"{f}: kind {raw.get('kind')!r} in the {d}/ directory (expected {kind!r})")
            if f.stem in lib.raw:
                errors.append(f"{f}: duplicate id {f.stem!r} (also {lib.paths[f.stem]})")
            lib.raw[f.stem], lib.paths[f.stem] = raw, f
    for i, raw in (extra or {}).items():
        lib.raw[i] = raw
    for i, raw in lib.raw.items():
        c = check_entry(raw, ctx, where=str(lib.paths.get(i, i)))
        check_literals(c, raw)  # a literal is sourced by the file that writes it (an override needs its own source)
        check_dangling(c, raw)
        errors += c.errors
        lib.warnings += c.warnings
        if raw.get("status") != "stub" and raw.get("base") is None and "hits" not in raw:
            errors.append(
                f"{lib.paths.get(i, i)}: hits: required unless status is stub (write hits: {{}} for a shock that cuts nothing, e.g. R0, or a response that only sets model_flags)"
            )
        if raw.get("status") == "out_of_scope":  # D-RS-P3NDAA-01: inert by construction, with its reason
            where = lib.paths.get(i, i)
            if raw.get("base") is not None or any(v for v in (raw.get("hits") or {}).values()) or raw.get("model_flags") or raw.get("triggers"):
                errors.append(f"{where}: status out_of_scope: an entry the model does not reach writes no base, hits, model_flags or triggers")
            if not str(raw.get("note") or "").strip():
                errors.append(f"{where}: status out_of_scope: the note must give the reason")

    def resolve(i: str, seen: tuple = ()) -> dict | None:
        if i in lib.entries:
            return lib.entries[i]
        if i in seen:
            errors.append(f"{i}: inheritance cycle {' -> '.join(seen + (i,))}")
            return None
        raw = lib.raw[i]
        b = raw.get("base")
        if b is None:
            out = copy.deepcopy(raw)
        elif b not in lib.raw:
            errors.append(f"{i}: base {b!r} is not in the library")
            return None
        else:
            parent = resolve(b, seen + (i,))
            if parent is None:
                return None
            if parent.get("kind") != raw.get("kind"):
                errors.append(f"{i}: base {b!r} is a {parent.get('kind')}, not a {raw.get('kind')}")
            out = merge(parent, raw)
            out.update({k: raw[k] for k in ("id", "kind", "label", "status") if k in raw})
            out["base"] = b
        out.setdefault("hits", {})
        lib.entries[i] = out
        return out

    for i in lib.raw:
        e = resolve(i)
        if e is None:
            continue
        for t in e.get("triggers") or []:
            if isinstance(t, dict) and t.get("entry") not in lib.raw:
                errors.append(f"{i}: trigger entry {t.get('entry')!r} is not in the library")
    if errors:
        raise LibraryError(list(dict.fromkeys(errors)))
    if lib.warnings:
        import warnings

        for w in dict.fromkeys(lib.warnings):
            warnings.warn(w, stacklevel=2)
    return lib


def validate_file(path: str | Path, ctx: Context | None = None, library_root: str | Path | None = None) -> list[str]:
    """The errors of one file, in the context of its library (base and triggers resolved there): [] if it is valid."""
    path = Path(path)
    root = Path(library_root) if library_root else path.parent.parent
    try:
        lib = load_library(root, ctx)
    except LibraryError as e:
        mine = [x for x in e.errors if str(path) in x or x.startswith(f"{path.stem}:")]
        if mine or path.stem in {Path(x.split(":", 1)[0]).stem for x in e.errors}:
            return mine or [x for x in e.errors if Path(x.split(":", 1)[0]).stem == path.stem]
        return []  # the library has errors, none of them this file's
    return [] if path.stem in lib.entries else [f"{path}: not loaded"]


# --- what the engines read ----------------------------------------------------------------------------------------------------


def unwrap(v: Any) -> Any:
    """An inline literal {value, source} as its value; lists element by element; anything else as it is."""
    if isinstance(v, dict) and set(v) == {"value", "source"}:
        return v["value"]
    if isinstance(v, list):
        return [unwrap(x) for x in v]
    return v


@dataclass
class ModelInputs:
    """A resolved entry as the engines read it: c_A (china.simulate / bchina), c_Z (west.simulate / bwest), the v2 state for the
    dollar engine, and config `model:` overrides. timing, leakage and triggers are carried as written (the migrations map any
    non-default timing or leakage to keys, e.g. a West end -> end_q; the defaults are the scenario.* rows the blocks read already)."""

    c_A: dict
    c_Z: dict
    west_econ: dict
    cfg_model: dict
    timing: dict
    leakage: dict
    triggers: list


def to_model_inputs(entry: dict) -> ModelInputs:
    """A resolved entry as the model's inputs: China and West hits, config model overrides and flags."""
    hits = entry.get("hits") or {}
    flags = {k: unwrap(v) for k, v in (entry.get("model_flags") or {}).items()}
    c_A = {k: unwrap(v) for k, v in (hits.get("china") or {}).items() if v is not None}  # null removes a key
    cfg_model = {}
    cfg_flags = load_vocab().model_flags
    for k, v in flags.items():
        if v is None:
            continue
        if k not in cfg_flags and (k in CHINA_CATEGORICAL or ":" in k):
            c_A[k] = v  # a China setting (realloc, brick, ...); a config flag of the same name goes to cfg_model
        else:
            cfg_model[k] = v
    return ModelInputs(
        c_A=c_A,
        c_Z={k: unwrap(v) for k, v in (hits.get("west") or {}).items() if v is not None},
        west_econ={k: unwrap(v) for k, v in (hits.get("west_econ") or {}).items() if v is not None},
        cfg_model=cfg_model,
        timing={k: unwrap(v) for k, v in (entry.get("timing") or {}).items()},
        leakage={k: unwrap(v) for k, v in (entry.get("leakage") or {}).items()},
        triggers=list(entry.get("triggers") or []),
    )


DEFAULT_TIMING = {"start": "scenario.cut_start_q", "end": None, "ramp_q": 0}


def refuse_unmapped(mi: ModelInputs, entry_id: str) -> ModelInputs:
    """mi, or ValueError if its timing / leakage is not the default: no engine reads those blocks (the migrations map any other value
    to model keys), so an entry setting one would be built as if it had none (D-RS-RELCLEAN-02b; was policy_run.inputs' check)."""
    for k, v in mi.timing.items():
        if DEFAULT_TIMING.get(k, object()) != v:
            raise ValueError(f"{entry_id}: timing.{k} = {v!r} is not mapped to a model key (lane A1 maps none)")
    for k, v in mi.leakage.items():
        if v != f"scenario.cut_effectiveness.{k}":
            raise ValueError(f"{entry_id}: leakage.{k} = {v!r} is not mapped to a model key (lane A1 maps none)")
    return mi


def combo_id(entry: str, *others: str, lib: Library | None = None) -> str:
    """The grid's combo: the entry, then the paired shocks and responses joined by '+'. With `lib`, the others are put in kind order
    (policy, retaliation, response) then by id, so a combo has one spelling; without it, in the order given."""
    for x in (entry, *others):
        assert "+" not in x, f"an entry id has no '+': {x!r}"
    rest = list(others)
    if lib is not None:
        rest.sort(key=lambda i: (KIND_ORDER[lib.get(i)["kind"]], i))
    return "+".join([entry, *rest])


def is_literal(v: Any) -> bool:
    """Whether a value is a literal (a number, or a {value, source} pair)."""
    return is_number(v) or (isinstance(v, dict) and set(v) == {"value", "source"})
