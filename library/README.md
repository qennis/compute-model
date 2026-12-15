# library/

The shock library (restructure SPEC_v1 §1): one YAML file per policy, retaliation or response. Files go in `policies/`,
`retaliations/` and `responses/`. The file name is the id. Engines read these files instead of the scenario blocks of
`configs/toy.yaml`. The migration lanes (A1-A3) fill the folders.

## A shock file

```yaml
id: match_s4281                   # stable; used in the grid (letters, digits, _ . -; no '+')
kind: policy                      # policy | retaliation | response (must match the folder)
label: "S. 4281 as written"
status: example                   # example (modelled, in grid) | stub (defined, not run) | retired
sources: [D-HC-50, P1S-026]       # ids that justify the entry: decisions, deviations, FIX, evidence, source or derivation ids
field_sources:                    # the source of each bare literal: a path, or a prefix covering every literal under it
  hits.china.US: P1S-026
hits:                             # one block per side the shock touches; omit a side it does not touch
  china:                          # c_A keys (china.simulate): levers US NL JP JPX KR SG CHIPS CHIPS_<stream>; <prefix>:<lever> with
    US: 1                         #   lag eff service leak leak_extra leak_floor leak_floor_cover leak_window_q leak_decay_q cert_extra
    service:US: scenario.service_denial   # cert_scenario deadline_q impose_q imposed ease_* reimpose_* reach; relief:goods|service;
  west: {}                        #   tool:<g>[:<lever>] part:<p> off:<item>; concession_*, licensed_add; settings realloc brick sunset ...
  west_econ: {}                   # c_Z keys (west._retaliation): any input with a west.<input>.lever row, node:<JP|KR|TW|EU|SEA>,
                                  #   cascade end_q relief end2_q relief2 relief_u relief_prob fabtool; settings case target sunset
                                  # west_econ: {state: <v2 state id>, rows: {<country>.<input>.<field>: value}}
timing: {start: scenario.cut_start_q, end: null, ramp_q: {value: 0, source: D-HC-50}}
leakage: {tool: scenario.cut_effectiveness.tool, part: scenario.cut_effectiveness.part, service: scenario.cut_effectiveness.service}
base: null                        # inherit another entry of the same kind, then override
triggers:                         # coupling to other entries, evaluated per draw
  - {entry: retal_tc, when: always}
  - {entry: fold_concession, when: "p=fold.prob", u: fold.u, at_q: fold.q}
model_flags: {}                   # only flags that define the shock: a configs/toy.yaml `model:` flag or a China setting (realloc: mix)
```

Names the model never reads are refused, so a misspelt entry cannot validate and do nothing:

- `tool:`, `part:` and `off:` items must be tool groups, vendor shares or parts that `model.scenarios.lever_items` lists.
- `reach:` applies to the CHIPS levers only.
- `case` must be in `core.CASE_TEXTS` or among the config's cases, and `target` must be `named`, `named_narrow` or `dc`.
- A string-valued model flag takes only the settings used somewhere in `configs/*.yaml`.
- `hits.west_econ.state` must be a file in `econ/west_econ/states_v2/` when that folder exists; otherwise it raises a warning.
- A key written twice in one mapping is an error.
- `hits` is required unless the status is `stub`. Write `hits: {}` for a shock that cuts nothing (R0) or for a response that only
  sets `model_flags`.

`library/vocab.py` lists the allowed keys. It reads them from the model code, the params table and the config. A test checks
that every token appears in `model/*.py` and that every scenario in `configs/toy.yaml` passes.

**The value rule.** Every value has to be one of these:

- **A params row.** It is drawn per draw. Where the model's own reader allows it, it can also combine rows. A China lever,
  `tool:` or `part:` cut is one row (`frac`), and other China keys, `timing`, `leakage` and `at_q` may be a sum `a+b` (`val`).
  A West value may be a product `a*b`, and a list of rows stacks layers.
- **A literal with a source.** Write it inline as `{value: 1, source: <id>}`, or name its path in `field_sources`.

The loader rejects an unsourced literal, a row name that does not exist, and a number written as a string. A setting (`realloc:
mix`, `sunset: false`, `case: TCB`, a model flag) defines the shock rather than measuring anything. The loader checks it
against the values the model accepts. It does not need a source.

**Inheritance.**

- Mappings (`hits`, `model_flags`, `timing`, `leakage`, `field_sources`) merge key by key.
- In `hits` and `model_flags`, `null` removes an inherited key.
- Each file keeps its own `id`, `kind`, `label` and `status`.
- `sources` accumulates from the base.
- A literal is sourced in the file that writes it. An inherited literal keeps its base's source; a child that overrides it needs its own.
- A base must have the same kind. Cycles are errors.

## API (import from `library`)

```python
from library import load_library, validate_file, default_context, to_model_inputs, combo_id, LibraryError

lib = load_library()  # every file validated + resolved; raises LibraryError (all errors, one per line)
entry = lib.get("match_s4281")  # resolved mapping (base applied)
lib.ids(kind="retaliation", status="example")
mi = to_model_inputs(entry)  # ModelInputs(c_A, c_Z, west_econ, cfg_model, timing, leakage, triggers)
combo_id("match_s4281", "realloc_none", "retal_tc", lib=lib)  # 'match_s4281+retal_tc+realloc_none' (kind order, then id)
validate_file("library/policies/x.yaml")  # [] or that file's errors (in the context of its library)
ctx = default_context(strict_sources=True, extra_rows=module_table.index, extra_source_ids=())
```

`to_model_inputs` sorts the keys for the engines:

- `hits.china` goes to `c_A`, together with any China settings in `model_flags`.
- `hits.west` goes to `c_Z`.
- The other `model_flags` go to `cfg_model`, the overrides for the config's `model:` block. A name that is both a config flag and
  a China setting (`sunset`, `cert_scenario`, `hbm_kr_sg`) goes to `cfg_model`; for the per-scenario key, write it under
  `hits.china`.
- A `null` in `hits` or `model_flags` removes the key, with or without a base.

`timing`, `leakage` and `triggers` pass through as written. A migration lane that needs a non-default value maps it to the model's
keys, for example a West `end` to `end_q`. The defaults are the `scenario.*` rows the engines already read.

Tests: `tests/test_library_schema.py`, `tests/test_library_roundtrip.py`. Test fixtures: `tests/fixtures/library/`.
