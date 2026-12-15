"""The shock-file schema (SPEC_v1 section 1) and its validator.

A shock file is library/<kind dir>/<id>.yaml (kind policy -> policies/, retaliation -> retaliations/, response -> responses/):

    id, kind, label, status, sources       required in every file
    field_sources                          optional: {<field path or prefix>: <id> | [<id>, ...]} (the source of bare literals)
    hits: {china: {...}, west: {...}, west_econ: {...}}    required after inheritance (may be {}); a side it does not touch is omitted
    timing: {start, end, ramp_q}           optional
    leakage: {tool, part, service}         optional
    base: <entry id> | null                optional: inherit that entry, then override
    triggers: [{entry, when, at_q?, u?}]   optional: when is "always" or "p=<row or number>"
    model_flags: {<key>: <setting>}        optional: a config `model:` flag or a China setting key (realloc, brick, ...)
    note                                   optional free text

The value rule: a value is either a params row (drawn per draw; a sum "a+b" or product "a*b" of rows where the model's own `val`
reads one; a list stacks layers on the West side), or a literal (a number, or a list of numbers) with a source id. A literal is
sourced inline as {value: <literal>, source: <id or [ids]>}, or by a `field_sources` entry naming its path or a prefix of it
("hits.china" covers every literal under hits.china). An unsourced literal is an error. A setting (realloc: mix, sunset: false,
case: TCB, a model flag) is a definition, not a quantity: it is checked against the values the model accepts, not sourced.
null removes a key (in hits and model_flags, inherited or not: to_model_inputs drops it) or means "none" (timing.end).

Paths are dotted, with list positions in brackets: hits.china.service:US, triggers[0].when, hits.west.dy_magnet[1].
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

from .vocab import Vocab

KINDS = {"policy": "policies", "retaliation": "retaliations", "response": "responses"}
STATUSES = ("example", "stub", "retired", "out_of_scope")  # out_of_scope (D-RS-P3NDAA-01): defined, deliberately not modelled
TOP_FIELDS = ("id", "kind", "label", "status", "sources", "field_sources", "hits", "timing", "leakage", "base", "triggers", "model_flags", "note")
REQUIRED = ("id", "kind", "label", "status", "sources")
SIDES = ("china", "west", "west_econ")
TIMING_KEYS = ("start", "end", "ramp_q")
LEAKAGE_KEYS = ("tool", "part", "service")
TRIGGER_KEYS = ("entry", "when", "at_q", "u")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]*$")  # no '+' (combo separator) and no '~'
SOURCE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/\-]*$")
NUMERIC_STR = re.compile(r"^[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?$")


@dataclass
class Context:
    """What a value is checked against. rows: every params row a value may name (params/*.csv, plus any module table). source_ids:
    every id a source may cite (None: pattern check only). west_econ_states: the v2 state ids (None: pattern check only)."""

    vocab: Vocab
    rows: frozenset[str]
    source_ids: frozenset[str] | None = None
    west_econ_states: frozenset[str] | None = None


def is_number(x: Any) -> bool:
    """Whether x is an int or float (not a bool)."""
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _join(path: str, key: Any) -> str:
    return f"{path}[{key}]" if isinstance(key, int) else (f"{path}.{key}" if path else str(key))


class Checker:
    """Walks one entry; collects errors and the paths of bare literals (each must be sourced)."""

    def __init__(self, ctx: Context, where: str):
        self.ctx, self.where = ctx, where
        self.entry_id = ""
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.literals: list[str] = []

    def err(self, path: str, msg: str) -> None:
        self.errors.append(f"{self.where}: {path}: {msg}" if path else f"{self.where}: {msg}")

    def warn(self, path: str, msg: str) -> None:
        self.warnings.append(f"{self.where}: {path}: {msg}")

    def sources(self, path: str, s: Any) -> None:
        ids = s if isinstance(s, list) else [s]
        if not ids or not all(isinstance(i, str) and SOURCE_RE.match(i) for i in ids):
            self.err(path, f"source must be an id or a non-empty list of ids, got {s!r}")
            return
        if self.ctx.source_ids is not None:
            unknown = [i for i in ids if i not in self.ctx.source_ids]
            if unknown:
                self.err(path, f"unknown source id(s) {unknown} (not a decision, deviation, FIX, evidence, source or derivation id)")

    def expr(self, path: str, s: str, ops: str = "") -> None:
        """A params-row expression: a row, or rows joined by the operators in `ops` ('+' where china's val sums, '*' where the
        West's val multiplies, '' where the model reads a single row)."""
        if NUMERIC_STR.match(s.strip()):
            self.err(path, f"{s!r} is a number written as a string: write the number, with a source")
            return
        bad = [o for o in "+*-" if o in s and o not in ops]
        if bad:
            self.err(path, f"{s!r}: the model reads {'a single row' if not ops else 'only ' + repr(ops)} here, not {bad}")
            return
        names = [a.strip() for a in re.split(r"[+*-]", s)]
        # D-RS-RCREG-02: china's val reads a term round(<row>) as the row rounded half to even (model.china.row_value)
        names = [a[6:-1] if "+" in ops and a.startswith("round(") and a.endswith(")") else a for a in names]
        missing = [a for a in names if a not in self.ctx.rows]
        if missing:
            self.err(path, f"{s!r} names no params row ({missing}): a field is a params row or a sourced literal")

    def value(self, path: str, v: Any, allow_list: bool = True, ops: str = "") -> None:
        """The value rule (module docstring). ops: the operators the model's reader accepts here (see expr)."""
        if v is None:
            return
        if isinstance(v, bool):
            self.err(path, f"a boolean ({v}) where a number or a params row is expected")
        elif is_number(v):
            if not math.isfinite(v):
                self.err(path, f"{v!r} is not a finite number")
            self.literals.append(path)
        elif isinstance(v, str):
            self.expr(path, v, ops)
        elif isinstance(v, list):
            if not allow_list or not v:
                self.err(path, "a list is not allowed here" if v else "empty list")
            for k, x in enumerate(v):
                self.value(_join(path, k), x, allow_list=False, ops=ops)
        elif isinstance(v, dict):
            if set(v) != {"value", "source"}:
                self.err(path, f"an inline literal is {{value, source}}, got keys {sorted(v)}")
                return
            lit = v["value"]
            if not (is_number(lit) or (isinstance(lit, list) and lit and all(is_number(x) for x in lit))) or not all(
                math.isfinite(x) for x in (lit if isinstance(lit, list) else [lit]) if is_number(x)
            ):
                self.err(path, f"inline value must be a number or a list of numbers, got {lit!r}")
            self.sources(f"{path}.source", v["source"])
        else:
            self.err(path, f"unsupported value {v!r}")


def check_entry(raw: dict, ctx: Context, where: str = "", resolved: bool = False) -> Checker:
    """Structural and value checks on one entry (a file as written, or resolved with its base). Literal coverage is checked by
    `check_literals` on the resolved entry. Returns the Checker (errors, literal paths)."""
    c = Checker(ctx, where or str(raw.get("id", "?")) if isinstance(raw, dict) else where)
    if not isinstance(raw, dict):
        c.err("", "an entry is a mapping")
        return c
    c.entry_id = str(raw.get("id", ""))
    for k in raw:
        if k not in TOP_FIELDS:
            c.err(k, f"unknown field (allowed: {', '.join(TOP_FIELDS)})")
    for k in REQUIRED:
        if raw.get(k) in (None, "", []):
            c.err(k, "required")
    if resolved and not isinstance(raw.get("hits"), dict):
        c.err("hits", "required (may be {})")
    if isinstance(raw.get("id"), str) and not ID_RE.match(raw["id"]):
        c.err("id", f"{raw['id']!r}: letters, digits, _ . - only (no '+')")
    if raw.get("kind") is not None and raw.get("kind") not in KINDS:
        c.err("kind", f"{raw.get('kind')!r} not in {tuple(KINDS)}")
    if raw.get("status") is not None and raw.get("status") not in STATUSES:
        c.err("status", f"{raw.get('status')!r} not in {STATUSES}")
    if raw.get("label") is not None and not isinstance(raw.get("label"), str):
        c.err("label", "a string")
    if raw.get("sources") is not None:
        if not isinstance(raw["sources"], list):
            c.err("sources", "a list of ids")
        elif raw["sources"]:
            c.sources("sources", raw["sources"])
    if raw.get("base") is not None and not (isinstance(raw["base"], str) and ID_RE.match(raw["base"])):
        c.err("base", f"an entry id or null, got {raw['base']!r}")
    fs = raw.get("field_sources")
    if fs is not None:
        if not isinstance(fs, dict):
            c.err("field_sources", "a mapping {path: id or [ids]}")
        else:
            for p, s in fs.items():
                c.sources(f"field_sources.{p}", s)
    _hits(c, raw.get("hits"))
    _block(c, "timing", raw.get("timing"), TIMING_KEYS)
    _block(c, "leakage", raw.get("leakage"), LEAKAGE_KEYS)
    _triggers(c, raw.get("triggers"))
    if raw.get("kind") == "policy" and raw.get("triggers"):  # RCB-07, D-RS-RELCLEAN-02e
        c.warn("triggers", "ignored by the grid: it pairs a policy with its retaliation by D-RS-GRID-01; triggers are read by west_econ only")
    _flags(c, raw.get("model_flags"))
    return c


def _hits(c: Checker, hits: Any) -> None:
    if hits is None:
        return
    if not isinstance(hits, dict):
        c.err("hits", "a mapping with sides china, west, west_econ")
        return
    for side, cuts in hits.items():
        p = f"hits.{side}"
        if side not in SIDES:
            c.err(p, f"unknown side (allowed: {SIDES})")
            continue
        if cuts is None:
            continue
        if not isinstance(cuts, dict):
            c.err(p, "a mapping of keys to values")
            continue
        if side == "west_econ":
            _west_econ(c, cuts)
            continue
        for key, v in cuts.items():
            kp = f"{p}.{key}"
            key = str(key)
            if side == "china":
                why = c.ctx.vocab.china_key(key)
                if why:
                    c.err(kp, why)
                elif c.ctx.vocab.china_categorical(key):
                    if v is not None and (why := c.ctx.vocab.china_setting(key, v)):
                        c.err(kp, why)
                elif key.startswith("off:") and isinstance(v, bool):
                    pass  # off:<item> is a switch (china.simulate `cut`)
                else:
                    # a lever, tool: or part: cut is read by china.simulate's `frac` (one row); the other keys by its `val` (a sum)
                    single = key in c.ctx.vocab.china_levers or key.split(":", 1)[0] in ("tool", "part", "off")
                    c.value(kp, v, allow_list=False, ops="" if single else "+-")  # '-': china's val (D-RS-FIX237-06)
            else:
                why = c.ctx.vocab.west_key(key)
                if why:
                    c.err(kp, why)
                elif c.ctx.vocab.west_categorical(key):
                    if v is not None and (why := c.ctx.vocab.west_setting(key, v)):
                        c.err(kp, why)
                else:
                    c.value(kp, v, allow_list=True, ops="*")  # west's val: a row or a product of rows; a list stacks layers


def _west_econ(c: Checker, we: dict) -> None:
    for k in we:
        if k not in ("state", "rows"):
            c.err(f"hits.west_econ.{k}", "allowed keys: state (a v2 state id), rows ({row: value})")
    st = we.get("state")
    if st is not None:
        if not (isinstance(st, str) and ID_RE.match(st)):
            c.err("hits.west_econ.state", f"a v2 state id, got {st!r}")
        elif c.ctx.west_econ_states is None:
            c.warn("hits.west_econ.state", f"{st!r} not checked: no v2 state directory in this tree (econ/west_econ/states_v2)")
        elif st not in c.ctx.west_econ_states:
            c.err("hits.west_econ.state", f"{st!r} is not a v2 state (econ/west_econ/states_v2)")
    rows = we.get("rows")
    if rows is not None:
        if not isinstance(rows, dict):
            c.err("hits.west_econ.rows", "a mapping {<country>.<input>.<field>: value}")
        else:
            for k, v in rows.items():
                c.value(f"hits.west_econ.rows.{k}", v, allow_list=True)


def _block(c: Checker, name: str, d: Any, keys: tuple) -> None:
    if d is None:
        return
    if not isinstance(d, dict):
        c.err(name, f"a mapping with keys {keys}")
        return
    for k, v in d.items():
        if k not in keys:
            c.err(f"{name}.{k}", f"unknown key (allowed: {keys})")
        else:
            c.value(f"{name}.{k}", v, allow_list=False, ops="+")


def _triggers(c: Checker, tr: Any) -> None:
    if tr is None:
        return
    if not isinstance(tr, list):
        c.err("triggers", "a list of {entry, when, at_q?, u?}")
        return
    for i, t in enumerate(tr):
        p = f"triggers[{i}]"
        if not isinstance(t, dict):
            c.err(p, "a mapping")
            continue
        for k in t:
            if k not in TRIGGER_KEYS:
                c.err(f"{p}.{k}", f"unknown key (allowed: {TRIGGER_KEYS})")
        if not (isinstance(t.get("entry"), str) and ID_RE.match(t["entry"])):
            c.err(f"{p}.entry", "an entry id")
        elif t["entry"] == c.entry_id:
            c.err(f"{p}.entry", "an entry cannot trigger itself")
        w = t.get("when")
        if w == "always":
            pass
        elif isinstance(w, str) and w.startswith("p="):
            x = w[2:].strip()
            if NUMERIC_STR.match(x):
                c.literals.append(f"{p}.when")
            else:
                c.expr(f"{p}.when", x, "")
        else:
            c.err(f"{p}.when", f"'always' or 'p=<row or number>', got {w!r}")
        if "at_q" in t:
            c.value(f"{p}.at_q", t["at_q"], allow_list=False, ops="+")
        if t.get("u") is not None:
            if isinstance(t["u"], str):
                c.expr(f"{p}.u", t["u"])
            else:
                c.err(f"{p}.u", "a params row (a uniform draw)")


def _flags(c: Checker, flags: Any) -> None:
    if flags is None:
        return
    if not isinstance(flags, dict):
        c.err("model_flags", "a mapping")
        return
    v = c.ctx.vocab
    for k, x in flags.items():
        p = f"model_flags.{k}"
        if k in v.model_flags:  # a config model: flag (wins where a China setting has the same name: sunset, ...)
            _flag_value(c, p, x)
            if why := v.flag_setting(str(k), x):
                c.err(p, why)
        elif v.china_categorical(str(k)):
            if x is not None and (why := v.china_setting(str(k), x)):
                c.err(p, why)
        else:
            c.err(p, "neither a config model flag (configs/toy.yaml model:) nor a China setting key")


def _flag_value(c: Checker, p: str, x: Any) -> None:
    """A config flag's setting: a name, a boolean, null, a list or mapping of those; a number is a literal (sourced)."""
    if is_number(x):
        c.literals.append(p)
    elif isinstance(x, str):
        if NUMERIC_STR.match(x.strip()):
            c.err(p, f"{x!r} is a number written as a string: write the number, with a source")
    elif isinstance(x, list):
        for k, y in enumerate(x):
            _flag_value(c, _join(p, k), y)
    elif isinstance(x, dict):
        for k, y in x.items():
            _flag_value(c, _join(p, k), y)
    elif not (x is None or isinstance(x, bool)):
        c.err(p, f"a setting, got {x!r}")


def covered(path: str, prefixes) -> bool:
    """Whether a field path is one of the prefixes or lies under one."""
    return any(path == q or path.startswith(q + ".") or path.startswith(q + "[") for q in prefixes)


def check_literals(c: Checker, entry: dict) -> None:
    """Every bare literal of a resolved entry (c: its Checker) is covered by a field_sources path (its own or inherited)."""
    fs = entry.get("field_sources") or {}
    for path in c.literals:
        if not covered(path, fs):
            c.err(path, "unsourced literal: write it {value: x, source: <id>} or name its path in field_sources")


def check_dangling(c: Checker, raw: dict) -> None:
    """Every field_sources path a file writes (c: the file's own Checker) covers one of the file's own literals."""
    for q in raw.get("field_sources") or {}:
        if not any(covered(path, [q]) for path in c.literals):
            c.err(f"field_sources.{q}", "covers no literal of this file")
