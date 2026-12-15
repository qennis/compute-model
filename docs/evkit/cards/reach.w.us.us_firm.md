# Definition card: `reach.w.us.us_firm`
Card written 2026-10-22 from `model/reach.py` (`reach` 119-126, `base` 138-149, `FAB_SPECIFIC` 135, `_factor` 152-154, `factors`
157-169), `model/china.py:simulate` (`reach_of` and `bite`, 866-896), `configs/toy.yaml` (model.service_reach q8, line 442;
service_reach_base by_category, 447), `params/china_phase8b_svc.csv:23` and `docs/phase8b/research_targets.csv` (RT-SVC-01).

- **What the model does with it.** Under `model.service_reach q8` (default, S. 4281 scenarios only) the US lever's servicing bite
  (`service:US`, service and repair) is multiplied by a reach factor `f = clip((R - B) / (1 - B), 0, 1)`. `R` is the weighted
  mean of the `us` column's cells over the US set (us_firm, a5_us, us_firm_nonus, third_party, remote), weights
  `reach.w.us.<category>` normalised within the set (`reach.py:119-126`); `B` is the same mean of the `cur` cells, except that
  `us_firm`'s base is 0 on the US lever because today's US-person rule (EAR 744.6) is fab-specific and the US pre-cut shares
  already remove those fabs (`FAB_SPECIFIC`, 135; `base`, 138-149). This row is the US-persons category's weight: AMAT, Lam and KLA
  staff. Its cell is high (`reach.us.us_firm` 0.85 | 0.95 | 1) and its base 0, so a larger weight raises `f`. At every other row's
  central, `f` is 0.621; with this weight at 0.05 it is 0.526, at 0.6 it is 0.744 (computed from the rows and `reach.factors`).
  Unit: relative weight (only ratios to the other `reach.w.us.*` rows matter). Current 0.05 | 0.2 | 0.6, placeholder, grade D.
  Acts at central. It changes nothing under the variant `service_reach_broad` (Q5's rule) or for the other bill texts.
- **Observable.** Share of the servicing of US-produced front-end tools (etch, deposition, process control, ion implant) installed
  at the Chinese-owned fabs the model covers (logic and HBM lines) that is done by US persons employed by US-organised toolmakers.
  Measured as field-service headcount, or as service hours, or (a weaker proxy) as service revenue split by who does the work.
  It is a share within a set, so only its ratio to the other categories' shares matters: Chinese and other non-US staff of US firms'
  China subsidiaries (`reach.w.us.us_firm_nonus`), Chinese third-party servicers (`reach.w.us.third_party`), remote and software
  servicing (`reach.w.us.remote`), and US citizens at A:5 firms (`reach.w.us.a5_us`).
- **Denominator.** All servicing of US-produced tools at the model's Chinese-owned fabs, by the same measure (heads or hours). It
  leaves out the foreign-owned fabs (Samsung Xi'an, SK hynix Wuxi, TSMC Nanjing: weight 0 in the model, `reach.py:28`).
- **As-of.** 2026-27, the model's start (2027Q1). It needs the split under the controls in force today, not before October 2022.
- **Records, most primary first.** US toolmakers' 10-Ks and annual reports (AMAT, Lam, KLA: China revenue, service revenue,
  headcount by region, and statements on US persons withdrawn after October 2022); their China subsidiaries' filings and job
  postings (field engineers by nationality or location); BIS rule texts and FAQs on 744.6 (who counts as a US person); press
  reports of US staff leaving YMTC, CXMT and SMIC sites in 2022-23 (secondary); SEMI and CSIS estimates of China's servicing market
  (secondary).
- **Known traps.** A share of China *revenue* is not a share of servicing *work*, and service revenue at a China subsidiary is mostly
  done by non-US staff, who belong in `us_firm_nonus`. The share before October 2022 overstates today's. The share at the
  advanced-node fabs under 744.6 is near 0 today and is not the population that matters (see below). Installed base by vendor
  (`etch.us_vendor_share`) is a different row.

### For Quinn
- **Population.** The row and RT-SVC-01 say "at Chinese-owned fabs (logic and HBM lines)", but on the US lever `us_firm`'s base is
  0 because the fabs where US persons are already barred are taken out by the pre-cut shares. What the bill's increment then acts
  on is US persons' share of servicing at the *rest* of the fleet, the fabs today's 744.6 does not reach. A record of the
  fleet-wide split mixes the two populations: the share at the fabs already cut is near 0 by law. A researcher needs to know which
  population to measure.
- **Decided (2026-10-23, DECISIONS.md D-HC-09, block NT; docs/hillclimb/readings/NT.md):** a definition correction. The weight is US persons' share of servicing at the fabs today's controls leave serviced (the fleet the US lever's bite acts on), and the other reach.w.us.* rows' notes say the same population. Values unchanged (no evidence to move them).
