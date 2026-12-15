# Q6 model handoff: non-fab flows (rented, licensed, smuggled)

Verifier, 2026-10-15. Proposals only; the model and `params/` are untouched. Units as in `params/`: "x" = multiple of domestic fab output per quarter at 2027Q1 (0.30M H100e/q, so 1.0x = 1.2M H100e a year). Claim ids refer to `claims.csv`; rows of `flows.csv` give the reasoning in full.

## 1. Proposed values

| parameter | current | proposed low / central / high | grade | basis |
|---|---|---|---|---|
| `nonfab.rented.share` | 0.17 / 0.42 / 1.0 | **0.25 / 0.55 / 1.1** | C | Rented additions 0.3 / 0.65 / 1.3M H100e/yr. Kept side by side: Epoch-tracked Johor/Batam sites +0.735M in Jan-Oct 2026 = 1.06M/yr annualised (Q6-D-001); SemiAnalysis +0.67 GW/yr converted = 0.33-0.80M/yr (Q6-D-002); B9b 0.5M. |
| `nonfab.rented.growth_q` | -0.05 / 0.05 / 0.12 | replace with two phases: **to 2027Q4: -0.05 / 0.03 / 0.10**; **2028-2034: -0.10 / 0.00 / 0.08** | D | Leased GW doubling 2026-29 (Q6-1-023) and per-watt gains vs a front-loaded 2026 Johor ramp, host limits, renters' stated shift home (Q6-V-003). If one row must stay: -0.08 / 0.02 / 0.10. |
| `nonfab.rented.reach` | 0 / 0.4 / 0.7 | today's rules **0 / 0.05 / 0.2**; with a remote-access rule **0.2 / 0.5 / 0.85**; single row spanning both **0 / 0.35 / 0.85** | A (rule text) / D (reach) | BIS 31 May 2026 guidance reaches new chips at Chinese-owned sites only, installed kept 'until further notice' (Q6-1-025). Bills need a Secretary determination (Q6-1-014/015). |
| new: `nonfab.rented.rule_prob` | none | P(remote-access rule in force by end-2027) **0.03 / 0.10 / 0.25** | D | Senate Banking no action since Jan 2026; Commerce draft not followed up by 15 Oct; Busan truce (Q6-1-020). |
| new: `nonfab.rented.cut_lag_q` | none | **2 / 4 / 8** quarters from enactment to effect | D | Determination then rulemaking; Chip Security Act's 180-day clause is the nearest analogue (Q6-3-022). Existing 5-year leases may be grandfathered. |
| `nonfab.licensed.share` (phase 3) | 0.01 / 0.07 / 0.75 | ration level **0.005 / 0.03 / 0.07**; fill as below | B / C | Q6-2-038 (corrected). |
| `nonfab.licensed.fill_prob` | 0.05 / 0.3 / 0.7 | **0.03 / 0.12 / 0.3** | D | P(US licences hold) x P(Beijing lifts the per-order gate by 2027) = 0.75 x 0.2 (Q6-2-040, corrected). No data point supports 0.7. |
| `nonfab.licensed.share_ration` | 0.01 / 0.07 / 0.15 | **0.005 / 0.03 / 0.07** | B (low, central) / C (high) | H200 0 in Feb-Jun 2026, ~20k in one quarter, guided 0 for Aug-Oct; MI308 0.01-0.04 (Q6-2-001/003/007/008). |
| `nonfab.licensed.share_fill` | 0.275 / 0.55 / 0.825 | **0.1 / 0.4 / 0.83**, paid only until a cumulative cap is reached | C | Cap reached in 12 / 6 / 3.4 quarters (Q6-2-039). |
| new: `nonfab.licensed.cap` | none | **0.4 / 0.85 / 1.0M H100e** cumulative | B (850k) / C | CNAS via B9b; per-firm 75-100k x ~10 (Q6-2-004, Q6-2-035). Rises only with US sales. |
| `nonfab.licensed.growth_q` | -0.1 / 0 / 0.15 | ration state **-0.15 / 0 / 0.05**; fill state none (step to cap) | D | Every move since 2022 was a step. |
| `nonfab.licensed.reach` | 0.9 / 1 / 1 | keep **0.9 / 1.0 / 1.0**, within 1 quarter | A | B9b episode 3; H200 must pass US inspection. |
| `nonfab.smuggled.share` | 0.12 / 0.33 / 0.85 | **0.10 / 0.30 / 0.80** | C | 2025: Epoch 0.40, ChinaTalk 0.26, Epoch Q4 allocation 0.32 (Q6-D-003). No 2026 estimate; 2026 signals mostly down (Q6-3-007, -015, -005, -030). |
| `nonfab.smuggled.growth_q` | -0.08 / 0 / 0.08 | **to 2027Q4: -0.10 / -0.02 / 0.06**; **2028-2034: -0.12 / -0.02 / 0.08** | D | Enforcement tightened on three layers in 2026; per-chip gains push up. |
| `nonfab.smuggled.reach` | 0.1 / 0.3 / 0.6 | **0.15 / 0.30 / 0.55** | C | Detection prior 25% (assumption); one route -80%; 43% seized in one detected case. |
| `concession.licensed_add_ration` | 0 / 0.01 / 0.05 | **0 / 0.02 / 0.07** | B (low, central) / C | H20 concession ~0; H200 concession 0.022 averaged, 0.067 at peak. |
| `concession.licensed_add` (scenario.csv) | 0 / 0.05 / 0.7 | **0 / 0.02 / 0.07** if Beijing keeps rationing; the 0.7 tail belongs to the fill state | B / C | As above. |
| `concession.licensed_add_fill` | 0 / 0.1 / 0.4 | keep; placeholder | D | No episode raised the cap. |

## 2. Functional form
- **Rented:** a level of additions at 2027Q1 times a two-phase growth rate, plus a **step**: with probability `rule_prob` a remote-access rule takes effect `cut_lag_q` after enactment and removes `reach` of the rented stock and flow. Operator terminations (0-0.15 a year, central 0.03) are a small separate drain. Rented compute is counted as frontier-usable; the share used for frontier training is unmeasured (0.3 / 0.6 / 0.9, D) and is a flag, not a discount.
- **Licensed:** two states drawn once. Ration: flat level `share_ration`, small steps up on concessions (`concession.licensed_add_ration`). Fill: flow `share_fill` until the cumulative `cap` is reached, then zero unless the cap rises with US sales. A constant fill rate held to 2034 overshoots the cap about 26-fold.
- **Smuggled:** level times growth, with a separate long-run rate; enforcement reach as now; the Chip Security Act as an optional step (P enacted by end-2027 0.05 / 0.2 / 0.4, D; affects new transfers 2+ quarters after enactment).
- Near-term rates are evidence-based to about 2027; long-run ranges are wide scenario ranges with stated reasoning, not extrapolations.

## 3. Double-count boundary with Q4
- **Stock at 2027Q1 belongs to Q4-R1.** Offshore rented stock is ~1.03M H100e at 2026Q1 (ChinaTalk, B9b) and 1.37M H100e at the four Epoch-tracked sites by Oct 2026 (Q6-D-001). If Q4 counts the offshore stock in `conv.N_Z0_quarters` (Q4-R2 does, as frontier-usable), Q6 flows start at 2027Q1 and must not re-add 2026 additions.
- Megaspeed (Q6-3-013, ~50k GPUs unaccounted) straddles rented and smuggled: count it once.
- Oracle Batam's 'Tencent #speculative' tag (Q6-V-002) may be part of the Tencent-Oracle 100k lease (Q6-1-002).
- H200 kept in Hong Kong count as licensed, not rented, though their revocability resembles rental.
- IDC's 678k Nvidia units in H1 2026 (Q6-2-028) are not licensed flow; Nvidia says Hopper to China was under 1% of Data Center revenue.
- Stockpiled TSMC dies are inside domestic output (B9b section 3); no Q6 row.
