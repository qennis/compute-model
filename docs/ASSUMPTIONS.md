# Assumptions log: the ChinaTalk compute model (code: MATCH)

Modelling choices the prompts did not fix, newest last. Placeholders are flagged row by row in `params/*.csv`; this file covers structure.

## 2026-10-09: version 0 (from `TOY_MODEL_PROMPT.md`)
Still in force unless revision 1 below says otherwise.

- **Baseline imports.** m_p⁰(t) and the West's input flows come from an order-up-to rule in the baseline run (refill the stock to its months-of-cover target), then are replayed in scenarios scaled by (1 − c). Fabs do not re-order in response to a cut.
- **Baseline domestic supply** a_p⁰(t) = share(t) × baseline net need for new parts. It displaces imports in the baseline. s_j is treated the same way.
- **Non-poolable failures** (1 − π) are served by dedicated spares (`stock.dedicated_months`, 0 by default), otherwise only by arriving parts. Arrivals go to down tools first.
- **Cannibalization is free and complete**: U = min over part slots, as the spec's formula implies.
- **Light source**: two sub-fleets (US 60%, JP 40%) with identical parameters; each runs out independently.
- **Failures** use the exact Weibull integral over each step, not h·Δt. Repair still works under a cut.
- **Consumables**: a part with mean life under two steps is a flow, not a cohort.
- **Domestic tools** carry no modelled parts and count at `tau_D_rel` throughput after `qual_lag_q`.
- **Etch and HBM tool imports** grow at litho's rate (`M0_rel`).
- **κ** responds to litho uptime in every group. **η** applies to the whole chip stock at once. [Superseded (2026-11-17 doc check): the code now runs `eta_mode: cohort`: each quarter's chips keep the efficiency they were made with, and power goes to the most efficient cohorts first when power binds (debate 30, D076).]
- **West**: inputs arriving in a quarter are usable in that quarter. The gate binds about half the time because transformer supply starts at 80% of gate demand and grows faster. N_W = 1.05 × baseline power. c_Z is keyed by input, so "narrow" hits batteries only.
- **Ranges**: where the prompt gave none, low and high are my brackets.

## 2026-10-09: revision 1 (from `TOY_MODEL_REVISION_1.md`)

### 1. Cut-responsive substitution
- Implemented as specified: a_p(t|S) = a_p⁰(t) + α_p·G_p(t − δ_p) with G_p = m_p⁰·c_A, and A_g(t|S) = A_g⁰(t) + α_g·(M_g⁰ − M_g)(t − δ_g). The old "same path in every scenario" assumption is gone.
- The response adds to deliveries; a domestic tool still waits `qual_lag_q` before it counts, so the effective tool lag is δ_g plus the qualification lag.
- The two light-source sub-parts share one α and one δ.
- Extra domestic tools replace lost imports one for one in count (times α), not in throughput: each counts at `tau_D_rel`.
- **Etch and HBM domestic tools** are set relative to baseline imports (`A_rel_start`, `A_rel_end`): etch 0.3 → 0.6, HBM groups 0.1–0.2 → 0.3–0.5. All placeholders.
- Domestic tools still carry no parts, so they never go down. This flatters them.

### 2. Wear tracks throughput
- u_g = chip output ÷ group g's chip-equivalent capacity, capped at 1.
- For age-cohort parts u_g is the previous step's value (failures have to be known before output is). For consumables it is the current step's value.
- Consumables are now fully poolable (π and dedicated spares do not apply to them).
- In the baseline, etch and HBM run at about 80–90% utilization because they have 10% headroom, so their baseline part imports are lower than in v0.

### Monotonicity after 1 and 2
The two v0 failures (NL with others at 0.3; US with others at 1.0) now pass. **One case still fails**, pinned as `xfail`: raising the NL cut when US and JP are fully cut raises C_Z by up to 2%.
- **Main cause: κ uses an uptime ratio.** κ_g depends on U_litho/N_litho. With light sources cut, fewer imported litho tools (and more domestic ones, which need no parts) share the same light sources. The ratio rises, κ falls, and the binding HBM groups produce more. With β = 0 the rise shrinks to 0.05%.
- **Residual: timing.** Lower output early saves cut consumables for later (seen in grinding wheels in 2028Q3). A retiring chip stock weights later output more. With β = 0, no integer floor and ρ = 0, C_Z is monotone to within 0.001% (`test_monotone_once_kappa_feedback_floor_and_retirement_are_off`).
- A κ that depends on litho capacity relative to need, not on the uptime ratio, would remove the main cause. I left the spec's formula in place.

### 3. West segments
- I implemented the complementary version. Segments: compute = (1 − share) of the gate; storage/UPS = share. Energized power P_W = min(P_compute/(1 − share), P_storage/share), and C_W uses P_W.
- **Storage gate.** Storage is asked to cover the compute built so far, so it can catch up after a shortfall instead of being capped at its share of the gate.
- **Shared input.** When transformers are short, each segment gets the same fraction of what it asks for. Transformers not used by storage (because cells are short) go to compute.
- **Consequence.** `west.storage_share` has no effect on Δ (Morris μ* = 0): with strict complementarity a given percentage shortfall in cells delays the same percentage of energized power whatever the share. The battery cut still gates all energized additions; what changed is that compute keeps being built and transformers are no longer stranded.

### 4. Starting fleet ages
- **Litho profile** from `trade_data/out/A3_litho_from_NL.csv`, implied immersion tools by import year at the $75M/$12M price split: 12 / 18 / 19 / 12 / 72 / 99 / 116 for 2019–2025. They sum to 348 against CTS's ~343 and put 62% in 2024–25 (CTS: about half). Used as weights on `litho.N_W0` = 343. The P2 ledger has no year-by-year split beyond ~90 + 89 for 2024–25. [Superseded (2026-12-05, restructure): the profile is `litho_cn.vintage.*`. 2016, 2019-21 and 2025: CTS's Chinese-owned counts; 2026: CTS's 11 plus 47; 2022-24: all imports to China, an upper bound (D-RS-PX2-05 item 4 as corrected by D-RS-PX2-06).]
- These are implied from value and unit counts, not counted, and include foreign-owned fabs. 2026 imports are not added to the 343.
- Tool age at 2027Q1 = 2027.0 − (import year + 0.5).
- **Part age** = min(tool age, a draw from the stationary renewal distribution), applied as a distribution, not a draw.
- **Etch and HBM** use the litho profile. Placeholder: no vintage data found.

### 5. HBM block
Five tool groups replace the generic one, each with one critical part. The pair 1 and pair 2 ledgers contain nothing on HBM tools (INDEX.md lists this as a blind spot), so lever holders come from a quick web search (2026-10-09, secondary sources, unverified):

| Group | Tool lever | Basis | Part (lever) | Part life |
|---|---|---|---|---|
| `hbm_tsv` | US | Lam Syndion reported as sole TSV-etch supplier to Samsung and SK hynix (TrendForce, 2023) | chamber kit (US) | 1.5 yr, borrowed from the ESC row P1A-049 |
| `hbm_depo` | US | AMAT, Lam Sabre 3D; domestic ACM, Naura | deposition kit (US) | 2 yr, placeholder |
| `hbm_bond` | KR | Hanmi 71–90% of HBM TC bonders; ASMPT second | bond head (KR) | 2 yr, placeholder |
| `hbm_thin` | JP | DISCO ~65–75% of grinders (industry blog) | grinding wheels and dicing blades (JP) | 0.05 yr consumable, placeholder |
| `hbm_metro` | US | KLA, Onto; my assignment, not checked | sensor module (US) | 3 yr, placeholder |

- **KR is not a lever in any scenario**, so bonding is never cut. Adding KR to `scenarios.allied` in the config is enough to test it.
- **Missing, not guessed:** part lifetimes, stocks and repair shares for every HBM part; the installed base relative to logic (CXMT's HBM targets range from ~10k to 60k wafers a month against ~300k of DRAM; no tool counts); whether the Dec 2024 BIS rule reaches TSV or bonding tools; temporary bonding (TEL, JP) and hybrid bonding (Besi, NL) are not modelled. Each group has 100 placeholder tools and 10% headroom.

### 6. Litho baseline imports
- `litho.M0` = 18 tools a quarter, from the same trade file: 49 implied immersion tools in January–August 2026, about 74 a year. Low 12 (2026 at the $85M/$20M split); high 29 (the 2025 pace, 116 a year). `P2A-002` is no longer used.
- The trade data brackets the disputed ~90 a year; it does not confirm it.

### 7. Cut start
- `scenario.cut_start_q` in `params/scenario.csv`: quarters after 2027Q1, central 2 (2027Q3), range 0–5 (2027Q1–2028Q2), rounded to whole quarters. One value applies to both c_A and c_Z.
- Metrics are reported at calendar quarters (2028Q4, 2031Q4) and at 6 and 18 quarters after the cut. Time to 50% is in quarters since the cut and is censored at the end of the horizon when never reached (`t50_reached` says which).

### 8. China chip-bound by construction
- P_Z⁰(t) = (1 + `conv.P_Z_margin`) × N_Z⁰(t)·p_Z/η_Z⁰, taken from the baseline run and reused in every scenario. `conv.P_Z_growth` is removed.
- ρ and the starting chip stock no longer flip the regime (tested). `conv.N_Z0_quarters` is still the second most influential parameter and ρ the sixth, so their influence is real: they set how much a production loss dilutes into the stock.
- γ and the margin are almost inert (Morris μ* under 0.003): to become power-bound, a scenario's chip stock would have to stay above 87.5% of baseline while litho is mostly down.

### 9. c_A and c_Z
Already separate in v0: `scenarios.allied` holds c_A by lever and applies only to China-side imports; `scenarios.retaliation` holds c_Z by input and applies only to West-side imports. No rename was needed.

### 10. Morris
- SALib 1.5.1, 40 trajectories, 4 levels, 131 parameters with a range, 5,280 model runs (about 3 minutes). Bounds are the low/high columns; a missing bound defaults to central.
- Rows under `default.*` stand for several parts or groups at once (all five HBM groups share `default.group.*`; every HBM part shares `default.part.r`), so their μ* is a joint effect.
- Lags and the cut start are rounded to whole quarters, so their effects are stepwise.
- `tornado.png` and `sensitivity.csv` are kept as a secondary one-at-a-time view, ordered by Morris μ*.

### Other
- `binding_china.png` shows chip output per quarter against baseline, coloured by the binding group, as my reading of "stacked chart of China's binding group".
- `REPORT.md` is no longer written. `morris_rank.csv` averages μ* over the eight Δ outputs.
- `trade_data/raw/` and `trade_data/clean/` (about 1 GB) are git-ignored.

## 2026-10-09: refinement loop (from `TOY_MODEL_LOOP.md`)
Cycle-by-cycle detail, runs and numbers are in `RUNLOG.md`. This section lists the standing modelling choices the loop added.

### Flags that change the spec (all off by default; awaiting sign-off)
- `model.kappa_mode: capacity_need`. κ and η respond to max(0, 1 − litho throughput ÷ its baseline path), not to the share of litho tools down. It also penalizes lost tool imports, which the spec's ratio ignores.
- `model.storage_mode: ups_bess`. Only the UPS share of the storage/UPS segment is strictly required; compute lacking grid-scale BESS is energized after `west.bess_delay_q`; scarce cells go to UPS first.
- `model.repair_mode: cut_dependent`. Repair share becomes r_p·(1 − c_A·(1 − `r_keep`)).
- `model.service_mode: decay`. Western tools in a group whose tool lever is cut fade toward a throughput loss of `service_loss` with time constant `service_tau_q`. The loss scales with the cut fraction and never recovers.

### Structure
- **Parts covering part of a fleet.** Tools that no part of a slot covers need no part for that slot (previously only slots whose shares summed to one worked).
- **Domestic litho tools** now carry one part, a Japanese subsystem fitted to a share of them (`litho.dom_jp_part.*`). Domestic etch and HBM tools still carry none.
- **Single-item cuts.** A cut can target `part:<name>` or `tool:<group>`; used only by the diagnostic tables.
- **West inputs.** GOES and Dy magnets are inputs like the others (Leontief within their segments). `west.transformer.china_share` is now the direct share only; the sub-tier share sits in `west.goes.china_share`. "Sweeping" cuts all four inputs.
- **HBM binds at baseline.** HBM group headroom is 0.9, so litho and etch have slack at baseline. Baseline output is the min over all seven groups.
- **Litho fleet** is 390 at 2027Q1: CTS's 343 at 2026Q1 plus three quarters of imports at `litho.M0`. [Superseded (2026-12-05, restructure): `litho.N_W0` is 325 | 390 | 445 at end-2026. The central is CTS's 343 plus 47. The ends come from lane PX2's bracket 328 | 377 | 444, built from customs and ASML's figures with an owner-share judgement and a +/-25% method error; the lane's own central is 377 (D-RS-PX2-05, D-RS-D1T-01).]
- **Chip stock** counts domestic chips in units; imported Nvidia chips enter only through the high end of `conv.N_Z0_quarters`. [Superseded (2026-11-17 doc check): the code now carries non-fab compute in five streams (licensed, smuggled, stockpile, rented, compliant cards; `nonfab: components`, `compliant: stream`; D096, D265).]

### Sensitivity and uncertainty
- **Morris** uses 150 trajectories in parallel and also scores Δ at fixed quarters since the cut. Parameters that only a flag uses are still varied, and show μ* = 0 under the spec.
- **Stochastic mode** draws every ranged parameter from triangular(low, central, high), one draw shared by the baseline and all scenarios. Failures remain expected values, so the bands are parameter uncertainty only.
- **Unsourced repair shares** are centred mid-range (0.25) instead of 0.
- **Monotonicity** is tested to within 0.1% of C_Z. Below that sit the integer floor and a timing effect (lower output early saves cut consumables for later). The κ case stays an expected failure under the spec.

### Backtest
- `configs/ymtc.yaml` reuses the toy's parameter rows for a NAND fab: litho untouched, etch and deposition with a US share of the fleet (`ymtc.us_share`), deposition borrowing etch's rows, 60% of new etch and deposition tools lost. Baseline growth is the toy's placeholder, so only output relative to the no-cut path, and whether it collapses, are tests.

## 2026-10-09/10: overnight robustness loop (from `TOY_MODEL_OVERNIGHT.md`)
Cycle detail is in `RUNLOG.md` under "Overnight robustness loop". Standing choices:

### Defaults and variants
- **Defaults** are now the four signed-off flags: `kappa_mode: capacity_need`, `storage_mode: ups_bess`, `repair_mode: cut_dependent`, `service_mode: decay`. The original behaviour is the variant `spec_v1`.
- **Bottleneck modes** (structural variants, never averaged): `min`; `ces`, a nested equal-weight CES (HBM steps, logic groups, then the two chains) with one elasticity `conv.ces_sigma`, scaled so equal inputs return themselves; `yield`, where litho caps output and the worst shortfall elsewhere scales it down linearly to `conv.yield_floor`. Under `ces` output can exceed the weakest group; wear follows output ÷ capacity in every mode.
- **`eta_mode: vintage`** (flag, off): chips keep the efficiency they were made with, in nine classes, and power goes to the best chips first. Under the spec one η applies to the whole stock. [Superseded (2026-11-17 doc check): the canonical rule is `eta_mode: cohort` (chips keep their cohort's efficiency, best-first power), not the stock-wide η; vintage is a variant that cannot run with leased compute (D076).]
- **`west_subtier`** (flag, off): one placeholder electronics input gating compute.
- **`stochastic.part_failures`** (off): Poisson failure counts per age bin, one seed per draw shared by baseline and scenarios.

### Sampling
- **Draws (current rule; this loop drew every range uniform and independently, superseded since phase 7).** Each ranged parameter is drawn Beta-PERT with its mode at the stated central when the central is off the range's midpoint, uniform when it is at the midpoint, and triangular for the drift, set-up and yield-curve rows (Quinn's decision 6, D136; variant `draws_uniform`). The scanner and process-tool drift rows move together on a common severity factor (`model.drift_draws: common`; variant `drift_independent`). Four groups of parameters move together through one-factor Gaussian copulas (west_adjust, china_soften, ally, fold) and the TC depth rows are tied; everything else is drawn independently. The ranges are read as subjective distributions: shares of draws are probabilities under those distributions and no more. Centrals are used only by the central diagnostic run, the regime maps (other parameters at central) and Sobol (unselected parameters at central).
- **HBM headroom:** the HBM steps share one chain headroom with independent step multipliers (the tightest step's row `hbm.backend_headroom` under `model.hbm_headroom: binding`).
- **Cut date** is drawn with the other parameters (2027Q1–2028Q2, equal weight); claims are evaluated at quarters since the cut.
- **Width rule** for placeholders graded none or C: high/low ≥ 3, or a width of at least the central for shares, or the full 0–1; dates span 4+ years. A source attached to a placeholder counts as grade C at most.
- **Leads widen, never narrow.** Where a lead showed a range too narrow it was widened; no central moved on a source in this phase, and the centrals the previous loop moved on thin evidence were reverted.

### Claims
- A claim "holds" in a draw only beyond numerical noise (0.001 in Δ).
- "No retaliation" claims use the China term alone; "sweeping" subtracts the West term, which is the same for A1, A2 and A3.
- **Regimes** are read per draw: weakest chain at baseline at the cut date; China power-bound in any baseline quarter; West chip-bound in every baseline quarter; retaliation moving Δ by at least 0.05 at 18 quarters.
- **Robust** = at least 90% of draws under every structural variant. **Fragile** = under 70% in some variant, or a majority under one variant and a minority under another.

### Baseline policy (after the review fixes)
- Imports of a part cover, in order: slots the pool cannot serve, the dedicated-spare target, then the pool target. Arrivals are used in the same order in every run.
- Consumables are ordered for full use of every tool; actual use follows utilization.
- The starting chip stock is `conv.N_Z0_quarters` × chip output at t = 0, so it scales with whichever chain binds.
- West storage is allocated between UPS and BESS each quarter so as to energize the most compute.

## 2026-10-10: Quinn's four decisions, and a trial West structure

### Decisions (now defaults)
- **Service fade stays; its size is unknown.** `*.service_loss` is drawn from 0.05–0.95 for every group (litho to 1.0), was 0–0.8. The range comes from reading H.R. 8170 as introduced, not from data:
  - Sec. 3(i)(11) defines servicing as installation, calibration, repair, overhauling, refurbishing, testing, diagnosing, software and firmware updates, training, field services, application support, customization, process adjustments and troubleshooting, in person or remote.
  - Sec. 3(c)(3)(B) puts all of it under a policy of denial at covered facilities, for every item that is or can be made subject to the EAR (zero de minimis), so it reaches Dutch and Japanese vendors after the 150-day window whether or not their governments act.
  - So everything an OEM does is withdrawn at once, which is why the low end is no longer zero and the high end reaches a tool that cannot hold spec. The text says nothing about how far or how fast throughput falls; `service_tau_q` stays 1–20.
- **Things the bill text implies that the toy does not model:**
  - a five-year sunset (sec. 3(h)): cuts would end about 20 quarters after enactment unless renewed;
  - repair and refurbishing are servicing, so `r_keep` is the domestic remainder only;
  - foreign-owned fabs in China that existed at enactment are exempt;
  - the April 2026 substitute drops the policy of denial for servicing (Reuters, P2S-048), which would make the service cut a licensing share, not 1.
- **China's compute includes non-fab supply** (`chip_imports: true`): `conv.import_share`, 0–2 × baseline domestic output per quarter, untouched by cuts. Variant `no_imports`. [Superseded (2026-11-17 doc check): the code now runs `nonfab: components` (`conv.import_share` is not read): five streams, each with its own reach row (D096, D265).]
- **Leakage is a parameter** (`leaky_cuts: true`): every allied cut is multiplied by `scenario.cut_effectiveness`, 0.3–1 (was 0.5–1). Variant `no_leak`.
- **Chips retire by age** (`retire_mode: lifetime`): each chip retires at 1/`conv.rho` quarters. Variant `retire_constant`. `eta_vintage` still runs on constant retirement, because efficiency classes are not tracked by age. [Superseded (2026-11-17 doc check): the code now runs `retire_mode: split`: physical loss plus economic retirement on a logistic in age, the economic life stretched under scarcity (D150).]
- **Old chips kept under scarcity** (`scarce_life: china`, the default since debate 4 on 2026-10-11; `fixed_life` is the earlier rule and `scarce_life_both` adds the West). Chips past 1/`conv.rho` stay available up to `conv.life_max_q`; a scenario keeps them in service for the share `conv.keep_share` of the chips it is short of the baseline. With `both`, West hardware layers do the same (`west.hw_keep_share`), only for hardware there is power to run. The stock never passes the baseline, never falls below the fixed-life result, and a zero cut is the baseline exactly. Chips retired before the cut can return (a few quarters of cohorts; no visible effect on the shares). Orders for new West hardware are unchanged. [Superseded (2026-11-17 doc check): under the canonical `retire_mode: split` the scarcity response stretches the economic life (`conv.keep_share`); the old-chip pool is read only under `lifetime` (D150).]
- **Trial, `stock_age: young` and `old_power: cost` (both off by default; variants `stock_young`, `old_power_cost`, `stock_young_power`).** `young`: the starting chip stock is spread over ages in proportion to (1 + `conv.stock_growth_q`)^-age instead of evenly, because acquisitions grew before 2027 (0 reproduces the even spread). `cost`: a kept old chip needs `conv.old_power_x` times the power per unit of compute; power goes to the other chips first, and old chips are kept only as far as the rest can run them (1 reproduces par). On 300 draws neither moves a headline share of the default by more than a point. [Superseded (2026-11-17 doc check): `stock_age: young` is now the default; the even spread is the variant `stock_even` (D151).]
- `spec_v1` puts all seven flags back to the original spec.

### What does not make sense in the current West block (`west_mode: segments`)
1. **Optional storage competes with compute.** UPS (a few minutes of backup, needed per MW) and grid-scale storage (hours, optional) sit in one segment and share transformers with compute, so a cell cut can raise West compute.
2. **Proportional rationing.** Data centres lose the Chinese share of every input, as if they could not outbid anyone. They are a small, high-value part of the transformer, cell and magnet markets. In the 2025 magnet squeeze a Ford line stopped and data-centre gear showed no disruption.
3. **No response to a cut.** China's side replaces part of what it loses (`alpha`); the West's substitution is a fixed ramp that runs whether or not there is a cut. This asymmetry tilts Δ.
4. **Replayed supply.** Scenario inflows are the baseline's, scaled down, so spare non-Chinese capacity can never take up a cut and a backlog can never be worked off.
5. **No catch-up.** Compute that misses its quarter is lost for good, while storage can catch up.
6. **One undifferentiated power gate.** Cells matter only where new power depends on storage. The share of new data-centre power that does is the P3 memo's second unknown and has no parameter.
7. **Only additions are exposed.** Nothing the installed base needs (replacement UPS batteries, fans, spares) is modelled, so retaliation cannot touch running compute.
8. **Chips are exogenous**, and so are servers, PCBs and power supplies unless `west_subtier` is on.
9. **"West" is US shares** of US imports, and a global Chinese cutoff that pulls Korean and European capacity elsewhere is not modelled.
10. **Retaliation starts on the same date as the allied cut**, and Dy/Tb flows to the US are already about zero, so part of the "cut" is already in the baseline.

### Trial: `west_mode: sites` (off by default; variant `west_sites`)
Addresses 1–6; 7–10 are still open.
- Energized compute = min(finished sites, power). Power is the sum of sources: grid, gas, solar-plus-storage. Shares are `west.src.*.share`.
- A site needs transformers, GOES, cooling magnets, UPS cells (`west.battery.q_site`, small) and electronics. Solar-plus-storage needs cells and PV. Grid and gas have no China-exposed input; their limits sit in the gate.
- UPS has first call on cells. Sites are not finished ahead of power.
- Unbuilt plan is a backlog, rebuilt at up to (1 + `west.catchup`) × the gate. The share `west.src_flex` of a source's shortfall is built by other sources after `west.src_flex_lag_q`.
- Orders are recomputed in every run up to a supply-capacity path. A cut removes the Chinese share of each order, less `west.<j>.alpha` after `west.<j>.resp_lag_q`.
- Data centres are `dc_share` of each input's market and can take the share `outbid` of what other buyers still receive. `outbid = 0` is proportional rationing.
- Transformers are a site input only (one transformer bill per energized MW), not also a source input.
- Every new row is a placeholder with a wide range. With `outbid` and `alpha` at zero the trial gives about the same West term as `segments`.

## 2026-10-10 (afternoon): Quinn's second set of answers

- **Data centres are supplied first in a shortage** (confirmed). `west.<j>.outbid` stays a drawn parameter, 0–0.5.
- **`west_mode: sites` is the default West block.** The earlier block is the variant `west_segments`. Under `sites` the flags `storage_mode` and `west_subtier` do nothing.
- **Scenarios tighten non-fab compute.** Each allied scenario has a `CHIPS` lever set equal to its US lever (A1 0.3, A2 and A3 1.0). It cuts the non-fab inflow by the lever × `scenario.cut_effectiveness` × `scenario.import_reach` (0–1: smuggling is the part a control cannot reach). Variant `imports_untouched` is the earlier behaviour. [Superseded (2026-11-17 doc check): the headline text M has no CHIPS key; each non-fab stream has its own reach row and `cut_effectiveness` is not applied again; CHIPS is only in companions such as `M+chips` (D096).]
- **The bill's sunset is on by default** (`sunset: true`), because it is in the text as introduced: all cuts end `scenario.sunset_q` quarters after they begin (16–20; five years less the 150–240-day lead-in). Assumptions made here, none of them in the text: [Superseded (2026-11-17 doc check): `model.sunset` is still true, but every canonical phase-6 text sets or inherits `sunset: false`, which overrides it (`core.cut_window`), so the canonical headline has no sunset.]
  - retaliation ends on the same date;
  - service returns at once (the fade resets to zero loss);
  - tool and part imports resume at the baseline rate, with no catch-up orders.
  Variant `no_sunset`.
- **The substitute text is a variant** (`service_substitute`): the share `scenario.service_denial` (0–1) of servicing is denied, and tool and part cuts are unchanged. I have not read the substitute text, only Reuters' account of it (P2S-048), so what else it changes is not modelled. The default is the text as introduced (full denial).
- **`spec_v1`** also turns off the sunset and the CHIPS lever and uses `west_segments`.

### Trial: `west_hardware` (off by default; variant `west_hardware`)
- West chips, servers and optics become a third layer under `sites`, built at (1 + `west.chip_margin`) × the power gate, replacing the fixed chip path.
- Its inputs are InP (transceiver lasers), gallium (GaN power stages, GaAs) and germanium (fibre dopant), each with the same supply, stock, response and outbidding parameters as the other West inputs. Sweeping retaliation cuts all three.
- (Superseded the same day; see "After the 30 hardware cycles" below.) Each input was first a hard complement.
- Indium is already under a live control (Ann. 10), so part of the cut may already be in the baseline.
- Not included: tungsten, antimony, rare earths in drives, and Chinese inputs to the fabs that make Western chips.

### After the 30 hardware cycles (2026-10-10; detail in `RUNLOG.md`)
- **Layers:** chips (tungsten), optics (InP, germanium, isolator crystals), power electronics (gallium). Hardware in service is the smallest of what each layer supports; a layer short by x costs `west.hw.<layer>.essential` × x of compute (1 for chips).
- **Ordering:** each layer is ordered for the power expected when it is finished (`lead_q` ahead) plus what will retire meanwhile. Work in progress at the start is at the baseline's rate and no cut reaches it.
- **Ageing:** hardware retires at `west.hw_life_q`; the starting fleet's age profile assumes past growth of `west.gate0` a quarter; optics also fail in service.
- **A cut on a mineral is reduced, in order, by:** the share already withheld under a live control (`pre_cut`, which also lowers the Chinese share in the baseline), rerouting through third countries (`reroute`), supply response after a lag (`alpha`), and redesign after a longer lag (`design_out`). Redesign applies to the loss only, never to all use.
- **InP use per unit of hardware rises** at `west.inp.q_growth`; supply grows at its own rate, so the baseline can be short of InP.
- **Supply (all `sites` inputs, hardware or not):** capacity is `west.supply_slack` × the input's own `supply_ratio0` × baseline demand. Supply that meets normal demand loses the Chinese share; spare capacity above it is Chinese to the share `west.spare_china_share`.
- **Trial, `west_supply: own | own_net` (off by default):** inputs with a `west.<j>.supply_own` row (transformer, goes, battery, pv, inp) use that ratio alone, without `west.supply_slack`; cells and PV take their own `west.<j>.spare_china`. Inputs with no evidence stay in the common pool. Under `own_net` the gate is read as realised additions, which already contain the non-Chinese shortage of the inputs in `west.sites.in_gate`: their ratios are divided by the lowest of them in each use (if below 1), so the scarcest has no spare and the baseline is not slowed twice. That holds at t=0 only: afterwards capacity grows at the input's `supply_growth` and demand with the gate, upkeep and `q_growth`, and where supply grows more slowly the input binds the baseline (fifth review, finding 1). **Trial, `west_supply: own_gate` (off by default; variant `west_supply_own_gate`):** the gate contains the shortage at every date. An in-gate input's capacity in a quarter is the larger of its own path (netted as under `own_net`) and what the baseline orders in that quarter, so it never binds the baseline by itself and has spare only where its own supply outgrows the build-out. The floor is recorded in the baseline run and replayed in every scenario, so a scenario cannot move it. A cut takes the Chinese share (`china_share`) of the baseline's order, which includes upkeep and `q_growth` (under the other values the rise in InP use per unit counts as spare capacity), and the share `spare_china` of any spare above it. No new parameter. Electronics is in `in_gate` with its own ratio and spare share (2026-10-11 research: AI-grade laminate and MLCCs on allocation; the tight sub-tiers are Japanese and Taiwanese). `west_outbid: spare_only` (trial, off by default) switches `outbid` off for an input in `in_gate` whose supply is below baseline demand: such an input is rationed by allocation, and buyers who could outbid would already have.
- **Trial, `west_grid_inputs`, `west_gas_inputs` (off by default):** the share `west.src.<k>.input_dep` of a source's new power needs the inputs in `west.sites.source_inputs` (cells and PV for the grid, yttrium for gas turbines); only that share is held up when they are short. Turbine slots are not a separate limit: they are part of the gate and of `west.src.gas.share`.
- **Trial, `west_idle_stock: resold` (off by default; variant `west_idle_resold`):** by default (`banked`) an input a scenario cannot use, because a cut has left another input short, waits in the builder's stock. Where that input is short at baseline and the cut does not reach it, the delayed build later passes the baseline: sites that were not running needed no replacements, and hardware built later retires later. The same deliveries are used later; nothing is created (above baseline by over 0.1% at some quarter in about 5% of draws, at most about 8%; summed over the run only with the hardware layer, 0.4% of draws, at most 0.4%). `resold` caps a scenario's stock of each input at the baseline's stock at the same date: the unused supply goes to other buyers. Sites and power then never pass the baseline or rise with the cut; compute does in 0.1–0.3% of draws, by under 1%, through hardware built later with spare supply. The price: a delayed build no longer catches up from stock, so the West loses over 1% at 18 quarters in 35% of draws against 30% (over 5%: 21% against 19%; over 25%: unchanged; 1,000 draws, two other samples give +4 and +6 points). Which is nearer the truth is open: a builder who knows an input is short would hold on to it, but a supplier who is sold out need not let a stalled buyer bank years of allocation. `resold` also takes away stock the scenario held before the cut, as fast as the baseline uses its own (over a tenth of a starting stock in 27% of draws, over half in 14%).
- **Trial, `west_idle_stock: deferred` (off by default; variant `west_idle_deferred`):** between the two. A scenario takes no delivery that would lift its stock of an input above the baseline's at the same date (the order is deferred and the supply goes to other buyers), but stock it already holds stays until used. No new parameter. About half the effect remains: above baseline by over 0.1% at some quarter in 2.2% of draws, over 1% in 0.5%, at most 2-3%; at 18 quarters in 0.5% of draws, never by 1%. The West loses over 1% at 18 quarters in 33% of draws (banked 30%, resold 35%); over 5% in 19.7% (19.4%, 21.1%). No headline verdict changes under any of the three (1,000 draws; claim d: 0.80, 0.80, 0.78).
- **Parameters are drawn independently.** The minerals result depends on that (RUNLOG, hardware loop status).

### Softeners move together; hardware is the default (2026-10-11, Quinn's decisions; detail in `RUNLOG.md`)
- **Each side has one common factor** for the parameters that soften a cut for it. A draw's softeners sit near the same quantile of their ranges, as far as that side's correlation (itself drawn 0–1) says. The two sides are independent of each other.
- **A softener is a response to a cut** (rerouting, leakage, reach, substitution and supply response and their lags, redesign, outbidding, repair kept, service fade). Exposure facts (Chinese shares, stocks, supply ratios, baseline domestic shares) stay independent. This split is my judgement.
- **On China's side this ties leakage to the domestic response.** A world of leaky controls is not obviously one of fast domestic substitution; the drawn correlation covers both views.
- **West chips, optics and power electronics are part of the default West block.**

### After the refinement debates of 2026-10-11 (detail in `RUNLOG.md`)
- **Leakage** applies to tool and part imports only. OEM service and repair stop in full when cut; what third parties still manage is `service_loss` and `r_keep`. The chip lever has its own leak, `import_reach`.
- **Common factors:** China's covers the domestic response only (leakage and reach are drawn independently).
- **Non-fab compute** starts at `conv.import_share` × domestic output at 2027Q1 and grows at its own rate; it no longer tracks China's fab output.
- **Old chips are kept under scarcity** on the China side, up to `conv.life_max_q`, for the share `conv.keep_share` of the shortfall.
- **HBM capacity per tool grows** at `hbm.growth_q` in the baseline and every scenario alike. Compute per chip does not grow in the default, which understates how young the stock is.
- **West supply:** six inputs with evidence use their own supply ratio; for transformers, steel, electronics and InP the baseline shortage is read as part of the gate. Data centres can still outbid other buyers for a short input (the variant `west_no_outbid_short` removes that).
- **Sunset:** the 18-quarter reading falls at or after the sunset in roughly half of draws. Whether China falls below half of baseline depends on the sunset; both cases are reported.

## The model as it stands after the refinement pass of 2026-10-11/12

This section restates the default model in one place. Each item names the debate in `RUNLOG.md` that settled it. Earlier sections describe how it got here; where they disagree with this one, this one is current. Every rule replaced during the pass is still available as a named variant in `configs/toy.yaml`, and the robustness table reports each one.

### What the headline measures
- Δ = ln(China's compute under the cuts / its no-cut baseline) − ln(West's compute under retaliation / its baseline), read 6 and 18 quarters after the cuts begin.
- "Compute" is installed, energised compute on both sides. A switch (`used_compute`) shows the result if cuts first absorb idle capacity; it is off (debate 24).
- Without retaliation a cut can only lower China's compute, so "Δ < 0" then fails only on an exact zero. The claims that can fail are those with retaliation, the orderings, and the sizes.

### The scenarios, and what the bill does and does not contain
- A1, A2, A3 set US, Dutch and Japanese levers on tools, parts and servicing, plus a chip lever on China's non-fab compute. **No text of the bill controls chips or cloud access**; the chip lever is a companion-policy assumption. `imports_untouched` is the bill alone.
- **No text has a partial or US-only setting.** Non-alignment by an ally triggers US extraterritorial controls. A1 (levers at 0.3) and A2 (Japan not cut) are enforcement-failure states.
- Servicing of scanners falls under the countrywide controls in all four texts (denied in three, licensed with no stated policy in the House substitute). Only servicing of other items is by facility (debate 20).
- The House substitute keeps a five-year sunset; neither Senate text has one. Default: sunset on; `no_sunset` reported beside it (debate 8).

### China's side
- **Tools and parts.** Fleets of litho, etch and five HBM tool groups; parts with lives, stocks, repair and domestic substitution. Baseline import flows are the 2026 customs pace.
- **Leakage** (`scenario.cut_effectiveness`, 0.2–1) applies to tool and part imports. OEM service and repair stop in full when cut (debate 2).
- **Vendors.** A lever stops only its own vendors' share of etch tools and etch servicing (US vendors 0.4–0.8; the rest Japanese). HBM tool groups stay on one lever each (debates 7, 19).
- **Servicing already withdrawn.** US-vendor service lost since 2022 is not cut a second time (10–100% of the US-vendor fleet in the logic chain; 0–100% in the HBM chain) (debate 25).
- **Service fade.** Tools that lose OEM service fade toward a loss of `service_loss` (scanners 0.05–1.0; etch 0.05–0.6, narrowed on the YMTC record) over `service_tau_q`. No recovery in the default (debate 7). This is the main source of China's loss from the bill itself, and for scanners it has no natural experiment. [2026-12-05, restructure: the continuous fade (`model.service_mode: decay`, uncalibrated) is 38-47% of the q16 headline median and 37-40% at q28 (38% / 37% is the paired median (seed 1 x 300, relative only; D-RS-GRID-43a); 47% / 40% is the difference of medians on the grid (fade_none twin)). The discrete form is a floor only early: +0.14 months at q16, +1.45 at q28 against no fade (D-RS-GRID-43 AN-08, D-RS-INT-FADE-a).]
- **Chip output** is the weaker of the logic and HBM chains (debate 14).
- **Baseline growth.** HBM capacity per tool and compute per chip both grow, the same in the baseline and under cuts, and fall to a share of their early rates after a break year around 2031 (debates 6, 21, 29).
- **Chip stock.** Chips retire at an age of 1/`conv.rho`; under a cut, old chips are kept past that age for a share (0–0.6) of the shortfall (debate 4). The starting stock is spread evenly over ages (debate 10). [Superseded (2026-11-17 doc check): the code now runs `retire_mode: split` (logistic economic life plus physical loss, stretched under scarcity) and `stock_age: young` (D150, D151).]
- **Efficiency.** A chip keeps the efficiency it was made with; it matters only when China is short of power (debate 30).
- **Non-fab compute** (smuggled, licensed, rented) starts at a multiple (0–4) of domestic output at 2027Q1 and grows at its own rate; the chip lever removes the share `import_reach` (0–0.85) of new inflow (debates 3, 17).
- **Partial cuts** are linear in the lever (debate 26).

### The West's side
- **Structure.** Finished sites and power sources (grid, gas, solar plus storage); site inputs transformers, electrical steel, magnets, UPS cells, electronics; a hardware layer (chips, optics, power electronics) gated by tungsten, InP, germanium, isolator crystals, gallium.
- **Baseline.** New AI data-centre power starts at 3–20% of the installed base a quarter (central 13%) and grows at a constant rate held under a ceiling of 150–400 GW by 2035 (debate 31). Whether chips or power gate the build-out is drawn (`west.chip_margin` −0.2 to 0.2, central 0): chips gate in the draws with a negative margin, about a fifth of all draws. [Superseded for West compute (2026-12-05, restructure): the West core sets West compute as the per-draw, per-quarter minimum of the power path and the chip-supply path; the build-out's own compute is the variant `west_core_buildout` (D-RS-C2-14).]
- **Inputs short at baseline for non-Chinese reasons** (transformers, steel, electronics, InP) are read as part of that pace at every date, so they never slow the baseline by themselves; the five unsourced minerals likewise (debates 5, 18, 28).
- **Demand** is counted on whichever of the site and power gates binds; transformers have their own built-to-order stock row; postponable electronics refresh waits behind new building (debate 23).
- **What softens a Chinese cut, in order:** supply already withheld under controls in force (`pre_cut`; it also removes the Chinese spare a cut could take); planned diversification (`sub_cover`); rerouting through third countries; stocks; a UPS fallback chemistry (debate 16); redesign after its own lag; and replacement from the non-Chinese market, which is limited in time.
- **The time limit on replacement.** k quarters into a cut, at most k / `soften_full_q` of it can be made up by spare capacity, outbidding and supply response together: 16–60 quarters for the four minerals, after a delay; 5–16 for electronics; 4–60 for the rest (debates 22, 27). For the minerals, planned diversification counts against the same limit (debate 28).
- **Outbidding** is the share (0–1) of data centres' own lost supply that they win back from other buyers (debate 15).
- **Stock held while building is stalled** is kept and used later (debate 12).
- **Electronics** is one aggregate with a rerouting row (debate 13).

### Sampling
- 1,000 joint uniform draws of every ranged row. One common factor per side on that side's own adjustment: China's service fade, repair kept and substitution rows; the West's supply response, redesign and planned diversification rows. Leakage, reach, rerouting, outbidding and controls in force are drawn independently (debates 1, 9 and the confirmation debate).

### Known limits
- A3 can sit above A2 in a few draws (parts saved while another chain idles).
- Under the default, West compute under sweeping retaliation does not pass the baseline (largest excess 0.003%) and a larger retaliation cut never leaves more compute than a smaller one (seventh review). Both can still occur under some variants.
- Two outputs depend on the time step (the West's baseline level in the first quarter; China's chip output in the first quarter after the sunset). Headline terms move by about 0.01–0.02.
- The backtest configs carry their own settings; their wafer-output results are right, their Δ columns are not comparable.
- The 18-quarter reading falls at or after the sunset in roughly half of draws.

## Phase 2 (2026-10-12): the bill as written

This section replaces the A1/A2/A3 scenario family in every output. The model underneath (the section above) is unchanged except where stated. Sources for the texts are in `TEXT_DIFF.csv` and `sourcing/B1.md`; for everything else in `sourcing/B2.md` to `B9.md`.

### Baseline: only the controls in force today
Nothing anticipated is in the baseline. Status as verified to 12 October 2026 (`sourcing/B1.md` section 6, with grades).

| Who | Measure | Date | Status | In the model |
|---|---|---|---|---|
| US | Advanced computing and chip-tool rule, with the first US-person servicing controls | 7 Oct 2022 | in force | `logic.pre_cut.US`, `hbm.pre_cut.US`: the share of US-vendor tools already without service |
| US | Chip-tool rule update | 17 Oct 2023 | in force | same |
| US | Foreign-direct-product additions, new tool entries (3B993), entity listings | 2 Dec 2024 | in force | same; HBM exports controlled (imported HBM is a stock and a small flow) |
| US | US-person servicing rule, 15 CFR 744.6(c)(2) | as of 1 Jan 2026 | in force | reaches advanced-node fabs only; it does not list 3B993.f.1, so servicing of 1970i/1980i-class scanners at other fabs is not covered today |
| US | Affiliates (50%) rule | 29 Sep 2025 | suspended to 9 Nov 2026 | not modelled |
| NL | Licence for NXT:2000i and later | 1 Sep 2023 | in force | new tools not in the baseline flow |
| NL | Licence for NXT:1970i/1980i, and for their servicing, parts and software | 7 Sep 2024 | in force, case by case | `logic.pre_cut.NL` = 0: no servicing is recorded as denied |
| JP | 23 tool categories on the control list, all destinations | 23 Jul 2023 | in force | no servicing rule; nothing withheld in the baseline |
| CN | Gallium and germanium licensing | 1 Aug 2023 | in force | `west.gallium.pre_cut`, `west.germanium.pre_cut` |
| CN | Graphite; antimony licensing | 1 Dec 2023; 15 Sep 2024 | in force | not model inputs |
| CN | Ban on gallium, germanium, antimony to the US | 3 Dec 2024 | suspended to 27 Nov 2026 | not in the baseline beyond the measured flows |
| CN | Tungsten, tellurium, bismuth, molybdenum, indium (and InP) | 4 Feb 2025 | in force | `west.tungsten.pre_cut`, `west.inp.pre_cut` |
| CN | Seven medium and heavy rare earths and their magnets (Announcement 18) | 4 Apr 2025 | in force, general licences since Dec 2025 | `west.dy_magnet.pre_cut` |
| CN | October 2025 expansion | 9 Oct 2025 | suspended to 10 Nov 2026 (an extension to 10 Jan 2027 is reported, not confirmed) | not in the baseline |

Three of these lapse or return just before 2027Q1. The baseline holds each at its status on 12 October 2026.

### Scenarios: the texts (`configs/toy.yaml`, `phase2.allied`; `TEXT_DIFF.csv`)
A text is a set of levers (US, NL, JP at 1) with its own sunset, servicing policy and timing. The US lever is the US layer, unconditional in every text. The Dutch and Japanese levers are the allied layer, which for each ally is either adopted by the ally (certified aligned) or imposed by the United States on that ally's items through the zero de minimis and foreign-direct-product language.

| Scenario | Sunset | Servicing denied: US | Servicing denied: an aligned ally | Timing |
|---|---|---|---|---|
| **S. 4281 as written (headline)** | none | all (policy of denial) | `scenario.service_denial.aligned`, 0 to 1: the alignment test does not mention servicing | US rules at `scenario.cut_start_q`; allies `scenario.waiver_q` later (0 or up to one quarter) |
| SA 6691 sec. 6040 | none | `scenario.service_denial.presumption`, 0.5 to 1 | the same row | as S. 4281 |
| House substitute | five years | `scenario.service_denial`, 0 to 1 (licence, no stated policy) | `scenario.service_denial.aligned` | one quarter later on every lever (240 days against 150) |
| H.R. 8170 as introduced | five years | all | `scenario.service_denial.presumption` | as S. 4281 |

- **Imposed rather than adopted** (`S4281-JPimposed`, `S4281-imposed`): the ally's tools and parts are cut at `scenario.eff.imposed` in place of `scenario.eff.aligned` (both 0.2 to 1, drawn separately: there is no evidence which leaks more), its servicing is denied at `scenario.service_denial.imposed` (0.2 to 1), and both begin `scenario.impose_lag_q` (0 to 6 quarters) later, because no text gives allied controls a date of their own.
- **Certification and waiver are executive decisions**: `scenario.waiver_q` and `scenario.impose_lag_q` are their timing.
- **Chip lever**: no text controls chips or cloud access. `S4281+chips` is a companion scenario labelled "not in bill text" and is in no headline.
- **Not modelled**: the exclusion of pre-existing foreign-owned fabs (they are outside the China block); the 75% test for which tools are covered; whether regulations issued before a sunset survive it (they are assumed to lapse).
- The A1/A2/A3 family stays in the config for the code path and the tests. It is in no phase-2 output.

### Retaliation: graded (`phase2.retaliation`; `sourcing/B3.md`, 23 episodes)
| Level | What is cut | Depth | Duration |
|---|---|---|---|
| R0 | nothing | | |
| R1, licensing slowdown | the six inputs already under Chinese licensing (magnets, gallium, germanium, tungsten, InP, Faraday rotators) | `retal.R1.depth` 0.25 to 0.8 for 1 to 2 quarters, then the share `retal.R1.acute_relief` of it is lifted (a plateau) | plateau to the end of the run |
| R2, targeted embargo | magnets and gallium | `retal.R2.depth` 0.6 to 1 | to the end of the run |
| R3, aimed at Japan | the same six inputs, each at `retal.R3.depth` x Japan's share of the West's supply (`west.<input>.japan_share`) | 0.5 to 1 | to the end of the run |
| R4, sustained broad cutoff | all eleven inputs in full | 1 | to the end of the run. Stress test only, in no headline |

- Depths are gross of rerouting, which the West block applies itself. Controls already in force (`pre_cut`) are not cut twice.
- **Retaliation does not end within the horizon unless a concession is modelled.** In the episode set, every fast return to baseline came with a US concession; six easings came without one and all were partial or slow; eight Chinese measures never eased. A text with a sunset passes it to the retaliation of the same run.
- **Concession variants** (`S4281+concession` with `R1c`, `R2c`, `R3c`): at `concession.q` (1 to 12 quarters after the cuts begin) the share `concession.retal_relief` (0 to 1) of the retaliation is lifted, and the implementation of the Act softens: the shares `concession.relief_goods` and `concession.relief_service` (each 0 to 1, including no effect) of the allied cut and of the servicing denial are given back. Every recorded concession softened how a rule was applied and left the rule in place. "China licenses favoured hubs" is not a separate mechanism.
- R3 is thin: Japan supplies 5 to 15% of the West's magnets but most of its non-Chinese magnets, so a cut on Japan removes the West's fallback more than its supply. The model has no channel for that.

### China side
- **Memory block** (`model.memory_tiers`, on; variant `memory_hbm_only`). Three tiers: domestic HBM (the HBM tool chain, as before); imported HBM (a stock `mem.import_stock_q` and a flow `mem.import_flow`); capacity-tier memory fitted to the chips HBM cannot supply. A chip with capacity-tier memory counts as inference share x its value in inference + (1 − inference share) x its value in training. Conventional capacity-tier memory exists from the start (about half of Huawei's 2026 units carry it, `sourcing/B6.md`); a better tier (phase-change and other storage-class memory) raises the inference value from `mem.alt_b_start_yr` (2029 to 2040; past 2035 is "not within the horizon"). An HBM shortfall therefore shifts the mix to cheaper chips at a discount; it no longer removes chips. No tier is hit by a cut on HBM tools except the domestic one. All ranges are grade C.
- **Shell and power** (`conv.P_Z_margin` 0 | 0.4 | 1.5). Public figures: 24 to 40 GW of data centres of all kinds against about 8 GW of chip-implied need at 2027Q1; AI-suited halls are over 70% full (`sourcing/B7.md`). The SemiAnalysis "24 GW" is the current fleet of all data centres, not AI-only and not an end-2026 forecast. A margin fixed in proportion to the baseline's need means power never binds in a cut; the run reports the share of draws in which it ever binds.
- **Non-chip limits: none added.** Fifteen candidates were assessed (`sourcing/B7_limits.csv`). None follows from a tool and service cut within two to three years. Rejected, with the reason:
  - switch chips: needs a separate US control; one press report on dependence;
  - 2.5D packaging, testers and bonders: no capacity figure to size them; a cut caps growth, not the level;
  - ABF film and T-glass, photoresist, mask blanks: real and Japanese, but no MATCH text or Japanese rule reaches them (photoresist would act within months if Japan cut it);
  - design software: acts on growth of compute per chip, not output; Huawei is already cut off;
  - optical modules, cooling, power chips, storage, server CPUs, construction and grid, software stack, labour: China is not import-dependent, or the limit is already in a parameter.
- **Use share** (`model.use_trend`, on; variant `use_flat`): China's use share rises from `conv.use_share` to `conv.use_share_end` by 2030 (`sourcing/B9.md`, grade C), so the idle capacity that absorbs a cut shrinks.

### Outputs
- **Compute in use is the headline**; installed compute is reported beside it. In use: the baseline runs a share of what is installed, a scenario runs the same share and can press part of its idle capacity into service (`conv.idle_usable`, `west.idle_usable`). [Superseded (2026-11-17 doc check): installed compute is the headline (line below; `phase2.HEAD = "installed"`; analysis plan `outcome_main: relative_installed`).]
- **Delay**: delay(t) = t − t′, where the baseline's compute at t′ equals the scenario's at t, read on the baseline's own path nearest to t and log-linear between quarters. The relative delay is China's less the West's, in months. A level the baseline never showed is dated before 2027Q1 with the baseline's average growth and counted as censored. Delays are capped at 20 years. [Superseded (2026-11-17 doc check): the code also shifts both paths by the baseline's falls before dating (`lag_basis: falls_out`, FX13), extrapolates above the baseline's end at its last year's growth, and clips at +/- 80 quarters.]
- **West compute is power x compute per watt** (`model.west_perf_growth`, on; `west.perf_growth_q` 0.02 to 0.09 a quarter, grade B). It changes no ratio; it shortens the West's delay in months.
- The approximation −ln(C^S/C⁰)/g is computed beside the exact delay (`delay_approx_gap.csv`).
- Every result is a series by quarter since the cut (0 to 30) with 5/25/50/75/95 bands. Claims are P(relative delay > X months) for X in 1, 3, 6, 12, 18, 24, 36, per structural variant (42 specs x 3 bottleneck rules), never averaged. A claim is robust if it holds in at least 90% of draws under every variant.
- **Compute to capability is not modelled.** `sourcing/B8.md` is the note to cite: one month of fleet compute is roughly 0.2 to 0.8 months of capability if methods diffuse freely, up to 1 if algorithmic progress depends on a country's own experiment compute.

## Phase 3 (2026-10-13): the West built out, non-fab compute by stream, Japan measured

Prompt: `TOY_MODEL_PHASE3.md`. Everything in "Phase 2" above holds except where this section says otherwise. Each structural addition is behind a flag with the old rule kept as a named variant, and results are reported per flag setting, never averaged.

### Decisions applied from phase 2
- **Installed compute is the headline measure.** Compute in use is reported beside it under both readings of China's use share, `used_trend` (rising to `conv.use_share_end` by 2030) and `used_flat` (constant). The two are co-headlines and come from the same runs.
- **For the record: `use_trend` was added in phase 2 in response to an outcome.** The first phase-2 trial, with a flat use share, gave a median delay in use of zero for five years; the rising share was added after seeing that, on grade-C evidence. That is why the flat reading is reported everywhere beside it.
- `conv.idle_usable` stays at its full range (0 to 1). B13 found the direction is low (the idle pool is old cards, minor domestic chips and local-government sites) but no source gives a number.
- **Servicing under alignment: two headline variants.** `S4281`: the alignment test carries no servicing test, so an aligned ally denies the share `scenario.service_denial.aligned` (0 to 1) of servicing. `S4281-svc`: alignment means matching the US policy of denial, so an aligned ally's servicing stops in full, as the US lever's does. No new parameter.
- **Sunset.** The texts' savings clauses say expiry does not affect actions already commenced, so regulations issued before the sunset stay and only new actions stop. In the model nothing new is issued after year five, so under this reading the House texts' controls run to the end of the run and the sunset is inert. `HouseSub-lapse` and `HR8170-lapse` are the phase-2 reading (controls and retaliation lapse), kept as variants.
- **R2-wide** (`R2w`): seven materials at `retal.R2.depth`: the six inputs under Chinese licensing (magnets, gallium, germanium, tungsten, InP, Faraday rotators) plus battery cells (the October 2025 controls on lithium cells and graphite anode material, suspended at Busan). `R2w6` is the same without cells, because cells turn out to carry most of the difference from R2.
- **Power as a stock** (`model.power_stock`, off; variant `power_stock`): China's shell and power at t are sized, with the same margin, on the baseline's chip power need `conv.power_lag_q` quarters earlier (0 | 4 | 10, unsourced). The baseline is then power-bound wherever its need grows by more than the margin over the lag. Off by default because the lag has no source; it is one of the robustness variants.

### The West
- **Allied supplier nodes** (`model.west_nodes`, on; variant `west_no_nodes`). Nodes: Japan, Korea, Taiwan, the EU, South-East Asia. `node.<n>.<input>.share` is the node's share of the West's non-Chinese supply of an input, and `node.<n>.<input>.upstream` the share of that output that needs Chinese upstream material. US domestic supply and whatever the shares leave have no Chinese upstream.
  - A cut on a node's upstream removes that share of its deliveries, pro rata with its other customers, after `node.stock_q` quarters of its own stock, less what it replaces: a straight line to `node.soften_ceiling` over `node.soften_full_q` quarters.
  - Two ways a node is cut. `node:<n>` in a retaliation is a cut aimed at an ally (R3: Japan). `cascade` (`retal.cascade`, 0 to 1, unsourced) is the share of a direct cut on an input that China also applies to allied suppliers' Chinese material for the same input, as the re-export clauses of the December 2024 ban and the 0.1% rule of October 2025 did.
  - Node rows with a source: Japan's share of non-Chinese magnets 0.37 | 0.6 | 0.75 (A) and its heavy rare-earth dependence 0.6 | 0.75 | 0.95 (B); Japanese and German gallium (B, A); Japanese HF (A: 97% of imports Chinese); Korean and Japanese cells' graphite (A: 66 to 93%); South-East Asian board materials (A: Thai laminate 60% Chinese). The rest are placeholders (`sourcing/B10.md`, `B11.md`).
  - **R3 is redefined** as a cut on Japan's Chinese upstream (`node:JP` at `retal.R3.depth`). The phase-2 R3, which scaled a direct cut by Japan's share of supply, is gone.
  - Simplifications: one stock and one replacement ramp for every node and input; a node rations all customers alike; the softeners of a direct cut (rerouting, the recovery limit) do not apply to a node's loss, while redesign, outbidding, the UPS alternative and the West's own stocks do. Where an input's `china_share` already counted Chinese material embedded in allied products, the node loss counts it twice; the node share applies only to the non-Chinese remainder, so the total cannot pass the whole supply.
  - **Evidence against the channel, kept in view:** ten months into China's halt of heavy rare earths to Japan (from December 2025), Japan's magnet exports had not fallen and its shipments to the US had risen (B11, grade A). The stock and replacement rows have to carry that.
- **New inputs** (`model.west_inputs: p3`; variant `west_inputs_p2`). An input was added only if B10 found a non-trivial Chinese share and a mechanism that cuts compute within the horizon:
  - `optics_module` (hardware layer optics): modules from Chinese-owned makers, about 0.6 of world datacom optics (B). Only 2.9% of US arrivals are made in China, so a cut would be an order to firms, not a customs embargo. No Chinese control exists; cut in R4 only.
  - `hf` (hardware layer chips): hydrogen fluoride and through it NF3 and etch gases for Korean and Taiwanese fabs (A: Korea 76% and Japan 97% of HF imports from China). Uncontrolled today; cut in R4 only. Japan's HF makers are a node, so R3 reaches the chip stage.
  - `nd_magnet` (site): NdFeB magnets beyond the dysprosium grades, in fans, pumps and chillers (A: China 67.5% of US magnet imports, 78 to 91% for Mexico, Germany and Korea). The share of cooling that needs them is unsourced. Not under a Chinese control today; cut in R4 only.
  - **Rejected** (`sourcing/B10.md`, with the reason for each): finished cooling equipment, refrigerants and US fluorspar, switchgear, generators, gas turbines, copper, antimony, PV as a new input, server assembly, power supplies and passives as separate inputs, thermoelectric coolers, silicon metal and polysilicon, NF3 and C4F6 as separate inputs, rare gases, CMP ceria, magnets in fab tools, quartz, graphite parts, silicon wafers, tantalum, hafnium, arsenic, indium, bismuth, scandium, leadframes and Chinese OSATs, HBM inputs. Most are 1 to 13% Chinese in US imports, already rerouted, or grams per unit. Legacy power chips were left out for want of a bill of materials.
- **West chip supply as a stage.** The hardware layers of phase 2 already build chips, optics and power electronics from their own inputs (`model.west_hardware`). Phase 3 adds HF to chips and modules to optics, and reports the stage that binds per draw: the stage of the input that binds most often in the quarters where Western compute is more than 0.1% below its baseline (`west_delay.csv`, columns `binds_*`).
- **Substitution, redesign and demand reduction with lags and ceilings** are the rows the West block already had, now filled for the new inputs: another supplier (`alpha` after `resp_lag_q`, inside the recovery limit `soften_full_q`), planned capacity (`sub_cover`, with announced capacity as an upper bound: B11 finds achieved over announced of 0.05 at two years, 0.3 at four, 0.45 at eight), redesign (`design_out` after `design_lag_q`), rerouting. No separate demand-reduction row was added: in a quantity model it is the same arithmetic as `design_out`.
- **Demand-side slack** (`model.west_slack`, off; variant `west_slack`): from `west.slack.lag_q` after a cut, the share `west.slack.priority` (0 | 0.5 | 0.95, grade C) of what AI data centres are short is made up by priority over other buyers and deferred builds, never more than other buyers still receive. Off by default because B11 found no fill-rate evidence and no DPAS rating for data centres. Reallocation between inference and training is not modelled: it changes what compute is used for, not how much there is.
- **Prices: not added.** B11 gives price multiples (1.5 to 10) and a two-year supply elasticity of 0 to 0.3. In a model with quantities only, a price response is a supply response with a lag, which is `alpha`; a second row of the same form would count it twice.

### Non-fab compute
- **Four streams** (`model.nonfab: components`; variant `nonfab_merged`), each `nonfab.<k>.share` x what Chinese fabs add per quarter at 2027Q1, growing at `nonfab.<k>.growth_q`, reached by the chip lever as far as `nonfab.<k>.reach` (`sourcing/B9b.md`):

| stream | size (low, central, high) | growth a quarter | reach of the chip lever | grade |
|---|---|---|---|---|
| licensed imports | 0.01, 0.07, 0.75 | −0.10, 0, 0.15 | 0.9, 1, 1 | size B (high end C), growth C, reach A |
| smuggled chips | 0.12, 0.33, 0.85 | −0.08, 0, 0.08 | 0.1, 0.3, 0.6 | C |
| stockpile of foreign-made dies and HBM | 0, 0.1, 0.5 until 2025.9, 2026.5, 2027.5 | none | none | B |
| compute rented abroad | 0.17, 0.42, 1.0 | −0.05, 0.05, 0.12 | 0, 0.4, 0.7 | C [Superseded (2026-11-17 doc check): the ranges in this table no longer match params: `nonfab.licensed.share` 0.005|0.03|0.75 (read only under `licensed_state: uniform`), `nonfab.rented.share` 0.17|0.55|1.5, the bill's rented reach `nonfab.rented.reach` 0|0.05|0.2; Commerce's remote-access rule (`rule_reach` 0.2|0.55|0.9) acts in both arms (D287).] |

  - Rented compute is access, not chips China owns: the chip lever switches off its reach of the whole rented pool in the quarter it starts, and the pool is back if the cut ends. [Superseded (2026-11-17 doc check): the leased pool now runs off by cohort under a rule (`rented_runoff: mixed`, D281), and Commerce's remote-access rule removes part of it in the baseline and every scenario alike (D287).]
  - The stockpile is spent before 2027Q1 in most draws; most sources already count those chips as domestic output.
  - The streams are drawn independently, so their sum (about 0.3 to 2.6, central 0.8) is narrower than the merged row (0 to 4).
- **Concession coupling** (`S4281+conc-chips`, `S4281+concession`): from `concession.q`, licensed imports rise by `concession.licensed_add` (0 | 0.05 | 0.7, same unit) over four quarters. **The prompt asked for a rise in growth; the level form is used because the record is a step.** Both real concessions (H20 licences in August 2025, H200 in February 2026) moved licensed compute by about zero, because Beijing rationed purchases; before Beijing objected, sales recovered 2.5 to 2.8 times within two to four quarters.
- The chip-lever companion (`S4281+chips`) now reaches each stream by its own row.

### Japan
- **Japanese items added on B12's evidence** (`model.japan_items`, on; variant `japan_items_p2`). **This is a structural addition made after seeing a result** (phase 2's "Japan's lever is small"), so the model without it is reported beside the default.
  - `track`: coater/developers as a tool group on the Japanese lever (B: about 0.9 of Chinese purchases; the domestic maker has been near 8% for three years).
  - SiC rings sit on the Japanese lever only for the share made in Japan (`etch.sic_ring.jp_share` 0.15 to 1; the main ring plant is Korean).
  - ArF photoresist is a consumable of every scanner on a lever of its own, `JPX`, **which no text of the bill sets**: resist is a material, not equipment, and Japan lists no resist. It appears only in the companions `S4281+JPresist` and `JPresist-alone`. [Superseded (2026-11-17 doc check): under `resist: bill` every mirror scenario with Japan on carries JPX with Japan's keys (`cert.apply`; D253, D-HC-49).]
  - Not added: furnaces and batch ALD (Japan about 0.45, domestic 30 to 40%), CD-SEM, testers, wet clean, mask blanks, silicon wafers. Each is either well substituted or has no measured share inside leading-edge Chinese fabs.
- `etch.us_vendor_share` narrowed to 0.5 | 0.62 | 0.8 on customs origin (B).
- The Japan-against-Dutch test: what each lever carries is China's delay under the headline less the same without the lever (`japan_dutch.csv`); the parameters that decide the ranking and the values that would overturn it are in `japan_dutch_params.csv` and `japan_dutch_thresholds.csv`.

## Phase 4 (2026-10-13/14): the AI subfleet, reallocation, fade or brick, hold or fold

Prompt: `TOY_MODEL_PHASE4.md`. Everything in "Phase 3" above holds except where this section says otherwise. Each structural addition is behind a flag with the rule before kept as a named variant (`variants` in `configs/toy.yaml`; `phase3` puts all four new defaults back at once). The scenarios are in the config's `phase4` block, read by the same code as phase 2 and 3.

### Defaults that changed
| Flag | Default | Variant (the rule before) | What it does |
|---|---|---|---|
| `foreign_fix` | true | `foreign_in_vintages` | Import years of the Chinese-owned scanner fleet from CTS (B14, grade B), not customs weights that include foreign-owned fabs |
| `licensed_state` | mixed | `licensed_uniform`; also `licensed_ration`, `licensed_fill` | Licensed chip imports in one of two drawn states: Beijing rations (the record) or the US cap fills |
| `service_fade` | subsystems | `fade_single` | The service fade built from subsystems, uptime x yield |
| `fleet_split` | true | `fleet_whole` | AI chips follow the AI subfleet; the rest of China's fleet is a donor pool under a scenario's reallocation policy |
| `surge`, `pullforward`, `idle_tools`, `service_local` | false | the same names switch each on; `mechanisms_all` all four | The expert-review mechanisms A0b.2-4, reported as variants on the same draws [Superseded (2026-11-17 doc check): `surge` and `pullforward` are now on by default (D253, D-HC-49); `idle_tools` and `service_local` stay off.] |

### What "aligned" means now
An aligned ally mirrors exactly what the bill requires of the United States, servicing included. Two ally parameters are left: certification timing (`ally.cert_q`, plus `fold.cert_extra_q` when the executive folds) and enforcement leakage (`ally.leakage.NL`, `ally.leakage.JP`, running off with `ally.leakage.decay_q`), the share of the lever's cut on goods and servicing still getting through. They are drawn together (common group `ally`). B17: leakage is set by the form of control, not the country: a ban with a grandfather window let about 0.45 of a year's flow through in 1.3 quarters then stopped; case-by-case licensing let 0.88-0.9 through with no run-off; servicing has never been refused. A mirror carries a policy of denial, so the central sits near the first; the high end is the second. The "no servicing test" reading (`S4281` in the phase-4 block) is a variant, not a headline. [Superseded (2026-11-17 doc check): enforcement leakage now runs off as a step window (`leak_runoff: step`, `ally.leakage.window_q`, D215) and applies to whole tools only (`ally_leak_scope: part`, D251); allied parts leak at `scenario.cut_effectiveness.part`, and mirror servicing is denied in full from the lever's start (D248, D251), scaled by the servicing reach factor (`service_reach: q8`, D198).]

### The fleet split
- **Who is in the AI subfleet.** Of a group's Chinese-owned tools, the share at AI-relevant fabs (SMIC's advanced lines, the Huawei-linked fabs, CXMT): litho and tracks 0.18 | 0.33 | 0.53, etch 0.12 | 0.25 | 0.40, HBM back end 0.5 | 0.85 | 1.0 (B14, grade C). Of the AI fabs' capacity, the share on AI chips: 0.05 | 0.10 | 0.33 for logic (CTS 5/10/20%, grade B; high end from B15), 0.7 | 0.95 | 1.0 for HBM; growing in the baseline by `ai_use_growth_q` (unsourced). So the AI subfleet is 1-17% of the scanners, and most of the AI fabs make other things.
- **Excluded.** Foreign-owned fabs in China at enactment (Samsung Xi'an, SK hynix Wuxi and Dalian, TSMC Nanjing) are outside the China block in every text; `litho.N_W0` already left them out.
- **What stays fleet-wide.** Parts pools, failures, wear, imports and tool counts are one pool for the whole fleet, as before. The split decides who bears a shortfall, and the AI subfleet's output is computed from its share of running tools, its own service fade and its own baseline. At the even spread (policy none) with the already-denied tools spread evenly (`fleet.pre_cut_conc` 0) the AI subfleet is a scaled copy of the fleet and the model is the phase-3 model exactly (a test checks it).
- **Already-denied tools.** The share of tools already without a lever's service (`logic.pre_cut.US` etc.) sits mostly at the AI fabs (`fleet.pre_cut_conc` 0 | 0.7 | 1: the October 2022 rules name advanced logic, DRAM and NAND fabs). A new denial therefore reaches less of the AI subfleet and more of the rest.
- **Node.** The subsystem table is written for multipatterning nodes; a yield subsystem drifts `node_x` times slower on the rest of the fleet (B13b: overlay 2/4/10, focus 1.5/2.5/4).
- **Etch headroom** (`etch.headroom`) is now the AI subfleet's. B14 puts it at 0.45 | 0.75 | 1.15 (grade C for the level, B for the direction: at SMIC's advanced lines etch-family tools bind and scanners have slack); the model's range is 0.45 | 1.1 | 1.6 (widened only).

### Reallocation
- **Policies** (scenario key `realloc`), reported separately, never averaged: none (the even spread, comparable with phases 2-3), mix (only the AI fabs' other products make way), floor (every channel, until the rest's output would fall below `realloc.rest_floor`, 0.3 | 0.6 | 0.9, of its baseline), full (every channel), drawn (intensity `realloc.intensity`, not in the headline).
- **Channels** (B15, all grade C), in the order they are used, each with a reach (the share of the donor pool that fits or can move), a lag and ramp, and a ceiling (the most of the gap it fills): idle tools at the AI fabs (flag `idle_tools`, any policy); product mix at the AI fabs; parts and consumables taken from the rest's running tools (a restored AI tool costs the rest 1 / `realloc.parts.yield` running tools); whole tools moved in from the rest (output `realloc.tools.derate` of a native tool); servicers redirected (raises the AI subfleet's service cover and lowers the rest's). Etch and HBM have their own reach rows (HBM 0 | 0.1 | 0.4: close to no donor pool). [Superseded (2026-11-17 doc check): the idle-tools channel is off in the canonical run (`idle_tools: false`; D141).]
- **Never above the baseline.** Reallocation fills the AI subfleet's gap against its own baseline throughput, by group, and no more.
- **Cost.** The rest's output against its baseline (the weakest of its logic groups, each taken as just enough at baseline, since the rest's own headroom is unknown), with and without reallocation. In money at the rest's fab-gate value (B16: about 66 bn USD a year, 36-111, set by memory prices; 41 without CXMT's commodity DRAM).
- **Simplifications.** Wear and part use follow the AI chain's utilisation for the whole fleet, as before. Domestic tools count as Western-tool equivalents in the donor pool. The allocation is recomputed each quarter (tools can move back), within a cumulative reach that opens with the lag and ramp.

### The service fade by subsystem
Per subsystem (`china.subsystems`; rows `svc.<table>.<subsystem>.*`): drift per quarter of its contribution with no OEM service (low end 0), the share of it Chinese servicers correct on the tools they cover, and (yield rows) the node factor. A tool's output is the product over subsystems of exp(-cumulative drift) on uptime and on yield; each lever's clock starts when its servicing is cut, as before. Chinese cover (`service.<table>.cover`) grows after the cut to a ceiling and is raised on the AI subfleet by the service channel. Discrete part failures stay in the parts layer. B13b: no measured drift rate exists anywhere, so every row is grade C; the central total for scanners is 0.133 a quarter before recalibration (high end 0.575). Under uniform draws the typical draw is near half the high end, faster than the central: that is why `fade_single` and `fade_conditional.csv` are reported beside the default.

### Fade or brick; hold or fold (the four headline cases)
- **Brick** (scenario key `brick`) replaces the fade on scanners, never both in a run: where a lock is possible (`brick.possible` 0 | 0.2 | 0.6), `brick.exposed_share` of the scanners stop `brick.delay_q` quarters after their service is cut; the rest of the scanners do not fade. Teardown speeds the domestic response for scanners and their parts by what is not already captured. Etch and the other groups fade as in the fade case.
- **Hold:** truce collapse (TC) sustained. **Fold:** the same, eased where the executive concedes (probability `fold.prob`), with softer implementation and later certification. Severity and concession are drawn together (common group `fold`).
- **Truce collapse** (`TC`): the R2-wide materials plus NdFeB magnets at `retal.TC.depth` (0.7 | 0.9 | 1.0), extended to allied suppliers' Chinese material (cascade 1). `TC6` without cells.

### Other phase-4 parameters
| Item | Range | Grade | Source |
|---|---|---|---|
| Licensed imports, ration state | 0.01 / 0.07 / 0.15 | B | B9b |
| Licensed imports, fill state | 0.3 / 0.55 / 0.75 | C (cap B) | B9b |
| Probability the cap fills | 0.05 / 0.3 / 0.7 | none | |
| Surge multiple, delivery cap | 1 / 1.4 / 2; 1 / 1.6 / 2.5 | C | B18 (2023: x1.9 in units, A) |
| Pull-forward share of the 2026 pace | 0 / 0.15 / 0.4 | C | B18 |
| Idle scanners | 0 / 0.2 / 0.55 | C | B14, B18 (utilisation 94-103%, B) |
| Local field staff cover | 0 / 0.3 / 0.7 after 1 / 3 / 8 quarters | C | B18 (800+ ASML service engineers in China, B) |
| Brick: possible, exposed, delay | 0 / 0.2 / 0.6; 0.05 / 0.4 / 1; 0 / 1 / 4 q | C | B18 |
| Teardown already captured | 0.4 / 0.7 / 0.95 | C | B18 |
| Fold: probability, timing | 0.3 / 0.6 / 0.9; 0.25 / 0.5 / 2 q | C; B | B18 |

### Not modelled
- Nodes: the model has no node roadmap, so the SMIC backtest checks output, not node progress.
- The rest of the fleet's own headroom and product mix; a price for its lost output beyond fab-gate value (B16's downstream multiplier, 1 to 40, is too uncertain to use).
- A WF6 grade split (no evidence to size it; the reported Japanese stop is not confirmed).
- A Dutch node in the West block: retaliation aimed at the Netherlands acts through the EU node.

## Phase 5 (2026-10-14/15): fixes from phase 4, and fold by country

Prompt: `TOY_MODEL_PHASE5.md`. Everything in "Phase 4" holds except where this section says otherwise. The scenarios are in the config's `phase5` block (same code). Variant `phase4` puts the three new model defaults back (`drift_draws`, `late_cert`, `ai_inflow`); the split-triangular severity is a sampling choice (`stochastic.split`).

### Defaults that changed
| Flag or setting | Default | Variant (the rule before) | What it does |
|---|---|---|---|
| `drift_draws` | common | `drift_uniform_indep` | A subsystem's drift = table central x its own deviation (Tri 0.5/1/1.5) x a severity factor per mechanism (scanner; process tools), kept in the row's range [Superseded (2026-11-17 doc check): the canonical rule is `drift_draws: copula`, a one-factor Gaussian copula per mechanism at correlation 0.5 (D246); `drift_common` is a variant.] |
| `stochastic.split` | `svc.severity.*` | `--set stochastic.split=[]` (Tri 0/1/3.3) | The severity factors drawn split triangular: mode and median at 1, top 3.3 (two-agent debate) |
| `scanner_gate` | holds | `gate_fails` | Fails: no Chinese correction of the calibration row; lens, stages and sensors drift faster with time (Q1's calibration gate). Reported beside, never averaged [Superseded (2026-11-17 doc check): the variant `gate_fails` is now `setup_p: one` (p = 1); the B13b gate described here is `gate_fails_p5` (D125).] |
| `late_cert` | imposed | `late_cert_none` | An ally certified late carries the imposed leakage from the deadline plus the imposition lag until certified [Superseded (2026-11-17 doc check): the default became `deadline` (decision 9, D134); under the canonical C-B-slow route `cert.apply` drops `impose_q`/`deadline_q` for every switched mirror lever, so `late_cert` has no effect there and `late_cert_lagged` is near the default (measured: 0.00 change at every quarter).] |
| `ai_inflow` | own | `ai_inflow_fleet` | The AI fabs take 0.11 / 0.22 / 0.35 of new imports (B20) plus 0 / 0.6 / 2.5 scanners a quarter diverted from the rest |
| Brick | not run | scenario key `brick` (code kept) | Quinn: too unlikely |

### Fold by country
- **US fold** (`-fold`): softer implementation of the US lever only (`relief_levers: US`), certification later by `fold.cert_extra_q`, retaliation eased on the West side (TCf). Coupled to severity (common group `fold`).
- **Allies following** (`-fold-allies`): where the US folded, each ally eases its own goods and servicing controls with its own probability, lag after the US fold and relief shares (`allyfold.<NL|JP>.follow_*`, B19, grade C).
- **An ally alone** (`-NLsolo`, `-JPsolo`): independent of any US fold, under truce collapse or retaliation aimed at that ally (`allyfold.<ally>.solo_*`, B19, grade C: Nexperia is a Dutch fold, joint with a US concession; Japan has not folded in 11 months). `-reimp`: the United States then imposes on the ally's items (`allyfold.reimpose_prob` 0.2 / 0.6 / 0.95 after 0.66 / 1 / 3 quarters; S. 4281's imposed route, no precedent).
- Phase 4's single fold (every lever eased together) is `M-fold-p4`, for comparison.

### Imposed and late certification
- Imposed controls are a leakage like the mirror's, drawn higher: leak + `ally.imposed_extra.<ally>` (0 / 0.3 / 0.7, no source) x (1 - leak), with the same run-off, from the deadline plus `scenario.impose_lag_q`. Phase 4's definition (phase-2 rows) is `M-NLimposed-p2`.
- A late ally (`ally.cert_q` beyond the deadline plus the imposition lag) carries that imposed leakage until certified. [Superseded (2026-11-17 doc check): under the canonical C-B-slow route `cert.apply` drops the imposition and deadline keys of switched mirror levers, so this late-ally rule does not act in the headline (cert.py; D253).]

### SMIC backtest
Drawn: scanners on advanced lines at 2022Q4 (4 / 9 / 16), inflow including diversion (0.4 / 1.5 / 3.8 a quarter), etch inflow (0.8 / 2 / 5), all B20 grade C. Scored on the share of draws with 2023Q4 -> 2025Q4 growth inside the record's range (1.3 / 2.7 / 5).

### Ranges widened by the range rule
The 26 phase-4 rows below the audit's width rule (listed in `RUNLOG.md`, phase 5 cycle 0), each with its before-range in its note.

### Not modelled (new)
- node_x widening to Q2's yield curves (needs a set-up downtime row; the debate did not converge on the draw shape).
- B21's HBM vendor shares and donor reach by group (grade C; would re-centre existing rows).
- Scanner slack at SMIC's advanced lines (B20: etch bound, not scanners).
- West-side easing when an ally folds alone (China lifting its retaliation on that ally): the model's R3/R3NL move the West's delay by about zero.

## Phase 6 (2026-10-15): R1-R3 and Quinn's decisions (TOY_MODEL_PHASE6.md)

These follow Quinn's instructions and were not settled by debate. Each new default has a named variant that undoes it (`configs/toy.yaml`, `variants`).

### The scanner fade (R2)
- **Rows.** Q1's 22 scanner rows (`research/Q1/drift_estimates.csv`), gross, in Q1's units (share of tool output lost a quarter, uptime and yield separately), for the AI subfleet at multipatterning nodes. Each is drawn on its own, triangular with the mode at Q1's central. There is no common severity factor, and the drift rows are out of the domestic-response copula (`china_soften`). [Superseded (2026-11-17 doc check): the drift rows now move together through a one-factor Gaussian copula per mechanism on `svc.severity.*`, correlation 0.5 (`drift_draws: copula`, D246).]
- **Correction.** Each row's Chinese correction is its B13b row's, times the servicers' cover, as in phase 4.
- **Coupling.** The only coupling between rows is the reference term: Q1's five loop-dependent rows (wafer-stage grid, lens ageing, reticle stage, alignment sensor, level sensor) gain U_j·r·t, with t the quarters since the cut and U split by the rows' centrals. U is 0.3 | 0.5 | 1 and r is 0 | 0.02 | 0.05 (Q1, D). It makes the loss convex in time.
- **Variant.** `drift_common_factor` is phase 5's scheme on Q1's rows, for robustness only.

### The set-up gate (R3)
- **The event row.** Set-up calibration after a major interruption is λ × per-event loss × p: [Superseded (2026-11-17 doc check): under `setup_loss: share` the yield loss is λ·(−ln(1−v·p)) per tool-quarter, equal to λ·v·p only for small v·p (0.8 against 1.61 at v·p = 0.8) (D256).]
  - yield λ·v·p and uptime λ·hours/2184·p; [Superseded (2026-11-17 doc check): the yield term is λ·(−ln(1−v·p)) (D256).]
  - λ 0.1 | 0.2 | 0.3 per tool-quarter, v 0 | 0.2 | 0.33, hours 0 | 160 | 500 (Q1, D).
- **p.** p is the chance a set-up is not restored to spec without ASML. It replaces the row's Chinese correction and is a slice: 0.1 / 0.4 / 0.7 (Q1's bracket from B13b's correction 0.9 / 0.6 / 0.3). It is never drawn and never averaged. p = 1 (`gate_fails`) is the top slice's check.

### Yield curves (R1)
- **Per channel.** Overlay, focus and CD each sit on a Weibull curve per segment, Y = exp(−ln2·(Δ/Δ50)^β), from `research/Q2/curves/cliff.csv`. Δ50 and β are drawn triangular on P10-P90, as Quinn specified; that is narrower than the grade-C width rule.
- **Units.** Q1's yield units are read on SMIC N+2 under the defect-limited reading. A cumulative drift D there is a physical error Δ = Δ50·(D/ln2)^(1/β), and each segment's yield follows its own curve at that Δ.
- **Segments.**
  - AI subfleet: SMIC N+2 for its logic lines, CXMT G4 for CXMT's scanners (`fleet.logic.ai_hbm_share`, 0.3 | 0.45 | 0.65, B14, C). [Superseded (2026-11-17 doc check): under `front_end_split: split` the AI subfleet is read on the logic curve alone and CXMT's share drops out of the logic chain; `curve_hbm` is unread (D270).]
  - Rest: 28nm.
- **Uptime** is not translated (Q1: not node-scaled).
- **Two-channel rows.** Lens ageing and the wafer table are split half and half between overlay and focus (`svc.scanner_q1.overlay_share`, D).
- **Set-up row.** Its downtime (uptime) and its yield effect (overlay) are separate rows.
- **Operating point.** SMIC's operating point is a slice of the overlay Δ50 (`operating_point_sweep.csv`): defect-limited, OPO 2-2.75 nm (leads), or litho-limited, 4.1-4.5 nm.
- **Variants.** SMIC N+3; HBM on the N+2 curve; the rest at 16/14nm; linear overlay; node_x (phase 5's factor).
- **node_x stays for the process tools** (etch, TSV etch, bonders, the other HBM tools): the lithographic curves say nothing about them. A question for Quinn. [Superseded (2026-11-17 doc check): under `process_node_x: q7` the TSV, bond and other HBM tables carry no node_x; only etch and track keep it (D161).]

### Quinn's decisions 4-9
- **4. Joint Dutch fold.** The Dutch solo fold is drawn jointly with the US fold. Where the US folds: `allyfold.NL.solo_prob_fold` 0.2 | 0.55 | 0.9, 0.05 | 0.1 | 1 quarters after it (Nexperia: 9 days). Where the US holds: `allyfold.NL.solo_prob`, now 0.02 | 0.1 | 0.35. All B19, grade C.
- **5. US reimposition** after an ally folds alone is a variant only.
- **6. SMIC backtest.** The advanced lines have scanner slack: litho capacity is 1.3 | 1.8 | 2.3 times the binding need (CSIS: litho for 85k FinFET wpm against about 20k of output; B14 utilisation 0.47-0.71; C). So etch can bind. [Superseded (2026-11-17 doc check): the slack applies only to a group with a `slack` key, which only the SMIC backtest's config has (`configs/smic.yaml`); no main-model group has one.]
- **7. HBM back end** (B21, grade C):
  - Vendor shares are of each whole group: TSV etch US 0.5, JP 0.1; deposition US 0.5, JP 0.12; metrology US 0.45, JP 0.1; thinning JP 0.85; bonders JP 0.15, US 0.03.
  - The rest (domestic, Korean, Israeli, Singaporean, European tools) is on no lever and never cut. B21's per-group donor reach replaces B15's common 0 | 0.1 | 0.4.
  - Variant `hbm_lever`: each group on its single lever.
- **8. The rest's headroom.** Each of the rest's logic groups has spare capacity `fleet.rest.headroom` 0 | 0.15 | 0.5 over its baseline output (one draw for all groups; read for the rest's cost, not by the donor pool).
- **9. Late certification.** An ally certified after the deadline counts as imposed from the deadline itself (no added imposition lag).

### Not modelled (new)
- Q1's regime (iii-a) (the stability-loop software stops) and an absolute matching penalty for a fleet that drifts in common mode.
- Q1's "software: updates" row (central 0).
- Rest headroom as a donor pool.

## 2026-11-17: doc check against the code

A line-by-line check of this log, `docs/ODD.md` and the model card against `model/*.py` and the canonical run (`README.md`, "The
runs"). The code wins; the lines above that it contradicts carry a bracketed "Superseded (2026-11-17 doc check)" note, and the
history is otherwise unchanged. What the code does now, in short:
- **China's compute.** Efficiency by cohort with best-first power when power binds (`eta_mode: cohort`); five non-fab streams with the
  compliant cards (`compliant: stream`, `compliant_stock0: in`), each with its own reach row and no CHIPS key in the headline text;
  retirement `split` on a young starting stock; Commerce's remote-access rule drawn in both arms (`rule_prob` 0.8|1|1, `rule_reach`
  0.2|0.55|0.9, leased pool run off by cohort, `rented_runoff: mixed`; D287), the licensed cap in both drawn states
  (`licensed_cap: all`) and the demand response in scenarios (`demand_response: on`).
- **Service fade.** The set-up event's yield loss is λ·(−ln(1−v·p)) (D256); every servicing and repair cut is scaled by the reach
  factor (R−B)/(1−B) (`service_reach: q8`, D198); the drift rows sit on a copula (D246); the AI subfleet is on the logic curve alone
  (`front_end_split: split`, D270); the HBM tools carry no node_x (`process_node_x: q7`, D161); scanner slack is the SMIC backtest's
  only.
- **Allies and timing.** Allied leakage is a step window on whole tools only (D215, D251); JPX rides with Japan under `resist: bill`
  (D253); surge and pull-forward are on (D-HC-49); `late_cert` has no effect under the canonical C-B-slow route, because `cert.apply`
  drops the imposition and deadline keys of switched mirror levers.
- **Reallocation and metric.** Idle tools are off (`idle_tools: false`); the headline is installed compute; the delay shifts both
  paths by the baseline's falls before dating them (`lag_basis: falls_out`, FX13) and clips at ±80 quarters.
- **Sunset and the West.** `model.sunset: true` is overridden by every canonical text's `sunset: false`. The written `config.yaml`
  shows `west_gas_inputs: false`, but `core.v4_cfg` sets it true at simulate time for the v4 channels, so the gas input is live; the
  v4 twin rows act in every West text, the truce collapse included.

## 2026-12-05: restructure (SPEC_v1)

- **Headline (pending canonical).** Candidate grid run grid-20261205-fffbc899: relative installed delay, S. 4281 x TC, q16 median
  7.25 months (5-95%: 2.10 to 14.27; seeds 1-5 x 2,000); q28 17.71; China's own 7.45. The drift from the pre-restructure 8.20 is
  traced step by step in `validation/restructure/waterfall/WATERFALL.csv` (D-RS-GRID-41, -41a).
- **The West core** (D-RS-C2-14). West compute is the minimum of the power path and the chip-supply path. The build-out is the
  variant `west_core_buildout`.
- **Fleet wear consistent** (D-RS-B4A-05): ruled the default by main (D-RS-B4A-05a); against anchored_v1 it moves the headline -0.07 / -0.40 months (q16 / q28, paired median).
  - The AI subfleet wears at its own utilisation.
  - The rest has one output for both wear and cost, anchored on reported fab utilisation (`fleet.rest.headroom`).
  - The slices are `fleet_wear_anchored_v1`, `fleet_wear_by_group` and `fleet_wear_shared`. Shared is known wrong in mechanism
    (D-RS-B4W-01).
  - The bu gap is closed as resolved (main, D-RS-BU-01d): the reported fab utilisation (about 94%) is SMIC's wafers out over
    estimated capacity, a wafer-level rate, read here as the binding step's (our reading; the release does not define capacity).
    The model's binder (etch) meets it in the median draw (etch is the top logic group in 79% / 71.5% of draws at t=0 / q16; the
    logic chain's most-utilised group has p05 0.78 / 0.69). The about 0.77 is litho's slack behind the bottleneck, not comparable
    with it. Calibrating the binder to the reported rate (model.bu_calib reported, off) moves the relative
    headline by -0.02 / -0.02 months at q16 / q28 (paired median; validation/restructure/bu/BU_EFFECT.csv).
- **China's t=0 at end-2026** (D-RS-D1T-01). `conv.N_Z0_quarters` has central 14.2. The starting split by source,
  `levels.stock0_share`, keeps Q4's composition (61 / 27 / 12) with ranges widened (domestic 0.39-0.72; D-RS-S0-02f): the filed
  H200 and Cambricon quarters (60 / 26 / 14) rest on one price source for units, so they are context only. Grade capped D
  (Huawei's 2026H2 and 2026 smuggling have no primary source).
- **CTS / IFP re-derivations** (lanes PT, PX1-3).
  - CTS / IFP are cross-checks where a primary source exists. Rows where they still set an end are tagged, and probed in the grid
    (D-RS-GRID-42).
  - On the headline the largest single-parameter swing is `litho.M0`'s range, -3.32 months at q16. Like for like it is +0.31.
- **The West sales rows** (`west_core.sales.2022-27` only) are judged part by part, a registered judgement and not part of the range rule, ratified by main for the freeze; Quinn to confirm or overrule (D-RS-PX1-09a, -09b). The non-NVIDIA part, 5% to 33% by year (about a third from 2024; 32% of the sales behind the end-2026 stock), rests on one B secondary.
- **The service fade** is 38-47% of the q16 median (D-RS-GRID-43 AN-08): 38% / 37% is the paired median (seed 1 x 300, relative only; D-RS-GRID-43a); 47% / 40% is the difference of medians on the grid (fade_none twin).
- **Open items** at the freeze: `validation/restructure/docs/OPEN_ITEMS.csv`.
