# Prompt for Claude Code: deterministic toy model

You're working in `~/Projects/MATCH`. Build a **deterministic toy version** of the MATCH compute-gap model in Python.

The purpose is to sanity-check the dynamics and **rank which parameters matter most**. It is not meant to produce real estimates. All parameter values are placeholders unless marked otherwise. No Monte Carlo yet, but structure the code so stochastic draws can be added later without a rewrite.

Read `INDEX.md` and the `pair*/memo.md` files for context. Where a placeholder below cites a ledger ID (e.g. P2S-001), look it up in that pair's `ledger_combined.csv` and record the ID in the params file.

## Setup
- `git init` if it isn't a repo already. Add `.gitignore` entries for `comtradeapikey.txt`, `__pycache__`, `.venv`.
- Create a venv. Pin `numpy`, `pandas`, `matplotlib`, `pyyaml`, `pytest` in `requirements.txt`.
- Layout:
  - `model/`: `core.py`, `china.py`, `west.py`, `scenarios.py`, `run.py`
  - `params/`: CSVs, one per block
  - `runs/`: outputs, one subfolder per run, timestamped
  - `tests/`
  - `notebooks/explore.ipynb`: optional; keep the core in `.py` files
- Entry point: `python -m model.run --config configs/toy.yaml` runs everything and writes the outputs.

## Model spec (implement exactly; discrete quarterly steps, 2027Q1–2035Q4)

**Scenario layer**
- `c_A[lever]` ∈ [0,1] is the allied cut fraction for lever ∈ {US, NL, JP, none}.
- `c_Z[lever]` ∈ [0,1] is China's retaliation cut, for lever ∈ {Z, none}.
- The baseline scenario "0" has all cuts = 0.

**Headline**
- Δ_S(t) = ln(C_Z^S / C_Z^0) − ln(C_W^S / C_W^0)
- Δ < 0 means China lost more compute than the West, relative to its own baseline.

**Compute (both sides)**
- C(t) = min(N·p, P·η)

**China**
- N_Z(t+1) = (1−ρ)·N_Z(t) + min(W_L·d·y_L, H/h)
- W_L(t) = min_g U_g·τ_g/κ_g(t), over logic tool groups
- H(t) = min_g U_g^H·τ_g^H/κ_g^H(t) · y_H, over HBM tool groups
- κ_g(t) = κ_g⁰·[1 + β_g·(1 − U_litho/N_litho)]
- η_Z(t) = η_Z⁰·[1 − γ·(1 − U_litho/N_litho)]
- P_Z is exogenous (baseline growth rate).

**Tools by vintage v ∈ {W, D}**
- U_g = U_g^W + U_g^D
- U_g^v = min(N_g^v, min over parts p of the vintage of ⌊Q_p/n_p⌋)
- N_g^D(t+1) = N_g^D + A_g(t)
- N_g^W(t+1) = N_g^W + M_g(t|S)
- M_g(t|S) = M_g⁰(t)·(1 − c_A[ℓ_g])

**Part pools**
- Q_p(t+1) = Q_p + r_p·f_p(t−ω_p) + a_p(t) + m_p(t|S) + n_p·Λ_g^{v(p)}(t) − f_p(t)
  - Λ^D = A_g and Λ^W = M_g: new tools arrive with their parts installed.
- m_p(t|S) = m_p⁰(t)·(1 − c_A[ℓ_p])
- Domestic-vintage parts have m_p = 0.
- **Failures (deterministic version):** f_p(t) = n_p·U_g^v(t)·h_p(age)·Δt.
  - Track installed parts in **age bins** (cohorts). The Weibull hazard h(age) = (k/λ)(age/λ)^(k−1) is applied to each bin.
  - Failed parts leave their bin. Replacements enter at age 0.
- **Pooling:** a fraction π_p of failures can draw from the shared pool. The remaining (1−π_p) take a tool down unless a dedicated spare exists.
  - Toy simplification, documented in the code: tools that go down for a non-poolable failure stay down until a spare of that part arrives.

**West**
- P_W(t+1) = P_W + min(ΔP_gate(t), min_j X_j/q_j)
- X_j(t+1) = X_j + o_j + m_j(t|S) + s_j − q_j·ΔP_W − e_j
- m_j(t|S) = m_j⁰(t)·(1 − c_Z[ℓ_j])
- N_W, p_W and η_W are exogenous trajectories.
- B_W(t) = N_W,delivered − C_W/p_W

## Toy scope and placeholder values

Normalize units wherever real values are unknown (baseline capacities = 1). Only ratios enter Δ, so the absolute units cancel.

**Each `params/*.csv` row** has these columns:
`param, block, value_low, value_central, value_high, unit, placeholder (y/n), ledger_id, note`

**China logic: litho group**
- N^W(0) = 343 immersion tools (P2S-001 / CTS).
- Baseline imports M⁰ ≈ 22/quarter, from ~90/yr (CTS). Range 10–25.
- Domestic tools A: 1/quarter in 2027, rising to 5/quarter by 2028, then flat. Range ×0.5–×2.
- Domestic tools count at 50% of a Western tool's effective throughput, plus a placeholder qualification lag.
- Parts:
  1. **Light-source module.** Weibull k=3, mean life 0.9 yr (P2A-032/045). n=1. Lever split 60% US / 40% JP: model it as two sub-parts, each with the full tool share. r=0.3, ω=2q. π=0.8.
  2. **Stage/optics module.** k=2, mean 6 yr. Lever NL. r=0.2, ω=4q. π=0.6.
  3. **General litho spares.** k=1.5, mean 2 yr. Lever NL. r=0.5, ω=1q. π=0.9.

**China logic: etch group**
- Normalize N^W(0) so etch has 10% capacity headroom over litho at t=0.
- Parts:
  1. **CVD-SiC focus ring.** k=3, mean 0.06 yr (≈3 weeks; P1A-017, C-grade). Lever JP (CoorsTek Japan plants, P1S-053). r=0. π=1. Domestic substitute a_p starts at 0, ramp placeholder.
  2. **Electrostatic chuck.** k=2.5, mean 1.5 yr (P1A-049). Lever JP. r=0.7, ω=1q. π=0.7.
  3. **RF generator.** k=1.5, mean 3 yr (MTBF unknown, wide range). Lever US. r=0.5, ω=2q. π=0.9. Domestic substitution ramp from ~12% domestic share (P1A-010).

**HBM block**
- One group, one part, generic. k=2, mean 2 yr. Lever US. N normalized.

**Initial spare stocks**
- 12 months of expected consumption for every part (SMIC ">12 months", 2020, P1A-018).
- Range 3–18 months. This is likely a top-sensitivity parameter.

**Conversion and power**
- β = 0.5, γ = 0.3, ρ = 0.03/quarter.
- d, y_L, h, y_H, p_Z, η_Z⁰ are normalized.
- P_Z grows 4%/quarter, so China is chip-bound at baseline.

**West**
- Two inputs:
  - **Transformers.** Effective China share 15%, direct plus sub-tier, range 5–40% (P3 memo). Stock 3 months.
  - **Battery cells.** China share 65% (P3S-016). Stock 2 months.
- s_j ramps from 0 to cover 50% of the China share by 2029.
- ΔP_gate grows 3%/quarter and binds at baseline about half the time.
- N_W grows so the West is mildly power-bound at baseline.

## Scenarios to run (deterministic)
- **0: baseline.** All cuts 0.
- **A1: as written.**
  - c_A: US 0.3, NL 0.3, JP 0 (servicing licensed, not denied).
  - c_Z = 0.
- **A2: strong, no Japan.**
  - c_A: US 1, NL 1, JP 0.
  - c_Z = 0.
- **A3: strong, full Japan.**
  - c_A: US 1, NL 1, JP 1.
  - c_Z = 0.
- **Retaliation variants of A1–A3** (9 scenarios in total):
  - c_Z = 0;
  - narrow: c_Z = 0.3 on battery cells only;
  - sweeping: c_Z = 1 on both inputs.

## Outputs (to `runs/<timestamp>/`)
1. `timeseries.csv`: per scenario and quarter, C_Z, C_W, Δ, U_g by group and vintage, Q_p by part, W_L, H, N_Z, P_W, B_W.
2. `delta.png`: Δ_S(t) for all scenarios on one chart.
3. `decomposition.png`: for A3-sweeping, the contribution to Δ from each side and from the binding tool group or input over time.
4. **One-at-a-time sensitivity.** For scenarios A2 and A3 (no retaliation and sweeping), vary each parameter low/high with all others at central.
   - Record Δ at 2028Q4 and 2031Q4, and time-to-50%-of-baseline China compute where reached.
   - Write `sensitivity.csv` and a tornado chart `tornado.png`.
5. `summary.json`: stable schema (scenario → series and key metrics), so a future microsite can read it.
6. `REPORT.md`: one page.
   - Top 10 parameters by influence.
   - Any dynamics that look wrong, or that are artifacts of toy simplifications.
   - Which parameters are placeholders vs. ledger-sourced.

## Tests (pytest)
- With all cuts = 0, S equals baseline exactly (Δ ≡ 0).
- With infinite initial stocks and no cuts on new tools, China's Δ contribution is 0.
- Monotonicity: raising any c_A never raises C_Z; raising c_Z never raises C_W.
- Parts conservation: the pool never goes negative; installed ≤ N·n_p.
- U_g^v ≤ N_g^v at all times.

## Constraints
- Keep it lean: no classes beyond what's useful, no dashboards.
- Vectorize where easy, but readability beats speed at this size.
- Every placeholder is flagged in the params CSVs. Never hard-code a parameter value in model code.
- When a modeling choice isn't specified above, pick the simplest option, note it in `REPORT.md` under "Assumptions I made", and keep going.
