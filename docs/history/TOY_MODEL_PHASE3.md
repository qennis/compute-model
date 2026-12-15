# Prompt for Claude Code: phase 3, building out the West, sourcing Japan and non-fab compute (~6 hours)

You're working in `~/Projects/MATCH`. Read these first:
- `RUNLOG.md`, `## Phase 2 status`;
- `ASSUMPTIONS.md`, the "Phase 2" section;
- `TEXT_DIFF.csv` and `sourcing/`;
- the canonical run, `runs/20261012-224416`.

Start `caffeinate -dimsu &` and record its PID. Kill it at the end. Work autonomously and log every decision. Commit after every cycle. Tests must pass at every commit.

Like phase 2, this phase runs two things in parallel:
- **(A) Model changes,** in the main loop.
- **(B) Sourcing subagents,** launched in cycle 0 and merged as they land.

---

## A. Model changes

### A1. Decisions on phase 2 (apply first)
1. **Use share.**
   - `use_flat` and `use_trend` become **co-headlines**, reported side by side everywhere.
   - `use_trend` was added in response to an outcome (a flat share gave zero delay). Log that in `ASSUMPTIONS.md`.
2. **Headline measure.**
   - **Installed compute** becomes the headline. Compute in use is reported beside it.
   - Reason: for the AI timeline, idle chips are mostly in the wrong place and the wrong generation for frontier work, and `idle_usable` is unsourced. Keep `idle_usable` wide until B5 lands.
3. **Servicing under S. 4281 alignment.** Run and report both readings as named headline variants:
   - (a) alignment carries no servicing test (current);
   - (b) alignment implies matching the US servicing policy.
4. **Sunset.** Follow the texts: expiry does not affect actions already commenced. Regulations issued before the sunset persist; only new actions stop. Re-run the House texts on that basis. Keep the old "controls lapse" behaviour as a variant only.
5. **Wider R2.** Add **R2-wide**: a package of 4–7 materials, drawn from the historical packages in the B3 episode table. It sits between R2 and the R4 stress test.
6. **Power (low priority, only if time remains).** Replace the fixed `P_Z` margin with a power stock that follows chip demand with a build lag, behind a flag.

### A2. Build out the West: more inputs and more structure
The West is now the weakest part of the model. R1–R3 do nothing, partly because the West side is thin. Build both kinds of change behind flags and report each separately. **No prior on whether retaliation should matter.**

**More inputs.** Use subagent B10's inventory of the inputs to Western AI compute that China could withhold, covering both:
- the **datacenter build-out**: power equipment, cooling, UPS, optics, passives and PCBs, magnets beyond Dy (NdPr in fans, pumps and chillers), graphite and battery materials, antimony, fluorochemicals and others;
- the **Western chip supply chain**: TSMC, Samsung, SK hynix, Micron and Intel fabs and their OSATs, which rely on Chinese gallium, germanium, tungsten, rare earths, fluorspar or high-purity materials, and on Chinese-made parts.

Add an input only if B10 gives it a non-trivial Chinese share **and** a mechanism by which a shortfall cuts Western compute within the horizon. Log every candidate rejected, with the reason.

**More structure.**
1. **Allied supplier countries as nodes.**
   - Japan, Korea, Taiwan, the EU, Southeast Asian assembly hubs (Vietnam, Malaysia, Thailand), and US domestic supply.
   - Each West input draws from these nodes with sourced shares. Each node's own dependence on Chinese upstream inputs is explicit.
   - This gives R3 (China targets Japan) a channel, e.g. Japan as the West's main non-Chinese source of magnets, and of some chemicals and substrates.
   - It also lets retaliation cascade: China cuts Japan's upstream inputs, so Japan's exports to the West shrink.
2. **West chip supply as a constrained stage.** West compute is currently power × compute per watt. Add a chip-supply stage fed by the inputs above, so a shortfall in fab or packaging inputs can bind. Report which stage binds by draw.
3. **Substitution and redesign with lags.** For each input:
   - an alternative supplier ramp, with announced capacity treated as an **upper bound only**;
   - redesign away from the input (e.g. magnet-free or low-Dy motors, ferrite fallback);
   - a demand-side reduction.

   Each gets a lag and a ceiling.
4. **Demand-side slack.** Deferral of non-AI datacenter builds, priority allocation of scarce inputs to AI, and inference/training reallocation. These are wide placeholders unless B10/B11 find evidence.
5. **Prices.** If cheap to add: a price response that draws in marginal non-Chinese supply. Behind a flag.

After building, re-run R0–R4 including R2-wide, and the concession variants. Report the West's delay distribution under each, and how much of each concession's effect now runs through the West's term.

### A3. Non-fab compute, linked to concessions
- Non-fab compute is the top Sobol driver of the relative delay, on grade-C evidence. Re-parameterise it from B9 into its components:
  - licensed imports;
  - smuggled chips;
  - the stockpile of TSMC-made Ascend dies;
  - overseas rented compute.

  Each gets its own size and growth. Keep a merged variant for comparison.
- **Concession coupling.** The most plausible executive concession is looser chip export licensing (as with the H20/H200 decisions in 2025). In concession variants, let the concession raise licensed-import growth by a drawn amount, alongside its effect on implementing MATCH. Report the effect of concessions through each channel separately.
- Keep the chip lever as a companion scenario. Re-run it with the component structure: the lever reaches licensed imports and rental differently from smuggling.

### A4. Japan, sharpened
- Re-run the Japan lens with A2's structure:
  - aligns vs imposed, under both servicing readings;
  - China targets Japan, now with the cascade channel;
  - attribution of Japanese inputs on installed compute.
- Use B12's sourcing to replace the Japan placeholders: Japanese shares of Chinese fabs' tools, parts, consumables and servicing.
- Report whether "Japan's leverage is small and the Dutch lever carries the result" survives the sourced ranges. That may be the piece, so test it hard:
  - Which parameter values would make Japan's lever as large as the Dutch one?
  - Are those values inside or outside the sourced ranges?

---

## B. Sourcing subagents
The rules are the same as in phase 2:
- Search the local sources before the web: ledgers, `trade_data/out/`, `sourcing/`, `~/Projects/gallium` and `~/Projects/RobotScoping/Robot`.
- Grade every value. Tighten a range only on grade A/B evidence, logging before and after in `RANGE_AUDIT.csv`. Grade C may only widen.
- Never print, log, commit or write the API keys in `*apikey.txt`. Read them from file into a variable only.

The subagents. Each writes `sourcing/<id>.md` plus a values CSV.

- **B9b, non-fab compute (the top priority).** Gather size and growth by component, 2023–2026, with forward ranges:
  - Nvidia's China revenue and unit estimates by quarter, and licensing decisions with their dates;
  - smuggling prosecutions, seizures, and reported volumes (DOJ, BIS, press);
  - Epoch and SemiAnalysis estimates of Ascend output and the stock of TSMC-made dies;
  - overseas rented compute used by Chinese labs (Malaysia, the Middle East, others) and any rules on it;
  - how licensed-import volumes moved after past US–China deals, which is the evidence for the concession coupling.
- **B10, the West's input inventory.** One row per candidate input:
  - which stage it serves (datacenter or chip supply);
  - the Chinese share globally and for the US;
  - which allied countries supply it, and their own upstream dependence on China;
  - stocks, substitutes and redesign options, and their lags;
  - whether it is already controlled by China;
  - whether a shortfall cuts compute within 2–3 years, and by what mechanism.

  Use USGS, trade data (Census HTS-10, Comext, e-Stat, Korea Customs, all keys on disk), company filings and the RobotScoping magnet panel.
- **B11, West structure parameters.** Evidence for:
  - allied countries' upstream dependence on Chinese inputs (e.g. Japanese magnet makers' rare-earth sourcing);
  - substitution and redesign lags from past episodes (2010–11 rare earths, 2023–25 gallium and germanium, 2025 magnets);
  - non-AI datacenter deferral and priority allocation during past shortages (e.g. transformers 2022–25).
- **B12, Japan's role in Chinese fabs.**
  - Japanese toolmakers' China revenue shares by quarter (filings).
  - Japanese shares of Chinese imports of tools, parts and consumables at HS-8/9, from GACC and e-Stat (keys on disk).
  - Which Japanese parts and consumables have no non-Japanese source.
  - Japanese servicing presence in China.
  - What Japan's current control lists cover (METI 2023 and later additions).
  - What's known about Chinese substitution for each.

  Measure Japan's share wherever it can be measured, rather than leaving it as a placeholder.
- **B13, extra digging on service fade.** Look for secondary evidence of how DUV immersion scanners drift without OEM service:
  - any disclosed uptime, yield or overlay data from Chinese fabs since 2023;
  - third-party servicing reports;
  - analogues such as Russian fabs after 2022 and other unserviced fleets.

  The B5 interview questions go out separately (Quinn); don't wait on them.

---

## Rules
- **No prior.** Don't tune toward any outcome. If a structural addition is made after seeing a result, log it as such and keep the pre-change behaviour as a co-headline or variant.
- Structural additions go behind flags. Report the results for each flag setting separately; never average across them.
- At least 1,000 draws with common random numbers. Profile before cutting draws.
- Files you may write:
  - `RUNLOG.md`
  - `ASSUMPTIONS.md`
  - `RANGE_AUDIT.csv`
  - `ROBUSTNESS.csv`
  - `SOURCING_LEADS.md`
  - `TEXT_DIFF.csv`
  - `sourcing/`
  - run folders

## At the end
Kill `caffeinate`. Add `## Phase 3 status` to `RUNLOG.md`, with:
1. **Headline:** the relative delay in months over time, installed and in use, for `use_flat` and `use_trend`, under both servicing readings. State which size claims are robust.
2. **West:** which new inputs and structures were added (and which candidates were rejected); the West's delay under R0–R4 and R2-wide; which stage binds; and whether R1–R3 still do nothing.
3. **Non-fab compute:** the size and growth of each component, with grades; the effect of concessions through each channel; and the chip-lever companion re-run.
4. **Japan:** whether "small Japanese leverage, Dutch lever carries it" survives sourcing, and the parameter values that would overturn it.
5. **Sourcing:** each range that moved, with its grade; what is still unsourced; and the top 10 Sobol parameters.
6. **Questions for Quinn.**
