# Definition card: `etch.service_loss`
Card written 2026-10-22 from `model/china.py:_groups` (service fade 350-507: `table` 396, the subsystem branch 496-500, the single
multiplier 501-506), `model/bchina.py:_groups` (the same, 1019-1041), `configs/toy.yaml` (service_mode decay, line 28; service_fade
subsystems, 296; group `etch` with `subsystems: etch`, 684; china.subsystems.etch, 700; china_soften copula group, 1387-1394; variant
fade_single, 555), `params/china_etch.csv:60-61` and `evidence/tables/derivations.csv` (row etch.service_loss).

- **What the model does with it.** Nothing in the canonical model. Under `model.service_fade subsystems` (default) a group that has
  a subsystem table fades by its subsystems' drift rows (`svc.etch.chamber`, `svc.etch.rf`, `svc.etch.software`: drift_q, recal,
  node_x), and the etch group has one (`subsystems: etch`); `service_loss` is read only in the other branch (china.py:501-506,
  bchina.py:1036-1040), the single multiplier that heads for `service_loss` with time constant `service_tau_q`. It is read under the
  variant `fade_single` (robustness specs) and in older phase configs. Checked: with every other row at central, changing it from
  0.05 to 0.6 leaves the chip stock in scenarios M, M-floor and M-full unchanged. In the canonical run it is drawn (it is a member
  of the `china_soften` copula group, `down`), so its draws carry the group factor's signal. Unit: share of throughput lost at the
  plateau. Current 0.05 | 0.3 | 0.6 (transformation: adopted from evidence rows B13-003-c1 and B5-003-c1), placeholder flag from its
  note's "Own row (was a shared default)".
- **Observable (for the fade_single variant).** The share of a Western etch or deposition tool's throughput (uptime x yield) lost
  once OEM service and repair have been withdrawn long enough for the loss to level off, at Chinese fabs, against the same tools with
  OEM service. Proxies: utilisation and output of fabs whose US tools lost OEM service in October 2022 (YMTC, SMIC South), against
  their own earlier records; disclosed maintenance failures and their cost.
- **Denominator.** Throughput of the same tools with OEM service (baseline uptime x yield).
- **As-of.** The plateau after a cut: 8-20 quarters after service ends.
- **Records, most primary first.** SMIC and Hua Hong quarterly reports (utilisation, output, disclosed equipment incidents); YMTC
  disclosures and bond prospectuses; Lam/AMAT/KLA 10-Ks (service withdrawn); Chinese third-party servicers' filings; broker notes
  (secondary).
- **Known traps.** Fab utilisation mixes demand with capacity. The subsystem drift rows are per quarter, this is a plateau. Tools that
  kept service through local staff are not tools without service.

### For Quinn
- **Inert in the canonical model but ranked 20th by value of information.** The gap list gives it 0.0387 (policy share 0.077, above
  its permutation floor; measured given the china_soften factor), with a variance share of 0.035, yet the canonical model never reads
  it (etch fades by subsystems). The signal can only come from its copula draws (the group factor and correlation) leaking past the
  conditional estimator, or from noise at 1,000 draws. Its sibling `etch.service_tau_q` is unread for the same reason. Suggest the
  value-of-information ranking drop rows the canonical configuration does not read (a "read" check like this one), so research is not
  sent after them. No research campaign should target this row while `service_fade` is `subsystems`.
