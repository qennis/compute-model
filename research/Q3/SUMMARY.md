# Q3 summary: China's AI-relevant fabs, what's in them, and how fast production can shift to AI chips

2026-10-15. Two teams, each three Sonnet researchers and one Opus verifier, over two rounds; every source re-opened by a verifier; an independent check (`work/CHECK.md`) and corrections after it. **204 verified claims** (A 113, B 9, C 77, D 5; 101 accepted as found, 103 corrected, 1 rejected) in `claims.csv`. Deliverables: `fabs.csv` (50 rows), `tools_by_fab.csv` (104), `idle_tools.csv` (35), `fleet_split.md`, `reallocation.csv`/`.md`, `model_handoff.md`, `interview_questions.md`, `LOG.md`.

## The main finding
**Public records cannot count the tools in China's AI fabs, and no tool move between operating Chinese fabs is documented.** Every environmental filing after 2017 that we opened for an AI-relevant or advanced fab withholds its equipment table: CXMT Beijing (blank, Q3-I-009), Nexchip (商业秘密, Q3-I-012), XMC ("**", Q3-I-024), SiEn and Huali Fab 6 (涉密已删除), YMTC's 2020 change report (table missing). Pensun, PXW and SwaySure have no findable report or permit. OEM filings anonymise customers. Mature donors can be counted (Hua Hong Wuxi Fab 7, below). So the fleet split and the reallocation channels stay mostly grade C; what changes is that the uncertainty is located and bounded, and several rows are re-centred.

## What is known, by grade
**A (primary, opened)**
- **One whole-fab tool table, a mature donor:** Hua Hong Wuxi Fab 7 at 65k wpm (2022 acceptance report, Q3-I-001..008): 17 scanners, 21 tracks, 66 dry-etch tools; 58 CVD, 30 PVD, 9 epi, 52 furnaces; 44 implanters, 28 CMP; all installed as designed. 3.9 etch tools per scanner: a mature-fab shape, not SMIC's.
- **Utilisation:** SMIC 92.5-95.8% by quarter 2Q25-2Q26, up from 68-78% in 2023 (Q3-I-038..040); CXMT 94.6% (1H25) and 95.7% (FY2025), up from 85.5% in 2022 (Q3-I-036, Q3-D-072); a note to CXMT's audited statements reports "no significant temporarily idle fixed assets" (fixed assets only, Q3-I-035); Hua Hong above 100%.
- **Construction in progress:** SMIC Shanghai site group RMB 16.2 → 69.0bn over 2022-25 (Q3-I-087); CXMT 26.6 → 31.8bn, peaking at 51.5bn in 2023 (Q3-I-034); Nexchip equipment awaiting installation RMB 11.7bn (Q3-I-093).
- **CXMT filings to September 2026:** no HBM or TSV text anywhere (Q3-D-071, 074, 075); in-place line upgrades buy new etch, deposition and cleaning tools, planned over 10-12 quarters (Q3-D-020, 073); tools removed in 2024 were scrapped (Q3-D-076); own DDR4 starts were switched to DDR5/LPDDR on the same lines from end-2024 "without large amounts of equipment idle for long" (Q3-I-036, Q3-D-015). Spare-part purchases RMB 2.7/4.1/5.3bn in 2022-24 (Q3-D-018).
- **SMIC's mix moves fast in revenue terms:** the smartphone share of revenue moved up to 7 pp in a quarter and 15 pp over 8 quarters (Q3-D-004); the 14/28nm share fell from 14.6% to 5.0% when SMIC was entity-listed and recovered to 18.6% within five quarters (Q3-D-067).
- **Domestic toolmakers' acceptance cycles:** 2-24 months; 1-2 years for a first tool at a new customer (Q3-I-052, 059, 063, 065). **First primary non-OEM install time:** refurbished metrology about 150 days to install and accept (Zhuohai, Q3-D-087).

**B**
- CTS scanner allocation: 343 Chinese-owned immersion tools (312-383), of which a documented 73 sit at SMIC Shanghai and CXMT (B14).
- Rongxin reused the failed Dehuai fab's tools in place and reached volume in about 14 months (Q3-D-091, Q3-I-095).
- The April 2022 Shanghai key-enterprise list named SMIC, Hua Hong, ASML Shanghai and Applied Materials China; set up about 8 days after the lockdown began, with 91% of listed IC firms working 23 days later (Q3-D-085, 086). A China precedent for state priority, not for AI.

**C**
- In revenue dollars, SMIC's 14/28nm business was back above its pre-shock level two quarters after the trough (Q3-D-068; derived, pooled row, pull-in confounded).
- CIP / (machinery + CIP) 0.12-0.24 at the big producers (an upper bound for tools; includes buildings).
- Etch/deposition located at AI fabs: 0.26 / 0.33 / 0.43 of equipment value, with five assumed inputs (Q3-I-107).
- Scanner slack at SMIC SN: 0.47-0.76 of capacity against etch-bound output (dates mixed).
- The SiEn/Pensun/Huawei Dongguan → SN2 tool transfer (2024Q4-2025Q1) still rests on CSIS alone (Q3-D-053).
- The NXT:2050i brings a new stage, hood and sensors (ASML page, Q3-D-040); that 2050i/2100i receivers therefore have few donors is our inference.
- Analogues: HBM conversion at incumbents (more than 20% of DRAM lines in about 5-6 quarters, Q3-D-027); foundry mix shifts in 2021; TI's fab-scale tool reuse in 12-16 months (Q3-D-092, 093).

## Biggest remaining uncertainties
1. **Etch and deposition counts at SMIC SN and CXMT.** These set `etch.headroom` and the etch fleet split. No public count exists.
2. **Where 164 of the 343 immersion scanners sit** (48% have no fab). This drives `fleet.logic.ai_fab_share` 0.18-0.53.
3. **Non-OEM requalification time and derate of a moved scanner or etch chamber.** These set `realloc.tools.*`. No public case.
4. **Whether running tools are stripped for parts, and how many harvested parts work** (`realloc.parts.*`). No Chinese case is documented; Russian primary filings were unreachable.
5. **CXMT's real HBM capacity.** Press ranges from a few thousand to 60k wpm (rumour); filings are silent.
6. **Reach, ceiling, rest floor and intensity** for every channel are still the modeller's values. The evidence gives direction only: a high rest floor; priority partial today but imposable within weeks.

## Implications for the model (detail in `model_handoff.md`)
- **Re-centre** (all C): `fleet.etch.ai_fab_share` → 0.12 / 0.30 / 0.43 (judgement under the value proxy); `fleet.logic.ai_hbm_share` → 0.33 / 0.50 / 0.65; `realloc.tools.lag_q.etch` high end 4 → 8; `idle.etch.share` high end 0.25 → 0.15 and `realloc.mix.lag_q` → 0 / 0 / 2, `ramp_q` → 1 / 2 / 4 (judgement; widen-only alternatives given).
- **Add HBM-specific mix rows:** lag 1 / 2 / 4, ramp 2 / 5 / 8 (analogue upper bound on speed; low end judgement); count 1/3-1/4 of commodity bits per wafer moved.
- **Keep, now with evidence:** `fleet.logic.ai_fab_share`, `ai_use_share`, `ai_inflow_share`; `idle.logic.share`, relabelled as scanner slack behind etch (wafer-level slack is 0-7.5%); `realloc.tools.lag_q`, `realloc.service.lag_q`, consumables timing.
- **Idle tools look like a pipeline more than a pool.** Kind 1 (warehoused) is near zero at the fabs with acceptance records, outside failed fabs and the one stockpile already absorbed. Kind 2 is tools clearing qualification over 2-28 months. Kind 3 is 0-7.5% of wafer capacity. None of this counts idle tools by group at the AI fabs. The model's large idle effect comes from scanner slack at SMIC, which matters only if etch can follow.
- **Reallocation on the record happens by changing what runs on existing tools** (revenue mix moves within quarters; China priority can be set within weeks) **and by in-place upgrades with new tools** (planned over 2-12 quarters). No public source documents tools moved or stripped between operating fabs; that is absence of a record, not evidence it cannot happen. The full-priority swing rests on whole-tool and parts channels whose reach and derate are unsourced. Interview on those first.
- **Check one structural point:** parts and consumables draw donors from the AI fabs' own non-AI pool as well as the rest, while mix uses only that pool and whole tools only the rest.
