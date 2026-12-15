# configs/

Model settings and scenario definitions (YAML), read by `model.run`.

| File | What |
|---|---|
| `toy.yaml` | the canonical config (variants, scenarios, steps' settings); **run-hash input** |
| `smic.yaml`, `ymtc.yaml` | the SMIC and YMTC backtests' configs (`smic.yaml` is a SMIC-id input) |
| `phase7_changes.yaml`, `phase8_changes.yaml`, `phase8b_changes.yaml` | the parameter rows each change moves (the paired chains of effects) |
| `corpus_firms.yaml`, `corpus_ir_west.yaml`, `lightsrc.yaml` | the document corpus's firm lists and sources |

Editing `toy.yaml` or `smic.yaml`, comments included, changes the run id (`workflow/README.md`).
