# Definition card: `west.tungsten.sub_end_yr`
Card written 2026-10-22 from `model/west.py:_sites` (lines 483-487, 532-542; batched twin `model/bwest.py` lines 568-569, 704-711),
`configs/toy.yaml` (`west_sub_budget limit`, lines 115-119; `west.sites_p3.soften_delayed`, line 813; `phase6.retaliation` TC)
and `params/west.csv:166-181, 252`. Adopted from the kit draft with corrections (tungsten is in `soften_delayed`: the hedge is
removed; effect at central).

- **What the model does with it.** Tungsten (contacts and interconnect in the fabs that make Western chips; WF6 and targets) is
  an input of the hardware layer `chips` (`west_hardware`, default; `essential` 1), cut in TC at `retal.TC.depth`. Planned
  diversification: the Chinese share a cut can reach is `china_share x (1 - sub_cover x ramp(year, sub_start_yr, sub_end_yr,
  0, 1))` (line 483), then reduced by `pre_cut` (0.2 | 0.45 | 0.9). `sub_end_yr` is the year by which the share `sub_cover`
  (0 | 0.5 | 1) of the Chinese share has moved to planned non-Chinese supply, cut or no cut. Start 2027 (no range). Tungsten is
  in `west.sites.soften_delayed`, so under `west_sub_budget limit` (default) planned diversification counts inside the
  recovery limit: until its `soften_full_q` (16 | 28 | 60 quarters) the loss is read on the Chinese share at the cut date
  (`china0`, lines 535-538), so the ramp after the cut date acts only once the limit has passed. Unit: calendar year. Current
  2028 | 2029 | 2033, placeholder. No effect in the baseline (the share is read only under a cut). Drawn in the copula group
  `west_adjust` (`down`).
- **Effect.** Small at central: a one-at-a-time probe (2026-10-22) moved summed West compute by 0 in TC and R4 at both ends.
- **Observable.** The dated path of the non-Chinese share of tungsten supply (APT, oxide, powder and WF6) to the fabs that make
  Western chips, as already-committed projects would move it; the year the planned shift completes. Proxies: dated start-ups
  of non-Chinese mines, APT refineries and WF6 plants with capacity; fab suppliers' qualification dates.
- **Denominator.** Tungsten (contained W) used by those fabs per year, all origins, including Chinese content inside
  non-Chinese WF6 and targets.
- **As-of.** Plans known before the cut date (`scenario.cut_start_q`, central 2027Q3); the year lies in 2027-2035.
- **Records, most primary first.**
  1. Project filings and feasibility studies with production dates (e.g. Almonty Industries, Sangdong mine, Korea); WF6
     makers' capacity announcements (Japanese, Korean and US gas makers).
  2. USGS Mineral Commodity Summaries and Minerals Yearbook; national stockpile and procurement notices (DLA).
  3. Customs data on APT, WF6 and tungsten oxide by origin (UN Comtrade, US Census, Japan, Korea, Taiwan customs).
  4. B11's achieved and announced ratios, to discount announced capacity.
- **Known traps.** Mine output is not APT or WF6 capacity; Chinese concentrate processed in Japan is still Chinese upstream (the
  `node.JP.tungsten` rows). Tungsten for carbide tools dominates demand and is not the fab grade. A response *after* a cut is
  `alpha`, not planned diversification.
