# Prompt for Claude Code: toy model revision 1

You're working in `~/Projects/MATCH`. Revise the deterministic toy model built from `TOY_MODEL_PROMPT.md`. Read the last run's `runs/20261009-164454/REPORT.md` and `ASSUMPTIONS.md` first.

Keep everything that isn't mentioned below. Commit before starting so the old version is recoverable.

## 1. Cut-responsive domestic substitution
Domestic substitution now responds to the shortfall a cut creates.
- **Parts:** a_p(t|S) = a_p⁰(t) + α_p · G_p(t − δ_p), where
  - G_p(t) = max(0, m_p⁰(t) − m_p(t|S)) is the import shortfall the scenario creates;
  - α_p ∈ [0,1] is the response rate;
  - δ_p is a response lag in quarters.
- **Tools:** apply the same form to domestic tools, A_g(t|S) = A_g⁰(t) + α_g · (M_g⁰ − M_g)(t − δ_g).
- **Ranges:** α_p and α_g get wide ranges (low 0, central 0.3, high 1.0). δ ranges from 2 to 12 quarters, central 6. All are placeholders.
- **Etch and HBM:** add domestic tool vintages here too, with placeholder ramps.
- **Remove** the old assumption that substitution follows the same path in every scenario.

## 2. Wear tracks throughput, not uptime
- f_p(t) = Σ_v n_p · u_g(t) · U_g^v(t) · h_p^v(age) · Δt
- u_g(t) = min(1, needed wafers_g / capacity_g) is group g's utilization. It equals 1 at the binding group and is below 1 elsewhere.
- Idle capacity ages parts but doesn't wear them.
- Once this is in, un-pin the two monotonicity `xfail` tests and check whether they pass. If one still fails, report why in `ASSUMPTIONS.md`.

## 3. West: inputs gate only their own segment
Split power additions into two segments: k ∈ {grid-connected compute, storage/UPS}.
- ΔP_W(t) = Σ_k min( ΔP_gate,k(t), min_{j ∈ J_k} X_j(t) / q_{j,k} )
- Transformers gate both segments. Battery cells gate only storage/UPS.
- Storage/UPS is a placeholder 15% of baseline additions (range 5–30%). Compute can't run without it, so model it as a complementary requirement: energized compute ≤ storage/UPS capacity / its share.
  - If that's awkward to implement, use the simpler version and log it in `ASSUMPTIONS.md`: storage/UPS shortfall only delays the matching share of compute MW.
- Consumption is Σ_k q_{j,k} · ΔP_W,k.

## 4. Starting fleet ages
- Replace the stationary age distribution with each fleet's import vintages.
- **Litho:** use the CTS / P2 memo figures for the installed base by import year. Roughly half of the ~343 tools were bought in 2024–25. Find the year-by-year split in the P2 ledgers, or in `trade_data/out/A3_*` if available.
- Installed parts start at their tool's age, adjusted for the part's replacement cycle. The simplest defensible choice: part age = min(tool age, a draw from the stationary distribution). Log what you choose.
- **Other groups:** if no vintage data exists, use the litho profile and flag it as a placeholder.

## 5. Source the HBM block
Replace the generic HBM part with sourced values where the ledgers or a quick search allow, and flag the rest as placeholders.
- CXMT's HBM tool groups: TSV etch, deposition, bonding/hybrid bonding, metrology.
- The likely critical Western/Japanese parts and lever holders.
- Installed base, relative to logic.

Search the pair memos and ledgers first (`pair1_*`, `pair2_*`). Note what's missing in `ASSUMPTIONS.md` rather than guessing silently.

## 6. Replace P2A-002
P2A-002 (~90 tools/yr) failed verification.
- Derive litho baseline imports M_g⁰ from `trade_data/out/A3_litho_from_NL*.csv` (unit counts from the Netherlands) if it's usable.
- Otherwise use a CTS-consistent figure, and record which source you used.

## 7. Cut start date as a scenario parameter
- Add `cut_start` to the scenario config: central 2027Q3, Morris range 2027Q1–2028Q2.
- Report results against both calendar time and quarters since the cut.

## 8. Keep China chip-bound at baseline by construction
- Set P_Z relative to the baseline chip trajectory, e.g. P_Z⁰(t) = (1 + margin) × baseline chip power demand, with the margin as a parameter (0.25, range 0.1–0.5).
- Retirement ρ and the starting chip stock should no longer flip the regime. If they still dominate, they're real. Report them.

## 9. Split the scenario cut into c_A and c_Z everywhere
Use c_A (allied) on China-side imports and c_Z (Chinese retaliation) on West-side imports. Rename in config and code if they aren't already split.

## 10. Morris global sensitivity (replaces one-at-a-time)
- Add `SALib` (pinned).
- Run Morris elementary effects over all non-structural parameters, using the low/high ranges in `params/*.csv` as uniform bounds. Include α, δ, `cut_start`, the margin and the storage share.
  - r = 20 trajectories, 4 levels, as a start. Increase r if runtime allows.
- Outputs, for A2, A3, A2-sweeping and A3-sweeping, at 2028Q4 and 2031Q4:
  - μ* (mean |effect|) and σ (interaction / nonlinearity) for Δ;
  - the same for time-to-50%-of-baseline China compute.
- Write `morris.csv` and a μ*–σ scatter (`morris.png`) per scenario/date. Label the top 12 parameters.
- Keep `tornado.png` only if it's cheap. It's no longer the main ranking.

## Outputs
Same as before, in a new `runs/<timestamp>/`:
- `timeseries.csv`, `delta.png`, `decomposition.png`, `summary.json`, `morris.csv`, `morris.png`.

**Additions:**
- Add a "since cut" x-axis variant of `delta.png`.
- Add a stacked chart of China's binding group over time for A2 and A3.

**No report file.** Put new assumptions in `ASSUMPTIONS.md` (append, dated).

## Tests
Update the tests for the new structure. They should all pass:
- zero cuts → Δ ≡ 0;
- monotonicity, now expected to hold;
- conservation;
- U ≤ N;
- with α = 0, the substitution path equals baseline.
