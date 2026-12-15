# US exposure to Chinese retaliation, and what investment buys back

Owner: the US-exposure agent (v3, stage A). Written 2026-11-04; version 2 the same day, after two adversarial checks
(`verify_1.md`, `verify_2.md`; what changed is in section 7). Read-only use of the repo: nothing in `model/`, `params/`,
`configs/`, `runs/` or `evidence/` was changed, and no model was run. Every number here is a row of `us_exposure.csv`
(137 rows: F = the record, M = a reading of the canonical run `runs/p6-828e7d2c5ed8`, I and O = the inputs and outputs of the
separate dollar estimate). Scripts: `make_us_cost.py` (the estimate, under 2 seconds, under 100 MB) and `build_csv.py`.

## 0. Short version (for P2.1)

1. **China's toolkit is licensing, not a single switch.** Since 2023 MOFCOM has built a ladder: licences on gallium and
   germanium (2023), a ban on gallium, germanium and antimony to the US (December 2024), licences on tungsten and four other
   metals (February 2025), licences on seven rare earths and the magnets that contain them (April 2025, still in force), an
   October 2025 package with a 0.1% extraterritorial rule, rare-earth technology, battery cells and graphite anode (suspended
   until **10 November 2026**), a firm-specific export ban (Nexperia, October 2025), and a ban aimed at Japan's military end
   users (January 2026). Easing comes through licences, which Beijing can withdraw without a new legal act (F01-F10; B3).
2. **The US is exposed in carmaking, defence and electronics, not in the AI build-out the model measures.** Direct US imports
   of these materials are small in dollars: metal permanent magnets USD 0.41bn, rare-earth compounds USD 0.17bn, gallium metal
   USD 15m, germanium USD 66m (2025). What makes them matter is where they sit. A one-month magnet trough in May 2025 shut
   Ford plants for up to three weeks; the Nexperia ban cut Honda's sales forecast by 110,000 vehicles and its operating profit
   by about USD 1bn (a Japanese firm, mostly in Mexico); a Chinese-made magnet alloy halted F-35 deliveries for about five to
   six weeks in 2022 (F28-F30).
3. **The model finds the West's own delay small**: under the truce collapse (TC) its median is 0 in every year and its 95th
   percentile is about 1 month at year 2 and 1.5 months at year 4 (M01). That is defensible for the minerals China has
   actually restricted, which the US has rerouted around at higher prices (US gallium imports more than doubled in 2025 while
   China's exports fell 94%). It is not a statement about Chinese retaliation as a whole: the TC case does not cut
   Chinese-made electronics, optical modules or the Japanese and Korean chemical chain, and the model counts only new AI data
   centres. Under the stress case that does cut them (R4) the West's own delay is about 1 month at the median and 4 months at
   the 95th percentile by year 2 (M02).
4. **A separate dollar estimate (NOT a model output)** of the first 12 months, without batteries: about **USD 3bn** under the
   truce collapse (90% interval USD 0.9-7.5bn), **USD 4bn** (1.9-9.0bn) under a historical-size embargo (R2w), and
   **USD 8bn** (5.0-14.4bn) under the broad-cutoff stress case (R4). If China also withheld the non-EV lithium-ion cells the
   US buys from it, which no Chinese control has tried, add about USD 2bn in R2w or R4 (section 4). It counts price premiums,
   lost US vehicle output and USGS's estimate of output lost downstream of gallium and germanium; defence, embedded
   electronics and wider effects are left out.
5. **Investment buys back years 3 and later, not years 1-2.** Announced US magnet capacity (about 30,000 t a year across MP
   Materials, USA Rare Earth and Vulcan, much of it targets) is about 2.7 times the US need for Chinese-origin magnets at the
   central (5,548 t of direct Chinese shipments in 2025, times 2 for magnets inside imported assemblies), and two gallium
   plants with US money (Atalco, up to 50 t a year; Wagerup, 100 t shared with Japan) exceed US gallium use (19 t). But on
   the record, new non-Chinese plants deliver about 5% of announced capacity two years after a shock and 30% after four
   (B11), and the model already holds the West to that clock. Inside the window the article leads with, stockpiles are the
   lever that can work. A model variant `west_derisk` is proposed in section 5.

Suggested sentence for P2.1, written to underclaim:

> In the model, China's mineral retaliation barely slows America's AI build-out: data centres are small buyers of magnets
> and gallium, and the US has found other suppliers before. The costs land elsewhere. We estimate (separately from the model)
> that a collapse of the trade truce would cost US buyers and US car plants roughly $3 billion in its first year, with a
> wide range. New American magnet and gallium plants should help from about the third year; before then, stockpiles are
> the main lever.

## 1. China's retaliation toolkit, from the record

| Instrument | Date | What it covers | Status 4 Nov 2026 | Measured effect | Row |
|---|---|---|---|---|---|
| MOFCOM/GAC Ann. 2023 No. 23 | 1 Aug 2023 | Gallium and germanium licensing | In force | Gallium exports zero in Aug-Sep 2023, then a lower plateau | F01 |
| Ann. 2024 No. 46 | 3 Dec 2024 | Art. 1 dual-use ban on US military users; Art. 2 gallium, germanium, antimony, superhard materials to the US | Art. 1 in force; Art. 2 suspended to **27 Nov 2026** (Ann. 2025 No. 72) | China's gallium exports -94% in 2025; antimony -80 to -89% | F02, F13 |
| Ann. 2025 No. 10 | Feb 2025 | Tungsten, tellurium, bismuth, molybdenum, indium | In force | Tungsten concentrate USD 266 to 551/mtu during 2025 | F03, F24 |
| Ann. 2025 No. 18 | 4 Apr 2025 | Sm, Gd, Tb, Dy, Lu, Sc, Y and magnets containing them | In force; general licences to some exporters | Magnet exports to the US -93% in May 2025 | F04, F11 |
| Ann. 2025 Nos. 55-58, 61, 62 | 9 Oct 2025 | Five more rare earths; the 0.1% rule on foreign-made goods (61); rare-earth technology (62); high-energy cells, cathode, graphite anode (58) | Suspended to **10 Nov 2026** (Ann. 2025 No. 70) | Never took effect | F05 |
| Nexperia export ban | 4 Oct 2025 | Nexperia China and subcontractors | Eased by exemptions 1-9 Nov 2025 | First carmaker cut 23 days later; Honda's sales forecast -110,000 vehicles | F08, F29 |
| Ann. 2026 No. 1 | 6 Jan 2026 | Dual-use exports to Japanese military end users, with re-exporter liability | In force | Japan's yttrium oxide imports from China -84 to -100% in 2026 | F07 |
| Ann. 2026 No. 48 (MOFCOM/MOST) | 16 Oct 2026 | Draft technology export catalogue (AI, PV, biomed); interim registration | Comment period to 15 Nov 2026 | Too early | F09 |
| Unreliable entity list; Decree 835 | 2025; April 2026 | Firm listings; blocking rules against foreign extraterritorial measures | In force | Not measured | F10 |

Three points the article can make from this:

- **The suspension clock runs out this month.** The October 2025 package is suspended until 10 November 2026 and Art. 2 of
  the December 2024 ban until 27 November 2026. Neither we nor the verifier found a MOFCOM notice extending either by
  4 November (F06). One secondary report of an extension to 10 January 2027 could not be confirmed. The model's truce
  collapse (TC) is the case where these suspensions lapse and the rare-earth cut is broadened.
- **Licences, not laws, are the throttle.** No Chinese export-control instrument in the record has been repealed; two were
  suspended; easing meant licences being issued, which can stop again without a new act (B3).
- **A fast return to normal flows has come only with a US concession**, and even then not for every input: after Busan, China's
  gallium exports were 600 kg in eight months of 2026 against 14,364 kg in 2024 (F13; B3).

How the model encodes it (`configs/toy.yaml`, phase6.retaliation; rows in `params/`):

| Code | Meaning | Depth row (low / central / high, share of pre-control flow withheld) |
|---|---|---|
| R0 | none | - |
| TC | truce collapse, sustained: magnets (Dy grades and plain NdFeB), gallium, germanium, tungsten, InP, Faraday rotators, data-centre cells; cascade 1 (the 0.1% rule extended to allied suppliers' Chinese material) | `retal.TC.depth.metals` 0.15 / 0.75 / 1 (Ga, Ge); `.ree` 0.25 / 0.75 / 1 (magnets, Faraday); `.cells` 0 / 0.1 / 0.5; `retal.TC.depth` 0.15 / 0.75 / 1 (W, InP); all four share one quantile |
| TCf | TC, eased if the US executive folds | `fold.prob` 0.2 / 0.44 / 0.9; `fold.retal_relief` 0.3 / 0.7 / 1 |
| TC6 | TC without cells | as TC |
| R2w | embargo of a historical-size package (Dy-grade magnets, Ga, Ge, W, InP, Faraday, cells; not plain NdFeB) | `retal.R2.depth` 0.6 / 0.9 / 1; `retal.cascade` 0 / 0.5 / 1 |
| R3, R3NL | aimed at Japan's or the EU node's Chinese upstream | `retal.R3.depth` 0.35 / 0.85 / 1 |
| R4 | sustained broad cutoff, stress test: adds transformers, electrical steel, electronics, PV, HF, optical modules | 1.0 on every input, cascade 1 |

Antimony and graphite are in the record's packages but are not inputs of the model's West block (they do not enter the AI
data-centre build-out the model measures). Antimony is priced in the separate estimate; graphite only through cells.

## 2. US exposure, by input

| Input | US import reliance; China's share | Who in the US depends on it | What happened after past controls | Rows |
|---|---|---|---|---|
| Permanent magnets | US imports of metal permanent magnets (HS 8505.11, NdFeB, SmCo, AlNiCo) USD 0.41bn (2025), China 73% by value; of which sintered NdFeB from China 5,548 t, USD 183m; China makes 94% of the world's sintered magnets | Cars (traction motors, power steering), defence (F-35, munitions, actuators), data-centre fans, pumps and chillers, wind | May 2025: China's exports to the US -93%; Ford plants shut up to three weeks; US direct NdFeB import unit value did not rise (USD 36/kg 2024, 33/kg 2025) | F11, F12, F19, F20, F28 |
| Rare-earth oxides and metals (Dy, Tb, Y) | Net import reliance 67% (2025); China 71% of imports 2021-24 | Magnet makers, defence alloys, gas-turbine coatings (yttrium) | Dy oxide in Europe nearly x3 within a month of April 2025; Dy oxide USD 2,500-3,500/kg and Tb oxide 5,000-8,000/kg by Oct 2026 (Fastmarkets CIP global, quoted ranges; most trades reported below them) | F18, I.m.ree |
| Gallium | 100% import reliant; China 99% of world primary supply; 18% of US metal imports 2021-24 | ICs 73% (GaN radar and power, defence, high-performance computing), optoelectronics 26% | China's exports -94% in 2025, yet US imports rose 119% (Canada, Germany, Japan); US import unit value +30%, spot +200% | F13-F17 |
| Germanium | Net import reliance over 50%; China 23% of imports (41% of metal) | Fibre optics (largest US use), infrared optics, satellite solar cells | Metal imports -67% in 2025; price USD 1,991 to 4,100/kg | F21 |
| Antimony | Net import reliance 91%; China 55% of metal and oxide | Flame retardants 49%, lead-acid batteries and ammunition 40% | Under China's ban, US oxide imports rose from 24,000 t to 39,000 t (2025e) and apparent consumption by 57%, while the price rose x2.4 | F22 |
| Tungsten | Net import reliance over 50%; China 79% of world mine output | Cemented carbide tooling 60%; WF6 for chip fabs | Concentrate price x2.1 during 2025 | F24 |
| Graphite and anode material | 100% import reliant; China 46% of natural graphite, 55% of anode material | EV and storage batteries | Anode controls (Ann. 58) suspended before taking effect | F23 |
| Lithium-ion batteries | US imports USD 20.1bn (2025), China USD 11.9bn; non-EV from China USD 10.7bn in 2025, falling to a USD 5.5bn annual rate in 2026 | Grid and data-centre storage, UPS, EVs | Chinese cell controls never took effect (only cells of at least 300 Wh/kg were listed) | F25 |
| Legacy chips | Not measurable in trade data | Cars, industrial equipment | Nexperia: Honda's sales forecast -110,000 vehicles, JPY 150bn | F29 |
| Optical modules | Under 3% of US arrivals made in China, but Chinese-owned firms make about 60% of datacom optics (in Thailand and Vietnam) | Every AI data centre | No Chinese control so far | F26 |

The pattern: the US itself imports little of these materials directly, and every direct ban on the US has been rerouted at
a higher price. The exposure is in the conduits (magnets inside Mexican and Asian assemblies, Japan and Korea, which take 97%
and 76% of their imported hydrogen fluoride from China, Chinese-owned optics plants in Thailand) and in the
industries that cannot wait (car plants with weeks of stock, defence programmes bound by DFARS sourcing rules from
1 January 2027) (F26, F27, F31; B10).

## 3. How the model represents the West's side, and whether it is defensible

**What the retal.* rows do.** In the West block (`west_mode: sites`, `docs/ASSUMPTIONS.md`), a retaliation case removes the
withheld share of the Chinese supply of each input to the US AI data-centre build-out, net of what is already withheld today
(`pre_cut`, under `retal_depth: total`). The loss is then softened, in order, by planned diversification (`sub_cover`),
rerouting, stocks, a fallback chemistry for UPS cells, redesign after a lag, supply response, and data centres outbidding
other buyers (`outbid`). For the minerals (`west.sites.soften_delayed`: Dy and plain magnets, gallium, germanium, tungsten)
everything but stocks and outbidding sits inside one recovery limit (`west.<j>.soften_full_q`, with a flat start of
`west.soften_delay`), and planned diversification counts against that limit (`west_sub_budget: limit`). Under cascade 1,
allied nodes (Japan, Korea, Taiwan, the EU, Southeast Asia) also lose their Chinese upstream for the same inputs. The
West's own delay is how many months later the West reaches the compute it would have had; the additional compute gap is
China's delay minus it.

**What it gives.** Under TC (S. 4281, no reprioritisation): median 0 months in every year; 95th percentile 0.0 at year 1,
1.0 at year 2, 1.5 at year 4; over 1 month in 0.9%, 4.8% and 8.0% of draws (M01). In 733 of 1,000 draws the run records no
binding West stage (`west_stage|TC` = none); where it records one, it is finished sites (152, magnets and cells) or optics
(85) (M04). The truce collapse moves the headline little: on the headline (the NDAA as written + RASA, AI work first),
6.5 months of additional compute gap at year 2 under TC and 6.3 with the US fold drawn (M05). These are v2's canonical-run
numbers, before the approved RASA phase-out change; re-read them from the v3 run.

**Why it is small.**
1. *Data centres are small buyers.* The model's data-centre shares of each market run from 0.3-10% (magnets) to 20-90%
   (InP), and data centres can win back part of their lost supply from other buyers (`outbid` 0 / 0.3 / 1). In 2025 a Ford
   line stopped while no data-centre disruption was reported.
2. *Much of the cut is already in the baseline.* Gallium (`pre_cut` 0.15 / 0.5 / 0.97) and germanium (0.4 / 0.8 / 0.97)
   flows to the US are already near zero, so a new ban takes little more (`docs/ASSUMPTIONS.md`, open item 10).
3. *The record shows rerouting.* US gallium imports rose 119% in 2025 while China's exports fell 94%; US antimony oxide
   imports rose by about 60% under China's ban (F14, F15, F22).
4. *The compute path grows fast.* New AI power grows 3-20% a quarter (central 13%), so a shortfall of a few percent is a
   few weeks of delay.
5. *The rank correlations agree:* the depth rows (+0.28), magnet supply capacity (-0.23), the West's common adjustment
   factor (-0.20) and redesign and diversification rows (-0.17 to -0.20) carry what spread there is (M07).

**Is it defensible?** For the channel it covers (the minerals China has restricted, reaching new US AI data centres), yes:
the record since 2023 is rerouting at higher prices, not stopped data centres, and the ranges are wide. Three limits should
be said in the article or the caption:
- *Scope.* The model counts only new US AI data-centre capacity. Spares for the installed base, Western chip fabs' own
  inputs, cars and defence are outside it (`docs/ASSUMPTIONS.md`, "What does not make sense in the current West block",
  items 7-10, which the `sites` trial leaves open). The 2025 costs fell on those.
- *TC's input set.* TC leaves out the largest exposures B10 found: Chinese-owned optical module makers (about 60% of
  datacom optics), electronics and PCBs, and the Japanese and Korean chemical chain (`node.JP.hf`). Only R4 cuts them, and
  there the West's own delay is 0.9 months at the median and 4.0 at the 95th percentile by year 2 (M02); under S. 4281
  with AI work first, the additional compute gap at year 2 is then -0.7 months (-3.8 to 0.3): the US would lose more than
  China in most draws (SCENARIOS.md S5).
- *A Nexperia-type action is not in TC.* Legacy chips enter only through the electronics input, which only R4 cuts.

Recommendation for the text: "In the model, the minerals China has restricted so far barely slow the US AI build-out. A
broader cutoff, including Chinese-made electronics and optics, is a stress test the model runs separately; there the US
loses up to about four months by year 2." No change to the default is proposed here. A TC variant that adds
`optics_module` at a sourced depth would close the main gap; it needs a depth row with evidence (no Chinese control on
optics exists, so its depth would be a judgement) and is left to the MODELER and Quinn.

## 4. A separate dollar estimate of US costs (NOT a model output)

**This is not a MATCH output.** MATCH has no dollar variable. The estimate prices what the model leaves out, in the model's
retaliation cases, using the model's own depth rows (and `pre_cut` rows) for how deep each cut goes. It covers the first 12
months after a cut begins. Script: `make_us_cost.py` (version 2); inputs I.* and outputs O.* in `us_exposure.csv`. Where the
estimate's coverage differs from the model's case, it says so: R2w's magnet cut reaches only Dy-grade magnets, as in the
model (`dyshare.magnets`); in TC and R2w only the licensed rare-earth elements are priced (`ctrl.ree`).

**Method.**
- (A) *Price premiums.* For each material, cost = annual US value at pre-control prices x the share the case's control
  reaches x (price under a full cut / price before - 1) x (the extra share withheld beyond today's). The multipliers come from
  the 2023-26 episodes (gallium +30% in US unit values to +200% spot; germanium x2.1; antimony x2.4; tungsten x1.5-2.1;
  Dy oxide x3). Bases are imports at 2024 or 2025 prices; germanium is deflated to 2024 prices so the 2025 rise is not
  counted twice.
- (B) *Lost US vehicle output.* US motor-vehicle value added (BEA via FRED, USD 190.9bn, 2024) / 52 x weeks of stoppage x
  share of US output at affected plants x (1 - share made up later), scaled by the magnet depth. In R4 a Nexperia-type
  legacy-chip outage is added. These inputs are judgements anchored on Ford (three weeks after a one-month trough) and
  Honda (110,000 vehicles, about USD 1bn; a size anchor only, not counted as US harm). The central is a 2025-size episode;
  the high end (26 weeks) allows for a sustained cut outlasting stocks.
- (C) *Output lost downstream of gallium and germanium.* USGS (OFR 2024-1057) estimates that a complete restriction of
  China's gallium and germanium exports would lower US GDP by USD 3.4bn (1.7-9.0bn), 3.1bn of it from gallium, over 40% in
  semiconductor device manufacturing (F53). Here that loss is scaled by the extra share each case withholds (a linear
  reading: judgement).
- *Cells, a separate line, never in the headline.* The model's cell row is data-centre UPS and storage cells, and no Chinese
  control has covered the cells the US imports for storage. The line prices what it would cost if China withheld non-EV
  lithium-ion cells at the case's depth: base USD 5.5-10.7bn a year of non-EV Chinese cells (2026 run-rate to 2025; the
  flow is falling), times a judged origin premium of 10-60% (central 30%).
- *Interval.* 200,000 draws, each input from a PERT on its low / central / high (the model's default family), every depth
  row on one shared quantile (as the model draws them). The interval is simulated, not a corner case.

**Results, USD bn, first 12 months: median (5th-95th percentile); total also with the 25th-75th in brackets**

| Case | Price premiums (A) | Vehicles (B) | Ga/Ge downstream (C) | Total, without cells | Cells line (separate) |
|---|---|---|---|---|---|
| TC, truce collapse | 0.6 (0.2-1.2) | 1.6 (0.4-5.4) | 0.6 (0-2.1) | **3.0 (0.9-7.5)** [1.9-4.5] | 0.3 (0.1-0.9) |
| R2w, historical-size embargo | 0.7 (0.3-1.1) | 2.1 (0.5-6.7) | 1.2 (0.2-2.7) | **4.2 (1.9-9.0)** [3.1-5.8] | 2.1 (1.1-3.5) |
| R4, broad cutoff (stress) | 1.4 (0.9-2.1) | 5.0 (2.1-10.9) | 1.7 (0.7-3.4) | **8.3 (5.0-14.4)** [6.7-10.4] | 2.5 (1.3-4.0) |

(Medians of components do not add to the median total.)

How to read it:
- Under TC lost vehicle output is about half the median total; the price premiums are small because the US imports little
  directly (magnets 0.30, tungsten 0.14, rare earths 0.08 of the 0.6), and gallium's downstream term is small at the median
  because most gallium is already withheld today.
- R2w is larger than TC because its depth starts higher (`retal.R2.depth` 0.6-1, against TC's 0.15-1), even though it
  reaches fewer magnets.
- What drives the TC spread: the depth (rank correlation 0.62), the weeks of stoppage (0.54), the share of output affected
  (0.29), and, against, the share already withheld of gallium (-0.24) and the share of lost output made up later (-0.21)
  (`us_cost_tc_drivers.csv`). Two of the three largest drivers are judgements (grade C).
- Scale: USD 3.0bn is about 1.6% of a year of US motor-vehicle value added.

**What it leaves out (so it most likely understates):** defence programme delays and waivers (the F-35 case had no published
cost); magnets and chips embedded in imported goods beyond the embedded multiple (1 / 2 / 4, a judgement); electronics,
optics and transformers outside R4; graphite anode beyond cells; second-round effects on prices, employment and markets;
years after the first. It also leaves out gains (US producers selling at higher prices). It is not netted against anything.
Two biases run the other way and are small: (A) prices the whole base at the higher price while (B) treats part of the
magnet volume as not arriving; and the USGS figure partly overlaps the gallium and germanium premiums (together under
USD 30m at the R4 median).

## 5. What supply-chain investment buys back

**The programmes (public commitments, mostly loans and equity, not grants):**

| Programme | Commitment | Capacity and timing | Row |
|---|---|---|---|
| MP Materials-DoD (Jul 2025) | USD 400m preferred equity; NdPr floor USD 110/kg for 10 years; USD 150m loan for heavy rare-earth separation; USD 1bn bank financing | 10X plant commissioning 2028; about 10,000 t a year of US magnets once built; a DoD-backed offtake guarantee for all 10X output for 10 years (sold to defence and commercial buyers) | F40 |
| MP Independence, Fort Worth | (company) | 1,000 t nameplate; first commercial shipments expected 2026Q4 | F41 |
| Vulcan Elements (Nov 2025) | USD 620m conditional OSC loan; USD 50m from Commerce (form differs across reports); ReElement's USD 80m loan process withdrawn | Target 10,000 t a year (recycling-led), Benson NC | F42 |
| USA Rare Earth (Jan 2026) | Non-binding CHIPS LOI, USD 1.6bn | Stillwater first line 600 t a year in 2026Q1 (1,200 t announced; 10-K extract in B11); target 10,000 t | F43 |
| Atalco, Gramercy LA | DoW USD 400m preferred equity in two tranches (Jan and Aug 2026), plus private capital | Up to 50 t a year of gallium (a ceiling); pilot circuit in testing, first output expected autumn 2026 | F45 |
| Alcoa-Sojitz Wagerup gallium | US equity about USD 174m (secondary; one outlet USD 93m), Australia A$200m, Japan | 100 t a year (about 10% of world supply); FID July 2026, ground broken August 2026, built in phases; first output not dated by Alcoa | F44 |
| DPA Title III, DOE | USD 29.9m gallium demo; USD 80m antimony; tungsten awards in Nevada, New Brunswick, Yukon | Demonstration and mine stages | F46, F50 |
| Project Vault (Feb 2026) | Civilian stockpile, EXIM loan up to USD 10bn plus about USD 1.7-2bn private (about USD 12bn headline); GM, Stellantis, Boeing, Corning, GE Vernova, Google among users | Composition not published; reports differ (one names gallium, cobalt, lithium, rare earths; another antimony, cobalt, copper, graphite, lead, nickel, silicon) | F48 |
| DLA (FY2025 plan) | Potential acquisitions for the national defence stockpile | 300 t NdPr oxide, 450 t NdFeB block, 60 t SmCo | F49 |

**What it buys, on the record.** Announced capacity is large next to the US need. Magnets: about 30,000 t a year announced
(of which about 10,000 t is MP's, built or financed; the rest targets), against a US need for
Chinese-origin magnets of about 11,100 t (5,548 t direct, times the central embedded multiple of 2; 5,500-22,200 t across
1-4). At B11's ratios of achieved to announced capacity (0 / 0.05 / 0.3 at two years, 0.1 / 0.3 / 0.5 at four), that is
about 14% of the need at year 2 and 80% at year 4 at the central. Gallium: the two plants with US money (Atalco up to
50 t, Wagerup 100 t shared with Japan) against 19 t of US use; the 310 t of announced non-Chinese gallium (CSIS, July 2025)
predates both and includes European plants that do not serve US buyers. But announced capacity arrives slowly: MP's
Independence plant had no reported commercial tonnage six quarters after the April 2025 shock, and one announced gallium
plant (Nyrstar Clarksville) was shelved (F41, F47). Heavy rare earths are the hardest: Lynas made 62 t of Dy and Tb in its
first full year against about 170 t a year that Japan alone needs (F52). So in years 1-2 after the cuts begin (about
2028-29), investment mainly buys gallium and some plain NdFeB; Dy-grade magnets and germanium stay exposed, and stockpiles
are the lever that works inside the window.

**What the model already holds.** For the minerals, the model's recovery limit (`west.<j>.soften_full_q`, default
16-28-60 quarters with a flat start) is fitted to the same record (B11: about 5% back at two years), and planned
diversification (`sub_cover`) counts against it. Raising `sub_cover` or bringing `sub_end_yr` forward therefore changes
nothing in years 1-2: the limit, not the plan, binds. An investment scenario has to move the recovery clock itself, and it
should, because the record behind the default had one programme at a time and smaller capacity than now announced.

**Proposed model scenario `west_derisk`** (for the MODELER; nothing here is applied). A flag `model.west_derisk`:
`none` (default, unchanged) | `invest` | `stock` | `both`. Each row below has a twin `<row>.derisk`, read in its place
under the matching value (the pattern of `allyfold.NL.solo_prob_fold.sens` under `nl_joint`, `configs/toy.yaml` l.560-562).
Variants: `west_derisk_invest`, `west_derisk_stock`, `west_derisk` (both). These are policy conditions ("if the US funds and
fills these programmes"), not estimates of today's world, so they sit beside the default and are never averaged. Each
needs a row in `evidence/tables/parameter_rows.csv` and `derivations.csv` and a D-HC entry. All are grade C: the capacity
figures are A-B, the ratios B, the mapping onto the model's rows a judgement.

| Row | Default (low / central / high) | `.derisk` | Read under | Basis |
|---|---|---|---|---|
| `west.nd_magnet.soften_full_q` | 6 / 28 / 60 q | **6 / 22 / 60** | invest | Share back at quarter k is ((k / full_q) - delay) / (1 - delay); with the central delay 0.25, full_q 22 gives 15% at quarter 8 and 64% at quarter 16: the central coverage above (30,000 t x 0.05 / 11,100 t at two years; x 0.3 at four, 0.8, so 64% is below it). High end unchanged: MP alone (10,000 t) against the high need (22,200 t) at the low four-year ratio (0.1) gives 5% at quarter 16, which the default's 60 already allows. Low end unchanged. |
| `west.gallium.soften_full_q` | 16 / 28 / 60 q | **8 / 17 / 28** | invest | US-allocated new output (Atalco 50 t; a judged third of Wagerup, 33 t) against the Chinese-origin US supply at the cut (19 t US use x `west.gallium.china_share` central 0.7, about 13 t): x 0.05 at two years gives about 30% back at quarter 8, which full_q 17 gives at delay 0.25. Low 8: all back by quarter 8 if the two-year ratio is 0.3. High 28 (the default central): Atalco's pilot slips and Wagerup's output goes mostly to Japan (Nyrstar's shelving is the precedent). |
| `west.nd_magnet.stock_months`, `west.dy_magnet.stock_months` | 1 / 2.5 / 12 | **1 / 3.5 / 15** | stock | Project Vault's EXIM loan (USD 10bn) is 15 times the 2025 US import value of magnets, rare-earth compounds, gallium and germanium (USD 0.65bn): each 1% of Vault held in these is about 1.8 months of US imports. Vault names rare earths (oxide), not magnets, and oxide needs magnet-making capacity to help, so the increment here is +0 / +1 / +3 months (judgement: 0 / 0.5% / 1.5% of Vault). Assumes Vault releases reach the site-equipment chain (fans, pumps, chillers); one hyperscaler (Google) is a named user. DLA stock is not counted: it is released for defence. |
| `west.gallium.stock_months` | 1.5 / 2.2 / 6 | **1.5 / 4 / 12** | stock | As above, +0 / +2 / +6 months (0 / 1% / 3% of Vault): gallium is named in one Vault report (Washington Times, 2 Feb 2026), not in the others; low end 0 for that reason. |
| `west.germanium.stock_months` | 1 / 2 / 8 | **1 / 3 / 11** | stock | +0 / +1 / +3 months: germanium is named in no Vault report, and it has no announced US capacity, so this is its only lever. |
| `west.tungsten.stock_months` | 1 / 4 / 12 | **1 / 5 / 15** | stock | +0 / +1 / +3 months: not named in any Vault report; DPA tungsten mines are not producing. |

What does not change, and why:
- **No `retal.*` row changes.** The depth of a cut is Beijing's choice, and investment does not change what China withholds;
  it changes what the West does without. Keeping the depth fixed is what makes the comparison a test of the investment.
- **No `sub_cover` or `sub_end_yr` twin.** Under `west_sub_budget: limit` they act only after the limit releases them (the
  version 1 proposal twinned them and would have shown nothing in years 1-2).
- **`west.nd_magnet.supply_own` and `west.nd_magnet.origin_share` unchanged**, so new capacity is not counted both as a
  faster recovery and as a smaller Chinese share or a larger supply.
- **`west.dy_magnet.soften_full_q` and `west.soften_delay` unchanged.** Heavy rare-earth separation outside China is about
  62 t a year (Lynas) and MP's is loan-stage; `soften_delay` is one row for every delayed mineral, including those with no
  programme.
- **`outbid`, `alpha`, `design_out` unchanged.** Investment buys supply and stock, not bargaining power or redesign.
- **One channel the model does not hold: the fold.** The June 2025 US concessions were traded for magnets ("We put that in
  the trade deal with the magnets", Lutnick, via B3). A less exposed West plausibly folds less. A sensitivity with a lower
  `fold.prob` under `west_derisk` would test that, but no source gives the size; it is Quinn's call whether to add it.

**What the variant can be expected to show.** Because the West's own delay under TC is already 0 at the median,
`west_derisk` cannot move the median additional compute gap. The `stock` twins can lower the upper tail in years 1-2
(today 1.0 month at year 2, 95th percentile, under TC; 4.0 under R4); the `invest` twins act mostly from year 3 (at the
central, 15% of the magnet cut is back at quarter 8 against 5% today). Suggested pairs: the headline (NDAA as written +
RASA, AI work first) under TC and TCf, and S. 4281 (M-mix) under R4, each with `none`, `stock`, `invest` and `both`. Not run
here.

## 6. Open items

1. Whether MOFCOM extends the 10 November and 27 November 2026 suspensions (F06). Check mofcom.gov.cn after 10 November.
2. The Vulcan Elements loan is conditional and the USA Rare Earth LOI non-binding; ReElement's USD 80m was withdrawn.
3. Wagerup has no dated first output; the US equity amount is secondary and conflicting (USD 174m or 93m).
4. Project Vault's holdings by material are not public and the reported lists differ; every `stock_months.derisk` value
   rests on judgement.
5. The embedded-magnet multiple (1 / 2 / 4), the Dy-grade share of magnet imports, the licensed share of rare-earth imports,
   the cell origin premium and the vehicle-stoppage inputs are judgements; no source measures them.
6. The FY2026 NDAA sec. 848 change to the 2027 DFARS magnet rule comes from a law-firm note; the statute was not read.
7. Decree 835's date: law-firm alerts give 7 and 13 April 2026; the gov.cn text was not opened.

## 7. Changes in version 2, and verifier points not taken

**Changes** (v1 numbers in brackets): the cell term left the headline and is now a separate line on non-EV Chinese cells
at a judged origin premium (v1 applied the case depth to all USD 11.9bn of 2025 Chinese battery imports at BNEF's
regional pack gap); R2w's magnet premium reaches only Dy-grade magnets; rare-earth compounds are priced only for licensed
elements in TC and R2w; a downstream term (C) for gallium and germanium from USGS OFR 2024-1057; vehicle value added
190.9bn (185.9bn); germanium deflated to 2024 prices; antimony base on imports; weeks of stoppage high end 26 (13).
Totals: TC 3.0bn (2.7), R2w 4.2bn (7.1), R4 8.3bn (10.7). The P2.1 sentence no longer says "$7 billion or more if
batteries are included". The ASML comparison was dropped. Atalco, Wagerup, Vulcan, Project Vault, Honda, F-35, Dy/Tb price
labels, the magnet HS label, citations (archive path of `west_softeners.md`, USAR 10-K) and the antimony "1.9 times" claim
(no source; replaced by USGS figures) were corrected. In section 5 the `sub_cover` and `sub_end_yr` twins were replaced by
`soften_full_q` twins, the DLA increment was dropped, coverage is computed against direct x embedded magnets, and the 10X
offtake is described as a guarantee, not DoD use.

**Verifier points not taken:**
- verify_2 M2 (stoppage weeks as a formula of depth and stock): not taken; the formula ignores the licences, redesign and
  reallocation seen in 2025, so the high end was widened to 26 weeks instead and the central labelled a 2025-size episode.
- verify_2 L1 (A and B overlap at high depth): not changed; most withheld volume has been rerouted at the higher price,
  so the overlap is small; stated in section 4.
- verify_2 L2 (multipliers observed at depth near 0.9, not 1): not changed; a small understatement, consistent with
  underclaiming.
- verify_1 8 (use the NdFeB-only USD 183m as the magnet base): not taken; SmCo magnets are also licensed (samarium), so the
  HS 8505.11 value is the right base; the label is corrected.
- verify_1 1 (2026 run-rate base for all cells): taken in a different form; the base is now non-EV Chinese cells over the
  2026 run-rate to the 2025 value, and outside the headline.
- verify_1 14, Decree 835's date: not resolved; both dates stated, gov.cn not opened (open item 7).
- verify_2 H3 (re-derive the `sub_end_yr` twins): moot; those twins were dropped (H2). Its finding about the default is
  passed on below.

## For the article

In the model, China's mineral retaliation barely slows the US AI build-out, because data centres buy little of these
materials and the US has rerouted around past bans at higher prices. The costs fall on carmakers, defence and electronics,
which the model does not count. A separate rough estimate puts the first-year cost of a truce collapse to US buyers and US
car plants at about $3 billion, with a range from under $1 billion to about $7.5 billion that rests mostly on judgements
about how long plants stop. New magnet and gallium plants backed by federal money should help from about the third year
after the cuts begin; in the first two years, stockpiles are the main lever, and how much they hold is not public.

## For the model

1. **`west_derisk` scenario** (section 5): flag `model.west_derisk` none | invest | stock | both, twin rows
   `west.nd_magnet.soften_full_q.derisk` 6 / 22 / 60 q, `west.gallium.soften_full_q.derisk` 8 / 17 / 28 q,
   `west.nd_magnet.stock_months.derisk` and `west.dy_magnet.stock_months.derisk` 1 / 3.5 / 15, `west.gallium.stock_months.derisk`
   1.5 / 4 / 12, `west.germanium.stock_months.derisk` 1 / 3 / 11, `west.tungsten.stock_months.derisk` 1 / 5 / 15 months; all
   grade C, sources F40-F48, F51 and B11 rows sub.announced_to_actual; variants `west_derisk_invest`, `west_derisk_stock`,
   `west_derisk`; never averaged with the default. Report pairs as in section 5.
2. **Finding: the default `sub_end_yr` rows** (2028 / 2029 / 2033, note "Placeholder") put half of the Chinese share replaced
   by 2029 at the central, against B11's 0 / 0.05 / 0.3 at two years. Inert under the default `west_sub_budget: limit` for the
   minerals, but live under the `sum` variant and for the non-mineral inputs; worth a sourced note.
3. **Finding: `retal.R2.depth`'s note** says the low end was raised to 0.81 by the census correction (B3-009-c1), but the row
   is 0.6 / 0.9 / 1 in `params/scenario.csv` and the canonical `params_used.csv`. One of them is wrong.
4. **Finding: `west.dy_magnet.sub_cover`** (0 / 0.5 / 1) may be generous next to B11's heavy rare-earth ceiling row
   (0 / 0.3 / 0.8); inert under the limit for now.
5. No change to any `retal.*` row or to the defaults is proposed.
