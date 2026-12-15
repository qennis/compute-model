# Pair 1 reconciliation: China, non-litho tool parts and subsystems

## Bottom line
The data supports a part-by-part buffer rather than a single fleet-level one. Most consumables by spend (quartz, Si electrodes and rings, mechanical parts) are already domestic or China-made. The binding items are a short list of fast-cycle or depot-dependent parts with no qualified domestic supply: 12in CVD-SiC etch rings, harsh-duty pump rebuild parts, ESCs, and RF generators.

Two things drive that result:
- **Stocks are almost unmeasured.** The only hard figure is SMIC's ">12 months" in 2020.
- **The levers sit mostly in Japan and Switzerland.** Japan controls neither parts nor servicing, so every natural experiment so far is a US-only cut. Each shows degradation (yield and node lag), not a cliff, and none tests the full-enforcement scenario.

## Parameter table

| Item | Stock | Flow / cadence | Substitution ramp | Lever | Status |
|---|---|---|---|---|---|
| Si focus rings/electrodes | Unmeasured | 10–12 d (Samsung 2022; P1A-017, C) | 神工 Si parts +100% in 2025 (P1S-022) | CN largely | Agreed |
| CVD-SiC etch rings | Unmeasured | 15–20 d (P1S-045, C) | No qualified domestic 12in etch ring; 志橙 makes epi/MOCVD parts only (P1S-060) | CoorsTek (US HQ, Japan plants; P1S-053), AGC (JP) | Agreed |
| ESCs | Unmeasured; refurbishment roughly doubles stock (P1A-049/050, C) | 12–24 mo life; OEM lead time 6–12 mo (P1A-049) | 珂玛 >10 cumulative units by end-2024 (P1A-039); Naura captive ESCs for Lam tools (P1S-008); qualification 2–3 yr (P1A-008) | JP: 84.7% of production (P1A-007) | Agreed |
| RF generators | Unmeasured | MTBF unknown; depot repair (P1A-057) | <12% domestic in 2024, from 1–5% (P1A-010, P1S-005); 恒运昌 3.4x in 2 yr, >100% utilization (P1S-006); AE displaced (P1S-042) | US (MKS, AE); CH/DE (Comet, Trumpf) | Agreed |
| Dry pumps | Parts pipeline ≈ one lead time, 2–4 mo (P1S-052, inference) | Harsh ALD/CVD 1–6 mo (P1A-059); general etch unknown; clean duty years | <10% installed base, ~13% new flow (P1A-052/025); rotors and end caps import-only; qualification 1–2 yr (P1S-051) | UK/SE, JP, DE | Agreed |
| Valves | Low wear | China valve service ~CHF 60M/yr, derived (P1S-043) | <1% (2021Q1); VAT CEO: "replacing a supplier, you can do" (P1A-020) | CH | Agreed |
| MFC, O-rings, gauges | Unmeasured | — | 2021Q1 baseline only: 1–5%, <1%, <1% (P1A-021) | JP/US | Agreed (stale) |
| Quartz, mechanical parts | — | Wet-clean kits weekly to monthly (P1A-051) | 菲利华 OEM-certified, +35% (P1S-023); 富创 ~50%/yr (P1A-013) | CN; Ferrotec China plants | Agreed |
| Total spares | >12 mo at SMIC in 2020 (P1A-018); post-2022 only qualitative (P1S-050) | ~$1.9bn/yr fab-direct (P1S-037) + OEM channel ≈ $3–5bn/yr | — | Mixed | Agreed (soft) |
| HS 8486.90 imports | — | $7.02bn (2021) → $4.59bn (2023) → $5.74bn (2025) (P1S-027) | — | JP ~30% of SME origin (P1S-034) | Agreed, 8486.90 only |
| Whole-tool localization | — | — | 13.6% / 23% / 35% depending on definition; advanced lines exempt from the 50% rule (P1A-038, P1S-013, P1S-012, P1S-018) | — | Agreed |

The $3–5bn/yr total rests partly on P1A-046, which was downgraded. Lam says China's service share is below its systems share (P1A-056), so treat $3bn as nearer the central case.

## Natural experiments
**YMTC (Dec 2022 Entity List).**
- Fabs 1–2 run at 200k wpm with an 11.8% NAND share in 2025 (UBS; P1A-016).
- Overall tools are ~45% domestic, and Lam tools are still in use two years on (P1S-049).
- The cost appeared as defects, yield loss and slower node cadence (P1S-041/049/061). Naura reverse-engineered Lam ESCs (P1S-008).
- TrendForce's ex-ante call that YMTC "could be out of 3D NAND by 2024" was badly wrong (P1A-061).

**SMIC.**
- A Q1 2025 maintenance and validation incident cost about one quarter (P1A-034).
- The year still closed at 93.5% utilization (P1A-036).
- The idle-tool reports are unsourced (P1A-035, C).

**AE 10-K.** A US-only RF lever leaked to non-US vendors within about 3 years (P1S-042).

**Limits.**
- Every case is a US-persons cut. TEL, ASML and other non-US service likely continued (P1A-044/060), and TEL's status at Entity-Listed fabs is unknown.
- YMTC is NAND. NAND is etch- and deposition-heavy but has looser overlay and defect budgets than 7nm logic or HBM.
- State demand support and capacity pre-builds hide yield costs: SMIC's finished-wafer inventory rose 36.8% (P1S-057).

## Live disputes
1. **How much a US-only cut understates full enforcement.** This would be settled by TEL, Ebara and NGK service and parts shipments to YMTC and SMIC since 2022. Sources: TEL Field Solutions revenue by region, or Japanese customs HS 8486.90/8414 exports to China by month.
2. **Whether the 2021 import peak was spares stockpiling.** This would be settled by Comtrade for HS 8414.90, 8481.90, 9026, 6909 and 7020 over 2017–25, by origin. The 8486.90 trough-to-2025 path is a base, not a test.

## Unknowns ranked by leverage on the estimate
1. **Current spares on hand.** SMIC and Hua Hong 备品备件 balances sit in their annual-report notes. Either agent could pull them with a PDF parser rather than WebFetch. This is the stock term for every item.
2. **TEL and Japanese service status.** This decides whether the YMTC/SMIC evidence is a lower or upper bound.
3. **Consumption of SiC rings and harsh-duty pumps at Chinese 7nm and DRAM lines, and whether domestic 12in SiC rings qualify.** These are the fastest clocks with no domestic substitute.
4. **Domestic ESC refurbishment capacity.** It roughly doubles the effective ESC stock.
5. **RF MTBF and domestic depot repair.**
6. **Idle tools available for cannibalization.** P1A-033 counts DUV tools only.

## Shared blind spots
- **Wrong process proxy.** Both sides anchor on NAND (YMTC). Neither gathered anything on CXMT, HBM or 7nm-logic consumption intensity. DUV multipatterning at 7nm raises the number of etch and deposition passes per wafer, and so parts burn, relative to the cadences logged.
- **Non-Chinese cadences.** Every cadence comes from Samsung or Edwards (Japan) contexts from 2015–22. None is measured at a Chinese fab.
- **One upstream dataset.** All category localization tables trace to a single ~2021 芯谋 dataset (P1S-038). Most market shares come from QYResearch or Frost & Sullivan, relayed by Chinese brokers.
- **Outcome metric.** Both read output and utilization as health, but substitution shows up first in yield and node cadence, which neither could measure.
- **Scope drift.** P1A-031 reports that the revised MATCH text narrows non-litho controls to named fabs. If so, the cut-off set is a few fabs that can draw on China's unrestricted fleet for parts and engineers, which lengthens the buffer. Neither final memo prices this in.

## Verification results
| Row | Claim | Result |
|---|---|---|
| P1S-027 | HS 8486.90 imports $7.02bn (2021), $5.74bn (2025) | **Confirmed** (Comtrade API: 7,018,755,540; 5,737,816,405). 2022–24 values not re-fetched because of a 429 rate limit. |
| P1A-059 | Harsh-pump service 1 to 4–6 mo; failures at 457 h and 1,200 h | **Confirmed**, with nuance: the source states the original interval as "one to up to six months", not "~1 month". The date (~Feb 2015) is inferred from the URL. |
| P1A-018 | SMIC bought >1 yr of consumable parts; central shared warehouse | **Confirmed** (KrASIA, 30 Sep 2020). |
| P1A-016 / P1S-039 | 200k wpm, 11.8% share (UBS), ~45% domestic, Phase 3 50k wpm by 2027 | **Confirmed** (Tom's Hardware, 14 Apr 2026). |
| P1A-010 / P1S-005 | RF localization <12% (2024); 恒运昌 6.1% / 3.8%; Piotech 63.13% of 恒运昌 revenue | **Confirmed.** The article date is not shown; it is ~27 Oct 2025 by image path, so the ledger's "2025-06" as_of on P1S-006 is a different article. |
| P1A-007 / P1S-020 | ESC $1.327bn; top-5 75.98%; Japan 84.68% of production; China $108M; qualification 2–3 yr | **Confirmed.** The report itself is undated; the 2026-08 date comes from the URL. |
| P1S-042 / P1A-023 | AE: Chinese customers replaced AE with non-US competitors; Zhongshan manufacturing ceased Q2 2025 | **Confirmed**, verbatim. |

Merged ledger: `ledger_combined.csv` (125 rows; P1A-022 retracted and dropped).
