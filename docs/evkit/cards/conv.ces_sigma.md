# Definition card: `conv.ces_sigma`
Card written 2026-10-22 from `model/china.py` (`_ces` 668-675, `_bottleneck` 678-697, the mode read 1019), `model/bchina.py` (1478,
1499-1500, 1813), `configs/toy.yaml` (model.bottleneck_mode min, line 30; robustness.bottleneck_modes [min, ces, yield], 1420),
`runs/p6-8b51de7f305a/config.yaml` (bottleneck_mode min, line 17) and `params/china_conversion.csv:15`.

- **What the model does with it.** Nothing in the canonical model. Chip output from the tool groups' capacities is set by
  `model.bottleneck_mode`: `min` (default and the canonical run's: the weakest group caps output), `ces` (a CES aggregate across the
  HBM steps, across the logic groups, then across the two chains, all with elasticity `conv.ces_sigma`) or `yield`. This row is read
  only under `ces` (china.py:688-691), a structural variant reported in the robustness section (bottleneck_modes) and never averaged
  into the headline. Checked: with every other row at central, changing it from 0.05 to 0.8 leaves the chip stock in scenarios M,
  M-floor and M-full unchanged. Unit: elasticity of substitution between tool groups' capacities (dimensionless). Current
  0.05 | 0.3 | 0.8, placeholder ("No source").
- **Observable (for the ces variant; model-internal).** How far a fab's chip output falls when one tool group's capacity falls and
  the others do not: a shortfall in etch capacity of x% with litho intact cuts output by y%; the elasticity is what links them. No
  record states it. Proxies: (a) fab capacity-planning practice (line balancing: idle capacity in non-bottleneck tool groups, which
  says how far output can rise or hold when one group is short); (b) published fab simulation and queueing studies of output against
  a single tool group's availability; (c) episodes where one tool type was lost (a fire, an earthquake, a tool-specific outage) and
  output was reported. Each maps onto the elasticity only through the CES form: near 0 is Leontief (the `min` rule).
- **Denominator.** None (an elasticity).
- **As-of.** Not time-specific.
- **Records, most primary first.** Fab outage disclosures (Renesas Naka fire 2021, the Kumamoto and Taiwan earthquakes) with the tools
  affected and the output lost; peer-reviewed semiconductor manufacturing studies (IEEE Transactions on Semiconductor Manufacturing)
  on bottleneck tool groups and capacity loss; capacity planning texts (secondary).
- **Known traps.** Substitution between *chips* (domestic for imported) is a different elasticity. Rework and re-routing between tools
  of the same group are inside a group's capacity, not substitution between groups. A firm's output elasticity to total capital is not
  this.

### For Quinn
- **Inert in the canonical model but in the top 60 by value of information.** The gap list ranks it 79th by value of information
  (0.0197; policy share 0.039 above its permutation floor) though the canonical slice runs `bottleneck_mode min` and never reads it: a
  false positive of the permutation noise floor at 1,000 draws (a 95% floor passes about one null parameter in twenty). It should not
  be researched for the headline; suggest the ranking drop rows the canonical configuration does not read. Same finding for
  `etch.service_loss` (rank 20).
