# Mirror analysis: first pass

Set up 8 October 2026. This is a working note, not yet part of `REPORT.md`. Script: `scripts/mirror.py`. Outputs: `out/mirror_di.csv` (every pair and window), `out/mirror_monthly.csv`, `out/mirror_pairs.png`.

## Method

Taken from the gallium project (`phase11_common.py`):

- **Discrepancy index** DI = (M − X) / (M + X), where M is the importer's figure for a flow and X is the exporter's figure for the same flow. It runs from −1 to +1.
  - Near 0: the two ledgers agree. A gap of +0.03 to +0.05 is normal, because imports are valued with freight and insurance and exports without.
  - Above 0: the importer records more than the exporter books to that destination.
  - Below 0: the exporter records more than the importer attributes to that origin.
- **Confidence intervals** from a moving-block bootstrap (3-month blocks, 2,000 draws), which tolerates the two sides booking the same shipment in different months.
- **Shift test**: the bootstrap distribution of the change in DI between consecutive windows.

Windows for China's imports: W1 Jan 2019–Sep 2022; W2 Oct 2022–Sep 2023; W3 Oct 2023–Dec 2024; W4 Jan 2025 onward. For China's exports: before April 2025; April–July 2025; August 2025 onward.

China's side is Comtrade to December 2024 and the China customs files from January 2025. A 2025–26 month is used only when those files cover every 8-digit line under the heading.

**One difference from the gallium case matters throughout.** China records imports by country of origin; exporters record exports by destination. A US-made part shipped from a Singapore warehouse is "US origin" to China and a Singapore export to Singapore. So a non-zero DI here usually means routing, not a ledger going dark. What carries information is a *change* in DI across a control date.

## What the first pass shows

Value basis, China's imports against the partner's exports:

| Flow | Partner | W1 | W2 | W3 | W4 | Shift W3→W4 (95% interval) |
|---|---|---|---|---|---|---|
| Fab machines 8486.20 | Japan | +0.02 | +0.02 | −0.03 | +0.01 | +0.03 |
| | US | −0.19 | −0.10 | −0.07 | **+0.16** | **+0.23**, share of draws positive 1.00 |
| | Netherlands | +0.10 | +0.05 | +0.01 | **+0.13** | **+0.12**, share positive 0.98 |
| | Korea | −0.05 | +0.06 | +0.07 | +0.16 | +0.09, share positive 0.90 |
| | Singapore | −0.14 | −0.19 | −0.28 | −0.24 | +0.04 |
| | Malaysia | +0.91 | +0.96 | +0.96 | +0.99 | +0.02 |
| SME parts 8486.90 | Japan | −0.05 | −0.11 | −0.06 | +0.01 | +0.06 |
| | US | +0.48 | +0.23 | +0.41 | +0.30 | −0.11 |
| | Korea | +0.19 | 0.00 | −0.04 | −0.01 | +0.03 |
| | Malaysia | +0.17 | +0.02 | −0.31 | −0.42 | −0.11 |
| Photo chemicals 3707.90 | Japan | +0.08 | +0.16 | +0.15 | +0.14 | 0.00 |
| Vacuum pumps 8414.10 | Japan | +0.19 | +0.15 | +0.13 | +0.14 | +0.01 |

1. **Japan's ledger and China's agree on tools and parts in every window.** DI stays within ±0.11 and does not move at any control date. Japanese data can be used as a stand-in for China's where China's is missing.
2. **US-origin tools: a divergence opened in 2025.** Through 2024 the US reported exporting more tools to China than China recorded as US-origin (DI −0.07 to −0.19). From January 2025 China records 39% more US-origin tools than the US reports shipping to China ($2.77B against $2.00B over 17 months). From mid-2025 US-reported exports run at about $40M a month while China records $100–150M. US-origin machines are reaching China without being booked as US exports to China.
3. **Dutch-origin tools: the same pattern, later and smaller.** DI was +0.01 in W3 and is +0.13 in W4. The gap is concentrated in 2026: China records $4.5B of Dutch-origin lithography machines in January–August, the Netherlands $1.9B of exports in January–July.
4. **Malaysia is a one-sided ledger.** China has recorded $5.2B of Malaysian-origin fab machines since January 2025; Malaysia reports $36M of exports to China under the same heading. This has been true since 2019 and has grown with the volume. Either Malaysian-made tools leave under another code or free-zone regime, or they are not booked to China at all. Malaysian export data is useless for tracking tools.
5. **Singapore runs the other way.** Singapore reports more tool exports to China than China attributes to Singapore origin (DI −0.14 to −0.28), which is what re-exports of US-origin tools from Singapore would look like. Points 2 and 5 together suggest the US-to-China tool flow moved from direct shipment to third-country shipment, not that it stopped.
6. **US-origin parts were always mostly routed.** China has recorded 1.5 to 2.8 times as much US-origin parts value as the US reports exporting to China, in every window. The US export ledger captures a minority of US-origin parts reaching China, so US export data understates what a US parts cutoff would have to stop.
7. **Photoresist and pumps show a steady gap and no shift.** China records about 30% more Japanese photo chemicals than Japan reports exporting (by weight and by value) in every window. A stable gap of that size is routing through third countries or bonded zones, not a response to controls.

China's exports against the partner's imports:

| Flow | Partner | Before Apr 2025 | Apr–Jul 2025 | Aug 2025 onward |
|---|---|---|---|---|
| Magnets 8505.11, value | US | −0.07 | 0.00 | −0.04 |
| Magnets 8505.11, weight | US | +0.22 | +0.29 | +0.43 |
| PCBs 8534, value | US | +0.04 | −0.02 | −0.01 |
| | Mexico | +0.50 | +0.44 | +0.39 |
| | Thailand | +0.30 | +0.20 | +0.20 |
| MLCCs 8532.24, value | US | +0.89 | +0.79 | +0.64 |
| | Mexico | +0.76 | +0.77 | +0.80 |

8. **Magnets to the US: the two ledgers agree by value and did so through the April 2025 shock.** There is no sign in value terms of Chinese magnets reaching the US unrecorded on China's side. The weight series disagrees (the US records far more kilograms than China) and the gap widens after the shock. I do not trust that comparison yet: the US weight covers all of 8505.11 including heavy ferrite magnets, and the two sides may not measure the same thing. It needs to be redone on the sintered-NdFeB line alone.
9. **Mexico records two to three times the Chinese PCBs that China records sending there**, in every window. Mexico counts by origin, so boards routed through the US or Hong Kong appear only on Mexico's side. China's export data understates Chinese content going into Mexican assembly.
10. **MLCCs to the US are badly mismatched** (US records 5 to 16 times China's figure). This lines up with the 2024 outlier already flagged in the main report and makes the US MLCC-from-China series unreliable in both directions.

## Limits of this pass

- **November–December 2025 are missing on China's side for the 44 lines in the latest download.** The export hit the portal's 10,000-row cap; the 2025 file ends partway through November. Those two months are excluded for headings that need those lines (8486.20 and most consumable groups). One more download fixes it.
- Korea ends in December 2025 and Singapore in March 2026, so their W4 windows are shorter.
- Taiwan cannot be mirrored (not a reporter).
- The shift test treats the windows as independent samples. With 12–20 months per window the intervals are wide; only points 2 and 3 clear them.
- Nothing here identifies *which* third countries carry the routed US and Dutch tools. That needs the partner breakdown of US and Dutch exports of 8486.20 to all destinations, which has not been pulled.

## Next steps

1. Pull US, Dutch, Japanese and Singaporean exports of 8486.20 and 8486.90 to **all** destinations, to see where the tools that no longer go to China directly are being sent (Singapore, Malaysia, Korea, Taiwan, Hong Kong).
2. Redo the magnet weight comparison on matched lines: US 8505.11.0070 against China 8505.1110.
3. Add the entrepôt adjustment the gallium project used (drop or net out Hong Kong and Singapore re-exports) and report DI with and without it.
4. Add a placebo, as indium was for gallium: an uncontrolled machinery heading from the same exporters (for example 8479 or 8456) to show whether the 2025 US divergence is specific to fab tools.

## v2 sanity check (corpus agent TR, 2026-10-26)

The v2 pull replaces the Comtrade mirror for Japan, the US, the Netherlands and Germany with each country's own national source: e-Stat, Census exports and Comext. It adds Hong Kong as a destination and covers 2023–2025, with China's 2025 figures taken from GACC. The table is `clean_v2/mirror_8486_check.csv` (script `scripts/compare_v2.py`). The value-basis DI reproduces the first pass:

- **8486.20.** Japan stays within ±0.03 and the Netherlands within −0.01 to +0.08. The US moves from −0.12 (2023) to +0.07 (2025). Singapore stays at −0.20 to −0.28, and Malaysia's ledger remains one-sided (+0.96 to +0.98).
- **8486.90.** The US runs at +0.33 to +0.38 (China records about twice what the US reports). Japan goes from −0.10 to +0.06, and the Netherlands sits at −0.17 to −0.23.
- **Hong Kong.** Exports of 8486.20 to Hong Kong are material only for Singapore: $0.7–1.1B a year.
