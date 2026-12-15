# Definition card: `hbm_metro.sensor_module.omega_q`
Card written 2026-10-22 from `model/china.py:part_specs` (lines 102-129), `_parts` (533, 538-543), `_repairs` (572-574),
`_step_cohort` (577-614), the initial failure rate (1023-1026), `model/bchina.py:_part_static` (1069), `configs/toy.yaml`
(`china.parts` metro_module, 758; `model.repair_mode` cut_dependent, 27) and `params/china_hbm.csv:49-53, 59-62, 107, 153-157`.

- **What the model does with it.** Repair turnaround of the metrology/inspection sensor module (part `metro_module`, slot
  `sensor_module`) of the Western HBM metrology tools: parts failing at step t come back repaired at step t + `omega`, where
  `omega = max(steps(omega_q), 0)` for an age-cohort part (china.py:533; bchina.py:1069; the module's mean life, 1.5 | 3 | 6
  years, is above the 0.5-year consumable threshold). Repairs at t are `r_path[t] * failures[t - omega]` (574), with the
  t=0 failure rate standing in before the history starts (1023-1026); `r_path` is the repair share `r` (0 | 0.25 | 0.9)
  times what a cut on the part's lever leaves (`1 - cut x (1 - r_keep)`, 538-543). Repaired modules reduce the baseline's
  need for new modules (595) and, under a cut, are the supply that survives besides stock and domestic parts. A longer
  turnaround leaves tools down longer after each failure and, since repairs lag the failures of `omega` steps before, sets
  how quickly repair supply follows a rise in failures. Unit: quarters (whole steps). Current 1 | 2 | 6, judgement, no
  evidence row ("Own row (was a shared default)"). It acts at central (`r` central 0.25).
- **Observable.** Time from removal of a failed sensor/optical module of an HBM metrology or inspection tool (KLA, Onto,
  Camtek class) at a Chinese fab to its return as a serviceable spare after repair or refurbishment, in quarters: the
  turnaround of the repair loop actually used (OEM depot, OEM China repair centre, or third party).
- **Denominator.** None (a duration).
- **As-of.** 2027 onward; turnaround with the repair channel in force before a cut (a cut changes how much is repaired,
  through `r_keep`, not the turnaround in the model).
- **Records, most primary first.** OEM service terms and repair-depot disclosures (KLA, Onto, Camtek annual reports and
  10-K/20-F service sections; China repair-centre announcements); Chinese third-party refurbishers' prospectuses and annual
  reports (turnaround for metrology modules, customer lists); fab procurement notices for module repair services (维修服务)
  that state turnaround; export-licence and RMA processing times for repairs sent abroad.
- **Known traps.** Spare-part lead time for a *new* module is not repair turnaround; mean time to repair (MTTR, hours on the
  tool) is not the depot loop; the share of failures repaired is `r`, not this; turnaround for front-end wafer-inspection
  tools may differ from HBM back-end metrology but is the closest analogue.

### For Quinn
- The part is on one lever for the whole group (`hbm_metro.sensor_module.lever` US, no `follow_vendors` in the part spec,
  toy.yaml:758), while the group's tools are split by B21 vendor shares (US 0.45, JP 0.1, the rest on no lever,
  toy.yaml:693): a US cut stops sensor-module imports and repair for every Western metrology tool, Japanese and uncut-vendor
  ones included. This is a model-structure choice, not this row's; noted because evidence on US-only repair loops maps onto
  the part only under that reading.
