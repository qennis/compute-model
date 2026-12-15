# Q1 summary: DUV immersion scanners without OEM service

14 Oct 2026. 654 claims in `claims.csv` (631 kept: 406 A, 8 B, 186 C, 31 D; 23 rejected), each re-opened by a verifier. Desk research is saturated: all four verifiers judged that further literature search is unlikely to produce the two missing numbers. Bracket and derivations: `bracket.md`. Per-row rates: `drift_estimates.csv`.

## 1. What is now known

**A (primary, opened).** These cover mechanisms and procedures, not unserviced rates.
- The routine correction stack keeps running without ASML in steady state:
  - gas inject/refill, wavelength/E95, lens-heating feed-forward and per-lot alignment are in-tool (class a);
  - the stability loop (BaseLiner/SBC) re-baselines every few days to weekly from monitor wafers read on fab metrology (W1-113, W1-120, W1-169);
  - its reference layer can be fab-made (W1-191, W1-214), which makes the loop class (b).
- **The loop has one gate.** After any major interruption, a set-up calibration against ASML-made reference wafers is required before the loop may be reset (W1-130, W1-212). Base calibration is triggered when an SPC limit is violated, not on a calendar (W1-187).
  - A wafer-table swap adds up to 160 h of recalibration even under OEM service (W1-127).
  - It leaves a grid jump of about 5 nm "which wafer alignment can only partly correct" (W1-129).
- **The one measured wear rate:** wafer-table burls wear 5–80 nm/yr, unpredictably (W1-134). Only a part swap removes it, and the swap triggers the gate above.
- **Light source:** chamber end of life is condition-based, on dose-error rate (W1-006). Scheduled service comes at 30–40 Bp, about 7–12 months (W1-016; W1-009 is C).
- **Software:** no time-limited scanner licence was found. The PAS 5500 licence is paid-up and revocable only on customer default (W4-005). The traceable "time-based licences" are computational lithography (W1-201, C).
- **Law:** S. 4281 defines servicing to include calibration, diagnosing and software/firmware updates, in person or remote (W2-147, W2-160). Every class (c) task stops; class (a) and (b) loops are untouched.
- **ASML's own number on unserviced tools:** it assumes 33% of machines it no longer services are "still active", with no stated basis (W2-061).

**B.**
- Since 6 Sep 2024, a Dutch licence has been required for spare parts, software and technology to service 1970i/1980i tools in China (W4-046).
- ASML may not service overlay upgrades for China, or throughput upgrades beyond 1%, according to the FT and one independent source (W4-034).
- ASML's installed base in China was about 1,400 litho plus metrology systems at end-2023 (W2-079, W2-080).
- ASML China figures (CSEs 800+ in 2023, W3-067; staff >1,800 at end-2024, W3-098) are graded B in `claims.csv`. `asml_china_service.md` treats repeats of one ASML statement as one source, so it uses C for them.

**C.**
- China installed-base revenue (service plus upgrades), derived: €0.76bn (2022), €0.89bn (2023), €1.27bn (2024), €1.44bn (2025), error about ±€0.3bn.
- FT (Dec 2025): third parties fitted second-hand stages, lenses and alignment sensors to NXT:1980i tools. No numbers and no named firm; every relay traces to this one source (W4-031).
- Loop control against PM-only control on serviced 2010–11 XT tools: +0.5–2.9 nm overlay residual, 1.1–2.1× (W1-182, W1-189).
- The only tolerance + interval pair found: laser energy-monitor calibration, ±3% yearly against commercial meters (2003 Cymer design, W1-055). It is probably fab-executable.

**D.**
- ASML China service headcount: 1,000–1,500. Locally hired share: 0.90–0.98 (`asml_china_service.md`).
- CNAS's anonymous expert says ASML maintains "about every six months" and that a cut-off degrades the fleet "in just a year". Every relay of this traces to one source.
- Every per-quarter drift rate in `drift_estimates.csv`.

## 2. What remains unknown

- **No measured drift rate, in nm or output, exists for any scanner left without OEM service**, immersion or dry. Every published series is a residual after correction.
- **No OEM tolerance + interval pair exists for any NXT class (c) calibration**, so no tolerance ÷ interval bound can be formed.
- Unknown whether BaseLiner/GridMapper (ASML application software on a separate server) needs licences or ASML contact.
- Unknown how often major interruptions happen per tool-quarter (λ).
- Unknown who in China can perform post-interruption set-up calibration.
- No Chinese third party is verifiably servicing NXT immersion tools.
- No uptime or overlay figure for any Chinese fab.
- **The whole-tool evidence points both ways and is not quantified.**
  - Slower: Russia's dry fleet was still buying parts about 2 years after the cut-off.
  - Faster: CNAS, Bloomberg 2024 and Xueqiu say advanced DUVi degrades within about a year, with no mechanism given.

## 3. Bracket (per quarter, AI subfleet at multipatterning nodes, central)

| | net of Chinese recal | gross |
|---|---|---|
| (i) fade, fab loops running | 0.039 (uptime 0.011 + yield 0.028) | 0.116 |
| (i) + (ii) event-driven set-up loss | 0.061 | 0.171 |
| + reference coupling at year 2 | 0.086 | 0.25 |
| mature fleet, (i)+(ii) | 0.030 | 0.085 |

- **Top-down readings:** ASML's 33% assumption gives 0.018–0.055 over an assumed 5–15-year horizon. CNAS's "significant in a year", read as a 30–70% loss, gives 0.09–0.30. Both rest on assumptions.
- **The bottom-up reaches the fast reading only in one of three cases:** if no post-interruption set-up is ever restored (p → 1, giving 0.094), if ASML's loop software stops (regime iii-a), or once coupling has compounded for about 3–9 quarters.
- **The answer hinges on one parameter, p:** the probability that a post-interruption set-up is *not* restored without ASML.

## 4. Five questions only interviews can answer

1. After a wafer-table, WELLE or alignment-module swap on an NXT:1980i, what does the set-up calibration need: ASML reference wafers, service software, machine-constant access? Could a fab or ex-ASML team do it, and to what overlay? This question is p.
2. Does BaseLiner/GridMapper (or any NXT routine) check a licence, a dongle, a time limit or an ASML connection? What happens if the server is cut off from ASML?
3. How many major interruptions (part swaps needing re-qualification) does an NXT:1980i see per year? What sets them off: counters, conditions or failures?
4. With the stability loop running but no OEM calibration, which overlay, focus or CD terms drift out first, at roughly what nm per month, and how long until a 2.5 nm matched-overlay layer goes out of spec?
5. What does ASML's roughly semiannual PM on an NXT actually contain? Which of its items can't be done by fab staff (references, tooling, software)?

Ranked targets are in `interview_targets.csv`: 39 rows, 22 with a compliance flag. Priority 1 is CNAS/CTS/FT authors, former EOTS engineers, university-fab ASML tool managers, and authors of the stability-loop papers.

## 5. How the model's subsystem table should change (for the user to apply)

- **Recast `software: calibration routines after a part swap` as event-driven:** loss = λ × per-event loss × p. Gross central goes from 0.01 to 0.015 uptime + 0.04 yield, and the high from 0.05 to about 0.17. This row now carries most of the spread, and p should replace its `china_recal`.
- **Add a coupling term.** The loop-dependent rows (grid, lens ageing, reticle stage, alignment, level) are residuals. When references degrade at rate r, add U·r·t to their exponent, which makes the loss convex. U and r are assumptions (D).
- **Split brick into two regimes.** Add regime (iii-a), where the loop software stops: a step of 1.1–2.1× in overlay, C/D. Keep (iii-b), embedded lockout, with a low `brick.possible`, since no mechanism was found.
- **Narrowed:** light-source uptime (high 0.04 → ~0.018, central 0.01 → 0.005) and lens heating (yield high 0.03 → 0.02).
- **Raised:** the wafer-table low end, 0 → 0.002, on measured burl wear.
- **Widened:** the remote-diagnostics high, 0.04 → ~0.056.
- **Unchanged:** the remaining rows.
- **Regrade most rates from C to D** under the brief's rule. The evidence has not weakened; the label is now stricter.
- Report the model's results conditional on p (and on regime iii-a), not averaged over them.
