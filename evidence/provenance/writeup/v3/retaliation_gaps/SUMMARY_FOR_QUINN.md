# Retaliation gaps: one page for Quinn

2026-11-12. No model run, no git change, nothing written outside the work folder.

- **Labels:** every month or dollar figure not marked "model output" is a separate estimate, not a model output.
- **Model outputs** come from canonical run p6-423ef162465e. Its West delays are identical to p6-ccba0cab788e, the run quoted in `../us_cost/US_COST.md`.
- **Grades:** A = official data or a filing. B = good press. C = one secondary source, or arithmetic on A/B data. D = judgement.
- **Format:** median [5-95%], in months of US AI build-out delay at year 2 unless stated.
- **Holds** means Washington does not trade its controls back. **Deal** means a 2025-style deal ends the cut within months.

## What the model counts today (model output)
- **Inputs covered:**
  - Site inputs: transformer, GOES, Dy/Nd magnets, battery, electronics, PV.
  - Hardware: tungsten; InP, germanium, Faraday; gallium.
  - Allied nodes: JP, KR, TW, EU, SEA.
- **Truce collapse (TC):** 0 months at the median every year. The 95th percentile is 1.0 at year 2 and 1.5 at year 4.
- **Broad cutoff (R4):** 0.9 months at year 2 (95th 4.0) and 1.4 at year 4 (95th 6.2). Source: `../us_cost/US_COST.md`.
- **Why the delay is small** (`../us_exposure/US_EXPOSURE.md` sec. 3):
  - Data centres buy little of most of these inputs.
  - Gallium and germanium flows to the US are already near zero.
  - The record shows rerouting at higher prices: US gallium imports rose 119% in 2025 while China's exports fell 94% (F14, A).
- **Outbidding in the model:** `outbid` is 0/0.3/1, capped at what non-AI buyers still receive. I did not read its separate effect on the West delay. The variant `west_no_outbid_short` exists (`configs/toy.yaml` l.877).

## Channel by channel

### 1. Optics (finished modules and their parts)
Files: `optics.md`, `optics.csv`, `optics_estimate_output.txt`.

**Facts**
- Chinese-HQ makers sell about 60% of world datacom optics (F01, C).
- Innolight gets 62% of its revenue from US customers (F03, B).
- Under 3% of US arrivals are China-made, because the modules are built in Thailand, Taiwan and Vietnam (F05, A).
- The market is already about 30% short before any cut (F12, C).
- New laser lines take 21-24 months (F11, C).
- China has no control on modules. Its controls are on inputs: InP, gallium and terbium.

**Effect** (facts C, estimate inputs D)

| Case | Holds | Deal |
|---|---|---|
| TC | 0.11 [0.03-0.33] | 0.02 |
| R4 | **1.76 [0.79-3.41]** | 0.28 [0-0.80] |

- Year 4 is about the same.
- Dollars, extra price only, cumulative to year 2: TC 0.34bn; R4 **10.2bn [5.1-18.2]**; R4 deal 1.6bn.

**Outbidding**
- Non-AI buyers have little to give (dc_share 0.4/0.7/0.85).
- US buyers can take non-Chinese supply from AI buyers abroad. That covers at most 44% of the US loss at full reach, or 59% at central reach (C, arithmetic).
- Worst corner, with no outbidding: about 11 months.

**Versus the model**
- TC leaves Chinese-made optics out (DECIDED B4).
- R4 does cut modules, yet optics alone here is about twice the model's whole R4.
- Likely cause: `optics_module` reads copied Faraday placeholders. They give about 80% spare capacity against a market that is 30% short (`MODEL_PLAN.md` 2.1). This has not been checked in a run.

### 2. Western fab and HBM materials
Files: `fab.md`, `fab.csv`, `fab_estimate_output.txt`.

**Facts**
- Japan takes 97% of its imported HF from China, Korea 76% (F14, A).
- China mines 79% of the world's tungsten (F01, A).
- The 2026 tungsten cut to Japan raised WF6 prices five-fold (F06, B). Central Glass kept supplying and raised its guidance (F09, A). No chip output loss was reported (F12, B).
- Yttria for etch-chamber coatings: US arrivals fell from 333 t to 17 t (F24, B). The ex-China price is about USD 1,150/kg against USD 9 inside China (F26, B).
- China has no control on fluorspar, HF, WF6 or neon (F17, A).

**Effect**

| Case | Holds, year 2 | Holds, year 4 | Deal |
|---|---|---|---|
| TC | 0.24 [0.09-0.52] | 0.45 | 0 |
| R4 | **1.63 [0.81-2.86]** | **2.49 [1.23-4.70]** | 0.09 |

- The part the model does not count at all (yttria, magnets in tools, neon):
  - TC: 0.19.
  - R4: **0.73 [0.30-1.49]** at year 2, 1.47 at year 4.
- The material bill is tiny: the WF6 premium is 0.05bn a year under TC and 0.12bn under R4 (D).
- As scale only: the R4 delay defers about USD 100bn of big-four capex, at USD 61bn a month (F37, C). That money is spent later, not lost.

**Outbidding**
- It works for gases and chemicals. Fabs push the shortage onto NAND and commodity DRAM first; HBM is about 20% of DRAM wafers (F33, B).
- It fails for yttria: aerospace bids for the same oxide, and a price 128 times China's has not created supply.
- It fails against a licence refused for advanced-chip end uses (Ann. 61, paused to 10 Jan 2027; F23, B).

**Versus the model**
- The chips layer cuts tungsten (TC and R4) and HF (R4 only).
- The chip gate is set off power with a margin, so nothing slows the growth of new fab capacity.
- Fab alone (1.6) is more than the model's whole R4 (0.9).

### 3. Yttrium in gas turbines
Files: `yttrium.md`, `yttrium.csv`, `yttrium_estimate_output.txt`.

**Facts**
- The US imports all its yttrium, 70% directly from China (F01-F02, A).
- Yttrium has been licensed since April 2025 and was never part of the truce (F25, A).
- China's yttria exports fell 55% in 2026 against 2024 (F04, A). Exports to Japan fell from 1,572 t to 18 t (F07, A). Exports to the US fell 45% (F06, A).
- No turbine maker has reported output limited by yttrium (F16, B).

**Effect**

| Case | Holds, year 2 | Holds, year 4 | Deal |
|---|---|---|---|
| TC | 0.06 [0-0.25] | about the same | 0 |
| R4 | **0.26 [0-1.03]** | 0.29 | 0 |

- Data-centre turbines need about 1 t of yttria a year (O09, D). The premium is about USD 1m a year (O10, D).
- As scale only: the R4 delay defers about USD 16bn of capex, the TC delay about 3bn (O08).

**Outbidding**
- It mostly works, because AI needs about a thousandth of the turbine-coating market. It fails only if China enforces against re-exporters.
- Worst corner without it: about 20 months (O05, D). The 2025-26 record contradicts that corner.

**Versus the model**
- The model counts nothing for yttrium: `west_gas_inputs` is off and no retaliation text names yttrium.

### Together
- The model takes the worst of complementary inputs, so the channels will not add up.
- Designer's judgement for R4 with all three channels in: **roughly 1.5-3 months at year 2**, against 0.9 today (`MODEL_PLAN.md` sec. 7, D).
- The TC median stays 0 in every channel. Its 95th percentile may rise by a few tenths.
- Holds versus deal matters most here: a deal cuts every R4 channel to 0-0.3 months.
- The dollars that dominate a hold are not AI dollars. If China sustains the cut, US car plants lose about USD 40bn (TC) or 103bn (R4) by year 2 (`../retaliation_holds/BRIEF_FOR_QUINN.md`, C).

## Model plan (design only; detail in `MODEL_PLAN.md`)
1. **Order:** fix optics first (biggest gap, mostly a placeholder, little code). Then yttrium, turbines and fab yttria together. Then the WF6 node pass-through. Fab tool slip comes last: all its evidence is D, it needs the most code, and it bites mainly at year 4.
2. **Switch:** everything sits behind one flag, `model.west_v4`. With it off, the default run is bit-identical, proven by test. Value changes go into `.v4` twin rows.
3. **Effort:** about 38 hours. That includes ingesting the facts first (collection V3G, 4 hours) and the tests.
4. **Rebuilds:** three, after optics, after yttrium/fab, and after tool slip. Each takes about 18-20 minutes at CORES=4, run one at a time and not while Quinn is working. The first rebuild also runs diagnostics R4opt, R4fab and TCw, which show how much of today's 0.9 months comes from optics or chips.
5. **Quinn's calls:** cutting optics parts in TC reopens DECIDED B4. Making any channel the default is a later deviation.

## Fragments (not polished)
- *Retaliation:* The minerals China has actually restricted barely slow America's AI build-out in our model: zero months at the median after a truce collapse. A broad cutoff is different, and the model probably under-counts it. Optics is the reason. Chinese-owned firms make about 60% of datacom optics, mostly in Thailand and Vietnam, so customs data miss it. A separate estimate puts optics alone at about two months of delay, twice the model's figure for everything.
- *Retaliation:* Money solves most of this. AI buyers can outbid car and phone makers for gases, chemicals and turbine coatings. It cannot buy around a licence refused for AI chips, or create laser lines that take two years to build.
- *Retaliation (holds vs deal):* Every one of these delays nearly disappears if a deal ends the cut within months. They last only if Washington holds, and holding is also what makes the car-plant bill large.
- *Method note:* The West block counts new US AI data centres and the inputs China supplies them. It leaves out yttrium, the materials of Asian chip fabs and the magnets in fab tools. Separate estimates, not model outputs, suggest these add tenths of a month under a truce collapse and up to about a month under a broad cutoff.