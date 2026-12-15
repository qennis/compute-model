# Proposals from the research handoffs (phase 7, step A.1)

One YAML file per research block (`Q1.yaml` ... `Q7.yaml`; `Q6.yaml` is `research/Q4/Q6/model_handoff.md`) lists every parameter
change its handoff proposes, transcribed from the handoff's own tables and text. `python -m pipeline.evidence.proposals` builds
`evidence/tables/proposals.csv` from them (with each parameter's value in the phase-6 canonical run and its value now), writes the
claims file each block's proposals are ingested from (`<block>_claims.csv`, the claims template, one evidence row per proposal:
the handoff's proposed values, grade and basis, with the claims it cites as `depends_on`), and checks every proposal (well formed,
its cited evidence ids exist, its derivation computes, an adopted proposal's derivation is the parameter's live one).

## Schema of one proposal

```yaml
- id: Q3-P01                       # block, P, two digits, in handoff order
  section: "1. Fleet split"        # the handoff's section heading, verbatim
  param: fleet.etch.ai_fab_share   # the model parameter: an existing row of params/*.csv, or a new name (kind: new)
  kind: existing                   # existing | new | keep (no value change; the handoff adds evidence) | structural (no numeric row)
  current: [0.12, 0.25, 0.40]      # the handoff's "now" column, as it states it (null where it states none)
  proposed: [0.12, 0.30, 0.43]     # low, central, high as numbers; [null, x, null] for a fixed value; central null if none is stated
  alternative: [0.12, 0.25, 0.43]  # the handoff's own fallback (widen-only column, "if one row must stay", ...), when it gives one
  alternative_note: widen-only column
  distribution: range              # as the handoff states it ("triangular", "mixture: ...", "two states", ...), else "range"
  unit: share
  grade: C                         # the handoff's grade for the row; per end where it states them: {low: B, central: B, high: C}
  method: judgement                # the handoff's own word for how the values were reached
  basis: >-                        # the handoff's basis cell, verbatim where possible (numbers never paraphrased)
    ...
  claims: [Q3-I-107, B14-018]      # every evidence id the row cites, ranges expanded (Q7-A-001..009 -> each id); all in evidence.csv
  structure: ""                    # the structural change the row needs, in the handoff's words ("" if none)
  notes: ""                        # per-text values, conditions, anything else the row says
```

Status and adoption are recorded by phase 7 in the same file (`status: proposed | adopted | rejected | deferred`, `reason:`), never
by the transcription. Where an adoption adds parameter rows besides `param` (e.g. a sensitivity row read only under a variant), `rows:`
lists them, so the chain of effects (configs/phase7_changes.yaml) attributes them to the block.
