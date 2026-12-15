# Definition card: `hbm_bond.tau_D_rel`
Card written 2026-10-22 from `model/china.py:_groups` (lines 286, 309, 315-319, 344, 509, 515), `_raw` (630-632), the
reallocation (949-1011), the fleet's start (1018, 1396), `model/bchina.py:_groups` (1043, 1047), `configs/toy.yaml`
(`china.groups.hbm_bond`, 690-691; `model.hbm_vendors` b21, 404; `hbm_kr_sg`, 411) and `params/china_hbm.csv:3-8, 14, 17-18`.

- **What the model does with it.** Throughput of one domestic die bonder (TC bonder) at China's HBM lines relative to one
  Western bonder: `tau_D = tau_W * tau_D_rel` (china.py:509; bchina.py:1043), where `tau_W` is set so the Western fleet
  working at t=0 gives the group's capacity (`hbm_bond.headroom` x `hbm.headroom` x chain units, 309). Group throughput is
  `(U_W * tau_W * fade + U_D * tau_D) * gain` (632): domestic tools never fade from lost service and carry no modelled
  parts, so this ratio is their only penalty. The domestic fleet starts at 0 at 2027Q1 (1018) and grows from deliveries
  `a0 + alpha_tool * lagged(lost imports, delta_tool_q)` (344): `a0` is `A_rel_start` (0 | 0.02 | 0.3) rising to
  `A_rel_end` (0.05 | 0.3 | 1) times the baseline bonder imports over `A_ramp_q` (316-319), `alpha_tool` 0 | 0.6 | 1,
  `delta_tool_q` 2 | 8 | 16; each counts after `qual_lag_q` (1 | 6 | 12) (515, 1396). In the reallocation a domestic bonder
  counts as `tau_D_rel` Western-bonder equivalents (962, 1011). No flag; always read. Unit: ratio. Current 0.2 | 0.5 | 1,
  judgement, no evidence row (note: "Placeholder; own row so Morris reports it separately"). It acts at central in every run
  (baseline deliveries are positive from 2027Q1), and more under cuts of the bonders' vendor levers (b21 shares, with KR and
  SG under `hbm_kr_sg`).
- **Observable.** Good-wafer (good-stack) output per installed domestic thermocompression bonder at China's HBM lines,
  relative to a Hanmi/ASMPT-class TC bonder on the same HBM generation and stack height, both with normal service:
  units per hour x availability x bonding yield (1 - extra rework/scrap).
- **Denominator.** The same quantity for a serviced Western (Korean, Singaporean, Japanese or US) TC bonder on the same
  step and product.
- **As-of.** 2027-2035, tools as delivered over that period (later tool generations may differ).
- **Records, most primary first.** Domestic bonder makers' prospectuses, annual reports and exchange inquiry responses
  (the Chinese TC-bonder entrants; names to be established by the campaign, not assumed here) giving UPH, placement accuracy, uptime, customer
  acceptance and repeat orders; CXMT/Tongfu/JCET packaging-line procurement notices specifying throughput or accuracy;
  Hanmi/ASMPT investor materials (UPH of their TC bonders, the denominator); conference papers comparing tools (IEEE ECTC,
  SEMICON China); analyst notes (secondary).
- **Known traps.** Placement accuracy or spec-sheet UPH alone is not production throughput; uptime alone is not throughput;
  a domestic *share of capacity* is the product of domestic tool count and this ratio, not this ratio; bonders for
  ordinary flip-chip or for logic advanced packaging are a different product; hybrid bonding is not modelled; a
  comparison against Western bonders already degraded by lost service is the wrong denominator (fade is modelled
  separately).

### For Quinn
- Only the product (domestic deliveries x `tau_D_rel`) reaches capacity, so it is collinear with `A_rel_start`,
  `A_rel_end`, `alpha_tool` and `qual_lag_q`; a record of a domestic share of bonding capacity measures the product.
- It absorbs every domestic penalty the model omits (parts, yield, no fade); a yield gap of domestic bonders would belong
  here, not in a separate row.
- The domestic fleet starts at 0 at 2027Q1 (china.py:1018): domestic bonders already installed by then are counted, if
  at all, inside `hbm_bond.N_W0` at Western throughput, so `tau_D_rel` applies only to deliveries from 2027Q1.
- **Decided (2026-10-23, DECISIONS.md D-HC-09, block NT; docs/hillclimb/readings/NT.md):** a definition correction: the note now defines the ratio, says it carries the penalties the model leaves out and applies to deliveries from 2027Q1, and that a capacity-share record measures the product with the delivery rows. No model change: the collinearity is a property of what can be measured, not a disagreement between the code and the quantity. Values unchanged.
