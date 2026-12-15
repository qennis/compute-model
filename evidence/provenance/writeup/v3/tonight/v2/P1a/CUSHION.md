# P1a: the West's cushions (outbidding, essentiality, starting tightness)

Block P1a, 2026-11-13. Files: `claims.csv` (27 sourced claims plus 3 derivations, P1a-001..027 and P1a-D01..D03, all unverified), `proposals.csv` (24 rows), and build scripts in `_scratch/P1a/`. Every captured quote was checked as a substring of its evkit capture text (25 of 25). Bright Data credits used: 0 (logged in `research/credits.log`). I did not repeat the Mac mini's power-side work (`mini/x/match_power/`). Its outbid rows for transformers, switchgear, cable, gensets, chillers, PV, cells and yttrium are endorsed below, with one caveat.

Feeds the draft line: "hyperscalers are capital-flush and outbidding protects them. This costs much in dollars but little in compute."

## 0. What the model's `outbid` means (read this before using any value)

Under the default `west_outbid_form: cut` (configs/toy.yaml l.108; model/west.py l.597), `west.<j>.outbid` is **the share of data centres' own lost supply that they win back from other buyers**. The amount is capped by what other buyers still receive: `ob x min(lost, others x keep)`, where `others = (1 - dc_share)/dc_share`. The first sentence of the params note, and the mini's `meaning` column, still describe the older market form ("share of other buyers' remaining supply"). Ingest should carry the cut-form definition. The mini's values were set by qualitative reasoning, so they remain usable under it.

The cap means that outbidding matters most where data centres are a small share of the market: magnets (dc_share 0.02), yttrium, tungsten and transformers. Where AI is most of the market, as with optical modules (dc_share 0.7), the cap binds and the outbid share hardly matters.

## 1. Who got supply in real shortages

**2021-22 chip shortage.**
- Commerce's RFI found fabs at 90-95% of maximum capacity, up from 85-90% before the pandemic. Median inventory of the hardest-to-get chips fell from 40 days to under 5. Commerce said inventories were "even more depleted" in automotive and medical devices (P1a-001..003, B; the official page returned 403, so this rests on the Electronic Design relay).
- Foundries "prioritized high-margin orders from data center and PC customers and 'basically sidelined' everyone else" (Omdia via Data Center Knowledge, P1a-004, B). Allocation ran on margin and on the order book: carmakers had cancelled orders in H1 2020. Spot price was not the mechanism.
- Autos were about 3% of TSMC sales (P1a-008, C). AlixPartners forecast 7.7M vehicles of lost output (P1a-009, B).
- Priority did not mean immunity. Arista planned around 52-week lead times, server ICs ran 52-70 weeks, and Intel and AMD still could not meet data-centre demand "even after prioritizing production" (P1a-005/006, B/C).
- Governments pushed the other way. Taiwan's MOEA, and later Germany and the US, pressed TSMC to put auto chips first (P1a-007, B).

**2018 MLCC.** Murata and TDK's exit from low-margin lines caused the shortage (P1a-013, C). Lead times reached 52-99 weeks, with product on allocation (P1a-012, C). Murata raised prices by up to 30% and added about 10% to output (P1a-011, B). The visible loser was a small buyer: GoPro made 4.2M cameras against 5M it could have sold, about 16% short (P1a-010, B). Capacity was consolidated toward automotive.

**2025 magnet squeeze.** Reuters' factbox lists only auto stoppages and warnings: Ford Explorer (one week), Suzuki Swift, CLEPA supplier lines, Bajaj, Bosch, and BMW and ZF suppliers (P1a-014, B). No data-centre or Big Tech supply stop appears there or in the existing record (docs/history/INDEX.md). The absence is weak evidence on its own. Stocks and the short duration (about 6-8 weeks to bite, a deal within months) explain it as well as outbidding does.

The licence regime also allocated Chinese supply by end user, at Beijing's choice. By 2 July CLEPA's members had 50-60% of requested licences (P1a-015, B). In a licensed squeeze, therefore, **outbidding works only on non-Chinese supply.**

**2022-26 transformers.** The mini covers this. Slot reservations bought at a premium before sites are chosen, Korean frameworks with Big Tech, and small utilities pushed to foreign bids (PW-TRF-031..034, PW-NEWA-020/021) all show outbidding in progress. One fact cuts the other way: Wood Mackenzie says data centres used Chinese units to shorten lead times (PW-TRF-030). DC-bound supply is therefore more Chinese than the average, and a cut hits data centres harder before outbidding helps.

**2025-26 AI electronics (the live case).**
- AI customers' "deep pockets are funneling T-glass into high-end ABF substrates for AI GPUs and ASICs, starving BT substrates", and Goldman expects double-digit BT shortages (P1a-020, C).
- Samsung Electro-Mechanics has AI-server MLCC LTAs with about 10 customers. High-end lines run above 90% utilisation, AI-grade parts are up 50-60% in price, and high-spec lead times are 5-10 months (P1a-018/019, C).
- Laser makers ship to datacom ahead of telecom (P1a-022, B). The CEO attributes this to telecom-side supply, not to bids.

**Pattern (grade C overall, several independent B/C sources):** in every episode the large, high-margin, long-contract buyer was served first. The buyers that stopped were small, low-margin or politically weak: carmakers in 2021 and 2025, GoPro, small utilities, BT-substrate users. For most inputs data centres are now the first kind of buyer. Three limits apply:
1. **No pool to outbid.** For AI-specific inputs AI is most of demand. Optics run about 30% short today with no cut at all (P1a-021, B).
2. **Political and legal ceiling.** In 2021 governments steered TSMC toward autos, the sector with a visible stoppage (P1a-007). DPAS rated orders "take precedence over all unrated orders" (15 CFR 700.3, P1a-027, A). This bites for magnets, gallium, germanium, tungsten and yttrium, where defence is a buyer.
3. **Contracts, not price.** Allocation follows LTAs and order books. Outbidding takes quarters: lead times were 52-70 weeks in 2021, and AI MLCC capacity has slipped to 2027. `outbid_lag_q` 0/4/12 is consistent with this evidence.

## 2. Essentiality (how much compute a missing input costs)

**Optics.** Scale-up inside a GB200 NVL72 rack is already copper; Nvidia says copper NVLink saves about 20 kW per rack (P1a-024, B). A module shortage therefore lands on scale-out between racks, where copper does not reach. Frontier training loses close to proportionally. Inference, about 40% of Nvidia's data-centre revenue in FY2024 (10-K, P1a-025, A) and rising since, runs on single racks or small domains and degrades little. Taking training at 0.4-0.6 of compute with a loss of 0.7-1.0, and inference at 0.4-0.6 with 0.1-0.5, gives **0.35/0.6/0.8** (D). That narrows the current 0.2/0.6/1.

**Power electronics (GaN).** GaN is used in the LLC stage "enabling higher switching frequencies and improved power density", alongside Si and SiC, in Infineon's 8 kW AI PSU (P1a-026, C). It buys density. Silicon does the same job at lower density, so missing GaN costs rack space and some efficiency, not stopped compute. Proposed **0.1/0.35/0.8** (D), central lowered. The high end stays up for 800 VDC designs that lean on wide-bandgap parts. The model has no other essentiality rows: site inputs are full complements, softened through `design_out` and `site_alt`, which were out of scope here.

## 3. How tight each market was at the start

| Market | Evidence | Capacity/demand | Row reading |
|---|---|---|---|
| NdFeB magnets | China ~94% of output; capacity 380 kt vs 330-350 kt output in 2025 (P1a-017, C); operating rate 67-73% (P1a-016, C) | 1.1-1.5 world | `nd_magnet.supply_own` 0.62/1.5/4.2 to **0.95/1.25/1.6** (C). The spare is almost all Chinese, so it is no cushion in a cut |
| Dy-grade magnets | same | 1.1-1.5 | `supply_ratio0` **0.65/0.85/1.05** (D; times slack 1/1.5/2), or better a supply_own row equal to nd_magnet's |
| Optical modules | demand ~30% above supply (LightCounting, Lumentum; P1a-021, B); Innolight utilisation 84.7-86.2% (prospectus; P1a-023, B), so lasers bind, not assembly | ~0.77 | `supply_ratio0` 0.6/1.2/1.8 to **0.45/0.55/0.7** (C). The current product (median ~1.8) gives optics about 80% spare capacity that does not exist. Better: `supply_own` 0.7/0.8/1.0 |
| InP lasers | as optics | 0.65-0.8 | `inp.supply_own` 0.4/0.85/1.2 to **0.6/0.75/0.95** (B) |
| PCB/MLCC/T-glass (electronics) | high-end MLCC >90% utilisation, 5-10 month lead times; T-glass gap >40% in 2026, ~25% in 2027 | 0.6-0.9 | `electronics.supply_own` 0.45/0.7/1.2 to **0.5/0.7/0.95** (C) |
| Transformers, GOES, cells, PV | mini | | endorse the mini's supply_own / supply_ratio0 rows |
| Common slack | 2021 fabs 90-95%; every 2026 AI input short | | endorse the mini's `supply_slack` **0.9/1.15/1.5** |

## 4. Does outbidding fail under targeting? (cross-reference for P2a; targeting itself not researched)

RETALIATION_MAP X2 says outbidding is "reversed" under targeting. That holds only if re-sorting is policed. Take an input where China supplies the share c and data centres are the share d of demand. If Beijing bars sales to AI end users only, non-AI buyers can switch to Chinese suppliers, which frees non-Chinese output for AI. With unpoliced re-sorting, AI's shortfall is max(0, d - (1 - c))/d. **That is exactly the model's loss under a full cut with outbid = 1** (P1a-D01, C, arithmetic on the model's formula).

At the current central rows this is zero for every input except optical modules, at 0.36 of AI demand: non-Chinese module output is about 45% of the market against AI demand of about 70%. At the rows' high ends it reaches 0.65-1.0 for optics, InP, gallium, yttrium and HF. Targeting therefore bites in three cases:
- where non-Chinese capacity is smaller than AI demand (optics, now);
- where Beijing polices re-supply. Licences tied to named downstream customers are the tool, and the CLEPA episode shows licensing by end user is already practice;
- where re-sorting is slow, because contracts and qualification take time.

Targeting also removes the auto-plant stoppages that drive the US fold, so the pain lands on AI rather than on voters. P2a should model targeting as "outbid replaced by re-sort share, with a policing parameter", not as outbid with the sign flipped.

## 5. What it means for the model's months (not a run; direction only)

In dampers.md, an ad-hoc lead run not for citation, "no outbidding" moves year 2 from about 1.0 to 2.1 months. The proposals cut the ob = 0 tail and raise centrals from 0.3 to 0.35-0.6 for most rows. Taken alone, this should shrink the upper tail and pull the median down slightly. Two proposals push the other way: removing optics' phantom spare capacity (`optics_module.supply_ratio0`) and the InP and electronics tightness. Net direction unknown without a run. Both sets belong in the next rebuild together, not one at a time.

## Article lines

- In every recent shortage we checked (the 2021 chip crunch, the 2018 capacitor squeeze, China's 2025 magnet curbs, today's transformer backlog), suppliers served their largest, highest-margin, long-contract customers first. Carmakers, small utilities and gadget makers waited. For most inputs, AI data centres are now that customer.
- That protection is real where AI is a sliver of demand: magnets, rare earths, transformers. It is weak where AI is already most of the market. Optical transceivers are running roughly a quarter to a third short of demand before any Chinese cut, and there is no telecom buyer big enough to outbid.
- Outbidding also has a political ceiling. In 2021 Taipei, Berlin and Washington pressed TSMC to put auto chips first, and US defence orders legally jump the queue. A cut that idles car plants invites the same reallocation away from AI.
- Targeting AI buyers alone does not automatically defeat outbidding: if carmakers can switch to Chinese suppliers, non-Chinese output is freed for data centres. It bites where non-Chinese capacity falls short of AI demand, as in optics today, or where Beijing polices who resells to whom.

## What we could not find

- Any measured episode of how much of a cut data-centre buyers recovered from other buyers. Every number here is a judgement on qualitative allocation evidence, so the outbid rows are C or D, never B.
- The Commerce RFI original (commerce.gov returned 403; not unblocked, because the B relay suffices) and the Commerce text behind the 90-95% utilisation figure.
- Any data-centre equipment maker's own statement on magnet supply in 2025: fans and HVAC (ebm-papst, Vertiv), and whether DC fan motors are ferrite or NdFeB.
- GaN's share of server PSU power stages, and how long a Si-PSU requalification takes. Yole and TrendForce are paywalled.
- 2018 MLCC allocation by customer size from Murata or Yageo themselves (only distributor and analyst accounts).
- Non-Chinese NdFeB utilisation (Shin-Etsu, TDK, Proterial, VAC).
- Whether China's December 2025 "general" magnet licences tie to named downstream customers, which is the policing tool in sec. 4. This was seen only in an uncaptured search snippet and is passed to P2a as a lead.
- The Innolight prospectus PDF itself: P1a-023 rests on the OpticalTransceivers report's transcription.

## Proposed rows

Full table with evidence ids: `proposals.csv`. Grades are for the range.

| Row | Current | Proposed | Grade | Effect |
|---|---|---|---|---|
| west.dy_magnet.outbid / nd_magnet.outbid | 0/0.3/1 | 0.15/0.5/0.85 | D | narrows, central up |
| west.electronics.outbid | 0/0.3/1 | 0.2/0.5/0.85 | C | narrows, central up |
| west.optics_module.outbid | 0/0.3/1 | 0.2/0.6/0.9 | C | narrows (capped; little effect) |
| west.inp.outbid | 0/0.3/1 | 0.15/0.5/0.85 | D | narrows |
| west.gallium / germanium / faraday / tungsten / hf .outbid | 0/0.3/1 | 0.1/0.4/0.8 | D | narrows (DPAS caps high) |
| west.goes.outbid | 0/0.3/1 | 0.1/0.35/0.7 | D | narrows |
| west.transformer / battery / pv / yttrium .outbid | 0/0.3/1 | mini's values | C/D/C/C | endorse |
| west.outbid_lag_q | 0/4/12 | keep | C | more evidence |
| west.hw.optics.essential | 0.2/0.6/1 | 0.35/0.6/0.8 | D | narrows |
| west.hw.power_electronics.essential | 0.2/0.6/1 | 0.1/0.35/0.8 | D | central down |
| west.nd_magnet.supply_own | 0.62/1.5/4.2 | 0.95/1.25/1.6 | C | narrows (high 4.2 cut) |
| west.dy_magnet.supply_ratio0 | 0.6/1.2/1.8 | 0.65/0.85/1.05 (or a supply_own row 0.95/1.25/1.6) | D | narrows |
| west.optics_module.supply_ratio0 | 0.6/1.2/1.8 | 0.45/0.55/0.7 (or supply_own 0.7/0.8/1.0) | C | narrows, removes phantom spare |
| west.inp.supply_own | 0.4/0.85/1.2 | 0.6/0.75/0.95 | B | narrows |
| west.electronics.supply_own | 0.45/0.7/1.2 | 0.5/0.7/0.95 | C | narrows |
| west.supply_slack | 1/1.5/2 | 0.9/1.15/1.5 (mini) | C | endorse |
