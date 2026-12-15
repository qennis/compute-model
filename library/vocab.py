"""The key vocabulary of a shock file's `hits` and `model_flags`, read from the model code, the parameter table and the config.

Nothing here is guessed: each token below is a key the model's blocks read (china.simulate / bchina for c_A, west._retaliation /
bwest for c_Z, cert.SCENARIOS, core.CASE_TEXTS), and tests/test_library_schema.py checks that every token appears in model/*.py and
that every scenario in configs/toy.yaml (phase2, phase4, phase5, phase6, scenarios) is accepted. The lever and input names come
from the parameter table (rows `*.lever`, `*.tool_lever`, `west.<input>.lever`) and the config (`measures`, `west.nodes`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

# --- China side (c_A): keys model/china.py and model/bchina.py read --------------------------------------------------------------
# <prefix>:<lever> keys (china.simulate: lag:, eff:, service:, leak*:, cert_extra:, deadline_q:, impose_q:, imposed:, ease_*:,
# reimpose_*:; reach: from the measures blocks, model/reach.py; cert_scenario:<lever> from model/cert.py)
CHINA_LEVER_PREFIXES = (
    "lag",
    "eff",
    "service",
    "service_cbc",
    "leak",
    "leak_extra",
    "leak_floor",
    "leak_floor_cover",
    "leak_window_q",
    "leak_decay_q",
    "cert_extra",
    "cert_scenario",
    "deadline_q",
    "impose_q",
    "imposed",
    "ease_q",
    "ease_u",
    "ease_prob",
    "ease_joint_q",
    "ease_joint_prob",
    "ease_after_us",
    "ease_goods",
    "ease_service",
    "reimpose_q",
    "reimpose_u",
    "reimpose_prob",
    "reach",
)
# <prefix>:<item> keys: a single tool group, vendor share or part cut on its own, or an item left out (china.simulate `cut`)
CHINA_ITEM_PREFIXES = ("tool", "part", "off")
# relief:<channel> (china.simulate: relief:goods, relief:service)
CHINA_RELIEF_CHANNELS = ("goods", "service")
# plain keys holding a number or a parameter row
CHINA_NUMERIC = (
    "concession_q",
    "concession_u",
    "concession_prob",
    "licensed_add",
    "leak_window_q",
    "leak_decay_q",
    "licensed_stock",
    "licensed_stock_per_unit",
    "licensed_stock_land_q",  # licensed_stock*: D-RS-FILL237-01
    "licensed_stock_start_q",
)  # D-RS-FILL238-02: the landing start without a fold
# plain keys holding a setting (a name or a boolean), not a number: never a params row, never a sourced literal
CHINA_CATEGORICAL = (
    "realloc",
    "brick",
    "sunset",
    "cert_scenario",
    "cert_fixed",
    "relief_levers",
    "hbm_kr_sg",
    "takeover_ban",  # takeover_ban: bchina._takeover (D-RS-E2-2; D-RS-INT-03)
    "covered_rows",  # covered_rows: china.covered_rows_guard (D-RS-FIX237-04)
    "covered_tier",
)  # covered_tier: china.cut's covered-facility tier (D-RS-K8A237-03)
# prefixed keys whose value is a setting
CHINA_CATEGORICAL_PREFIXES = ("leak_floor_cover", "ease_after_us", "imposed", "cert_scenario")
REALLOC = ("none", "mix", "floor", "full", "drawn")  # china.realloc_policy

# --- West side (c_Z): keys model/west.py (_retaliation, _sites) and model/bwest.py read ------------------------------------------
WEST_NUMERIC = ("cascade", "end_q", "relief", "end2_q", "relief2", "relief_u", "relief_prob", "fabtool")
WEST_CATEGORICAL = ("case", "target", "sunset")
WEST_NODE_PREFIX = "node"

# --- west_econ: the v2 dollar engine's state ----------------------------------------------------------------------------------------
WEST_ECON_KEYS = ("state", "rows")


@dataclass(frozen=True)
class Vocab:
    """The names a shock file may use, from the parameter table and the config."""

    china_levers: frozenset[str]
    west_inputs: frozenset[str]
    west_nodes: frozenset[str]
    model_flags: frozenset[str]  # configs/toy.yaml `model:` keys (a model_flags key may also be a China setting)
    cert_scenarios: frozenset[str] = field(default_factory=frozenset)
    # item keys the model knows (tool:<group>[:<lever>], part:<part>, part:dom_<group>:<lever>); None: not checked
    china_items: frozenset[str] | None = None
    west_cases: frozenset[str] | None = None  # core.CASE_TEXTS + every case the config names (v4 channels' cases:, texts' case:)
    west_targets: frozenset[str] = frozenset(("named", "named_narrow", "dc"))  # west._sites' assertion
    # the settings each string-valued config flag takes somewhere in configs/*.yaml (default, variants, steps); a flag not here is
    # not enumerated (booleans, numbers, lists)
    flag_settings: dict[str, frozenset] = field(default_factory=dict)

    # ---- China ----
    def china_key(self, key: str) -> str | None:
        """None if `key` is a c_A key the model reads, else the reason it is not."""
        if key in self.china_levers or key in CHINA_NUMERIC or key in CHINA_CATEGORICAL:
            return None
        if ":" not in key:
            return f"unknown China key {key!r} (not a lever, not a key china.simulate reads)"
        prefix, rest = key.split(":", 1)
        if prefix in CHINA_LEVER_PREFIXES:
            if rest not in self.china_levers:
                return f"{key!r}: {rest!r} is not a China lever ({sorted(self.china_levers)})"
            if prefix == "reach" and not rest.startswith("CHIPS"):
                return f"{key!r}: china.simulate reads reach: only for the CHIPS levers"
            return None
        if prefix == "relief":
            return None if rest in CHINA_RELIEF_CHANNELS else f"{key!r}: relief takes goods or service"
        if prefix in CHINA_ITEM_PREFIXES:
            if not rest:
                return f"{key!r}: empty item"
            if self.china_items is None:
                return None
            item = rest if prefix == "off" else key
            ok = item in self.china_items or (prefix == "off" and any(i.startswith(item + ":") for i in self.china_items))
            return None if ok else f"{key!r}: {item!r} is not a tool group, vendor share or part the model has (scenarios.lever_items)"
        return f"unknown China key prefix {prefix!r} in {key!r}"

    def china_categorical(self, key: str) -> bool:
        return key in CHINA_CATEGORICAL or (":" in key and key.split(":", 1)[0] in CHINA_CATEGORICAL_PREFIXES)

    def china_setting(self, key: str, value) -> str | None:
        """None if a setting key's value is one the model accepts, else the reason."""
        base = key.split(":", 1)[0]
        if base in ("realloc", "cert_scenario", "cert_fixed", "relief_levers", "leak_floor_cover") and not isinstance(value, str):
            return f"{key}: a name, got {value!r}"
        if base == "realloc":
            return None if value in REALLOC else f"realloc {value!r} not in {REALLOC}"
        if base in ("brick", "sunset", "ease_after_us", "imposed", "takeover_ban"):
            return None if isinstance(value, bool) else f"{key}: a boolean"
        if base == "cert_scenario":
            return None if value in self.cert_scenarios else f"{key}: {value!r} not in {sorted(self.cert_scenarios)}"
        if base == "cert_fixed":  # a comma list of levers (cert.py splits it on ',')
            bad = [x for x in str(value).split(",") if x not in self.china_levers]
            return None if not bad else f"cert_fixed: {bad} are not levers"
        if base == "relief_levers":
            bad = [x for x in str(value).split(",") if x not in self.china_levers]
            return None if not bad else f"relief_levers: {bad} are not levers"
        if base == "hbm_kr_sg":
            return None if value is True or value in ("extend", "mirror") else f"hbm_kr_sg {value!r}"
        if base == "covered_rows":
            return None if value == "fleet_only" else f"covered_rows {value!r} not in ('fleet_only',)"
        if base == "covered_tier":
            return None if value == "prohibit" else f"covered_tier {value!r} not in ('prohibit',)"
        if base == "leak_floor_cover":
            return None if value in ("all", "tool") else f"{key} {value!r}"
        return None

    # ---- West ----
    def west_key(self, key: str) -> str | None:
        if key in self.west_inputs or key in WEST_NUMERIC or key in WEST_CATEGORICAL:
            return None
        if key.startswith(f"{WEST_NODE_PREFIX}:"):
            n = key.split(":", 1)[1]
            return None if n in self.west_nodes else f"{key!r}: {n!r} is not a West node ({sorted(self.west_nodes)})"
        return f"unknown West key {key!r} (not an input with a west.<input>.lever row, not a key west._retaliation reads)"

    @staticmethod
    def west_categorical(key: str) -> bool:
        return key in WEST_CATEGORICAL

    def west_setting(self, key: str, value) -> str | None:
        """sunset a boolean; case one of west_cases; target one of west_targets."""
        if key == "sunset":
            return None if isinstance(value, bool) else "sunset: a boolean"
        if not isinstance(value, str):
            return f"{key}: a name, got {value!r}"
        if key == "case" and self.west_cases is not None and value not in self.west_cases:
            return f"case {value!r} not in {sorted(self.west_cases)} (core.CASE_TEXTS and the config's cases)"
        if key == "target" and value not in self.west_targets:
            return f"target {value!r} not in {sorted(self.west_targets)} (west._sites)"
        return None

    def flag_setting(self, key: str, value) -> str | None:
        """A string setting of an enumerated config flag must be one the configs use."""
        allowed = self.flag_settings.get(key)
        if allowed is None or not isinstance(value, str) or value in allowed:
            return None
        return f"model flag {key}: {value!r} not among the settings the configs use ({sorted(allowed)})"


@lru_cache(maxsize=4)
def load_vocab(root: str | Path = ROOT, config: str = "configs/toy.yaml") -> Vocab:
    """The vocabulary under the repository at `root` (its params/ table and its config)."""
    from model import cert, core
    from model.china import KR_SG

    root = Path(root)
    cfg = yaml.safe_load((root / config).read_text())
    table = core.load_params(root / cfg["params_dir"])
    lever_rows = table[table.index.str.endswith((".lever", ".tool_lever"))].value_central
    levers = {v for v in lever_rows if v and v != "Z"} | set(KR_SG) | {"CHIPS"}
    for block in (cfg.get("measures") or {}).values():  # CHIPS_<stream> levers of the measures (china.with_measures)
        levers |= {k for k in block if ":" not in k}
    inputs = {i.split(".")[1] for i in table.index if re.fullmatch(r"west\.[a-z0-9_]+\.lever", i)}
    nodes = set((cfg.get("west") or {}).get("nodes") or [])
    flags = frozenset((cfg.get("model") or {}).keys())
    return Vocab(
        china_levers=frozenset(levers),
        west_inputs=frozenset(inputs),
        west_nodes=frozenset(nodes),
        model_flags=flags,
        cert_scenarios=frozenset(cert.SCENARIOS),
        china_items=_items(cfg, table, levers),
        west_cases=_cases(cfg),
        flag_settings=_flag_settings(root, flags),
    )


def _walk(o, fn):
    if isinstance(o, dict):
        for k, v in o.items():
            fn(k, v)
            _walk(v, fn)
    elif isinstance(o, list):
        for v in o:
            _walk(v, fn)


def _items(cfg: dict, table, levers) -> frozenset[str] | None:
    """Every tool group, vendor share and part key (model.scenarios.lever_items for each lever, plus tool:<group> for every group
    and part:<name> for every part); None (unchecked) if the model's listing cannot be read."""
    try:
        from model import china, core, scenarios

        p = core.values(table)
        out = {k for lv in levers for k, _ in scenarios.lever_items(p, cfg, lv)}
        out |= {f"tool:{g}" for g in china.active(cfg)["china"]["groups"]}
        out |= {f"part:{pc['name']}" for pc in china.part_specs(p, cfg)}
        return frozenset(out)
    except (ImportError, AttributeError) as e:  # a model version without the listing: names unchecked, said (RCB-10, D-RS-RELCLEAN-02e)
        import warnings

        warnings.warn(f"library vocab: the model's item listing cannot be read ({e!r}); tool: / part: / off: names are not checked", stacklevel=2)
        return None


def _cases(cfg: dict) -> frozenset[str]:
    from model import core

    out = set(getattr(core, "CASE_TEXTS", ()))

    def fn(k, v):
        if k == "cases" and isinstance(v, dict):
            out.update(str(c) for c in v)
        elif k == "case" and isinstance(v, str):
            out.add(v)

    _walk(cfg, fn)
    return frozenset(out)


def _flag_settings(root: Path, flags: frozenset[str]) -> dict[str, frozenset]:
    """For each config flag whose default is a string: every string setting it takes in configs/*.yaml (default, variants, steps,
    slices). Booleans, numbers and lists are not enumerated."""
    seen: dict[str, set] = {}

    def fn(k, v):
        if k in flags and isinstance(v, (str, bool, int, float)):
            seen.setdefault(k, set()).add(v)

    for f in sorted((root / "configs").glob("*.yaml")):
        try:
            _walk(yaml.safe_load(f.read_text()), fn)
        except yaml.YAMLError:
            continue
    # settings the model defines for library entries only, with no config variant: model.bill_text NDAA10323 (FY27 NDAA Sec. 10323's own
    # rows, D-RS-ADD237-07), every text the servicing reach table knows (model/reach.py TEXTS)
    from model import reach

    if "bill_text" in seen:
        seen["bill_text"] |= set(reach.TEXTS)
    cfg = yaml.safe_load((root / "configs/toy.yaml").read_text())
    defaults = cfg.get("model") or {}
    return {k: frozenset(x for x in v if isinstance(x, str)) for k, v in seen.items() if isinstance(defaults.get(k), str)}
