# Definition card: `reach.w.ally.remote`
Card written 2026-10-22 from `model/reach.py` (`cell` 106-116, `reach` 119-126, `base` 138-149, `_factor` 152-154, `factors`
157-169; the table in the module docstring, 12-33), `model/china.py:simulate` (`bite`, 872-896), `configs/toy.yaml`
(model.service_reach q8, line 442; bis_response unspecified, 453), `params/china_phase8b_svc.csv:33` and
`docs/phase8b/research_targets.csv` (RT-SVC-11).

- **What the model does with it.** Under `model.service_reach q8` (default, S. 4281 scenarios only) an allied lever's servicing bite
  (NL, JP, KR, SG) is multiplied by a reach factor `f = clip((R - B) / (1 - B), 0, 1)`, `R` the weighted mean of one column's cells
  over the ally set (us_firm, a5_us, ally_home, ally_china_sub, third_party, remote) with weights `reach.w.ally.<category>`
  normalised within the set, `B` the same mean of today's `cur` cells. The column is `cb` (the bill's 3(c)(3) on allied items)
  where the US imposes the controls (imposed windows, C-B scenarios, after a reimposition), `ca` (the ally's own law) where it is
  certified (`china.py:885-896`). This row is the weight of remote and software servicing using US-origin software. Its cells:
  `reach.cb.remote` 0.8 | 0.95 | 1 against a base `reach.cur.remote` 0.6 | 0.8 | 0.95; in the `ca` column the cell *is* the base
  ("as current", `reach.py:111-112`), so this category adds nothing to `ca`'s increment. A larger weight therefore raises the `cb`
  factor and lowers the `ca` factor. At every other row's central: NL `cb` 0.305, `ca` 0.250; this weight at 0.05 gives 0.288 and
  0.259, at 0.6 gives 0.343 and 0.228 (JP's `ca` 0.179, 0.185 and 0.163) (computed from the rows and `reach.factors`). Unit: relative
  weight (only ratios to the other `reach.w.ally.*` rows matter). Current 0.05 | 0.2 | 0.6, placeholder, grade D. Acts at central.
- **Observable.** Share of the servicing of allied-made front-end tools (ASML, TEL, SCREEN, Kokusai, ASM, Semes and other Dutch,
  Japanese, Korean and Singaporean tools) at the Chinese-owned fabs the model covers that is done remotely or through software and
  firmware that is US-origin or contains US-origin code above de minimis: remote diagnostics, recipe and software updates, fault
  analysis from the vendor's servers. Service hours or service events; headcount does not measure remote work.
- **Denominator.** All servicing of allied-made tools at the model's Chinese-owned fabs, by the same measure, across the six
  categories (on-site US persons, US citizens at A:5 firms, home-country staff, China-subsidiary staff, Chinese third parties,
  remote). Foreign-owned fabs are left out (weight 0).
- **As-of.** 2026-27, the model's start (2027Q1), under the controls in force today.
- **Records, most primary first.** Toolmakers' annual reports and service-contract descriptions (ASML's installed-base management
  and remote-connectivity offerings, TEL's TELeMetrics-type remote services, their China service revenue); BIS de minimis and
  software rules (EAR 734.4, 734.9) and any ruling on remote servicing; Dutch and Japanese licence conditions on remote access to
  tools in China; Chinese fabs' tenders for remote-diagnostic or software-update services; SEMI E-series standards on equipment
  remote access (EDA/Interface A) to say what can be done remotely (secondary for the share).
- **Known traps.** "Remote" servicing of US-made tools is `reach.w.us.remote`, a separate row. Software that is allied-origin with no
  US content is not this category's reach, though it is remote. Software *licence* revenue is not servicing work. A count of
  connected tools is not a share of servicing.

### For Quinn
- **Category definition.** The row defines the category as remote servicing *using US-origin software*, while the weight is a share
  of all servicing. If part of allied tools' remote servicing uses no US-origin software, it belongs nowhere in the set, and the
  weights then describe a pie that is not the whole: say whether the category is "all remote and software servicing" (with the
  cells averaging over US and non-US software) or only the US-origin part (and where the rest goes).
- **Decided (2026-10-23, DECISIONS.md D-HC-09, block NT; docs/hillclimb/readings/NT.md):** a definition correction. The category stays US-origin software (as Q8's cells read it); remote servicing with no US-origin content is counted in the category of the servicer who delivers it (mostly ally_home, whose note now says so), so the set covers all servicing. Values unchanged.
