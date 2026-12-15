# Campaign brief: idle and warehoused tools at China's AI fabs (c16-idle)

Chosen by the lead after D-HC-36: the live spec idle_tools moves the headline from 10.5 to 5.6 months at 16 quarters, and the gap
between its two readings (net 5.6, net_ai 9.7) is idle tools on the AI fabs' non-AI lines, which no record measures. Rows (values
in params/; derivations in evidence/tables/derivations.csv; mechanism in docs/hillclimb/readings/IT.md and model/china.py's idle
pool under model.idle_tools):

- `idle.logic.share` (0 | 0.2 | 0.55): installed scanners and tracks idle at China's AI logic fabs (SMIC's advanced fabs, the
  Huawei-linked fabs) at t=0, as a share of the fleet; the model nets it against its own slack at t=0. Observable: line-level or
  fab-level utilisation of SMIC's and the Huawei-linked fabs' non-AI (mature, phone-chip) lines 2024-2026; reports of underused
  advanced capacity (e.g. 7 nm lines waiting on demand or yield); SMIC's 12-inch utilisation by fab where disclosed.
- `idle.etch.share` (0 | 0.05 | 0.25): the same for etch tools.
- `idle.warehoused.share` (0 | 0 | 0.1): tools bought and not installed (stockpiled ahead of controls), as a share of the fleet.
  Observable: reports of tools in warehouses or awaiting installation at Chinese fabs 2023-2026 (Bloomberg, Reuters, Nikkei, SEMI,
  analysts; Chinese press: 设备 囤货 未安装 闲置), the gap between cumulative imports and installed counts for a tool class at a
  named fab, fab construction schedules (SwaySure 昇维旭, PST 鹏新旭, SiCarrier-linked fabs, SMIC Beijing/Shenzhen/Shanghai new
  fabs) with tools delivered before the buildings were ready.
- the quarters needed to run an AI flow on tools from a non-AI line (no row; elicitation T69): records of line conversions at a
  named Chinese fab (e.g. mature-to-advanced, DDR4-to-DDR5), with dates.
Campaigns c4-realloc and c8-stock, blocks IT and AR4 and research/Q3 touched these: read their notes and readings first. Note
(IT.md): CTS's 343 immersion scanners are cumulative imports, not installed counts; SMIC's company utilisation (95.7% 2025Q3-Q4)
and CXMT's (87-96%) are already in the record.
