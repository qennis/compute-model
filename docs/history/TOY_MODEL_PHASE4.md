# Prompt for Claude Code: phase 4, AI-relevant subfleet, reallocation, and the ally lens (~6 hours)

You're working in `~/Projects/MATCH`. Run this after phase 3. Read these first:
- `RUNLOG.md`, `## Phase 3 status`;
- `ASSUMPTIONS.md`, the "Phase 3" section;
- the phase 3 canonical run, `runs/20261013-110621`.

`TOY_MODEL_PHASE4.md` went into phase 3's last commit unread. This file is the current version.

**Keeping the machine awake.** Phase 3 slept despite `caffeinate`.
- Start it detached: `nohup caffeinate -dimsu >/dev/null 2>&1 & echo $!`, and record the PID. Don't tie it to a shell, because each shell call ends and would take it down.
- At the start of every cycle, check that the PID is alive and that `pmset -g assertions` shows it. If not, restart it and log the gap.
- Kill it at the end.

Work autonomously and log every decision. Commit after every cycle. Tests must pass at every commit.

**Order of work, in case time runs short.** Steps 1–5 are required. Steps 6–8 only as time allows; log anything not done.
1. Foreign-fab fix and A0.
2. A0c (subsystem decay; aligned = mirror).
3. A1 fleet split and A2 reallocation.
4. A0b items 1 (brick) and 5 (fold/hold).
5. The four headline cases and the SMIC backtest.
6. A0b items 2–4 and 6.
7. The ally lens.
8. Sobol and YMTC.

## Why
Today China's AI-chip output scales with the throughput of the **whole countrywide fleet**: all ~343 immersion scanners, a placeholder etch fleet and placeholder HBM groups. That implicitly assumes China spreads a cut evenly across every fab. Under scarcity it would more likely:
- **prioritise** AI lines, steering service capacity, parts and working tools to them;
- **cannibalise** the rest of the fleet as a donor pool.

Both probably shrink the AI-relevant delay. This phase makes that explicit. **No prior on how much.**

There is also a contradiction to resolve. `ASSUMPTIONS.md` says the litho vintages "include foreign-owned fabs", and also that pre-existing foreign-owned fabs are "outside the China block". Fix this first and log the effect.

---

## A. Model changes

### A0. Phase 3 carry-overs (apply first, in one cycle)
1. **Licensed imports: two states, not uniform draws.**
   - (a) Beijing rations purchases. This is the record: both past licensing concessions moved imports by about zero.
   - (b) The cap fills.

   Draw the state with a wide probability. Report each state separately as well as mixed. The licensing concession acts within each state.
2. **R2-wide with and without battery cells.** Cells were only in the suspended October 2025 package. Report both versions.
3. **Ally definition:** superseded by A0c.2 (aligned = exact mirror, with enforcement leakage and certification timing).
4. **Photoresist companion.** Add "S. 4281 + Japanese ArF resist control" as a named companion scenario, labelled "not in bill text", like the chip lever. Report it, but never in the headline.
5. **Etch headroom becomes fab-level.** Phase 3 found the Japan–Dutch ranking hinges on `etch.headroom` (Japan passes the Netherlands below about 0.6). After the fleet split, headroom is a property of the AI subfleet, not the whole country. B14 sources it for SMIC's advanced lines and CXMT. Report the ally ranking against AI-subfleet etch headroom explicitly.

### A0b. Mechanisms from expert review (Martin Chorzempa, PIIE, 13 Oct)
Each one goes behind a flag with wide ranges, including the "no effect" end.
1. **Bricking as a separate mode from fade.** Servicing loss currently drifts gradually.
   - **This is a scenario switch (`service_mode: fade | brick`), not a mechanism layered on fade.** In any one run the two never both happen. Report the fade and brick scenarios separately everywhere, side by side, the way the servicing readings are reported. Never mix them in one draw, and never average across them.
   - In brick mode, a software lockout, a licence that isn't renewed, or a remote disable takes the affected scanners to zero in one step. Gradual fade does not apply.
   - Draw the share of the fleet exposed, the timing after the cut, and whether remote disable is possible at all (including "not possible").
   - **Bricking unlocks teardown.** While ASML is on site, China has not reverse-engineered a scanner; a bricked fleet removes that constraint. Under bricking, raise the domestic substitution response rate and shorten its lag for litho parts and tools, by drawn amounts.
   - **Prior espionage.** China already holds substantial ASML data (the earlier breach). The teardown gain should therefore be drawn as partly already realised: a range from "large" to "most of it already captured".
2. **The pre-enactment stockpile window, and baseline imports pulled forward.**
   - Between passage and the 150-day deadline (plus the 90-day waiver), let China surge orders of tools and parts, by a drawn multiple of the baseline pace, limited by delivery capacity.
   - Separately, let the baseline import pace itself contain pull-forward demand (purchases anticipating controls) that would decline even without MATCH. The CTS report assumes ordering continues at the current pace; treat that as one end of the range.
   - Report how much each changes the delay.
3. **Overcapacity and idle tools.** Draw the share of China's installed scanners and etch tools that sit idle or underused at the cut, from 0 to a wide upper bound. Idle tools act as spare capacity and as a donor pool for A2's reallocation. Toolmakers say China uses all of them; B14 tests that claim.
4. **Service labour moving to China.** Draw the share of ASML's (and US toolmakers') China field service that is done by locally hired staff who could keep servicing as contractors or fab employees after a denial, and the lag before they do. This sets a ceiling on the service fade and interacts with A2's service channel. The precedent: after US engineers were pulled in 2022, Chinese fabs still advanced.
5. **Retaliation tied to enforcement ("fold vs hold").**
   - Expert view: S. 4281 is effectively a full embargo, delivered through the FDPR, of the major Chinese chipmakers. Toolmakers lose about a third of their revenue, China responds at scale, the truce collapses, and the executive may then soften enforcement (as with TikTok).
   - Model two regimes:
     - **Fold:** heavy retaliation, a high probability of an executive concession that softens implementation, and an earlier concession date.
     - **Hold:** heavy retaliation sustained, with no concession.
   - In both regimes, retaliation severity is drawn **jointly** with the probability and timing of a concession, not independently.
   - Add **"truce collapse"** as a retaliation level: the October 2025 package returns, plus a broad rare-earth cutoff. It sits between R2-wide and R4.
   - Report fold and hold separately; never mix them.
6. **WF6 / the tungsten channel.** Phase 3 sourcing (B11, B4) found that Kanto Denka and Central Glass stopped making WF6 on 1 July 2026, after 5–6 months on stock, once China cut tungsten to Japan. Check that WF6 is wired into the West's chip stage through the Japan node. Then add a stock buffer and a grade split so that an ally node passes a cut through only after its stock runs out.

### A0c. Decisions on structure (13 Oct, evening)
1. **Service fade is built up by subsystem; the single multiplier goes.**
   - Replace the single tool-level `service_loss`/`service_tau_q` with a table by subsystem for scanners: light source, projection lens, wafer and reticle stages, metrology and alignment sensors, immersion hood and water system, wafer handling, and software. Add etch and the HBM groups at coarser grain.
   - Per subsystem, record: the failure mode (discrete part failure, already in the parts layer, so don't double-count) **or** the drift mode (continuous); the drift rate; whether recalibration needs OEM software, metrology or reference standards; Chinese capability to recalibrate without the OEM; and the channel the loss acts through: **uptime vs yield**.
   - **Yield loss scales with node.** Overlay and focus drift eat the error budget of SAQP-type multipatterning at SMIC's advanced nodes far faster than at mature nodes. The same drift therefore costs the AI subfleet more yield than the rest of the fleet.
   - Tool output is uptime × yield, built from the subsystems.
   - Brick mode (`service_mode: brick`) is unchanged: it overrides drift for the tools exposed.
   - Keep the old single multiplier as the variant `fade_single`, for comparison.
2. **"Aligned" means an exact mirror of what the bill requires of the US, servicing included.**
   - The ally parameters collapse to two:
     - **certification timing**, an executive decision, which stays coupled to fold/hold;
     - **enforcement leakage**: grandfathered contracts, licences approved case by case, servicing under existing agreements.
   - Calibrate the leakage range on the 2023–25 Dutch and Japanese enforcement record (e.g. deliveries under licences issued before the Jan 2024 deadline).
   - The servicing readings are no longer a headline split. Keep "no servicing test" as a variant only.
   - Headline cases become 4: fade or brick × hold or fold.

### A1. Split each fleet (litho, etch, the HBM groups)
1. **AI subfleet.** The fabs whose output feeds AI compute: the SMIC advanced-node lines (N+2/N+3 and successors), the Huawei-linked fabs (SiCarrier-associated and others B14 identifies), and CXMT including its HBM lines. B14 settles membership. Ambiguous fabs get a drawn share.
2. **Rest of China's fleet.** Mature-node logic (Hua Hong, Nexchip, the older SMIC lines and others), NAND **including YMTC**, power and analog. It produces no AI compute, but it is a donor pool.
3. **Excluded.** Foreign-owned fabs in China that existed at enactment: Samsung Xi'an, SK hynix Wuxi and Dalian, TSMC Nanjing, and any others the text covers. S. 4281 exempts them. Remove them from the China block, and check `TEXT_DIFF.csv` for how each text treats them.

AI chip output then follows the **AI subfleet's** throughput, not the whole fleet's.

### A2. Reallocation from the rest to the AI subfleet
Each channel gets its own parameters: the reachable share, the speed (a lag and a ramp), and a ceiling.
- **Parts:** cannibalising parts from tools in the rest of the fleet, for tools in the AI subfleet. Compatibility is limited (tool generation and configuration), so the compatible share is drawn per part.
- **Service capacity:** domestic and third-party field engineers and repair capacity redirected to the AI subfleet.
- **Whole tools:** relocating or requalifying scanners and etch tools into AI lines. This is slower and partial, because older tools may not meet advanced-node specs.
- **Consumables:** priority allocation of scarce consumables (rings, chucks, gases, resists) to the AI subfleet.

**Costs.** The rest of the fleet loses output in proportion to what it gives up. Report that loss as a separate output: lost mature-node and memory production, as a share of baseline. It is real economic cost to China, even though it isn't AI compute.

**Policy.** Draw China's reallocation intensity from "none" (the current even spread) to "full priority", plus intermediate rules (e.g. AI lines first until a floor on mature output binds). Report each separately. Keep the even spread as a variant so results stay comparable with phases 2–3.

### A3. Re-run everything that depends on fleet structure
- **The four headline cases** (fade or brick × hold or fold), on installed compute. Report in-use compute with `use_flat` and `use_trend` beside them.
- **The ally lens, with Japan and the Netherlands weighted equally.** Run the same three analyses for each country, side by side in the same format:
  1. adopts (the mirror, with its certification timing and enforcement leakage) vs has controls imposed;
  2. China targets that country, through the West cascade channel built in phase 3. For the Netherlands, use the 2025 Nexperia episode as the reference case;
  3. attribution of that country's inputs to the AI subfleet: scanners, scanner parts and servicing for the Netherlands; tools, parts, consumables and servicing for Japan.

  Japanese consumables and Dutch scanner parts may matter more or less once they are allocated by priority. Report how each country's lever changes under each reallocation policy. Then report the conditions under which either lever is comparable to the other. Don't frame the result around Japan.
- The concession variants.
- **A second backtest: SMIC under past controls.** Earlier US controls did not stop China advancing about two node generations (to N+2/N+3 on DUV multipatterning). Replay 2019–2026 (US controls, Dutch and Japanese measures, servicing withdrawn by US firms in 2022) on the AI subfleet. Check whether the model reproduces continued node progress and rising advanced-node output, rather than a stall. If it predicts a stall, say which parameters cause it. This is the main external check on how fast China can substitute and adapt.
- The YMTC backtest, now naturally in the "rest" fleet. Check whether the backtest still constrains the parameters that now govern the AI subfleet, and say which ones it no longer reaches.
- Sobol on the new parameters.

**Report** how much reallocation shrinks the delay, by policy and over time, and when the donor pool runs dry. Also report which parts or tools have no donor pool (e.g. items unique to advanced nodes). Those are where the bill still bites under full priority.

---

## B. Sourcing subagents (launch in cycle 0)
The rules are the same as in phases 2–3:
- Local sources first.
- Grade everything.
- Tighten a range only on grade A/B evidence, logging before and after in `RANGE_AUDIT.csv`.
- Never print or write the API keys.

The subagents:
- **B14, fab-level installed base.** For each Chinese fab, gather:
  - owner;
  - node and product (logic/DRAM/HBM/NAND/mature);
  - wafer capacity;
  - tool counts by group where known (immersion and dry scanners, etch, deposition, HBM back-end);
  - vendor mix;
  - whether it is AI-relevant;
  - whether it is foreign-owned and pre-existing.

  **Start from CTS's Appendix E** (Brown and Khan 2026, pp. 87–107; a copy is in the chat uploads, or fetch it from techstatecraft.org/duv). Their P10/P50/P90 figures:
  - Chinese-owned imports: 312 / 343 / 383 systems, of which 249 / 270 / 294 are NXT:1980i.
  - Multinational fabs: 42 / 52 / 67 systems.
  - SMIC Shanghai: 19 / 24 / 28. CXMT: 20 / 33 / 44.
  - NXT:1980i at advanced fabs: 74 / 101 / 142, which is 27 / 38 / 53% of the fleet.
  - Share of advanced-fab litho used for AI: 5 / 10 / 20%.

  Note their caveats: the counts are cumulative imports with no retirements; customs codes may include used equipment; the province is where the importer is registered, not necessarily where the tool is installed. Use their ranges as priors and test them, rather than adopting them.

  Other sources: SEMI fab data (public extracts), company filings and prospectuses (SMIC, Hua Hong, CXMT, YMTC, Nexchip), BIS Entity List designations, TechInsights and SemiAnalysis public pieces, and Chinese local-government project filings.

  **Priority within B14:** etch capacity relative to need (headroom) at SMIC's advanced lines and at CXMT. Phase 3 showed the ally ranking turns on it. Look at utilisation disclosures, etch tool import volumes against wafer-start growth, and reports of etch bottlenecks.

  Reconcile the per-fab totals with the ~343 countrywide count and with the Dutch import vintages in `trade_data/out/A3_litho_from_NL*.csv`.
- **B15, evidence on reallocation.** Look for:
  - documented cannibalisation or tool relocation inside Chinese fabs since 2022;
  - prioritisation of AI lines (e.g. reports of SMIC's capacity going to Huawei);
  - part compatibility across scanner generations (NXT:1980i vs earlier NXT, and dry vs immersion) and across etch tool generations;
  - analogues: Russian fabs after 2022, Iranian aviation, and Soviet/Cuban fleets under embargo.
- **B17, the Netherlands' role, at the same depth as Japan's (B12).** Gather:
  - ASML's China revenue and installed base by quarter (filings);
  - Dutch export licences and the scope of current Dutch controls (2023 and later, including servicing and spare parts);
  - ASML's servicing presence in China, and which scanner parts have no non-Dutch source;
  - Dutch shares of Chinese imports of tools and parts at HS-8/9 (GACC, Comext; keys on disk);
  - the Nexperia episode (Dutch intervention, Chinese export ban, resolution) as a retaliation-and-easing case for the B3 table.

  Measure everywhere it can be measured. B12 found Japan at 26.5% of China's imports of tools and parts, against the Netherlands' 21.7%. Check and break down the Dutch figure at the same HS-8/9 level, so the two are directly comparable.
- **B13b, service fade by subsystem (still the largest unmeasured parameter).** Fill the A0c subsystem table. Per subsystem, find the drift rate, the recalibration interval, what needs the OEM, and Chinese recalibration capability. Rewrite `sourcing/B5_interview_questions.md` to walk through the subsystems one by one, instead of asking how fast a tool decays overall.

  Continue B13. Focus on evidence specific to scanners in the AI subfleet, and on whether a Chinese third-party service supply could be redirected to it (this links to A2's service channel).
- **B18, evidence for the A0b mechanisms.** Gather:
  - whether ASML or other OEMs can remotely disable or licence-lock tools, and any reported use;
  - the ASML espionage/breach cases and what was taken;
  - Chinese tool utilisation (fab disclosures, analyst checks against toolmakers' "fully utilised" claims);
  - order pull-forward in 2023–26 (orders and imports against fab capacity additions);
  - ASML China headcount and the share of locally hired field service staff, plus China service revenue, assuming it is roughly proportional to installed base if not broken out;
  - what US-firm engineers did after the 2022 withdrawal;
  - the 50% affiliates rule episode (scope, toolmakers' exposure, the Chinese response, how it was suspended), as the analogue for "fold";
  - SMIC's node progress and advanced-node capacity, 2019–2026, for the backtest.

  Treat the Lithos Graphein site (lithosgraphein.com) as one source among several and grade it accordingly.
- **B16, mature-node and memory output as a cost.** Gather the value of China's mature-node and NAND output, so that lost "rest" output can be stated in money and as a share, not just as tool-quarters.

---

## Rules
- **No prior.** Don't tune toward any outcome. Reallocation is a structure, not a knob for hitting a target delay.
- Structural additions go behind flags. Report results for each flag setting and reallocation policy separately; never average across them.
- At least 1,000 draws with common random numbers.
- Files you may write: the same set as phase 3.

## At the end
Kill `caffeinate`. Add `## Phase 4 status` to `RUNLOG.md`, with:
1. **The foreign-fab fix** and its effect, plus each phase 3 carry-over (A0) and each expert-review mechanism (A0b) and its effect. For each A0b mechanism, report how much it moves the delay, with fold and hold reported separately. Report the SMIC backtest result.
2. **Fleet split:** AI subfleet vs rest by group, with sources and grades.
3. **Headline:** the delay over time for the four cases (fade or brick × hold or fold), by reallocation policy. Give installed compute first, then in-use compute under both use-share variants. State which size claims are robust.
4. **Where the bill still bites under full priority:** the items with no donor pool, and when the donor pool runs dry.
5. **Cost to the rest of the fleet:** lost mature-node and memory output.
6. **The ally lens,** Japan and the Netherlands side by side: adopts vs imposed, targeted retaliation, and input attribution under each reallocation policy. Then the concession variants, re-run.
7. **YMTC backtest:** what it still constrains.
8. **Top 10 Sobol parameters,** and questions for Quinn.
