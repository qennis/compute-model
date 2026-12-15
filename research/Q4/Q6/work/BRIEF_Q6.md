# Q6 brief: non-fab compute flows going forward (read `research/Q4/work/BRIEF.md` first: it holds the tools, practice, grades and candidate schema, which apply to you unchanged)

Full prompt: `research/Q4_PROMPT.md`, section "Second team: Q6". You write only inside `research/Q4/Q6/work/` (your own files: `work/rK/*`, `work/sources/Q6RK-*.txt`, `work/scripts/Q6RK_*.py`) plus appends to `research/Q4/shared/THREAD.md` and `research/Q4/shared/concessions_for_Q5.md`. Everything else read-only; `research/Q5/` read-only. Never open any `*apikey.txt`.

## The question
The model's top non-fab drivers are unsourced: `nonfab.rented.growth_q` (Sobol 0.20), `nonfab.licensed.growth_q` (0.10), `nonfab.rented.share` (0.09); also `nonfab.licensed.fill_prob` (two states: Beijing rations vs the US licence cap fills), `nonfab.smuggled.*`, `nonfab.*.reach`. Read their rows in `params/china_conversion.csv` and **all of `sourcing/B9b.md`** (it already has Nvidia/AMD 10-Q revenue by quarter, licensing timeline to Aug 2026, the seven episodes, smuggling estimates and cases, the Malaysia customs collapse, offshore rental stock ~0.67-1.0M H100e at early 2026, Remote Access Security Act status, BIS 31 May 2026 guidance). Cite B9b rather than re-pulling; your job is the gaps, the **2026H2 update** (Sep-Oct 2026 news B9b could not reach), and forward rates.

**Projections:** for each stream give (1) **near-term rates to about 2027**, evidence-based, and (2) a separate **long-run range to about 2034**, wide, with reasoning stated. Not one constant growth rate. Where a step (a rule, a licence batch) fits better than a rate, say so and give the step's size and probability.

**No prior.** Record conflicting numbers side by side.

## Candidate ids and fields
Same schema as the Q4 brief. `cand_id` `Q6R1-001` etc.; `researcher` `Q6-R1`…; `stream` (`rented` | `licensed` | `smuggled`); `topic` (Q6-R1: `rented_cluster` | `rented_contract` | `rented_growth` | `rule_us` | `rule_host` | `provider_policy` | `revocability`; Q6-R2: `licensed_volume` | `nvidia_revenue` | `beijing_policy` | `domestic_preference` | `huawei_supply` | `licence_decision`; Q6-R3: `case` | `seizure` | `route` | `price_premium` | `smuggled_trend`; all: `concession_response`, `projection`). Add fields `horizon` (`history` | `near_term` | `long_run`) and, for rules, `time_to_cut` (how fast access could be switched off, with evidence). Append with `python3 work/scripts/append_cand.py work/rK/candidates.jsonl` run from `research/Q4/Q6`. Excerpts to `research/Q4/Q6/work/sources/<cand_id>.txt`.

## Concessions linkage (all three researchers)
For every stream, how volumes responded to past US–China deals and concessions (London/Geneva 2025, H20 licences Aug 2025, Busan Oct 2025, H200 Dec 2025/Jan 2026, Beijing summit May 2026, anything after). Append one entry per (stream, episode) to `research/Q4/shared/concessions_for_Q5.md`.

## Cross-team
`research/Q4/shared/THREAD.md`. Q4-R1 owns the historical stock of these streams; you own flows forward, rules and revocability. Grep both teams' candidates for a URL before pulling it.

## Your notes and draft
`work/rK/notes.md` (every search, every unopened lead, end summary) and `work/rK/draft_flows.csv` with columns `stream,component,metric,horizon,low,central,high,unit,form(rate|step|level),time_to_cut_q,cand_ids,reasoning`.

## Final reply to the Q6 verifier
Under 200 words: candidate count, the 5 most important numbers with cand_ids, proposed near-term and long-run rates, biggest conflicts, what you couldn't find.
