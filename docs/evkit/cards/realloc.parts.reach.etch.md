# Definition card: `realloc.parts.reach.etch`
Card written 2026-10-22 from `model/china.py:simulate` (`realloc_policy` 204-211, `_reached` 214-218, `get_r` 941-944, `allocate`
945-1010, the parts channel 993-1002), `configs/toy.yaml` (scenario keys `realloc`, lines 942-954; hbm_vendors b21, 404) and
`params/china_fleet.csv:14-17,29,34`.

- **What the model does with it.** Under `model.fleet_split` (default) the AI subfleet can be topped up from the rest of China's
  fleet when a scenario's reallocation policy reaches beyond the AI fabs (`realloc` floor, full or drawn; not none or mix:
  `pol["far"]`, 993). The parts channel restores AI-line Western etch tools that are down for a part by taking that part from the
  rest's running etch tools: per part slot, what can be restored is `lam x reach x reached(parts) x (1 - s) x n_up x
  realloc.parts.yield` (1001), and each tool restored costs the rest `1 / realloc.parts.yield` running tools (1002), within
  `realloc.parts.ceiling` of the gap. This row is `reach` for the etch group: the share of the rest's running etch tools whose parts
  fit the AI lines' etch tools. `get_r` reads the group's row first, then the chain's, then the common `realloc.parts.reach`
  (0.3 | 0.7 | 1); there is no `b21` row for etch, so this row is read. Slots that are consumables read
  `realloc.consumables.reach` instead (1000). Unit: share of the donor pool. Current 0.05 | 0.3 | 0.7, placeholder (B15: a guess).
  It acts only when the etch group's Western tools are short of parts under a far-reaching policy; one-at-a-time at every other
  central (scenarios M-floor and M-full) it moved nothing, so its value comes from draws where etch parts bind.
- **Observable.** Of the Western etch tools (Lam, AMAT, TEL) running at Chinese fabs outside the AI lines (mature logic, memory,
  power, MEMS), the share whose spare parts (chambers, RF generators, electrostatic chucks, focus rings, valves) are interchangeable
  with those of the etch tools on the AI lines (SMIC advanced logic, CXMT HBM's DRAM front end), by tool count. Proxies: (a) the
  platform mix of the two fleets (Lam Kiyo/Flex, AMAT Centris/Sym3, TEL Tactras) from import records and fab tool lists; (b) parts
  commonality across platforms and generations from vendor parts catalogues; (c) documented cannibalisation of tools at Chinese
  fabs after 2022.
- **Denominator.** The rest's running Western etch tools (the donor pool), by count.
- **As-of.** The cut date (2027Q1 in the model) and the quarters after it.
- **Records, most primary first.** Chinese customs imports of etch tools (HS 8486.20) by origin and year, against the fleet's vintage
  rows; fab tool lists in Chinese tender and award notices (采购/中标) naming platform models; vendor parts catalogues and
  service bulletins (platform-shared parts); Chinese parts suppliers' filings (e.g. 富创精密, 江丰电子) listing compatible
  platforms; broker and SEMI reports on refurbishment and cannibalisation (secondary).
- **Known traps.** Moving whole tools is `realloc.tools.reach`, not parts. Consumables (rings, liners) read
  `realloc.consumables.reach`. Chinese-made replacement parts are domestic supply (other rows), not harvesting. Etch tools at the
  foreign-owned fabs (Samsung Xi'an, SK hynix Wuxi) are not in the donor pool. Scanner parts commonality (B15's NXT:1980i figure)
  is the litho group's row.

### For Quinn
- The row's block is "reallocation", which the hill-climb excludes for now; a card is still needed for when it is included.
