"""Which settings and parameter rows each block reads: what lets the batch layer (model/bseries.py) run a China or a West block
once for every configuration that gives it the same inputs (docs/perf/PLAN_2026-10-29.md, item 4; attempt 4 of docs/perf/PERF_LOG.md).

A China block run depends on its parameter set, the config (only `model` differs between the robustness variants:
scenarios.variant_cfg) and its scenario; so does a West run. Two variants whose model blocks differ only in settings the China code
never reads have the same China runs, and the same holds for the West. The lists below are kept conservatively:

- WEST_ONLY: settings the China code never names. A setting the China code names anywhere (code, comment or docstring), or a
  setting not on the list, stays in the China key, which can only reduce the sharing, never make it wrong.
- CHINA_ONLY: settings the West code never names (likewise).
- WEST_ROWS / CHINA_ROWS: prefixes of parameter rows the other block never reads (no string literal of its code, nor of the config
  sections it reads, contains them), for settings that hold such a row at a value (model.depthslices, model.heldslices).

"The China code" is everything a China run executes: china.py, bchina.py, bchina_jit.py, cert.py and reach.py whole, the functions
of core.py they call (transitively), and the functions of bseries.py and phase2.py on the China side of the delay layer
(CHINA_PATH); "the West code" likewise (west.py, bwest.py, batch.py, WEST_PATH). verified() re-reads the sources and drops from each
list any setting the other side names, so a later change to the model that starts reading a setting on the other side ends its
sharing at once (tests/test_batch_sharing.py asserts that nothing is dropped, so the lists stay current).
"""

from __future__ import annotations

import ast
import inspect
import io
import re
import tokenize
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent

WEST_ONLY = (
    "dy_magnet_share",
    "nd_magnet_share",
    "nd_magnet_supply",
    "retal_depth",
    "storage_mode",
    "tc_depth",
    "west_demand_base",
    "west_design",
    "west_even_rows",
    "west_floor",
    "west_gate_shape",
    "west_gate_spare",
    "west_hardware",
    "west_idle_stock",
    "west_inputs",
    "west_mode",
    "west_nodes",
    "west_outbid",
    "west_outbid_cap",
    "west_outbid_form",
    "west_outbid_lag",
    "west_perf",
    "west_perf_growth",
    "west_site_alt",
    "west_slack",
    "west_derisk",
    "west_soften_cap",
    "west_soften_path",
    "west_stock",
    "west_stock_dep",
    "west_sub_budget",
    "west_supply",
    "west_supply_growth",
    "west_upkeep",
    "west_v4",
    "west_fcc",  # v4 West channels (core.v4_cfg, v4_rows)
    "west_margin_path",  # the chip margin's path (core.margin_path)
    "west_v4_by_case",
    "west_tool_gate",
    "west_buyer_target",  # the named buyers' scope (core.v4_text; west._sites)
    "retal_rows",  # D323, S6 wiring (core.retal_rows)
    "west_case_texts",  # D333 (core.case_texts_on)
    # west_core_cn_scale (D-RS-BF-01 item 5b, west_core.shipments) is no longer West-only: the China block reads it under
    # model.smuggled_anchor world (china.world_ai_volume; D-PILZ-SMUGGLING-01)
)

CHINA_ONLY = (
    "ageing_basis",
    "ai_inflow",
    "ally_leak_scope",
    "alt_tier_tsv",
    "baseline_growth",
    "bond_head_vendors",
    "bottleneck_mode",
    "ca_layer",
    "cb_service_compliance",
    "cert_scenario",
    "china_pre_cut",
    "chip_growth_basis",
    "chip_growth_cut",
    "chip_imports",
    "compliant",
    "compliant_stock0",
    "consumable_cover",
    "coupling",
    "curve_ai",
    "curve_hbm",
    "curve_rest",
    "demand_response",
    "dom_n0",
    "dom_n0_tied",
    "drift_combine",
    "drift_corr",
    "eta_mode",
    "fleet_split",
    "foreign_fix",
    "front_end_split",
    # fu_threshold is no longer China-only: west_core.mirror_factor reads it under model.us_stock_mirror on (D-PILZ-MERGE-MIRROR-01)
    "growth_basis",
    "growth_phase",
    "hbm_backend_pre_cut",
    "hbm_beta",
    "hbm_headroom",
    "hbm_import_pace",
    "hbm_kr_sg",
    "hbm_parts_vendor",
    "hbm_vendors",
    "idle_kinds",
    "idle_pool",
    "idle_tools",
    "import_cut",
    "import_qual",
    "import_qual_scope",
    "import_rate",
    "import_shape",
    "imposed_leak_floor",
    "imposed_leak_floor_cover",
    "imposed_leak_floor_scope",
    "imposed_service_row",
    "japan_items",
    "kappa_mode",
    "kr_sg_scenarios",
    "late_cert",
    "leak_rows",
    "leak_runoff",
    "leak_scope",
    "leaky_cuts",
    "licensed_cap",
    "licensed_cap_rise",
    "licensed_hk_stock",  # D-PILZ-MERGE-H200-02 (china.hk_stock_q)
    "licensed_lift",
    "licensed_state",
    "litho_uptime_floor",
    "measures",
    "mem_basis",
    "mem_value",
    "memory_tiers",
    "near_need",
    "near_split",
    "nonfab",
    "nonfab_growth",
    "nonfab_unit",
    "overlay_mode",
    "pkg_penalty",
    "power_stock",
    "process_node_x",
    "pullforward",
    "realloc_hbm_yield",
    "rent_fu_bound",
    "rented_rule",
    "rented_runoff",
    "rented_termination",
    "rented_us_migr_clock",
    "rented_us_migr_m",
    "rented_us_migration",
    "rented_wind_shape",
    "repair_mode",
    "resist",
    "resist_reach",
    "response_cap",
    "rest_headroom",
    "retire_mode",
    "rf_ramp",
    "scanner_table",
    "service_fade",
    "service_local",
    "service_mode",
    "service_reach",
    "service_scope",
    "service_shape",
    "service_vendors",
    "setup_loss",
    "setup_mode",
    "setup_p",
    "smuggled_anchor",  # D-PILZ-SMUGGLING-01 (china.smuggled_world_stream)
    "smuggled_response",  # D-PILZ-MERGE-SMUGGLING-03 (china.smuggled_response)
    "stock0_basis",
    "stock_age",
    "stock_idc",
    "stock_scope",
    "surge",
    "surge_parts",
    "surge_scope",
    "surge_window",
    "tool_vendors",
    "use_trend",
    "yield_map",
)
# nonfab_unit (D-RS-F1R-01c): the unit of the China block's non-fab streams; the West code never reads it.

WEST_ROWS = ("retal.",)  # the retaliation rows (model.depthslices holds retal.TC.depth and .ree)
CHINA_ROWS = ("etch.", "svc.")  # model.heldslices holds etch.headroom and svc.scanner_q1.floor

CHINA_MODULES = ("china", "bchina", "bchina_jit", "cert", "reach")
WEST_MODULES = ("west", "bwest", "batch", "west_core")  # west_core: read only under model.west_core stockflow
# the delay layer's functions on each side (module, function); bseries' own China / West task functions are added by name
CHINA_PATH = (
    ("bseries", "derived"),
    ("bseries", "cut_steps"),
    ("bseries", "_china"),
    ("bseries", "stand_in_china"),
    ("bseries", "_stand_in"),
    ("bseries", "_per_draw_base"),
    ("bseries", "lag"),
    ("bseries", "_level"),
    ("bseries", "_is_hbm"),
    ("bseries", "china_delays"),
    ("bseries", "_robust_china"),
    ("bseries", "_prep"),
    ("phase2", "specs"),
    ("phase2", "cert_pairs"),
    ("phase2", "cert_default"),
    ("phase2", "ranged_cut_high"),
    ("bseries", "_settings_block"),
    ("bseries", "_allied"),
)
WEST_PATH = (
    ("bseries", "derived"),
    ("bseries", "cut_steps"),
    ("bseries", "_west"),
    ("bseries", "stand_in_west"),
    ("bseries", "_stand_in"),
    ("bseries", "_per_draw_base"),
    ("bseries", "lag"),
    ("bseries", "_level"),
    ("bseries", "west_delays"),
    ("bseries", "_robust_west"),
    ("bseries", "_perf"),
    ("bseries", "_prep"),
    ("phase2", "west_perf"),
    ("phase2", "ranged_cut_high"),
    ("bseries", "_settings_block"),
)
# core.py functions that name another block's rows only to map row names for the sampler (the family a drift row is drawn from, the
# tied rows) or to build the parameter set, never to read a parameter: tests/test_batch_sharing.py checks the rows each side leaves
ROW_NAMES_ONLY = (
    "tied_rows",
    "_tc_groups",
    "sampling_args",
    "row_family",
    "values",
)  # builds P from the table: its `_rows` (drift and severity rows' bounds) is compared whole (bseries._differ)


def china_key(model: dict, drop=()) -> str:
    """What a China run reads of a model block: every setting but the West-only ones (and `drop`), with its value."""
    wo, _ = verified()
    return repr(sorted((k, repr(v)) for k, v in model.items() if k not in wo and k not in drop))


def west_key(model: dict) -> str:
    """What a West run reads of a model block: every setting but the China-only ones, with its value."""
    _, co = verified()
    return repr(sorted((k, repr(v)) for k, v in model.items() if k not in co))


# --- the check -----------------------------------------------------------------------------------------------------------------


def _core_closure(names, module="core"):
    src = (HERE / f"{module}.py").read_text()
    tree = ast.parse(src)
    funcs = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    seen, todo = set(), list(names)
    while todo:
        f = todo.pop()
        if f in seen or f not in funcs:
            continue
        seen.add(f)
        todo += [x.id for x in ast.walk(funcs[f]) if isinstance(x, ast.Name)] + [x.attr for x in ast.walk(funcs[f]) if isinstance(x, ast.Attribute)]
    return {f: ast.get_source_segment(src, funcs[f]) for f in seen}


def _core_imports(module):
    src = (HERE / f"{module}.py").read_text()
    out = set()
    for m in re.finditer(r"from \.core import \(?([\w, \n]+)\)?", src):
        out |= set(re.findall(r"\w+", m.group(1)))
    return out | set(re.findall(r"core\.(\w+)", src))


def west_core_closure() -> dict:
    """The west_core.py functions the China code executes {name: source} (D-PILZ-SMUGGLING-01, after the independent check: china.
    world_ai_volume calls west_core.shipments under model.smuggled_anchor world): every `west_core.<f>` the China modules name, with the
    module-level functions those call, transitively; so a setting read inside them counts as named by the China code and never stays
    West-only (no China run shared across a setting that moves it)."""
    names = set()
    for m in CHINA_MODULES:
        names |= set(re.findall(r"west_core\.(\w+)", (HERE / f"{m}.py").read_text()))
    return _core_closure(names, "west_core")


def _path_source(path):
    import importlib

    out = []
    for mod, name in path:
        m = importlib.import_module(f"{__package__}.{mod}")
        if hasattr(m, name):
            out.append(inspect.getsource(getattr(m, name)))
    return "\n".join(out)


@lru_cache(maxsize=1)
def sources() -> tuple[str, str, dict, dict]:
    """(China code, West code, China's core functions {name: source}, West's): the text each side executes (module docstring)."""
    zc = _core_closure(set().union(*(_core_imports(m) for m in CHINA_MODULES)))
    wc = _core_closure(set().union(*(_core_imports(m) for m in WEST_MODULES)))
    china = (
        "\n".join((HERE / f"{m}.py").read_text() for m in CHINA_MODULES)
        + "\n".join(zc.values())
        + _path_source(CHINA_PATH)
        + "\n".join(west_core_closure().values())
    )
    west = "\n".join((HERE / f"{m}.py").read_text() for m in WEST_MODULES) + "\n".join(wc.values()) + _path_source(WEST_PATH)
    return china, west, zc, wc


def tokens(text: str) -> set:
    """Every identifier-like word of a text."""
    return set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text))


@lru_cache(maxsize=1)
def verified() -> tuple[frozenset, frozenset]:
    """(WEST_ONLY, CHINA_ONLY) less any setting the other side's code names. A West-only setting must not be a name the China code
    builds (it builds none: tests/test_batch_sharing.py); the West code builds `west_<source>_inputs`, so no China-only setting may
    start with `west`."""
    china, west, _, _ = sources()
    zt, wt = tokens(china), tokens(west)
    return (frozenset(k for k in WEST_ONLY if k not in zt), frozenset(k for k in CHINA_ONLY if k not in wt and not k.startswith("west")))


def code_strings(text: str) -> list[str]:
    """The string literals of a source text (f-string parts included), docstrings left out."""
    out = []
    toks = list(tokenize.generate_tokens(io.StringIO(text).readline))
    kinds = (tokenize.STRING,) + ((tokenize.FSTRING_MIDDLE,) if hasattr(tokenize, "FSTRING_MIDDLE") else ())
    for i, t in enumerate(toks):
        if t.type in kinds:
            alone = (
                (i == 0 or toks[i - 1].type in (tokenize.INDENT, tokenize.DEDENT, tokenize.NEWLINE, tokenize.NL))
                and i + 1 < len(toks)
                and toks[i + 1].type == tokenize.NEWLINE
            )
            if not alone:
                out.append(t.string)
    return out


def config_strings(x) -> list[str]:
    """Every string (keys included) of a config section."""
    if isinstance(x, str):
        return [x]
    if isinstance(x, dict):
        return [s for k, v in x.items() for s in [str(k)] + config_strings(v)]
    if isinstance(x, (list, tuple)):
        return [s for v in x for s in config_strings(v)]
    return []


@lru_cache(maxsize=2)
def _literals(side: str) -> tuple[str, ...]:
    """The string literals of a side's modules and of its core functions (ROW_NAMES_ONLY aside)."""
    _, _, zc, wc = sources()
    mods, core = (CHINA_MODULES, zc) if side == "China" else (WEST_MODULES, wc)
    lits = [s for m in mods for s in code_strings((HERE / f"{m}.py").read_text())]
    return tuple(lits + [s for f, src in core.items() if f not in ROW_NAMES_ONLY for s in code_strings(src)])


def rows_unread(side: str, cfg: dict) -> tuple[str, ...]:
    """The row prefixes of the other block that this side never reads (WEST_ROWS for side 'China', CHINA_ROWS for 'West'), each kept
    only where no string literal of the side's own modules and no string of the config sections it reads (its block section, its
    scenario texts, the model block's values) has the prefix's stem as a word (core's ROW_NAMES_ONLY functions aside: they map row
    names for the sampler)."""
    secs: tuple[str, ...]
    prefixes: tuple[str, ...]
    if side == "China":
        prefixes, secs = WEST_ROWS, ("china",)
        specs = [b.get("allied") for b in cfg.values() if isinstance(b, dict) and "allied" in b]
    else:
        prefixes, secs = CHINA_ROWS, ("west",)
        specs = [b.get("retaliation") for b in cfg.values() if isinstance(b, dict) and "retaliation" in b]
    lits = list(_literals(side))
    lits += [s for sec in secs for s in config_strings(cfg.get(sec))] + config_strings(specs) + config_strings(list((cfg.get("model") or {}).values()))
    named = lambda stem: re.compile(rf"(?<![A-Za-z0-9_]){re.escape(stem)}(?![A-Za-z0-9_])")  # noqa: E731
    return tuple(p for p in prefixes if not any(named(p.rstrip(".")).search(s) for s in lits))
