# MATCH buffer-time research: index

Overnight, Oct 8, 2026. Four adversarial pairs: a skeptic (your prior) and an advocate (the convo's advocate). Six rounds: one round of gathering, four swaps, one final. About 510 ledger rows, plus 27 load-bearing rows re-verified against their sources by neutral reconcilers.

**Start with each pair's `memo.md`.** Each pair folder also contains:
- `ledger_combined.csv`: all rows, with a `side` column; retracted rows dropped.
- `final_skeptic.md` and `final_advocate.md`: each side's parameter ranges.
- `debate/`: the six rounds of challenges.

| Pair | Scope |
|---|---|
| 1 | China: non-litho spare parts and subsystems |
| 2 | China: lithography sustainment and process materials |
| 3 | US: grid and power equipment |
| 4 | US: minerals and non-optical components |

## Scenario caveat (affects everything)
The revised MATCH text (Reuters, Apr 16, 2026) keeps license requirements for servicing but drops the **policy of denial**. Its non-litho controls narrow to named fabs, and the NDAA vehicle failed on Jul 14. The agents researched your hypothetical (full US+NL+JP cutoff plus broad Chinese retaliation), which the bill as written does not produce. The earliest plausible cutoff is about mid-2027 (P2).

## Where the pairs converged

**China side (P1, P2)**
- **Stock is large and young.**
  - About 343 ASML immersion tools at Chinese-owned fabs, about half bought in 2024–25 (CTS, verified).
  - SMIC holds about 177 days of inventory against cost of sales and pre-built wafers (+37% in 2025).
  - SMIC held more than 12 months of spares in 2020. No post-2022 spares figure exists in public filings.
- **Fast-cycle chokepoints are narrow and specific.**

  | Chokepoint | Replacement cycle | Who controls supply |
  |---|---|---|
  | 12-inch CVD-SiC etch rings | Weeks | CoorsTek (made in Japan); no qualified domestic supply |
  | Harsh-process pump rebuild parts | 1–6 months | Import-only |
  | ESCs | Replaced every 12–24 months; 6–12 months OEM lead time | ~85% Japanese |
  | Light-source chamber service | Every 9–12 months | Cymer (US) / Gigaphoton (JP); split unknown |
  | ArF resist | Monthly use; 6–12 month shelf life | 1–5% localized; Japanese; **not controlled anywhere** (METI primary) |

  Most consumables by spend (quartz, silicon parts, chamber kits) are already China-made.
- **The levers are mostly not US.** The binding items are mostly Japanese, plus Swiss and European for valves and pumps. Japan currently controls neither parts nor servicing.
- **Natural experiments are all US-only cuts.** YMTC and the AE/RF case show degradation (yield, node lag), not a cliff. The ex-ante "out of NAND by 2024" forecast was badly wrong. **No advanced ASML immersion tool in China has publicly run without OEM service**, so any no-service buffer is an extrapolation.

**US side (P3, P4)**
- **Finished goods.** China's share of finished grid gear is small (about 2% of >100 MVA transformers; ≤6.5% of any grid line), and the US is already cutting it itself (EO 14421, the FCC). Servers are about 2% China-made.
- **Real exposures:**
  - Li-ion cells for battery storage and UPS: about two-thirds Chinese.
  - **Dy/Tb (heavy rare earths):**
    - There is no US stockpile, and China→US flow is already about zero.
    - The control (Ann. 18) is outside the truce.
    - Lynas' 2027 heavy-rare-earth output is 75% pledged to Japan.
  - Sub-tier, i.e. Chinese inputs inside non-Chinese products:
    - Mexican electrical steel (GOES);
    - PCB fabrication (more than half of global value is made in China);
    - MLCCs and GaN chips inside Thai-built power supplies.
- **Calibration point.** The 2025 magnet squeeze bit in **6–8 weeks** (US-bound −93%; Ford line stopped). Data-center gear showed no disruption.
- **Competing gates.** Grid buildout is already gated by non-China constraints:
  - 30–36 month transformer lead times;
  - gas turbines: GE Vernova's 116 GW backlog against ~20 GW/yr of output;
  - interconnection queues longer than 5 years.

  A Chinese cutoff bites mostly where those gates don't bind: onsite storage and UPS.

## Cross-cutting observation (worth testing)
The sharpest levers on both sides are Japanese-adjacent:
- China's hardest-to-replace fab inputs (ESCs, SiC rings, Gigaphoton, ArF resist) are Japanese.
- Japan is also where China is already demonstrating route-specific coercion: Ga/Dy/Tb/Y exports to Japan were zero in June 2026, and there is a dual-use ban.

Full enforcement therefore depends on Tokyo accepting exposure on the exact flows Beijing has already shown it will cut. That bears on your sequencing argument more than any single US number does.

## Policy clock
- **Oct 2025 MOFCOM package** (batteries No. 58, the 0.1% de minimis rule): MOFCOM's Sep 28 readout extends the Kuala Lumpur arrangement to **Jan 10, 2027** (verified). No implementing notice had been issued as of Oct 8. One P3 row still says Nov 10.
- **Ga/Ge/Sb ban to the US:** suspended to **Nov 27, 2026**. The extension is silent on it.
- **Dy/Tb (Ann. 18):** live, not suspended.

## Top unknowns that would move your estimate
1. Degradation curve of an unserviced NXT:1980i at 7nm multipatterning overlay (P2). No public data.
2. Whether TEL and other Japanese vendors have serviced Entity-Listed fabs since 2022. This decides whether YMTC was a US-only cut or close to full enforcement (P1).
3. Spare-parts inventory at SMIC and Hua Hong. The figures sit in the notes of the cninfo annual reports past page 100; the fetch tool cut off before them. **Worth a manual download:** static.cninfo.com.cn/finalpage/2026-04-08/1225084640.PDF
4. How China's 1980i fleet splits between Cymer and Gigaphoton lasers (P2).
5. US battery stock physically on hand (GWh), and realized US cell output in H2 2026 (P3).
6. Dy-grade magnet tonnage in data-center fans, pumps and chillers (P4).

## Verification notes and shared blind spots
- **Corrections found in verification:**
  - P2A-002's annual 1980i counts (~90/89) are not in the CTS text.
  - P3's "battery pipeline lasts ~2 years" is a journalist's framing, not WoodMac.
  - "GE Vernova 2030 slots mostly sold" is not in the cited 8-K.
  - MOFCOM Ann. 2026-34 (Aug 5 drone controls on the US) is missing from the ledgers.
- **Blind spots shared by both sides of a pair:**
  - P1 leans on YMTC (NAND) and has nothing on CXMT/HBM or 7nm parts consumption. Cadences come from Samsung/Edwards, not Chinese fabs.
  - P2 has no critical-layer tool demand, so the cannibalization ratio can't be computed.
  - P3 hasn't split HS 850440 (UPS/PSUs) by origin, assumes gas turbines carry no China exposure (yttrium coatings were on the Apr 2025 list), and doesn't model Chinese cutoff-driven competition for Korean and EU transformer capacity.
  - P4 reads only direct China→US flows, missing Chinese REE inside Japanese and Southeast Asian magnets.
- **Data limits:** search was capped at 200 calls per turn across all agents. The Comtrade API and Census API (no key) were blocked, so most trade-by-origin data is 2023 via TrendEconomy/DataMexico. Pulling 2025 USITC DataWeb by origin yourself would close several disputes.
