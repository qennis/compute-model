# Model handoff: Q3 results against the model's fleet-split, idle-tool and reallocation rows

For the modeller. **Nothing in the model has been edited.** Row names are as in `params/china_fleet.csv`, `params/china_etch.csv` and `params/smic*.csv`; sections as in `ASSUMPTIONS.md` "Phase 4" and "Phase 5". Claim ids are in `claims.csv` (Q3-I-### Team I, Q3-D-### Team D). Grades: A primary opened; B two independent secondaries or one with method; C single secondary, derivation or analogue; "unsourced" = no source found, model value kept.

**The short version.** Q3 confirms the structure of phase 4/5 and re-centres four rows; it sources the timing of the mix channel; and it finds no public number for any reach, ceiling, derate or parts yield. The two biggest swing items (full-priority reallocation and idle tools) stay mostly grade C, now with an evidence base that says *where* the uncertainty is: tool counts by fab are withheld in every Chinese filing after 2017, and no tool move between operating Chinese fabs is documented.

Where a proposal is narrower than the current range, the "widen-only" column gives the union with today's range, in case the project's range rule (phase 5, A2) is applied to grade-C rows.

## 1. Fleet split (`model.fleet_split`)

| Row | Now | Proposed | Widen-only | Grade | Basis |
|---|---|---|---|---|---|
| `fleet.logic.ai_fab_share` | 0.18 / 0.33 / 0.53 | **keep** 0.18 / 0.33 / 0.53 | same | B central, C range | Documented floor SMIC Shanghai + CXMT = 73 of 343 = 0.21 (P10-P90 of the floor 0.16-0.26, CTS via B14); CTS full allocation 0.36; 48% of scanners have no fab (`fleet_split.md` §2). Team I suggested raising the low end to 0.20; the floor's own P10 (0.16) does not support that, so keep 0.18. |
| `fleet.etch.ai_fab_share` | 0.12 / 0.25 / 0.40 | **0.12 / 0.30 / 0.43** | same | C | Equipment-value proxy 0.26 / 0.33 / 0.43 (Q3-I-107; CXMT machinery A, three assumed inputs). Low end kept at 0.12 because SMIC's advanced lines are etch-short relative to scanners (B14/B20/CSIS), so etch *count* share can sit below value share. No etch count exists for any AI fab. |
| `fleet.hbm.ai_fab_share` | 0.15 / 0.85 / 1 | keep | | unsourced | No HBM line appears in any CXMT filing to Sept 2026 (Q3-D-071, 074, 075, A); press only for HBM3E (Q3-D-023, C). |
| `fleet.logic.ai_hbm_share` | 0.30 / 0.45 / 0.65 | **0.33 / 0.50 / 0.65** | 0.30 / 0.50 / 0.65 | B/C | CXMT 29/42/53 against SMIC Shanghai 25/31/36 + Guangdong 3/6/22 (CTS); central 42/79 = 0.53. |
| `fleet.logic.ai_use_share` | 0.05 / 0.10 / 0.33 | keep | | B (central) | Implied working-on-AI share of all scanners 0.009 / 0.034 / 0.14 (Team I) = ai_fab_share × ai_use_share at centrals (0.33 × 0.10). SMIC reports no AI line (Q3-D-008); SemiAnalysis ≤20k of 45k wspm (Q3-D-010). |
| `fleet.logic.ai_use_growth_q`, `fleet.hbm.ai_use_*` | | keep | | unsourced | |
| `fleet.logic.ai_inflow_share` | 0.11 / 0.22 / 0.35 | keep | | C | 2025 value check: SMIC Shanghai site group + CXMT CIP additions ≈ 0.21 of China's HS 8486 imports, an upper bound (Q3-I-108). Brackets B20's 30% → 22% → 11%. |
| `fleet.logic.ai_divert_q` | 0 / 0.6 / 2.5 | keep | | unsourced | No scanner moved between operating Chinese fabs is documented. "Diversion in place" seen in filings uses *newly bought* etch/deposition/clean tools (CXMT upgrades, Q3-D-020/073, A; Hua Hong Fab 6, Q3-D-094, C); CXMT scrapped the tools it removed (Q3-D-076, A). Absence of a record is not evidence of absence (moves inside a campus would not be filed). |
| `fleet.pre_cut_conc` | | not addressed | | | |

## 2. Idle tools (`model.idle_tools`)

The code adds `idle.<group>.share × fab × work` at the AI fabs under any policy, and the same share of the rest's tools under far policies at `realloc.tools.reach` and `.derate` (`model/china.py`, `allocate`). Q3 splits the evidence by kind (`idle_tools.csv`, `fleet_split.md` §4):
- **Kind 1, warehoused:** 0 front-end tools uninstalled at Hua Hong Wuxi Fab 7's acceptance (A); 10% uninstalled at CR Micro Chongqing's (A); the one documented strategic stockpile (SiEn/Pensun/Huawei Dongguan) was absorbed by SMIC SN2 in 2025Q1 (C). Failed fabs (AMS, Dehuai) hold or held tools; Dehuai's were reused in place by Rongxin within ~14 months (Q3-D-091, B).
- **Kind 2, installed not qualified:** a pipeline, not a pool. CIP is 12-24% of equipment value at the big producers (A inputs); equipment dwell 2.5-28 months (C); domestic vendors had about 1,550 tools + 1,010 AMEC chambers shipped and awaiting acceptance worldwide at 2024-25 year-ends (C).
- **Kind 3, under-utilised wafer capacity:** 0-6% at SMIC, CXMT, Hua Hong, CanSemi today (A). CXMT's auditors: "no significant temporarily idle fixed assets" (A).
- **Scanner slack behind an etch constraint** at SMIC SN: 0.47 / 0.60 / 0.76 of scanner capacity (C; CSIS 85k wpm litho vs 20-45k output).

| Row | Now | Proposed | Grade | Note |
|---|---|---|---|---|
| `idle.logic.share` | 0 / 0.2 / 0.55 | keep | C | Wafer-level slack does not support 0.2; scanner slack at SN does. Relabel the row as "scanner and track slack behind the etch constraint" (it is read by the litho and track groups only; see §4.2). |
| `idle.etch.share` | 0 / 0.05 / 0.25 | **0 / 0.05 / 0.15** | C | Kind 3 near zero at every producer that discloses; the documented idle etch pool is gone; the rest is a qualification pipeline. |
| `idle.hbm.share` | 0 / 0 / 0.1 | keep | unsourced | |
| `etch.headroom` | 0.45 / 1.1 / 1.6 | keep (B14's 0.45 / 0.75 / 1.15 remains the best estimate for the AI subfleet) | C | Hua Hong Fab 7 (3.9 dry-etch tools per scanner, A) is a mature donor shape and must not be used for SMIC. |
| `smic.litho.headroom` | 1.3 / 1.8 / 2.3 | keep | C | Team I's scanner slack 0.47-0.76 at Dec 2024 implies 1.9-4.2 at that date, after two years of etch-led growth; it is not a 2022Q4 number. No new 2022 evidence. |

## 3. Reallocation (`realloc.*`; policies none / mix / floor / full / drawn)

Full table: `reallocation.csv`; narrative: `reallocation.md`.

| Row(s) | Now | Proposed | Widen-only | Grade | Basis |
|---|---|---|---|---|---|
| `realloc.mix.lag_q` | 0 / 1 / 4 | **0 / 0 / 2** | 0 / 0 / 4 | C | Ascend-over-Kirin priority already in force by Feb 2024 (Q3-D-035); SMIC's 2020 shock refilled within 2 quarters of the trough (Q3-D-067/068, A data); 2 q when a new product needs qualification (910C ~2 q, Q3-D-037). |
| `realloc.mix.ramp_q` | 0 / 2 / 6 | **1 / 2 / 4** | 0 / 2 / 6 | C | Application mix moves up to 7 pp a quarter, 15 pp in 8 quarters (A, revenue share); UMC 2021 4-6 pp in 1-3 quarters (C, analogue). |
| `realloc.mix.reach`, `.ceiling` | 0.3/0.8/1; 0/1/1 | keep | | unsourced | Binding constraints are contracts, N+2 shared by ≥7 AI designers, and no idle wafers (Q3-D-008, 029, 004). |
| HBM mix (**new rows** `realloc.mix.lag_q.hbm`, `realloc.mix.ramp_q.hbm`; today HBM groups fall back to the common rows) | (common rows) | **lag 1 / 2 / 4, ramp 2 / 5 / 8** | | C (analogue) | Incumbents converted >20% of DRAM lines in ~5-6 q (Q3-D-027); yield learning ≥2 q per generation; customer qualification 2-3 q (Q3-D-030, 077). Upper bound for CXMT, which has no HBM line in filings. One DRAM wafer moved yields 1/3-1/4 of its commodity bits (Q3-D-025, 013). |
| `realloc.parts.*`, `.parts.yield`, `.parts.reach.etch`, `.parts.reach.hbm` | | keep all | | unsourced (compatibility facts A) | No stripping of running tools documented in China (EN/ZH; Russia unreachable). Compatibility: NXT:1970Ci→1980Di field upgrade; generation break at NXT:2050i (new stage, hood, sensors) (Q3-D-039/040, A), so 2050i/2100i receivers have almost no donors. Spares are bought at scale and rising in price (CXMT RMB 5.3bn in 2024, index +57%, Q3-D-018, A). Usable fraction: qualitative only, pointing low (Q3-D-049). |
| `realloc.consumables.lag_q`, `.ramp_q` | 0/0/1; 0/1/2 | keep (now supported) | | C | 2022 Shanghai key-enterprise list named fabs and materials suppliers and took effect within ~8 days; 91% of listed IC firms working 23 days later (Q3-D-085/086, B/A; non-AI precedent). |
| `realloc.consumables.reach`, `.ceiling` | | keep | | unsourced | ArF resist shelf life 3-6 months caps any stockpile at 1-2 q (Q3-D-032, C). |
| `realloc.tools.lag_q` (scanners) | 1 / 3 / 8 | keep (now bracketed) | | C | OEM install-to-acceptance windows 1-3 months (Q3-D-058); non-OEM refurbished metrology 3-6 months install-to-acceptance (Q3-D-087, A); fab-scale OEM-supported reuse 12-16 months (TI, Q3-D-092/093, C); in-place reuse of a failed fab 14 months (Rongxin, B). No non-OEM scanner case. |
| `realloc.tools.lag_q.etch` | 1 / 2 / 4 | **1 / 2 / 8** | 1 / 2 / 8 | C | SN2 transfer 1-2 q, idle stock (Q3-D-053); first tool at a new customer or process 1-2 years; ACM tools unaccepted >2 years; deposition clears acceptance about twice as slowly as etch (Q3-I-065, 056, 079). |
| `realloc.tools.reach`, `.ramp_q`, `.ceiling`, `.derate`; `.reach.etch`, `.reach.hbm` | | keep all | | unsourced | Low end of scanner reach (0) is supported by the absence of any case. No measurement of a moved tool's output exists anywhere public. |
| `realloc.service.lag_q` | 0 / 1 / 3 | keep (low end now supported) | | B (precedent) | The 2022 list prioritised ASML Shanghai and Applied Materials China, i.e. OEM service arms a cut removes (Q3-D-085). |
| `realloc.service.reach`, `.ramp_q` | | keep | | unsourced | Domestic non-OEM service is small (one metrology refurbisher: 45-58 tools a year, Q3-D-088, B). |
| `realloc.rest_floor` | 0.3 / 0.6 / 0.9 | keep | | unsourced (direction: high) | SMIC protected and expanded mature output in 2021 (Q3-D-070); CXMT output contracted through 2027 (Q3-D-012); IC ranked above autos in 2022 (Q3-D-086). |
| `realloc.intensity` | 0 / 0.5 / 1 | keep | | unsourced | Revealed priority partial (Ascend over Kirin; "relatively low percentage" of SMIC on Ascend); the state can name priority firms within weeks (2022). |

## 4. Structural points for the modeller

1. **Parts and consumables draw donors from `1 − s`, which includes the AI fabs' own non-AI pool (`near`); mix draws only on `near`; whole tools only on `far`** (`allocate` in `model/china.py`). So under `mix` no parts move, and under `full` the near pool gives both its wafers and its parts. Plausible (the AI fabs' phone and DRAM lines are the most compatible donors), but confirm it is intended.
2. **Idle scanners behind an etch constraint.** Checked in `configs/toy.yaml`: the `litho` and `track` groups read `idle.logic.share`, the `etch` group (which also stands for deposition) reads `idle.etch.share`, and the HBM groups `idle.hbm.share`. So idle scanners raise AI output only where etch also has room, which is what Q3's evidence supports. Deposition has no group of its own; Q3 found nothing that would separate it from etch in the model.
3. **Qualification pipeline on new tools.** Imported tools sit 2.5-28 months between arrival and production (CIP dwell, Q3-I-049/093, C; SMIC site dwell 9-69 months including buildings, I2b). If the model counts imports as productive on arrival, a lag of about 2-8 quarters on `ai_inflow` would match the record. Not a reallocation row; flagged because it interacts with `idle`.
4. **HBM conversion efficiency.** If the HBM chain converts DRAM wafers, apply 1/3-1/4 bits per wafer moved (above).
5. **Range rule.** Proposed mix lag/ramp are narrower than today's; use the widen-only column if the grade-C range rule applies.
6. **What would change the rows most** (`interview_questions.md`): tool counts at SN and CXMT, a non-OEM scanner requalification time and derate, and whether running mature tools are stripped today.
