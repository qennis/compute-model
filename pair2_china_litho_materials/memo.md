# Pair 2 reconciliation: China lithography + process materials

## Bottom line
China's stock is large and young: ~343 ASML immersion DUV (DUVi) tools, half of them bought in 2024–25. Fabs have proven they will pre-buy even short-life consumables. The binding constraint is therefore the run-past-schedule behaviour of serviced subsystems (light-source chambers ~9–12-month cadence, overlay/CD drift), not the number of tools. That behaviour has never been observed for an advanced DUVi in China, because public evidence shows continuous OEM service to date. The lever is split three ways: Cymer is US, Gigaphoton is JP, and ArF resist is JP and currently uncontrolled. Any buffer estimate is an extrapolation conditioned on Japanese alignment, not a measurement.

## Parameter table
| Item | Stock | Flow / cadence | Substitution ramp | Lever | Status |
|---|---|---|---|---|---|
| DUVi installed base | ~343 tools (~270 1980i); ~half <3 yrs old (P2S-001/002, P2A-001) | Serviced continuously (P2S-071) | Domestic ~5 (2026), ~20 (2027), not qualified; ≈6%/yr of base (P2A-015/017) | NL; US via FDPR | Agreed |
| 7nm-capable domestic DUVi | — | — | Mid-2030s central, early 2030s plausible (P2A-019, P2S-022); UBS 2–5 yrs measures tool volume only (P2S-070) | — | Agreed after P2S-070 downgrade |
| Light-source chamber/modules | Young fleet | Scheduled ~9–12 months (P2A-032, P2A-045) | Domestic 60 W/6 kHz source; chamber life and bandwidth unknown (P2A-033, P2S-021) | US (Cymer) + JP (Gigaphoton), split unknown (P2A-052) | Cadence agreed; margin past schedule disputed |
| Laser gas (Ne/F2) | Storable | ~190 kL/yr per laser (P2A-035) | Domestic | CN | Agreed, weak lever |
| Scanner parts (stages, optics, sensors) | Gray market; ~45 older tools + mature-line donors (P2S-010, 027) | Unknown | One-off retrofits shown (P2S-066) | NL/US/DE | Sustainability disputed |
| Field-service labour | >1,000 China-based customer service engineers (CSEs) (P2S-040/P2A-008) | — | — | People in CN; parts, software, diagnostics abroad | Agreed |
| ArF/ArFi resist | Shelf life 6–12 months (some grades 3–6); stockpiled since late 2025 (P2S-041) | Monthly | 1–5% localized (P2A-021, P2S-069) | JP; unlisted (P2A-055/056) | Agreed |
| KrF resist | Same | Monthly | 10–15% (P2S-069) | JP | Agreed |
| Wafers, blanks, pellicles | Storable for years | Slow | Wafers 0% localized at 7nm (P2S-058, C grade) | JP/KR | Agreed weak |
| CMP, specialty gases | — | Continuous | Substantially local or made on-site (P2S-061/063) | Majors with plants in China | Agreed weak |
| SMIC buffers | Inventory ~177 days of COGS; wafer pre-build +37% (P2A-036/037) | Utilization ~94% | — | — | Agreed; spares split unknown |
| Policy | Revised MATCH drops servicing denial; NDAA vehicle failed Jul 14; earliest cutoff ~mid-2027 (P2S-048/049, P2A-010/011) | | | | Agreed |

## Natural experiments
- **YMTC 2022→2026** (P2S-045/046): expansion froze for ~12 months, then ~3–4 years to a larger footprint with ~50% domestic tools. Limits: NAND is litho-light, the case is confounded with the 2023 NAND slump, and YMTC was never cut off from ASML.
- **ASML US-content spares denial (2024)** (P2S-013): it covered a "limited number" of systems, and SMIC node progress continued (P2S-047). There are no uptime data and the affected tools are unidentified.
- **Dutch licence lapse, end-2024** (P2S-056): never confirmed, so it cannot be used.
- **FT third-party NXT:1980i retrofits** (P2S-066): these show non-OEM teams can do deep work on tools that are still being serviced. They do not show sustainment without OEM service.
- **Russian PAS 5500 spares via China** (P2S-067): an ecosystem for gray-market spares exists, but for 1990s dry tools.
- **Resist**: the 2021 Shin-Etsu KrF pause (P2S-032/P2A-029) is C-grade and single-source. The 2019 Japan→Korea licensing case (P2A-047) shows Japan used delay rather than denial, for about a month. The 2025–26 rumour (P2A-025, P2S-041) never resulted in a cutoff, but it did trigger stockpiling.
- **Counter-lever**: China's Jan 2026 dual-use ban against Japan (P2S-035) is live leverage over the Japanese supplier tier.

None of these cases measures an advanced DUVi running without service.

## Live disputes
1. **Run-past-schedule margin for lasers and scanners.** The skeptic says many months; the advocate says the margin is modest because degradation hits overlay and CD first. *Settles it:* field-reliability data on chamber/line-narrowing module (LNM) drift beyond the PM trigger, or the uptime and overlay history of any of the 2024 US-content-denied systems.
2. **Domestic DUVi ramp to 7nm-capable volume.** *Settles it:* Aishengna overlay and throughput specs, SMIC qualification outcome, and the UBS definition of HVM.
3. **Third-party sustainment of NXT tools.** *Settles it:* China HS 8486.90 imports by origin (spares volume), and whether ex-ASML teams maintain tools rather than only upgrade them.
4. **"Many" vs "some" Japanese parts in domestic DUVi** (P2A-016/040). *Settles it:* the original text in The Information. The Standard's Reuters copy does not mention Japan at all.

## Unknowns, ranked by leverage on the estimate
1. **Degradation curve of an unserviced NXT:1980i** at 7nm multipatterning overlay and CD.
2. **Critical-layer tool demand vs installed base.** *Shared blind spot:* neither side gathered SMIC/Huawei advanced-node wafer starts, or CXMT DRAM/HBM capacity. Without them the cannibalization ratio (donor tools per critical-layer tool) and the effective buffer cannot be computed. HBM is almost absent from both ledgers (only P2S-028).
3. **Cymer/Gigaphoton split in the 1980i fleet.** This determines whether a US-only action reaches roughly half the light sources or most of them.
4. **Japanese action on ArF resist, and upstream inputs.** *Shared blind spot:* neither side examined resin, photoacid generator (PAG) and monomer inputs. These are more storable than formulated resist and set the real ceiling on domestic formulation.
5. **Software, licence-key and remote-diagnostic dependence** of NXT tools and of Cymer OnPulse (P2A-034). *Shared blind spot:* both sides modelled hardware wear only, not lockout or loss of calibration software.
6. **NXT spares stockpile and SMIC raw-material vs spares inventory split.**
7. **RSLaser chamber life and retrofit fit.**

**Further shared biases:**
- Both sides anchor on one advocacy source (CTS) for the stock. Its "acquired" count is not the same as installed and qualified tools, and the "against interest" argument is weaker than claimed, because a large stock also strengthens a pro-ban urgency case.
- German levers (Zeiss lens repair, Trumpf) and Korean levers (blanks, pellicles) are thinly covered.
- Etch and deposition chamber parts and ESCs, which are central to the advocate's weeks-to-months prior, are not in this ledger. Confirm they are covered in another pair.

## Verification results
| Row(s) | Claim | Result |
|---|---|---|
| P2S-001 / P2A-001 / P2A-019 | ~343 DUVi (270/22/6/45); >$13B 1980i spend 2024–25; China share 26%→60–70%; 7nm DUVi mid-2030s | **Confirmed** (CTS, Sept 2026). The text says "over 330"; 343 is the sum of the breakdown. |
| P2A-002 (and P2S-002 by extension) | ~90 (2024) / ~89 (2025) 1980i units | **Mismatch in attribution.** The annual counts are not in CTS's page text, possibly only in a chart. P2S-002's LTN citation is the operative source and was not re-checked. |
| P2A-032 | XLR 1000ix: +20% interval, "single touch per year", 6.75 kHz, 60–90 W | **Confirmed** (Cymer product page). |
| P2S-041 / P2A-026 | TOK: Chinese fabs stockpiling since late 2025, settling 2Q26; KrF/ArF "not yet caught up"; China share flat | **Confirmed** (TOK Q&A, 9 Feb 2026, A16–A17). |
| P2A-055 | METI amendment of 14 Nov 2025 (effective 14 Feb 2026) contains no resist | **Confirmed.** No photoresist item anywhere in the document. |
| P2A-015 | Aishengna ~5 units 2026, ~20 in 2027; SMIC/Hua Hong/CXMT | **Confirmed** (The Standard/Reuters, 28 Jul 2026). Japanese-components detail is not in this source; it rests on Tom's Hardware and Implicator (P2A-016/040). |
| P2A-037 | SMIC 2Q26 inventory $4.361B, COGS $2.245B, 93.7% utilization, 1,096,500 wpm, China 90.2% | **Confirmed.** 177 days of COGS recomputes correctly (176.8). |

Merged ledger: `ledger_combined.csv` (126 rows; P2A-041 dropped as retracted).
