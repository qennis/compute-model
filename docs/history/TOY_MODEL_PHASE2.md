# Prompt for Claude Code: phase 2, the bill as written, plus sourcing (~6 hours)

You're working in `~/Projects/MATCH`. Read these first:
- `RUNLOG.md`, especially `## Overnight status` and the refinement pass of 2026-10-11/12;
- the last section of `ASSUMPTIONS.md` (the model as it stands);
- the canonical run, `runs/20261012-043923`.

Start `caffeinate -dimsu &` and record its PID. Kill it at the end. Work autonomously and don't stop to ask; take the simplest defensible option and log it. Commit after every cycle. Tests must pass at every commit.

This phase does two things in parallel:
- **(A) Restructure** the model around the bill as written, with new outputs.
- **(B) Sourcing.** Subagents source the parameters that now carry the variance.

Start the B subagents in cycle 0, then do A yourself in the main loop. Merge their results as they land.

---

## A. Model restructure

### A1. Scenarios: analyse what is written, not a hypothetical control
- **Baseline:** only the controls in force today. List each one with its date and source in `ASSUMPTIONS.md` (US rules, Dutch and Japanese measures, Chinese export controls in force or suspended). Nothing anticipated.
- **Headline allied scenario: S. 4281 as written.**
  - No sunset.
  - Applicable items include foreign-made items with any US content.
  - Scanner servicing falls under countrywide controls.
  - Servicing is licensed, with a denial policy if an ally is certified as not having adopted the controls.
  - 150-day deadline, with one 90-day waiver.

  Model the certification and waiver as executive decisions with timing parameters (see A3).
- **Text variants**, each reported separately:
  - SA 6691 sec. 6040: presumption of denial for servicing, no sunset;
  - the House substitute: licensing with no stated policy, five-year sunset;
  - introduced H.R. 8170: denial, sunset.
- **Drop the A1/A2/A3 family.** Keep the code path, but take it out of the outputs.
- **Chip lever (`import_reach`):** a companion scenario only, labelled "not in bill text". Never in the headline.
- **`TEXT_DIFF.csv`:** one row per text, with columns for:
  - servicing policy and its conditionality;
  - tools covered;
  - facility-wide vs countrywide;
  - deadlines and waivers;
  - sunset;
  - de minimis / US-content rule;
  - the source and the date retrieved.

  Map each column to the model parameter it sets. Subagent B1 supplies the texts.

### A2. Japan as a lens on the shared result
Report three Japan quantities. No separate Japan model.
1. **Japan aligns vs FDPR imposed.** Two variants of the headline, with separate wide leakage and cut-effectiveness ranges, and with timing differences where the text implies them (certification, then denial). The decision question to answer is: *does Japan aligning, rather than having controls imposed, change China's delay by enough to matter?*
   - Report the paired difference (common random numbers) in relative delay over time.
   - Add a heatmap of P(difference > X months) over X and t.
   - Don't pick a threshold.
2. **China targets Japan:** a retaliation variant (see A3, level R3).
3. **Attribution of Japanese inputs:** which Japanese consumables, spares and tools carry the early effect, using one-lever-off runs over time. Re-test the earlier finding ("Japan alone beats US alone at 6 quarters, conditional on stock cover") under the headline.

### A3. Retaliation: graded, long by default, with concessions modelled
- **Levels:**
  - R0: none.
  - R1: licensing slowdown.
  - R2: targeted embargo of 1–2 inputs.
  - R3: Japan-targeted.
  - R4: sustained broad cutoff. **Stress test only, never in the headline.**
- **Duration.** In the headline, retaliation does not end within the horizon, or the range is heavily weighted to the long end.
  - Every historical easing in the episode set came alongside a US concession.
  - Short-duration variants must therefore model the concession explicitly.
- **Concession channel.** The concession is *executive*, since MATCH is statute. It does two things:
  1. It ends or softens the retaliation.
  2. It can soften how MATCH is implemented: slower certification, a higher servicing licence approval rate, use of the waiver, lighter enforcement.

  Map (2) onto the existing leakage, service and cut-effectiveness parameters, with wide ranges that include zero effect. The concession variant therefore moves *both* terms of Δ. Report how much of its effect comes through each.
- **Do not** model "China licenses favoured hubs" as a separate mechanism.
- **Calibration.** Recalibrate `soften_full_q`, and add retaliation depth and duration ranges, using the episode table from subagent B3. Tag every episode with whether its easing coincided with a US concession. Ranges stay broad.

### A4. China side: memory and non-chip limits
- **Generalise the HBM block into a memory block** with three tiers:
  - imported HBM;
  - domestic HBM;
  - capacity-tier alternatives (3D XPoint-class phase-change memory and similar).

  The capacity tier substitutes for HBM only partially, weighted by the inference share of the workload (KV-cache-type capacity, not training bandwidth). Its maturity and volume timing get a wide range that includes "not within the horizon". Behind a flag, defaulting to on. Subagent B6 supplies the evidence.
- **Ground `P_Z` (shell and power).** Compare aggregate built datacenter MW with chip-implied MW, using public figures only. SemiAnalysis's public headline is 24 GW+ by end-2026; do not scrape paywalled data. Set the power-margin range from this comparison. Report the share of draws in which power ever binds.
- **Non-chip limits.** From subagent B7's list, add a limit behind a flag only if the evidence says it could bind within 2–3 years after the cut. Log every rejected candidate with the reason.

### A5. Outputs: months of delay against time
- **Compute measured:** *used* (effective) compute is the headline, because the question is the AI timeline. Report installed compute alongside.
- **Delay.** Compute the horizontal gap exactly: delay_Z(t) = t − t′, where C_Z⁰(t′) = C_Z^S(t). Do the same for the West.
  - The relative delay is delay_Z − delay_W.
  - Also compute the approximation −ln(C^S/C⁰)/g, with g the trailing baseline log-growth, as a check. Log where the two diverge.
  - Flag draws in which the delay grows without bound (the scenario path flattens); report the slope as well as the level.
- **No single reading date.** Every headline result is a time series with 5/25/50/75/95 bands, quarterly from the cut to the end of the horizon.
- **Size claims, not sign claims.** Replace the Δ<0-type claims with P(relative delay > X months) over a grid of X and t. Report each structural variant (`bottleneck_mode`, etc.) separately. The robustness rule is unchanged: a claim is robust only if it holds in ≥90% of draws under every structural variant.
- **Compute to capability is out of scope.** No modelling. Subagent B8 writes a note that the piece will cite as a separate, flagged step.
- **Keep the YMTC backtest running** under the new defaults, and report it.

---

## B. Sourcing subagents
Launch them in parallel in cycle 0. Each writes to `sourcing/<id>.md`, plus a CSV of values (parameter, low, central, high, source, date, grade A/B/C, notes).

Rules for all subagents:
- Search the pair ledgers (`pair*/ledger_combined.csv`), `trade_data/out/`, `~/Projects/gallium` and `~/Projects/RobotScoping/Robot` before the web.
- Never present a guess as sourced.
- Grade every value.
- **Narrowing rule:** the main loop may tighten a range or move a central only on grade A/B evidence, and must log the before and after values in `RANGE_AUDIT.csv`. Grade C may only widen.
- The Comtrade key in `comtradeapikey.txt` must never be printed, logged, committed or written to any output.

**The subagents:**
- **B1, bill texts.** Get the full texts of S. 4281, SA 6691 sec. 6040, the House substitute and introduced H.R. 8170. congress.gov blocks automated fetches, so try govinfo.gov (bill XML/text) first. Fill `TEXT_DIFF.csv`. Quote section numbers.
- **B2, essential share of West-side magnets.** Fine-grained first, rough as the fallback.
  - US Census HTS-10 imports of 8505.11 (rare-earth vs other permanent magnets) from China. This gives the true depth of the April 2025 dip; the HS6 value series in `RobotScoping/Robot/data/census_trade/us_850511_monthly.csv` includes ferrite.
  - The split by importing industry, from BEA input-output use tables plus 10-Ks (Vertiv, Eaton, Schneider and others on magnet content in cooling, UPS and power electronics).
  - Dy/Tb requirements by operating temperature and torque. This decides which uses are truly non-substitutable.
  - USGS Minerals Yearbook: rare-earth consumption by end use, and import reliance.
  - Announced non-China magnet and separation plants (MP Fort Worth, eVAC, Noveon, USA Rare Earth, Neo Estonia, others). These are an **upper bound only**.
  - Fallback: a wide bounded range with its reasoning stated.
- **B3, retaliation and easing episodes.** Build the ~20-episode table behind `soften_full_q`. Fields:
  - dates and instrument;
  - depth and duration measured in trade data where possible;
  - reroute share;
  - price response;
  - what ended or softened it;
  - whether a US or allied concession coincided;
  - source.

  Start with the two already measured:
  - **April 2025 magnets** (Announcement No. 18). US imports of 8505.11 from China were about −50% at the May low and Japan's about −75% (value, HS6). Both were back to baseline by Jul–Aug 2025, coinciding with the Geneva and London deals. Then the Oct 2025 expansion and its suspension at Busan.
  - **Aug 2023 gallium.** Chinese exports were zero in Aug–Sep 2023, partial recovery began in Oct, and the network settled within about 12 months. US gallium imports ended about 3× higher, with Canada up about 10× from three months after the controls and Germany as the redistribution hub. The Dec 2024 ban on exports to the US was suspended in Nov 2025 after Busan. See `~/Projects/gallium/docs/network_analysis_findings.md` and `canada_ga_investigation.md`.
- **B4, Ga/Ge/W/InP and other West hardware minerals.** Update reroute and stock ranges from the gallium project and recent trade data.
- **B5, service fade (the China-side crux).** Gather evidence on how DUV immersion scanners drift without OEM service:
  - CTS DUVi report (techstatecraft.org/duv);
  - Chinese third-party servicing and upgrades of NXT:1980i;
  - the ASML Beijing repair centre;
  - SMIC and Hua Hong disclosures.

  Also draft interview questions for ex-ASML/Cymer field engineers; Quinn will route these.
- **B6, alternative memory.** Status of Chinese 3D XPoint / phase-change memory and other capacity-tier memory: lab vs pilot vs volume, bandwidth, latency, endurance, the timing of any volume production, and CXMT's domestic HBM roadmap.
- **B7, non-chip limits on China's compute build-out.** List candidates (networking and interconnect, advanced packaging, datacenter construction, cooling, others). For each, give the mechanism, the evidence, and whether it could bind within 2–3 years.
- **B8, compute to capability.** A literature note covering:
  - the elasticity of capability with respect to training compute;
  - algorithmic progress rates and how they diffuse across borders;
  - fleet vs largest-single-run as the binding quantity.

  Also cover how others convert compute gaps into months. Note only; nothing is modelled.
- **B9, baseline growth `g_Z`.** Gather public estimates of the growth rate of China's AI compute: Ascend output, HBM supply, SemiAnalysis public statements, Epoch. Delay depends on g, so give a wide range.

---

## Rules
- **No prior.** Don't tune toward any outcome. If a result surprises you, rule out a bug first, then report it.
- Structural additions go behind flags. Report the results for each flag setting separately; never average across them.
- At least 1,000 draws with common random numbers. If runs get slow, profile and vectorise before cutting draws.
- Files you may write:
  - `RUNLOG.md`
  - `ASSUMPTIONS.md`
  - `RANGE_AUDIT.csv`
  - `ROBUSTNESS.csv`
  - `SOURCING_LEADS.md`
  - `TEXT_DIFF.csv`
  - `sourcing/`
  - run folders

  Charts go in run folders. Nothing else.

## At the end
Kill `caffeinate`. Add `## Phase 2 status` to `RUNLOG.md`, with:
1. **Headline:** under S. 4281 (R0 and the graded retaliation levels), the relative delay in months over time with bands, for used compute, and which claims are robust.
2. **Japan:** the answer to the aligns-vs-imposed question as P(difference > X) over time, the China-targets-Japan result, and the Japanese input attribution.
3. **Concession variants:** how much of each concession's effect runs through China's term vs the West's.
4. **What sourcing changed:** each range that moved, with its grade; what stayed unsourced; and the top 10 parameters by Sobol total order after the changes.
5. **Questions for Quinn:** e.g. which non-chip limits to keep, and any text-diff ambiguity that changes a parameter.
