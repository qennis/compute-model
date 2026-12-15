# Rental contract run-off for the remote-access rule (RASA): research and proposal

Stage A, light work. No model run, no test, no edit outside `docs/writeup/v3/rental/`. Revised 2026-11-04 after
adversarial verification (`verify_1.md`; every point taken, see section 6). Files:
- this note;
- `rental_sources.csv`: RS-01..RS-21, each with a quote, URL or repo path, date, grade and how it is used;
- `rental_params.csv`: five proposed parameter rows in the `params/*.csv` format, for the MODELER;
- `schedule_calc.py`: recomputes the section 3 table and the mean-remaining-term factors (no model code, no data read).

Approved by Quinn (BRIEF.md, model change 1): "covered rental contracts run off over months, with the distribution sourced
from contract terms."

## 1. What the model does today

A rule in force from step `rule_step` multiplies the whole leased pool by `1 - nonfab.rented.rule_reach` in one step:
- baseline path: `model/bchina_jit.py` l.946-953, and `model/china.py` (the `rented_rule` block, about l.1745-1756);
- the stream of new leases is cut by the same reach from that step.

In the bill's arm (`measures RASA: CHIPS_rented`, `lag:CHIPS_rented = nonfab.rented.rasa_lag_q`), the scenario reads
`rented = b_rented x (1 - rent_cut)`. Here `rent_cut` is the reach times the lever window, so it is also a step
(`model/china.py` l.1782-1790, `bchina_jit.py` l.956). At the central reach of 0.5, half the covered pool disappears in one
quarter. That causes fig 07's jump.

## 2. What the research says

**(a) Contracts do not protect access against a rule; the statute says so. Only grandfathering by BIS does.**
- ECRA s.1753(c) directs that controls be imposed "without regard to the nature of the underlying transaction ...
  including whether such export, reexport, or in-country transfer occurs pursuant to a purchase order or other contract
  requirement" (50 U.S.C. 4812(c); RS-19). All three RASA texts amend that subsection to add remote access (SA 6211 sec.
  1272(c)(5); S. 3519 sec. 2(c)(3); H.R. 2683 sec. 2(3)(C)). A remote-access control would therefore apply whether or not
  the access runs under an existing contract.
- Standard cloud terms say the same from the provider's side. AWS may terminate "immediately upon notice ... (C) in order
  to comply with the law or requests of governmental entities", and both parties must comply with the EAR (RS-12). The
  largest identified Chinese lease is with Oracle, whose agreement was not checked; the statute makes that moot for the
  legal point.
- A lease's length therefore matters only if BIS, writing the rule, chooses to let existing contracts run. Without that,
  the rule's wind-down window sets the pace.
- The run-off is therefore really two cases: grandfathered, or wound down. Contract terms set the pace only in the first.

**(b) RASA writes no transition terms, but it does not leave contracts neutral.** I searched all three texts (local
captures; RS-13): H.R. 2683 as passed, S. 3519, and SA 6211 to the Senate NDAA. None has a savings clause, a
grandfathering clause, a compliance date or a rulemaking deadline. They grant authority ("may") and require consultation
with Congress; S. 3519 and SA 6211 also give a one-year report and a 10-year termination of the authority, and H.R. 2683
gives neither. The transition terms are left to BIS, which has written savings clauses and compliance dates under the
same s.1753 before (RS-15, RS-16). The default the bills set, though, is the s.1753(c) clause above: contracts do not
shield access.

**(c) BIS precedents point both ways.**

| precedent | treatment of existing activity | source |
|---|---|---|
| BIS guidance, 31 May 2026 (an export-licence clarification for D:5-headquartered entities abroad; not about remote access or customers) | data-centre operators need not "cease the ongoing use ... of advanced computing items because of this guidance, until further notice from BIS": already-exported chips keep running | RS-14 (A) |
| AI diffusion IFR, Jan 2025 | effective on publication. Compliance delayed 122 days (to 15 May 2025); data-centre paragraphs delayed one year; shipments en route had 32 more days. Never enforced: BIS said on 13 May 2025 it would not enforce and would rescind | RS-15 (A) |
| Advanced computing IFR, Oct 2022 | savings clause of 31 days; a 5.5-month temporary general licence for supply chains | RS-16 (A) |
| IaaS customer-ID NPRM, Jan 2024 (the only precedent that regulates service relationships; a proposed rule, never finalised) | covers "all covered existing and prospective customers". Commerce "anticipates" compliance within one year of a final rule. A special measure takes effect 30 days after publication; providers must end a non-compliant reseller relationship within 30 days | RS-17 (A) |

There is no precedent for how BIS treats existing remote-access contracts. The May 2026 guidance shows that this BIS does
not claw back hardware already exported; it says nothing about service contracts. The only precedent that regulates
service relationships (the IaaS proposal) covered existing customers and gave 30 days to one year. Against
grandfathering: the statutory clause in (a); RASA's newest text (SA 6211) is aimed at training-scale clusters allocated to
one customer, so the existing pool is exactly what it targets. For grandfathering: a reported, unconfirmed five-year
Tencent-Oracle lease with about $2.1bn prepaid (RS-05, RS-06); SA 6211 has the cloud providers advise on the standard; and
BIS's own record of savings clauses and compliance dates.

**(d) How the compute is contracted.**

| segment | typical term | on-demand share | source |
|---|---|---|---|
| Western neocloud (CoreWeave) | weighted average about 5 years at end-2025, up from about 4 a year earlier; OpenAI and Meta contracts signed 2025 run to May and December 2031 (about 6 years); 67% of 2025 revenue is Microsoft | committed contracts over 98% of 2025 revenue (96% 2024, 88% 2023) | RS-01, RS-02, RS-03, RS-20 (A/B) |
| Western neocloud (Nebius) | large deals 1-3 years; some capacity kept for short, higher-priced engagements | small | RS-04 (C) |
| Hyperscaler reservations (AWS) | Savings Plans 1 or 3 years; GPU Capacity Blocks 1-14 days at launch (2023), now up to 182 days | on-demand available | RS-10, RS-11 (A) |
| Largest identified Chinese lease (Tencent-Oracle, SE Asia; about 452k H100e per IFP) | reported 5 years, about 30% prepaid; unconfirmed by either company | none (dedicated) | RS-05 (C) |
| ByteDance-Aolani (Malaysia) | not reported; H100 leases since Feb 2025, then a 36k-B200 cluster that Aolani owns | dedicated | RS-09 (C) |
| China's own GPU leasing market | "mostly long leases of 3 to 5 years"; one-year fixed terms count as short | | RS-07 (C) |
| IFP on the offshore pool | the dominant form is dedicated hardware owned by intermediaries (Megaspeed and others) | low | RS-08 (B) |

Not found: anyone's on-demand share of Chinese offshore rentals; any contract length for ByteDance's or Megaspeed's
arrangements; any Middle East contract term. The on-demand share is therefore graded C at best and kept wide.

## 3. Proposed schedule

Let the rule take effect at step `rule_step`, let τ be the quarters since then, and let C be the covered part of the
pre-rule leased pool (`rule_reach` x pool, as today). New leases after `rule_step` are barred at once, as today; that part is
unchanged. Only the existing covered pool runs off:

- **On-demand and short reservations, share `runoff_now`**, end over the wind-down in both branches (they have no contract
  to grandfather).
- **Branch W, wound down** (probability `1 - runoff_gf_prob`): the rest of C falls to 0 over `wind_q` quarters. The
  proposed shape is linear, `S_W(τ) = max(0, 1 - τ / wind_q)`. That is a modelling choice: the precedents give compliance
  dates (a cliff at the end of the window), not paths. Migration before the date is plausible for a 30-day window and less
  so for a year, since a lessee with a prepaid lease would use it to the last day. The flag `model.rented_wind_shape` keeps
  `cliff` (all of it at `wind_q`) and `late_ramp` (linear over the window's second half) as named variants.
- **Branch G, grandfathered** (probability `runoff_gf_prob`, drawn by `runoff_gf_u < runoff_gf_prob`, like `rule_u`): each
  covered cohort stays until its age in the pool reaches `contract_term_q`. Its remaining term is the term less its age, so
  the run-off comes from the model's own pool ages.

| row | low | central | high | unit | grade | basis |
|---|---|---|---|---|---|---|
| `nonfab.rented.runoff_now` | 0.02 | 0.08 | 0.25 | share of covered pool | C | RS-02, RS-08, RS-11 |
| `nonfab.rented.runoff_gf_prob` | 0.1 | 0.3 | 0.5 | probability | D | RS-19 statute; RS-12..RS-17 (A texts, judgement on mapping) |
| `nonfab.rented.runoff_gf_u` | 0 | 0.5 | 1 | quantile (support) | n/a | as `rule_u` |
| `nonfab.rented.wind_q` | 0.33 | 1.33 | 4 | quarters | D (A texts; two of three windows never operated) | RS-15, RS-16, RS-17 |
| `nonfab.rented.contract_term_q` | 8 | 16 | 24 | quarters | C | RS-01, RS-03, RS-04, RS-07, RS-10, RS-20 (RS-05 reported) |

All five rows are new, so the range rule has no before-range. They are wide because the Chinese-lessee evidence is grade C.
`runoff_gf_prob` was 0.15 / 0.35 / 0.6 in the first draft; the statutory clause in s.2(a) moved it to 0.1 / 0.3 / 0.5.

**What the schedule implies.** The table gives the share of the covered existing pool still accessible τ quarters after
the rule. It uses a stylised pool in which leases are signed at a growth rate r per quarter, so the share is
(1 - e^(-r(L-τ))) / (1 - e^(-rL)), and the model's own ages replace this in the code. `schedule_calc.py` reproduces
every entry (the verifier recomputed them independently and they match).

| τ (quarters) | 0 | 1 | 2 | 4 | 8 | 12 | 16 |
|---|---|---|---|---|---|---|---|
| G, term 8 q, r 0 | 1 | 0.88 | 0.75 | 0.50 | 0 | 0 | 0 |
| G, term 16 q, r 0.03 (model's 2027 growth) | 1 | 0.95 | 0.90 | 0.79 | 0.56 | 0.30 | 0 |
| G, term 24 q, r 0.03 | 1 | 0.97 | 0.94 | 0.88 | 0.74 | 0.59 | 0.42 |
| G, term 16 q, r 0.17 (IFP's 2026-27 near-tripling) | 1 | 0.99 | 0.97 | 0.93 | 0.80 | 0.53 | 0 |
| W, wind 0.33 q | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| W, wind 1.33 q | 1 | 0.25 | 0 | 0 | 0 | 0 | 0 |
| W, wind 4 q | 1 | 0.75 | 0.50 | 0 | 0 | 0 | 0 |

(W rows use the linear shape. Under `cliff` the share is 1 until `wind_q`, then 0.)

Mean remaining term in branch G: 4.0 q (term 8, r 0), 8.6 q (term 16, r 0.03), 13.4 q (term 24, r 0.03), and 11.2 q
(term 16, r 0.17). As a share of the term that is 0.50-0.56 at the model's growth and 0.70 at IFP's near-tripling. The
geometric fallback below uses 0.55, so it understates survival when the pool grows fast.

**The reading that matters for the article.**
- In branch W, the rule has removed the covered existing pool within months: 4 months at the central wind-down, a year at
  most.
- In branch G, much of the existing pool is still accessible 2 years after the rule (about 56-80% at the central term), and
  some of it 4 years after.
- Within the 0-4 year axis the two branches give very different paths. The grandfathering question decides RASA's
  near-term bite more than any contract term does. Grandfathering is a choice BIS makes when it writes the rule; RASA's
  default (s.1753(c), "without regard to ... contract requirement") leans against it but does not forbid it.
- Recommended treatment: draw the branch (as `rule_u` is drawn), and also run `grandfather` and `wind` as named
  conditions, so that the article can show both lines. That fits the article's practice of setting out conditions rather
  than averaging them.

## 4. Implementation notes for the MODELER (proposal only)

The flag is `model.rented_runoff`:
- `none` is today's step, kept as the named variant `rented_runoff_none` (CONVENTIONS.md rule 4);
- `mixed` (proposed default) draws the branch;
- `grandfather` and `wind` force a branch.

1. **Baseline path, `rent_pad` (age columns in `rent2`; column c is age c steps, column 1 newest; `_pb_shift_sum`
   l.205).** No new array is needed: cohorts added after `rule_step` are all uncovered, because the stream is already cut by
   the reach.
   - At `rule_step`, multiply every column by `1 - reach x runoff_now` (or spread that over `wind_q` with the W ramp; on-demand
     users leave within days, so a step of this small share is defensible).
   - Branch W: at each step τ in (0, wind_q], multiply each pre-rule column by the ratio of successive survivals of
     `1 - reach(1-runoff_now)(1 - S_W(τ))`, with `S_W` from `model.rented_wind_shape`.
   - Branch G: a pre-rule cohort is multiplied once by `(1 - reach) / (1 - reach x runoff_now)`, either when its age first
     reaches `contract_term_q` or at `rule_step` if it is already older. Older cohorts' contracts have run out, and a renewal
     is a new contract, which the rule bars.
   - The leased part of the starting stock (`conv.rent_stock0`) sits in the same columns and follows the same rule
     (it takes the owned stock's age profile, `china.py` l.1839-1841).
   - `nonfab.rented.termination_yr` (the operator drain, `rented_termination: true` in the canonical run) is a separate
     drain. Apply the run-off multiplier after it in each step, so the run-off acts on what the drain leaves and nothing is
     counted twice.
2. **`rent1` (retire_mode constant, no ages).** Branch G becomes a geometric run-off at hazard `1 / m`, with
   `m = 0.55 x contract_term_q` (section 3). Branch W is unchanged.
3. **The bill's arm (the headline NDAA + RASA).** `rent_cut[t]` must become the barred share of the baseline's rented compute
   at t, which is no longer a step:
   `rent_cut(t) = reach x [P_new(t) + (1 - P_new(t)) x R(τ)]`.
   - `P_new(t)` is the share of `b_rented[t]` that entered after the rule's effect. It needs the baseline's cohort split:
     store the baseline's pre-effect surviving pool, or recompute it from `surv0`.
   - `R(τ)` is the removed share of the existing covered pool, `1 - (1 - runoff_now) S(τ)`.
   - The ratio formula at `model/china.py` l.1784-1786 (the bill's measure against a drawn rule in both arms) then takes
     time-varying `a(t)` and `b(t)`. When both arms have rules with different effect dates, each needs its own `R`.
4. **Tests to add** (named files, `-n 2`):
   - `rented_runoff none` reproduces today bit for bit;
   - `wind` with `wind_q` to 0 and `runoff_now` 1 equals the old step;
   - the covered pool never increases;
   - the scenario arm's rented series equals the policy path's under the same draw;
   - with `contract_term_q` of 1 step, G equals the step;
   - `rented_wind_shape cliff` with `wind_q` of 1 step equals the old step.
5. **Timing.** `nonfab.rented.cut_lag_q(.RASA)` and `rasa_lag_q` run from enactment to the rule's effect, and the
   wind-down is added after the effect. Their basis (determination, then rulemaking; the Chip Security Act's 180 days) does
   not include a compliance window, so this is not double counting. Still, a reviewer could read the diffusion rule's 122
   days as part of "effect". If the MODELER prefers, `wind_q` can be applied with its start at
   `rule_step - min(wind_q, cut_lag_q)/2` so that the total delay is unchanged; this is flagged, not proposed.
6. Log a D-HC entry in `docs/hillclimb/DECISIONS.md`.

## 5. Caveats and open issues

- **A fast step is still legally possible.** In branch W with a 30-day window, the covered pool goes in about a month.
  The fix to fig 07 is that the step becomes one branch with a drawn width, not that the step is impossible. The figure's
  caption should say that the speed depends on the rule's transition terms, which BIS has not written, and that the path
  within the window (linear by default) is not sourced.
- **Front-running.** Between enactment and effect (2-8 quarters), lessees expecting grandfathering would sign long leases
  early, and the pool would grow before the rule. Operators expecting a wind-down would do the reverse. Neither is modelled.
  A buying-ahead row on the rented stream would be the analogue of the model's other buying-ahead rows; it is not proposed
  here (no source).
- **"Until further notice" grandfathering can end at any time.** BIS can revoke it by notice. Branch G caps that by the
  contract term, and an earlier BIS notice would sit between G and W.
- **Evasion is not run-off.** Shell lessees, sub-threshold allocations and PaaS or API access are outside `rule_reach`
  (RASA.md s.4), not part of this schedule.
- **Weakest rows:** `runoff_gf_prob` (grade D, a judgement); the Chinese-lessee contract terms (one five-year deal and trade
  press); and the on-demand share (no direct measure). The best evidence that would settle them is any BIS remote-access
  rule text or draft (its DATES and savings sections), or Oracle's or Tencent's disclosure of the lease terms.
- **A draft may exist.** The Information reported on 2026-08-28 that Commerce is drafting a rule against Chinese firms
  renting GPU compute in third countries, to go to trade groups "as early as September" (secondary coverage only; RS-21,
  grade C). No text, scope or transition terms have been published. Its DATES and savings sections would settle
  `runoff_gf_prob` and `wind_q`.

## 6. Verifier points not taken

None. Every point in `verify_1.md` (H1, M1, M2, L1-L9) was checked and applied. Two choices within the fixes:
- H1: the verifier suggested a high of 0.5 or below for `runoff_gf_prob`; set to 0.1 / 0.3 / 0.5, the top of that advice,
  because BIS has written savings clauses under the same section (RS-15, RS-16) and the statute does not forbid one.
- L1: of the verifier's two options, `wind_q` is graded D (not C with a reason), because two of its three windows never
  operated and none concerns remote access.

## For the article

- RASA would not let existing rental contracts protect Chinese access: the bills apply export-control law "without regard
  to ... contract requirement". Whether rented compute already in use is cut off within months or allowed to run until its
  leases end is a choice BIS makes when it writes the rule, and no such rule has been published.
- If existing contracts are wound down, most of the covered rented compute goes within months of the rule taking effect.
  If they are grandfathered, a large share (in our sketch, roughly half or more at a four-year term) could still be in use
  two years later.
- The model shows these as two conditions side by side, not as one averaged path. The size of RASA's bite in years 1-2
  depends on that choice more than on any contract term.
- The contract evidence for Chinese lessees is thin: one reported, unconfirmed five-year lease and trade press. The ranges
  are wide for that reason.

## For the model

Proposed for the MODELER (stage B); nothing here has been run.

Flags (each with the old behaviour kept as a named variant, CONVENTIONS.md rule 4):
- `model.rented_runoff`: `none` (today's step; named variant `rented_runoff_none`), `mixed` (proposed default: branch
  drawn by `runoff_gf_u < runoff_gf_prob`), `grandfather`, `wind`.
- `model.rented_wind_shape`: `linear` (proposed default), `cliff`, `late_ramp`.
- Scenario settings for the article: run the headline (NDAA as written + RASA, AI work first) under `rented_runoff
  grandfather` and `rented_runoff wind` as two named conditions, plus `mixed` for the drawn ensemble; fig 07 shows the two
  conditions as separate quarterly lines with light 25-75% bands.

Parameter rows (`rental_params.csv`, block `v3_rental`, all new, so no before-range):

| param | low | central | high | unit | grade | sources |
|---|---|---|---|---|---|---|
| `nonfab.rented.runoff_now` | 0.02 | 0.08 | 0.25 | share of covered pool | C | RS-02, RS-08, RS-11 |
| `nonfab.rented.runoff_gf_prob` | 0.1 | 0.3 | 0.5 | probability | D | RS-19, RS-13, RS-17, RS-12 (against); RS-14, RS-05, RS-06, RS-15, RS-16 (for) |
| `nonfab.rented.runoff_gf_u` | 0 | 0.5 | 1 | quantile | n/a (support) | as `rule_u` |
| `nonfab.rented.wind_q` | 0.33 | 1.33 | 4 | quarters | D | RS-15, RS-16, RS-17 |
| `nonfab.rented.contract_term_q` | 8 | 16 | 24 | quarters | C | RS-01, RS-03, RS-04, RS-07, RS-10, RS-20; RS-05 (reported) |

Implementation, tests and the D-HC entry: section 4.
