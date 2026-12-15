# Reallocation dynamics: what the sources support, channel by channel (Team D, Q3)

Prepared by the Team D verifier, 2026-10-15; corrected by the orchestrator after the independent check (`work/CHECK.md`, items 1, 5, 10-13, 16, 22, 28, 29). Numbers cite verified claims (`Q3-D-###`, verdicts in `work/teamD/verdicts_r1.jsonl` and `verdicts_r2.jsonl`; `Q3-I-###` from Team I's verdicts, cited not re-verified). The table is `reallocation.csv`; every value either cites a claim or says `unsourced (model value kept)`. Analogues are capped at grade C as China estimates.

## Summary
- **What changed against the model.** Five rows have sourced changes, all grade C:
  - `realloc.mix.lag_q`: 0/1/4 → 0/0/2.
  - `realloc.mix.ramp_q`: 0/2/6 → 1/2/4.
  - A proposed HBM-specific mix lag of 1/2/4 and ramp of 2/5/8. The model now uses the common mix rows for HBM.
  - `realloc.tools.lag_q.etch`: 1/2/4 → 1/2/8.
  - `idle.etch.share`: 0/0.05/0.25 → 0/0.05/0.15, following Team I.

  The other lags (`realloc.tools.lag_q`, `realloc.consumables.*`, `realloc.service.lag_q`) keep their values; sources now bracket them. Every reach, ceiling, derate and parts yield, plus `realloc.rest_floor` and `realloc.intensity`, stays at the model's value with no source.
- **What the record shows.**
  - China moves capacity by changing what runs on the tools it has: priority between products, and refilling lost demand within 2–4 quarters.
  - It upgrades lines in place with newly bought tools over 2–12 quarters.
  - It does not move scanners between operating fabs or strip running tools, as far as any open source shows.
  - The one tool transfer on record (SiEn/Pensun/Huawei Dongguan → SMIC SN2, 2025Q1) moved idle stockpiled etch, deposition and metrology tools. It rests on a single source.
- **Strongest new evidence.**
  - SMIC's 2020–21 shock and refill (A data).
  - CXMT's filings, which show no HBM line through September 2026, in-place upgrades taking 10–12 quarters, and tools removed in a 2024 upgrade being scrapped (A).
  - A primary non-OEM install-to-acceptance time for refurbished metrology tools of 3–6 months (A).
  - A documented state priority mechanism from April 2022 that named fabs, their OEM service subsidiaries and their materials suppliers, it was set up about 8 days after the lockdown began, and 91% of listed IC firms were working 23 days after that (B/A, non-AI precedent).

## Definitions: where the mix pool sits (B15 point 1)
B15 warned that the largest donor pool is inside the AI fabs: their phone, consumer and commodity-DRAM output. Counting it in both the AI subfleet and a reallocation channel would double it.

The model avoids this. In `model/china.py` (`fleet_shares`) the AI subfleet is `s = ai_fab_share × ai_use_share`, which is 1–17% of scanners. The AI fabs' other products are a separate pool, `near = ai_fab_share − s`, and the rest of China is `far = 1 − ai_fab_share`. The pools are used as follows:
- **Mix channel:** draws only on `near`.
- **Whole tools:** draw only on `far`.
- **Parts and consumables:** draw donors from `1 − s`, which includes `near`. This is plausible, since the AI fabs' own phone and DRAM lines are the most compatible donors. But it means a policy limited to "mix" cannot use near-pool parts, while "full" can take both the near pool's wafers and its parts. The modeller should confirm this is intended.

`fleet.logic.ai_use_share` (0.05/0.10/0.33) is consistent with CTS (5/10/20%, B) and SemiAnalysis (at most 20k of 45k wspm in its 2025 baseline, Q3-D-010, C). SMIC still reports no AI line: AI sits inside Industrial and Consumer (Q3-D-008).

## 1. Product mix inside the AI fabs: logic (`realloc.mix.*`, `fleet.logic.ai_use_*`)
**Evidence.**
- **Application mix (A):**
  - SMIC's revenue mix by application moves fast. Smartphone share fell from 32.0% to 24.9% in one quarter (2Q24 → 3Q24) and by 15 pp over 8 quarters.
  - Capacity grew 3.4% a quarter and utilisation rose from 80.8% to 93.7–95.7% (Q3-D-001..004).
  - These are revenue shares, not wafers.
- **SMIC's own shock, 2020–21 (A data, C reading):**
  - FinFET/28nm revenue share fell from 14.6% to 5.0% in the quarter of the Entity List listing.
  - In derived dollars it was back above the pre-shock level two quarters after the trough and at a new high after four (Q3-D-067, 068).
  - Utilisation never fell below 95.5% (Q3-D-069).
  - Management kept non-FinFET "fully loaded" and put most 2021 capex into new non-FinFET capacity (Q3-D-070).
  - This measures refill by demand on the same lines, not tool moves. The 3Q20 pull-in spike and the pooling of 28nm with FinFET in one reported row confound it.
- **Priority in practice (C):**
  - Huawei prioritised Ascend over Kirin in one facility by February 2024 (Reuters, Q3-D-035).
  - The 910C went from samples to targeted volume in about 2 quarters (Q3-D-037).
  - At least seven AI designers share N+2 (Q3-D-029).
  - SMIC states it serves contracted and strategic customers first and does not sell to the highest bidder (Q3-D-008).
- **Analogues (C):**
  - TSMC's MCU output was 60% higher in 2021 than in 2020, with capacity reallocated between customers; the share of TSMC capacity moved is not stated (Q3-D-036).
  - UMC's 22/28nm revenue share rose 4 pp in one quarter and 6 pp in three, in a fab with "no vacancy" (Q3-D-080, 082).
  - GlobalFoundries says long-term supply agreements constrain reallocation (Q3-D-081).

**Values.**
- Lag 0/0/2: priority switching is immediate; 2 quarters if a new product needs qualification.
- Ramp 1/2/4.
- Both are judgement from revenue-share moves, one undated priority report and foundry analogues, not a measured capacity-shift time. Widen-only alternatives: lag 0/0/4, ramp 0/2/6.
- Reach and ceiling stay at the model's values, unsourced.

**What binds:** contracts and customer commitments, shared N+2 capacity, and the absence of idle wafer capacity. Not tools.

**Analogue fit:** foundry mix shifts in 2021 happened in full fabs, as at SMIC today, so speeds transfer reasonably. Shares do not, because MCU is a small slice of TSMC.

## 2. Product mix: DRAM to HBM (`fleet.hbm.*`; the common mix rows)
**Evidence.**
- **CXMT (A):** no HBM, TSV or 硅通孔 anywhere in its draft prospectus, final prospectus, 1H26 report or September 2026 proceeds announcement (Q3-D-017, 071, 074, 075). Its products are DDR and LPDDR, with the DDR share of revenue at 46% in 1H26.
- **Press (C):** small-scale HBM3E production from August–September 2026 (Q3-D-023). The 60k wpm HBM3 target is a rumour (D).
- **Cost of conversion (C):**
  - HBM needs about 3× the wafer area per bit of DDR5, rising above 4× for HBM4E (Micron, Q3-D-025).
  - CXMT's HBM3 yield is about 25% (SemiAnalysis, Q3-D-013).
- **CXMT's own product switch (A):** it stopped its own DDR4 wafer starts from end-2024 as DDR5 volume began, and states it would "adjust the original DDR4 capacity to other corresponding products in time" without leaving much equipment idle for long; all three lines can make DDR5/LPDDR (Q3-I-036, Q3-D-015). DDR's share of revenue went from 13.3% (2024) to 27.8% (1H25). This is a commodity-to-commodity switch on the same lines in about 2 quarters, the best China-specific datum for the mix channel in DRAM; it says nothing about the HBM back end.
- **Incumbent analogues (C):**
  - Samsung and SK hynix converted over 20% of DRAM lines in about 5–6 quarters (Q3-D-027).
  - Samsung planned 40% more TSV capacity in 4 quarters (Q3-D-077).
  - SK hynix doubled HBM capacity in 2024 (Q3-D-079).
  - SK hynix converted DRAM packaging lines at M10F to HBM by about March 2025 by replacing some tools (Q3-D-078; no start date, so no duration).
  - Yield learning took at least 2 quarters per generation (Q3-D-077); customer qualification 2–3 quarters (Q3-D-030).

**Values.**
- Lag 1/2/4 and ramp 2/5/8, if the model gets an HBM-specific mix row. The central lag of 2 rests on yield learning and customer qualification; the low end of 1 is judgement (no sourced duration below 2 quarters).
- Each wafer moved yields about 1/3–1/4 of its commodity bits.

**What binds:** the back end (TSV etch, thinning, bonding) has almost no donor pool, plus yield. Front-end wafers are not the constraint.

**Analogue fit:** the incumbents had working back ends and qualified products. Their speeds are therefore an upper bound for CXMT.

## 3. Idle tools (`idle.*.share`)
Team I's evidence governs (`fleet_split.md` section 4).
- Slack at the wafer level is 0–6% at SMIC and CXMT and 0 at Hua Hong (A).
- The 0.2 central for `idle.logic.share` is scanner slack behind SMIC's etch constraint.

Team D adds three things, none of which raises any `idle` row:
- The only documented strategic stockpile was absorbed by SN2 in 2025Q1 (Q3-D-053).
- The failed Dehuai fab was reused in place by Rongxin within 14 months (Q3-D-091, B).
- CXMT scrapped the tools it removed in 2024 rather than holding them (Q3-D-076, A).

`idle.etch.share` is 0/0.05/0.15, following Team I.

## 4. Parts cannibalisation (`realloc.parts.*`, `.reach.etch`, `.reach.hbm`, `.yield`)
**Evidence.**
- **No documented case anywhere.** No stripping of running tools for parts is documented at any Chinese fab, after searches in English and Chinese. Russian primary filings could not be reached (mikron.ru 403, e-disclosure bot check), so Russia is unverified, not negative.
- **YMTC (B):** the chairman's 2023 statement is that legally bought tools "cannot even get parts" (Q3-D-084). The stronger wordings ("idle", "unrepairable") are a single relay and a Weibo paraphrase (Q3-D-047 C, Q3-D-089 D).
- **Spares are bought at scale (A):**
  - CXMT spent RMB 2.7/4.1/5.3bn on spares in 2022–24.
  - Its spare-part price index rose to 148–157 while every other input got cheaper (Q3-D-018).
  - Deflated spare volume grew roughly with capacity (Q3-D-019).
  - Hua Hong group's spare-part count rose from 455k to 799k pieces over 2020–22 (Q3-D-045).
- **Compatibility from OEM documents (A):**
  - NXT:1970Ci can be field-upgraded to NXT:1980Di (Q3-D-039).
  - New stage, hood and sensors from NXT:2050i onward (Q3-D-040).
  - The dry NXT:1470 has a new-generation stage module (Q3-D-044).
  - Lam supports old Kiyo/Flex etch generations for mature fabs (Q3-D-042), and Lam's Kiyo upgrades come as OEM kits (Q3-D-041).
- **Usable fraction:** qualitative only. "A large percentage" of parts sold online do not work or fit (Q3-D-049); a dealer finds harvesting at scale hard (Q3-D-048).

**Values:** all unsourced (model values kept). The evidence supports B15's structure: high reach for NXT:19x0 receivers, almost none for NXT:2050i/2100i receivers.

**What binds:** the will to strip running mature lines, and the usable fraction of harvested parts. The aviation analogues in B15 still carry the parts channel.

## 5. Whole tools moved and requalified (`realloc.tools.*`, `.lag_q.etch`, `.reach.etch`, `.reach.hbm`, `.derate`)
**Evidence.**
- **China:**
  - The SN2 transfer took 1–2 quarters from negotiation to completion, for idle stock (Q3-D-053, C).
  - Its only Chinese-side echo is a broker's note on a rumour of a whole-fab takeover (Q3-D-090, D).
  - No scanner moved between operating Chinese fabs is documented.
  - Failed fabs were reused in place (Dehuai/Rongxin, 14 months to volume, Q3-D-091 B), sold as a block (Q3-D-056), or left without a documented reinstall (HSMC, AMS: Q3-D-055, 057).
- **Single-tool lags:**
  - Domestic OEMs state 2–24 months from shipment to acceptance; Mattson states 4–6 months, and 1–2 years for a first tool at a new customer or product (Q3-I-052, 059, 063, 065; A).
  - Non-OEM refurbished metrology takes about 3–6 months from install to acceptance after 3–6 months for delivery (Zhuohai, Q3-D-087, A).
- **Fab-scale analogues (C):**
  - TI took 14–16 months from buying Qimonda's tools to first shipments from a new fab (Q3-D-092).
  - TI's Lehi fab took about 12 months in place (Q3-D-093).
  - Renesas planned to restart within about a month, with OEM replacements for 23 burned or affected tools, some not procurable until after June (Q3-D-096; a plan as of 30 March 2021, not an outcome).
  - A US live fab managed about 300 tool moves in 3 years, a count that includes new-tool installs (Q3-D-054).

**Values.**
- `realloc.tools.lag_q` stays at 1/3/8, now bracketed by the single-tool and fab-scale cases above.
- `realloc.tools.lag_q.etch` becomes 1/2/8. The SN2 transfer dates a sale (1–2 quarters from negotiation to completion) and does not measure requalification. The high end rose from 4 because first-of-kind tools take 1–2 years and ACM had tools unaccepted for over 2 years. Those are new domestic tools at new customers, the only public bound on qualifying a tool new to a line, not relocations of Western tools.
- Reach, ramp, ceiling and derate are unsourced (model values kept). The low end of reach (0) is confirmed by the absence of any scanner case.

**What binds:**
- Under the bill, installation and relocation are servicing, and the only non-OEM install times on record are for metrology tools.
- No measurement exists of a moved tool's output against a native one.

## 6. Servicers (`realloc.service.*`)
**Evidence.**
- **The 2022 precedent:** MIIT's April 2022 Shanghai "white list" of 666 firms named SMIC, Hua Hong Grace, Huali, ASML (Shanghai) and Applied Materials (China) among at least 62 IC firms (Q3-D-085, B; firm names from DRAMeXchange, https://www.dramx.com/News/IC/20220418-31295.html). It was set up about 8 days after the lockdown began, and 91% of listed IC firms were back at work 23 days later (Q3-D-086, A).
- **Domestic third-party service is small:** one metrology refurbisher sells about 45–58 tools a year and services many fabs (Q3-D-088, B).
- ASML keeps a repair centre in China (Q3-D-050, B).
- Nothing shows servicers directed to AI lines today.

**Values:** lag 0/1/3 kept, with the low end now supported. Reach and ramp unsourced.

**What binds:** the precedent prioritised OEM service arms, which a MATCH-style cut removes. The domestic pool's size is the open question, and Q1's service-cover rows carry it.

## 7. Consumables (`realloc.consumables.*`)
**Evidence.**
- The same 2022 list named materials suppliers: Merck electronic materials and Red Avenue resist (Q3-D-085).
- High-end resist lasts 3–6 months, localisation was about 10% in 2024, and a 2021 supply pause reportedly cut SMIC's efficiency by about 20% (Q3-D-032, C).

**Values:** lag 0/0/1 and ramp 0/1/2 kept, now supported by the precedent. Reach and ceiling unsourced.

**What binds:** short shelf life for imported ArF resist. Stockpiles cover at most 1–2 quarters.

## 8. Line qualification and diversion in place (`fleet.logic.ai_divert_q`; no qualification row)
**Evidence.**
- SMIC built 12nm as a platform in the 14nm family (SMIC 2019 Annual Report, Q3-D-066, A). Customer validation came about 2–3 quarters after 14nm volume (Q3-D-061, C).
- SMIC's average from new-tool install to customer volume is about 16 months (Q3-D-006, C).
- Hua Hong Fab 6 (22/28nm) is readying 7nm in place with domestic tools. R&D began in 2025 and the plan is a few thousand wpm by end-2026 (Q3-D-094, C).
- CXMT's in-place platform upgrades buy new etch, deposition and cleaning tools. They are planned to run 10–12 quarters from design to acceptance, with tool move-in during 2026–27 (Q3-D-020, 073, A). The removed tools were scrapped (Q3-D-076).
- Hua Hong Fab 9 took 18 months from building to production (Q3-I-092).

**Values:** `fleet.logic.ai_divert_q` (scanners diverted per quarter) stays unsourced, because no count exists. The lags above are informational: 2 quarters for a node variant, about 5 for new capacity, 4–8 for 7nm in place, 10–12 for a platform upgrade.

## 9. Wafer routing, rest floor, intensity
- **Wafer routing:** no new evidence and no model row.
- **`realloc.rest_floor` (0.3/0.6/0.9):** unsourced. The direction favours a high floor. SMIC protected and expanded mature output in 2021 (Q3-D-070). CXMT's output is contracted through 2027 (Q3-D-012). In the 2022 precedent the state ranked IC above autos (Q3-D-086).
- **`realloc.intensity` (0/0.5/1):** unsourced. Revealed priority is partial (Q3-D-035, 010). The 2022 precedent shows the state can name priority firms and act within weeks (Q3-D-085, 086), so high intensity is feasible, but nothing shows it is applied to AI lines.

## Where analogues were used and why
- **Foundry 2021 (TSMC, UMC, GF):** for mix speed in full fabs. They fit SMIC's present state, full lines and contract-bound customers.
- **HBM incumbents:** for HBM lag and ramp. They are an upper bound for CXMT, which has no running HBM back end in its filings.
- **TI, Renesas and the Polar fab:** for fab-scale tool reuse and replacement. All were OEM-supported, so they are lower bounds on lags without the OEM.
- **The 2022 Shanghai list:** a China precedent, but not for AI or reallocation. It shows the speed of state priority for named fabs, servicers and suppliers, not how a scarce input is split between users.
