# Finished optical transceivers: what a Chinese cut would do to the US AI build-out

**The estimates here are separate estimates, NOT MATCH model outputs.** Only the West-delay numbers quoted from
`../us_cost/US_COST.md` are model output. No model was run. Every number is a row of `optics.csv` (F = sourced fact,
E = input to the estimate, O = output of the estimate), with a source and a grade.

Grades follow the repo:
- **A**: official data, a filing, or the actor's own words, opened.
- **B**: reputable press quoting the company or an official, or two outlets that agree.
- **C**: one secondary source, or my arithmetic on A/B data.
- **D**: judgement, recall, or not checked.

The arithmetic is in `optics_estimate.py` (20,000 draws, seed 20261112; it runs in about a second) and its output is in
`optics_estimate_output.txt`. Research date: 2026-11-12. Channel analyst: optics.

## The short version

1. **The exposure is large and not in customs data.**
   - Chinese-headquartered makers sell about 60% of the world's datacom optics (Cignal AI, F01, C). Innolight alone has 34%.
   - About 62% of Innolight's revenue comes from US customers (F03, B).
   - Under 3% of US arrivals are made in China (F05, A), because the modules are made in Thailand, Taiwan and Vietnam.
   - So China cannot cut this with an export ban at its own border. It has to order its own firms, or stop the
     Chinese-made parts that go into modules assembled abroad.
2. **No Chinese control on modules exists** (F14, C). China has controls on the inputs:
   - InP and indium compounds since February 2025. AXT still had no permits to ship to US customers' US sites in mid-2026
     (F16, A).
   - Gallium compounds, including InGaAs.
   - Terbium, which feeds the Faraday rotators inside the isolators.
   - One episode has already hit the chain. Granopt, a Japanese maker, cut Faraday rotator output from January 2026
     because Chinese licences for its substrate supplier's feed were delayed (F17, B). New capacity at Oxide, also in
     Japan, comes 8-13 months later (F19, B).
   - The live trade action on optics so far is American: an FCC draft ban on new Chinese transceiver models, and
     Innolight on the DoD 1260H list (F23, B).
3. **Rough delay to the US AI build-out from optics alone.** These are separate estimates, not model outputs, given as
   median [5-95%] months at year 2:

   | Case | Washington holds | Resolved by a deal (2025-style) |
   |---|---|---|
   | Truce collapse (licence squeeze on Chinese-made parts other than InP and Faraday crystals) | 0.1 [0.03-0.3] | 0.0 [0-0.1] |
   | Broad cutoff (R4: Chinese firms stop supplying, offshore plants included) | **1.8 [0.8-3.4]** | 0.3 [0-0.8] |

   Year 4 is about the same (R4 1.77 against 1.76; the slowest recovery draws run into year 4), because no catch-up is
   assumed. The worst corner of the ranges is about 11 months: Chinese-HQ
   share 0.7, all of it stopped, replacement over 3 years, no outbidding, and a cluster useless without its optics.
4. **Dollars.** These are separate estimates, not model outputs, and count only the extra price US buyers pay for optics,
   cumulative to year 2:
   - TC, Washington holds: about **USD 0.3bn** [0.1-1.0].
   - R4, Washington holds: about **USD 10bn** [5-18].
   - Deal cases: under 0.1bn (TC) and 1.6bn (R4).
   - Hardware that sits waiting for optics is not counted. As a scale only, 1.8 months of big-four capex
     (USD 730bn a year, F27, C) is about USD 110bn that would be spent later rather than lost.
5. **Outbidding helps only partly.**
   - AI data centres are most of the market for these modules (`west.optics_module.dc_share` 0.4 / 0.7 / 0.85). The
     non-AI buyers mostly use lower-speed parts, so there is little to take from them.
   - What US buyers can do is take non-Chinese supply from AI buyers outside the US, while those buyers switch to Chinese
     makers. At central values and full reach that covers at most **44%** of the US loss (O.reshuffle_ceiling, C, my
     arithmetic); at the central reach of 0.75 the US loss is smaller and the ceiling is 59%.
   - The market is already about 30% short before any cut (F12, C), so price alone does not create modules. Money buys
     the re-allocation, not new capacity, inside the 18-24 months new laser and assembly lines need (F11, F13).
6. **Against the model.**
   - The model's TC does not cut modules and gives a West delay of 0 at the median.
   - The TC estimate here (about 0.1 months) does not change that picture.
   - The R4 estimate for optics alone (1.8 months at year 2) is about **twice the model's whole R4 West delay** (0.9
     months at year 2, every input together).
   - Reading the parameter rows suggests why, though I have not checked it in a model run (section 3): the optics rows
     copied from the Faraday placeholders give modules 80% spare capacity at baseline, where the evidence says the market
     is 30% short.

## 1. The facts

### China's share, direct and embedded

| What | Value | Grade | Row |
|---|---|---|---|
| Chinese-HQ share of world datacom optical component revenue, Q1 2026 | about 0.60 (Innolight 34%; top three 51%; market USD 7.7bn a quarter) | C | F01 |
| Chinese makers' share of world module contract-manufacturing capacity, 2026 | 0.56 (Innolight + Eoptolink + CIG 0.46) | C | F02 |
| US customers' share of Innolight revenue | 57.3% (2025), 61.7% (Q1 2026) | B | F03 |
| Chinese-HQ share of US hyperscaler 800G/1.6T supply | 0.6 (0.4-0.7); inferred, no source by speed grade or buyer | C | F04 |
| Made in China, share of US arrivals (HS 851762, a broad line) | 13.6% (2024), 6.5% (2025), 2.9% (Jan-Aug 2026); Vietnam 29%, Thailand 26% | A | F05 |
| Innolight capacity outside the mainland (Taiwan, Thailand) | 2.8m modules a month, "the vast majority" of its capacity | C | F06 |
| Mainland-made goods sold to the US | under 1% of Innolight revenue | C | F07 |

The embedded share runs through parts, not through finished modules:
- **Passive optics.** These are 10-20% of Innolight's module material cost (F21, C). TFC makes nearly all of its passives
  in China and sold 63% of its 2025 revenue to Fabrinet in Thailand. So the "non-Chinese" assembly route carries
  Chinese parts.
- **Isolators.** Chinese firms make about 90% of the world's optical isolators (F20, C). Their Faraday rotators need rare
  earths (Tb, Gd) and gallium. Coherent says it makes much of its own garnet and isolators (RWM-028, A); where its garnet
  is grown is not stated.
- **InP substrates.** AXT makes all of its substrates in China and is under licence (F16, A). Sumitomo and JX in Japan
  are the non-Chinese source. JX plans a 7-10x expansion over years (P4A-018-g1, C).
- **Germanium.** This is a fibre dopant, not a module input. The price doubled to USD 4,100/kg in 2025 (F22, A).

### US and allied dependence

- Every scale-out link above a few metres in a GPU cluster needs a pluggable or co-packaged optical engine. Copper covers
  short reach inside a rack (B10-006, C).
- An 800G-class cluster uses about 2-4 modules per accelerator (F25, D).
- Co-packaged optics are about 0.5% of AI data-centre modules in 2026 (F26, C), and they still need InP lasers.
- The allied nodes in this chain:
  - **Thailand**: Fabrinet, plus Chinese makers' plants.
  - **Taiwan**: Innolight capacity.
  - **Vietnam and Malaysia**: assembly.
  - **Japan**: InP substrates, rotators, Sumitomo's lasers.
- Thailand and Malaysia import 52% and 40% of their communications-equipment line from China (B10-014, C).

### Stocks

No source. A market already 30% short (F12, C) holds little finished stock, and buyers double-order. I use 0.5-3 months
(central 1.5) for modules in transit, in assembly and at the buyer (E.stock_months, D). The model's row is 1 / 2 / 4
(`west.optics_module.stock_months`, placeholder), plus 1.5 quarters of hardware already in the pipeline
(`west.hw.optics.lead_q`).

### Non-Chinese capacity and when it can grow

- **Coherent**: at most about 1m modules a month (F08, C). Its own InP laser capacity doubled in the year to September
  2026 and is to double again by end-2027 (F10, A).
- **AAOI**: about 0.2m a month in June 2026, with a target of 0.93m by end-2027 (F09, C).
- **For comparison**, Innolight alone has 2.8m a month offshore (F06, C).
- **New laser fabs** take 21-24 months from equipment order to volume (F11, C). Lumentum's North Carolina fab first
  books revenue in early 2028.
- **Analysts' replacement estimates**: 12-24 months (Counterpoint); "years" (Cignal) (F13, C).
- All of this new capacity is already sold into a market that is short. Growth that replaces Chinese supply has to come
  on top of growth that meets demand.

### Substitutes

- Co-packaged and linear-drive optics move assembly toward TSMC, ASE and Fabrinet flows from 2027-28 (RWP-006, A, for
  Coherent's timing). They still need InP lasers.
- Copper (AECs) covers short reach.
- The model's `west.optics_module.design_out` is 0 / 0 / 0.5. That fits: little redesign is available inside two years.

### Actual controls and episodes so far

| Date | Event | Grade | Row |
|---|---|---|---|
| Aug 2023 | Ga compounds (incl. InGaAs) under licence (MOFCOM Ann. 2023 No. 23) | B | F15 |
| Feb 2025 | InP and indium compounds under licence (Ann. 2025 No. 10). AXT got no permits until June 2025 and none to US sites by mid-2026; 6-inch InP wafers +250% | A (AXT), C (price) | F16 |
| Apr 2025 | Tb and other heavy rare earths under licence (Ann. 2025 No. 18) | A | F15 |
| 2025 | Faraday rotators +50% in a demand-pull shortage (no cut) | B | F18 |
| Jan 2026 | Granopt (Japan) cuts rotator output: substrate feed from China held up in licensing | B | F17 |
| Jun 2026 | Innolight on the DoD 1260H list (US) | B | F23 |
| Jul-Oct 2026 | FCC component rule adopted 22 July, effective 13 October (US) | C | F23 |
| 4 Aug 2026 | Reuters: FCC drafting a ban on new Chinese transceiver models. Not adopted in the latest reporting found. China: "all necessary measures" | B | F23, F14 |
| Aug-Sep 2026 | Oxide (Japan) adds rotator capacity, operating Sep 2026-Feb 2027 | B | F19 |

**Could China's controls reach the Thai and Malaysian plants?** Yes, in three ways:
1. **An order to the parent company.** Chinese parents follow Beijing. In 2025 MOFCOM stopped exports from Nexperia's
   Chinese plant, which shows Beijing will act at the level of a single firm.
2. **A licence on the mainland parts, tools and engineers** that the offshore plants still use.
3. **An extraterritorial rule** like the suspended Ann. 2025 No. 61.

Against these:
- The Thai plants could be sold or spun off.
- Output could be shipped through non-US buyers.
- Stopping US sales costs Innolight more than 60% of its revenue (F03), which makes the order costly for China.

I put the share actually stopped under R4 at 0.4 / 0.75 / 1 (E.r4.reach, D).

## 2. The separate estimate (not a model output)

### Arithmetic

For each month m after the cut, once stocks of s months are used up:

    loss(m) = share at risk x depth x max(0, 1 - m / R)       (supply lost, recovering linearly by month R)
    lost    = sum of loss(m) over months                      (months of US AI additions that cannot be networked)
    delay   = lost x (1 - outbid) x essential                 (months behind)

- **Deal case.** The loss stops at the month of resumption.
- **Essential** is the share of compute lost per unit of missing optics. It uses the model's row,
  0.2 / 0.6 / 1 (`west.hw.optics.essential`, no source). A cluster short of optics runs with fewer links and copper, as
  smaller clusters, or on inference first.
- **What is left out.**
  - No catch-up after recovery, which would shorten the delay.
  - No growth in the addition rate, which would also shorten it in months.
  - No effect on the installed base.

**Central R4, Washington holds, by hand:**
- Direct loss: 0.6 Chinese-HQ share x 0.75 reach = 0.45 of supply.
- Recovery over 18 months gives 0.45 x 9 = 4.05 months lost. Less 1.5 months of stock (0.45 x 1.5 x about 0.95) leaves
  about 3.4.
- Embedded parts: 0.4 x 0.2 = 0.08 of supply, recovering over 9 months, gives about 0.26.
- Total about 3.65 months of additions lost.
- Outbidding and essential: x (1 - 0.25) x 0.6 = **1.6 months**. The draws give a median of 1.8.

**Central TC, Washington holds:**
- 0.15 at risk x 0.4 depth = 0.06 of supply. The share at risk counts Chinese passives and isolator assembly beyond the
  crystal. It leaves out InP substrates and Faraday/garnet crystals, which the model's TC already cuts (`inp`, `faraday`).
- Recovery over 9 months gives 0.06 x 4.5 = 0.27; after 1.5 months of stock, 0.06 x 7.5^2 / 18 = 0.19 is left.
- x 0.7 x 0.6 = **0.08 months**. The draws give a median of 0.11.

**The inputs** (all E rows; all D unless marked):

| Input | TC | R4 |
|---|---|---|
| Share at risk | Chinese-made parts in any maker's modules, not InP or Faraday crystals: 0.05 / 0.15 / 0.4 | Chinese-HQ share 0.4 / 0.6 / 0.7 (C) x reach 0.4 / 0.75 / 1; plus embedded parts in the rest, 0.05 / 0.2 / 0.4 |
| Depth | 0.15 / 0.4 / 0.75 (licence squeeze) | 1 |
| Recovery R | 4 / 9 / 18 months (parts; C) | modules 12 / 18 / 36 (C); parts as TC |
| Stocks | 0.5 / 1.5 / 3 months | same |
| Outbid | 0 / 0.3 / 0.6 | 0 / 0.25 / 0.45 |
| Deal: resumption | 1 / 2.5 / 4 months (B, 2025 episodes) | 1 / 3 / 6 months |
| Price premium | 0.05 / 0.15 / 0.4 on squeezed supply, x1.5 spill-over | 0.2 / 0.5 / 1 on modules still bought |

### Results

| Case | Delay, year 2 (months) | Delay, year 4 | Extra optics spend to year 2 (USD bn) |
|---|---|---|---|
| TC, Washington holds | 0.11 [0.03-0.33] | 0.11 [0.03-0.33] | 0.34 [0.10-0.99] |
| TC, deal | 0.02 [0-0.08] | same | 0.08 [0.02-0.24] |
| R4, Washington holds | 1.76 [0.79-3.41] | 1.77 [0.79-3.51] | 10.2 [5.1-18.2] |
| R4, deal | 0.28 [0-0.80] | same | 1.6 [0.7-3.2] |

Dollars are the price premium only, applied to US optics spend of about USD 18bn a year. That is Cignal's USD 7.7bn a
quarter x 4 x a US share of 0.6 (E.us_share, C). The premium is paid while the shortage lasts.

**"Washington holds" vs "deal".**
- The 2025 record (`../retaliation_holds/episodes.md`) is that flows came back within about two months once Washington
  gave something.
- In this channel, 1.5 months of stock covers most of a two-month cut, so a deal case costs almost nothing in months.
- Holding is what makes R4 matter. The cost then runs until non-Chinese capacity is built, which is 18 months at the
  centre and possibly 3 years.

### Can AI buyers pay their way through?

Only partly. The input is too concentrated.

- **Little to take from outside AI.** AI data centres are most of the demand for 800G/1.6T modules, so non-AI buyers
  have little to give up.
- **What money can do.** It can re-allocate the non-Chinese 40% of world supply toward US buyers, while non-US AI buyers
  switch to the Chinese makers who have lost US orders.
- **The ceiling, at central values and full reach.**
  - US demand is 0.6 of the world, and Chinese-HQ supply is 0.6 of the world.
  - The US gets 0.24 of world supply from non-Chinese makers. Non-US buyers hold the other 0.16.
  - Taking all of that 0.16 covers 0.16 / 0.36 = **0.44 of the US loss**.
  - At the central reach of 0.75 the US loss is 0.27 of world supply, and the same 0.16 covers 0.16 / 0.27 = 0.59.
  - This counts non-US AI buyers. The model's outbid cap counts a different group, non-AI buyers, so the two numbers are
    not the same mechanism even where they come out close.
- **Why the realised share is lower.** I use 0 / 0.25 / 0.45 because:
  - each hyperscaler qualifies specific module models;
  - capacity is booked on contracts;
  - Beijing can ask non-US buyers for end-use checks, as its 2025 rare-earth rules did.
- **No new capacity from price.** A market already 30% short (F12) has no spare capacity for a price signal to call up
  before new lines arrive (F11).

## 3. Next to what the model already counts

- **TC.** The model's TC cuts the optics inputs (InP, Faraday, germanium) but not finished modules (B4 in
  `../us_exposure/US_EXPOSURE.md`; DECIDED B4 in `../night/DECIDED.md`). It gives a median West delay of 0. Adding a
  licence squeeze on Chinese-made module parts (other than InP and Faraday crystals, which the model's TC already cuts)
  adds about **0.1 months** at the median, 0.3 at the 95th percentile, and
  about zero if a deal comes within a few months. That does not change the article's sentence that the minerals China
  has restricted barely slow the US build-out. It is the largest unmodelled TC channel I can see, but it is small.
- **R4.** The model's R4 already cuts `optics_module` (1.0, cascade 1) and gives 0.9 months at year 2 for every input
  together. This estimate gives **about 1.8 months for optics alone** (0.8-3.4).
- **Why the model is likely lower.** This comes from reading `params/west.csv`; I have not checked it in a model run.
  - `west.optics_module.supply_ratio0` is 0.6 / 1.2 / 1.8, copied from the Faraday placeholder. It is multiplied by
    `west.supply_slack` (1 / 1.5 / 2), so the central module supply sits 80% above baseline demand. The evidence says
    the market is 30% *short* (F12). The same correction was already made for InP (`west.inp.supply_ratio0` 0.4 / 0.85 /
    1.2).
  - `west.optics_module.sub_cover` 0 / 0.5 / 1 (placeholder) removes half the Chinese share by 2029 through planned
    diversification. The capacity plans that exist (F08-F10) are already absorbed by demand growth.
  - `outbid` 0 / 0.3 / 1 lets the high end recover all of the loss from "other buyers". For modules, the ceiling is
    about 0.44 at full reach (section 2). The model's cap is a different mechanism (non-AI buyers).
  - The model does not separate "reach" (Beijing stopping offshore plants) from rerouting (`reroute` 0 / 0.2 / 0.6);
    those are roughly equivalent.
- **The model counts what this estimate does not.** It counts catch-up, growth in the addition rate, and the chip
  margin. Each of these shrinks a delay measured in months, so the true gap between the two is smaller than 2x.

## 4. How we would add this to the model (design only; no edits made)

Proposals for the MODELER and Quinn, in order of value.

1. **Fix the copied placeholders on `west.optics_module` before anything else.** These changes are evidence-led and
   leave the scenario set alone.
   - `supply_ratio0`: 0.6 / 1.2 / 1.8 to about 0.5 / 0.85 / 1.1, as for InP (F12, C). Alternatively, exempt modules from
     `west.supply_slack`.
   - `sub_cover`: to 0 / 0.2 / 0.5, tied to F08-F10 net of demand growth.
   - `supply_growth`: keep 0.02 / 0.03 / 0.13. RWP-029 (0.19-0.32 a quarter) is one maker's laser capacity from a small
     base, not all module supply.
   - `outbid`: to 0 / 0.25 / 0.45, using the reshuffle ceiling (0.44 at full reach, 0.59 at reach 0.75).
   - `resp_lag_q` and `soften_full_q`: keep 8 / 12 / 20, which is consistent with F11 and F13.
   - A re-run of R4 would then show how much of the 0.9 months comes from optics. A single-input diagnostic
     (`retaliation: {optics_module: 1.0}`) would isolate it.
2. **Split the input in two.**
   - `optics_module`: the firm-level stop. R4 only, or a new case between TC and R4. Add a row
     `west.optics_module.reach` (0.4 / 0.75 / 1, D) in place of the rerouting reading.
   - `optics_parts`: Chinese-made passives and sub-assemblies inside any maker's module, including isolator assembly
     beyond the crystal. Not InP substrates and not Faraday/garnet crystals: the model already has `inp` and `faraday`
     and cuts both in TC. Its china_share is 0.05 / 0.15 / 0.4 (D). It recovers on the parts clock: `soften_full_q` about 2 / 3 / 6, from RWIN-001
     and RWIN-006.
   - Only `optics_parts` belongs in a TC variant. It works the way TC's other licence squeezes do. The Granopt case
     (F17, B) is a Faraday-rotator episode, so it is evidence for the model's `faraday` input, not for this one; no
     parts squeeze is on record. A depth of 0.15 / 0.4 / 0.75 sharing TC's quantile would be my proposal (D).
     Putting Chinese-made optics parts in TC reopens DECIDED B4 ("TC variant with Chinese-made optics: no") and the
     article sentence that TC leaves out Chinese-made optics. That is Quinn's call; until then it is a variant only.
3. **Give the deal-vs-holds axis a clock for optics.** TCf already eases the cut when the US folds. For the deal case,
   the 2025 record gives resumption 1-4 months after the cut. With 1.5 months of stock that leaves almost nothing, so no
   new mechanism is needed. A test that `TCf` with a short fold clock gives near-zero optics delay would be enough.
4. **Count the US's own FCC action as a `pre_cut`-like row.** A ban on new Chinese models (F23) would move the 1.6T
   generation to non-Chinese makers before any Chinese cut. It shrinks what Beijing can take later and costs the US the
   same shortfall earlier. It belongs in the scenario description, not the default: it is a draft.
5. **Source `west.hw.optics.essential`.** It carries as much weight as any share row and has no source. Two routes would
   give a range:
   - Nvidia and hyperscaler reference designs: what a cluster loses when scale-out ports drop, and oversubscription
     ratios that still train.
   - An interview question for the experts list.

## 5. Gaps and cautions

- No source gives the Chinese share of US hyperscaler supply by speed grade or buyer. 0.6 is the world share (F04, C).
- F01 (Cignal) was opened today but is not archived. The repo's QA graded it C for that reason, and I kept C.
- Stocks, reach, embedded share, outbidding and essential are all judgement (D). The range of the result is mostly
  theirs.
- The dollar figure is a price premium only. The larger cost of an R4 cut would be GPUs waiting for networks and revenue
  deferred. Neither is priced here.
- Pricing it would need a split between hardware that is delivered and idle and hardware that is not ordered, which no
  source gives.

Sources opened today: Cignal AI (FCC ban note); iconnect007/TrendForce; Arnold & Porter (2 Sep 2026); ChinaTalk,
"China, the FCC, and the Logic of Transceivers"; search summaries for F24-F27. Everything else comes from rows already
in the repo (`evidence/tables/evidence.csv`, `params/west.csv`).
