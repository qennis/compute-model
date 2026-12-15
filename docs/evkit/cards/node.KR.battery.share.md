# Definition card: `node.KR.battery.share`
Card written 2026-10-22 from `model/west.py:simulate` (allied supplier nodes 408-423, the node loss 501-519), `model/bwest.py`
(532-536, 575), `configs/toy.yaml` (model.west_nodes true, line 276; west.nodes [JP, KR, TW, EU, SEA], 771; the phase-6 retaliation
sets, 1207-1219; the headline pairs, 1221), `params/west.csv:18,344-345` and `params/scenario.csv:31-34`. Adopted from the kit's draft (docs/cards in
MATCH_ingest), checked against the current code; the draft's line references and its account of which cuts reach the node are
corrected.

- **What the model does with it.** Under `model.west_nodes` (default) node KR's exposure for cells is `share x upstream`
  (`west.py:417`; `node.KR.battery.upstream` 0.66 | 0.8 | 0.93, the graphite anode feed). When KR's Chinese upstream is cut, the West
  loses `share x upstream x max(node:KR, cascade x direct cut on cells) x node_buffer` of its **non-Chinese** cell supply (507),
  times `1 - design_out` after the design lag (508-509), times the non-Chinese share of the market (`1 - west.battery.china_share`,
  511) to put it on the whole market (517, 519). No retaliation set has a `node:KR` key, so the node is reached only through
  `cascade` with a direct cut on cells: TC and TCf (truce collapse, held or eased by the fold: battery at `retal.TC.depth`,
  cascade 1.0; the retaliation of every headline pair, `phase6.report.headline`) and R2w (battery at `retal.R2.depth`, cascade `retal.cascade` 0 | 0.5 | 1); TC6 and R2w6 set battery to
  0 and so leave it alone. `node_buffer` is 0 for `node.stock_q` quarters, then falls to `1 - node.soften_ceiling` over
  `node.soften_full_q` (423). Rerouting and the recovery limit do not soften this loss; outbidding, the UPS alternative
  (`west.battery.site_alt`), redesign and stocks do. Cells serve site UPS and solar-plus-storage power. Unit: share. Current
  0.3 | 0.6 | 0.8, placeholder. Acts at central in TC and R2w.
- **Observable.** Share of the West's (US first) non-Chinese lithium-ion cell supply for stationary storage and UPS that comes from
  Korean- and Japanese-owned cell makers (LG Energy Solution, Samsung SDI, SK On, Panasonic and others), wherever the cells are made,
  by GWh in a year.
- **Denominator.** All non-Chinese cell supply to the same uses (stationary storage and data-centre UPS, West): total cell supply less
  the Chinese share counted in `west.battery.china_share`. Say whether Chinese-owned plants outside China, and Korean or Japanese
  plants in the US, are counted by owner or by location; the upstream exposure follows the maker's anode supply chain, so ownership
  is the closer match.
- **As-of.** Around the cut (2027Q1 in the model); the share is moving fast (US LFP/ESS lines starting 2025-27), so date every figure.
- **Records, most primary first.** Cell makers' annual reports and earnings calls (ESS revenue and GWh by region; US plant start-ups
  for LFP/ESS lines); US customs (Census, USITC DataWeb) for HTS 8507.60 by origin, and Korean and Japanese export statistics, by end
  use where possible; EIA battery storage installation data for the denominator; integrator procurement and supply contracts (Tesla
  Energy, Fluence; UPS makers Vertiv, Schneider Electric, Eaton) naming cell suppliers; analysts (Benchmark Mineral Intelligence,
  BloombergNEF, Wood Mackenzie; secondary, state the method).
- **Known traps.** EV cell share is not stationary/UPS share. Share of *all* cells (Chinese included) is not share of *non-Chinese*
  cells. Cells assembled in Korea or Japan from Chinese-made cathodes or anodes are this node (the exposure is in `upstream`), not
  Chinese supply. Lead-acid UPS batteries are the separate `site_alt`, not cells.

### For Quinn
- **Two nodes in one row.** The row is "Korean **and Japanese** cell makers" under node KR, and there is no `node.JP.battery` row. So
  R3 (`node:JP`, the Japan-targeted cut) does not reach Japanese cell makers. Today it matters only through `cascade`, which treats
  both alike, but a research record split by country will have to be summed for this row.
- **Decided (2026-10-23, DECISIONS.md D-HC-09, block NT; docs/hillclimb/readings/NT.md):** a definition correction, no model change: the row is Korean and Japanese makers together; the decision pairs reach the node only through cascade, where the merge changes nothing, and R3 (no decision pair) misses Japanese makers' part, small for storage cells (P3A-055). Values unchanged.
