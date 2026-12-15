# Bracket: ASML DUVi scanner drift without OEM service

Units follow the model (B13b §1): share of tool output lost per quarter, uptime and yield separately; output = Π exp(−drift·t). "Gross" means before `china_recal`; "net" applies B13b's central `china_recal` per row. Row values, derivations and claim_ids are in `drift_estimates.csv`. **No measured drift rate exists for any unserviced scanner, immersion or dry** (WS1 r2, WS4 r2). Under the team rule (verifier practice; BRIEF.md's D is forum post, rumour or unclear provenance), a rate that rests on an unsupported assumption is grade D. That puts most model rates at D. B13b labelled them C for the same reasoning; the evidence has not got worse.

## 1. Bottom-up

### 1a. Direct sum (rows of `drift_estimates.csv`, AI subfleet at multipatterning nodes)

| per quarter | regime (i) fade, loops running | (i) + (ii) event-driven | B13b (for comparison) |
|---|---|---|---|
| Uptime, gross, low / central / high | 0 / 0.034 / 0.16 | 0 / 0.049 / 0.22 | 0 / 0.043 / 0.18 |
| Yield, gross | 0.002 / 0.082 / 0.37 | 0.002 / 0.122 / 0.47 | 0 / 0.090 / 0.40 |
| Uptime, net (central recal) | 0.011 | 0.017 | 0.014 |
| Yield, net (central recal) | 0.028 | 0.044 | 0.031 |
| Mature fleet yield, gross / net central (÷ node_sensitivity) | 0.026 / 0.009 | 0.036 / 0.013 | 0.028 / 0.009 |

Highs add every row's high at once: a bound, not a scenario. Regime (i) is close to B13b. With (ii), central yield rises 36% and uptime 14% against B13b, almost all from one row: set-up calibration after a major interruption.

**How rows combine.** The model multiplies exp(−d_j·t), which assumes the rows are independent. The dependency graph (`dependencies.csv`) says they are not. Wafer-stage grid, lens ageing, reticle stage, alignment and level sensor carry a `drift_q` that is the **residual** after the class-(b) stability loop and fab APC. Those loops depend on:
- fab metrology (W1-113, W1-149);
- fab-made reference/monitor wafers (W1-191, W1-214), which wear out after 20–30 reworks (W1-122);
- alignment-sensor reproducibility, the loop's noise floor (W1-160);
- a reset that is allowed only after a class-(c) reference-wafer calibration following any interruption (W1-212).

### 1b. Dependency coupling

Let U_j be the drift that the loop removes from row j, and f(t) the share of reference effectiveness lost by quarter t. Then d_j,eff(t) = d_j + f(t)·U_j; with f = r·t the cumulative exponent gains Σ_j U_j·r·t²/2. The coupling makes the loss **convex**, which a sum of constant rates cannot do.

What the evidence gives on U:
- The loop resets daily to weekly (W1-120, W1-169); base calibration is condition-triggered with no stated interval (W1-187), so no interval ratio can be formed.
- What the loop removes is measured only on serviced 2010–11 XT tools, not NXT:1980i: PM-based control 3.5 nm vs weekly BaseLiner 1.7 nm (XT:1700i, W1-182); SBC off vs on lowers monitor residual 3σ by 0.5–2.9 nm (W1-189). Derived (C): PM-only is 1.1–2.1× the loop-on value. No source maps these nm to output.

So **U is an assumption (D)**: 0.3 / 0.5 / 1 per quarter summed over the five loop-dependent rows, i.e. 7.5–25× those rows' central d (0.01 + 0.01 + 0.005 + 0.01 + 0.005 = 0.04). r, the rate at which references weaken, is 0 / 0.02 / 0.05 per quarter (assumption, D).
- Central (U 0.5, r 0.02): gross coupling adds 0.01·t to the yield rate, +0.04/q at year 1 and +0.08/q at year 2, about two-thirds of the gross direct yield sum (0.122).
- Netted by the loop rows' own `china_recal` (d-weighted 1 − recal = (0.01·0.3 + 0.01·0.4 + 0.005·0.2 + 0.01·0.3 + 0.005·0.3)/0.04 = 0.31): +0.025/q at year 2. Netting may double count mitigation if r already reflects the fab's ability to re-make references.
- Low (r = 0): nothing. High (U 1, r 0.05): +0.2/q gross at year 1.

**Overlap.** Coupling (slow loss of fab-made secondaries between events), the event row's p·v (OEM primaries unavailable at each interruption) and regime (iii-a) (loop software stops) price loss of the same reference chain. Where r is driven by failure to re-anchor after events, it overlaps the event row, so (ii) + coupling is an upper reading, not a central one (reasoning).

On the mature fleet the XT-tool loop benefit (0.5–2.9 nm) is small against a ~10 nm-class 22 nm product budget (W1-188), so coupling there is second-order (reasoning).

One coupling is structural. A fab-made reference is anchored to a fab reference tool (W1-191), so a fleet that loses the OEM primaries (W1-211, W1-213) drifts **in common mode**. That largely cancels in layer-to-layer overlay inside one fab, but not in absolute matching or against tools outside the anchored set (reasoning). This argues against high r for the in-fab overlay part.

## 2. Top-down (whole-tool evidence)

| Evidence | Grade | Direction | Implied loss per quarter (steps shown) |
|---|---|---|---|
| CNAS 2025: ASML maintains "about every six months"; a cut-off "would significantly degrade its DUVi fleet in just a year" (W1-203, W1-204; AEI relays it, W4-035) | D: anonymous expert plus authors' assertion, no mechanism | faster | Reading only: "significant" as 30–70% loss at 4 q → −ln(0.7)/4 = 0.09 to −ln(0.3)/4 = 0.30 |
| Bloomberg 2024: withdrawal "could render at least some of them inoperable as soon as next year" (W4-093) | C (journalist inference) | faster, for a subset | Not quantifiable ("at least some"). No stoppage reported since; the FY2025 20-F mentions no lapsed licences (W4-074), which is silence, not evidence of renewal |
| Xueqiu post (W4-089) | D; verifier lists internal errors | mixed | Not quantifiable. "Faulty tools" (故障机台, not the fleet) become "scrap" within 12 months; the same post gives 28 nm yield −5–7% with no horizon (0.013–0.018 if over a year). Read as fleet loss, "scrap" (≥90% at 4 q → ≥0.58) and the yield figure are >30× apart |
| Russia, one Trouw story (W4-059, W4-062, W4-090): ≥170 PAS 5500 parts shipments Feb 2022–Dec 2023; ASML denies service; five ASML installations counted in 2022 | C | slower (qualitative) | Not quantifiable. Buying parts for ~23 months implies tools kept in use that long (reasoning); no output share reported. Dry 1990s–2000s tools, looser budgets |
| Same story: "Without new spare parts, a machine can break down after only a year, experts say" (W4-060) | D, unnamed | faster, if no parts | Not quantifiable; parts did flow |
| ASML: of machines no longer serviced by ASML, 33% assumed still active (W2-061) | A as ASML's stated assumption; basis, tool mix and horizon undisclosed | slower | −ln(0.33) = 1.11 over an assumed T = 5–15 yr (D) → 0.018–0.055. Includes economic retirement and third-party-serviced tools |
| UCSB PAS 5500 under OEM quarterly PM (W4-081, W4-082) | C | serviced noise ceiling | Lot CD SD 6.9% (mixes tool, resist, wafer, operator); ±10% shifts after logged interventions persisted for months: consistent with regime-(ii) steps, not attributed |
| Serviced baselines: NXT:1980Di "global system uptime of >97%" (W1-219, definition not given); OnPulse ">99% uptime" (W2-109, undated vendor banner, may predate 2022–24) | A as vendor claims | ceiling on serviced downtime | Serviced downtime ≤3% if "uptime" is calendar availability (C) |
| FT: third parties "provided on-site engineering to upgrade" NXT:1980i with second-hand stages, lenses, alignment sensors (W4-031) | C | — | Does not bound p: silent on who recalibrated; ASML still served China |

Not used: CTS's 97%→90% availability (an assumption, WS4 verifier notes); YMTC utilisation 94→98% after the US-person withdrawal (W4-078, A for the figure), because scanners stayed serviced, so it carries no information on unserviced scanners.

**What the top-down gives.** Two quantified readings, each resting on an assumption: 0.018–0.055/q (ASML's 33%, horizon assumed) and 0.09–0.30/q (CNAS, "significant" read as 30–70%). The rest is unquantified and points both ways: parts bought for ~23 months imply Russian dry tools were kept in use (reasoning); anonymous and journalistic claims say advanced DUVi degrades within about a year. No measured top-down range exists.

## 3. Reconciliation

| per quarter, total (uptime + yield exponents) | Bottom-up net, central | Bottom-up gross, central | Top-down reading |
|---|---|---|---|
| AI subfleet, regime (i) | 0.039 | 0.116 | — |
| AI subfleet, (i)+(ii) | 0.061 | 0.171 | CNAS 0.09–0.30 (D) |
| Coupling at year 2, central (yield) | 0.025 (netted) | 0.08 | — |
| AI subfleet, (i)+(ii) + coupling at year 2 | 0.086 (0.14 if gross coupling is added to net direct) | 0.25 | — |
| Mature fleet, (i)+(ii) | 0.030 | 0.085 | ASML 33%: 0.018–0.055 (D) |

**Where they are close.** The mature-fleet net central (0.030; 0.020–0.045 across p = 0–1) falls inside the ASML-33% reading; gross (0.085) is above it. This is agreement between D-rated rows and an ASML assumption run over an assumed horizon. It does not test either.

**Where they differ.** The CNAS reading is 1.5–5× the AI net central. The bottom-up reaches it only:
- with no Chinese correction at all (gross, `china_recal` = 0);
- in regime (ii) with p → 1 (0.094 at p = 1);
- in regime (iii);
- or with coupling: after ≈3 q if gross coupling is added to net direct, ≈9 q if coupling is netted (central U, r).

The fast claims state no mechanism, so which of these they rely on, if any, is unknown. A-grade sources show the loop's reference wafers and metrology can be fab-made (W1-191, W1-214) and the gas, lens-heating and alignment loops run in the tool (W1-005, W1-111, W1-138). They do not show that ASML's loop software runs in China without ASML (licence gating unknown, §5), so they neither exclude nor show a fast path through regime (iii-a). Post-interruption set-up needs reference substrates (W1-130, W1-212); who in China can do it is p. Neither side has a measurement.

## 4. Three regimes

| Regime | What happens | Rate form | AI subfleet | Mature fleet |
|---|---|---|---|---|
| (i) Fade, fab loops running (default) | Class (a)/(b) continue; only residuals escape, plus slow-diagnosis downtime | constant per quarter | net 0.011 uptime + 0.028 yield; gross 0.034 + 0.082 | net 0.011 + 0.009 |
| (ii) Event-driven | Each major interruption (table swap, WELLE, alignment module, light-source re-alignment) needs class-(c) set-up (W1-130, W1-127, W1-129). Regime (i) holds per tool only until its first such event (W1-212), mean 1/λ ≈ 3–10 q | λ × per-event loss × p. λ 0.1/0.2/0.3 (D). Extra downtime 160 h/event: W1-127's upper figure for a table swap under OEM service, applied to all major events (assumption, D). Grid residual 1.25–2 nm if ASML's fast method is available (patent illustration, W1-142, C), otherwise <5 nm (W1-129) | yield λ·v·p = 0.2 × 0.2 × {0, 0.4, 1} = 0 / 0.016 / 0.04 (p = 0.4 is B13b's central recal of 0.6); uptime 0.015·p | yield ÷ 4 (node_sensitivity); uptime 0.015·p, not scaled |
| (iii-a) ASML loop software (BaseLiner/GridMapper) stops, embedded control runs | Loop-removed drift returns over weeks (W1-120, W1-169, W1-158; reasoning, D). Size proxy: PM-only vs loop control on serviced 2010–11 XT tools, +0.5–2.9 nm, 1.1–2.1× loop-on (W1-182, W1-189; C) | step, then uncorrected drift | 1.1–2.1× a 2.5 nm matched spec (W1-144, W1-145) is 2.75–5.1 nm; whether that exceeds critical multipatterning budgets is not shown (D) | Small against ~10 nm (W1-188), then slow fade |
| (iii-b) Embedded lockout (brick) | Tool stops | step | No mechanism found. The PAS licence is paid-up and revocable only on default (W4-005); time-based licences are traceable only to computational lithography (W1-201, W1-202); "no kill switch" (W2-175, C, EUV) | same |

S.4281 names calibration, diagnosing, software/firmware updates and remote work (W2-147, W2-160). So every class-(c) task stops, regimes (ii) and (iii-a) are both live, and class (a)/(b) are untouched.

## 5. The single unknown

**p: the probability that a post-interruption class-(c) set-up calibration is *not* restored to spec without ASML**, i.e. 1 minus the chance that a Chinese fab, a Chinese third party or ex-ASML local staff can recalibrate machine constants and grid against reference substrates back to critical-layer overlay. (p = 1 − `china_recal` for this row; B13b's central 0.6 gives p = 0.4.) p does three things:
1. It sets regime (ii), the row that now carries most of the spread (gross central 0.055/q against 0.01 in B13b).
2. It decides whether regime (i) lasts beyond each tool's next major interruption (W1-212).
3. At central values the bottom-up reaches the CNAS reading only as p → 1 (or in regime iii).

At central values, moving p from 0 to 1 takes the AI subfleet from ≈0.039 to ≈0.094 per quarter and the mature fleet from ≈0.020 to ≈0.045 (uptime 0.015 of the 0.025 rise, because node_sensitivity scales only yield), before coupling. In relative terms p matters about equally on both fleets (+140%, +128%).

Second-order unknowns: λ (fleet logs exist inside ASML: W1-170, W1-173); whether BaseLiner/GridMapper are licence-gated, the switch into regime (iii-a); r; and U, which needs a fab's mapping from loop-removed overlay to output. The first three are interview questions (WS1 r2 gaps 1–3; WS4 r2 R5-31/33).
