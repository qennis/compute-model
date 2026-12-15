# MATCH buffer-time research: shared protocol

## The question
Quinn (a ChinaTalk analyst) wants to estimate the **buffer time** on each side if MATCH is fully enforced and Beijing retaliates broadly.
- **China side:** how long Chinese fabs can sustain advanced-node logic (7nm-class) and advanced DRAM/HBM output once Western (US, Dutch and Japanese) tools, spare parts, consumables and servicing are cut off.
- **US/West side:** how long the US AI/data-center buildout can sustain its pace if China cuts off the minerals, grid equipment and components it controls.

You gather the parameters. **You do NOT produce the final estimate.** Quinn makes it.

For every item, aim to collect the same three numbers, plus context:
1. **Stock**: inventory on hand, stockpiles, installed base, months of supply.
2. **Flow / consumption rate**: replacement cycle, burn rate, annual demand, China's share of supply.
3. **Substitution ramp**: non-adversary or domestic capacity, its current scale, credible ramp timeline, qualification time.

Also gather **evidence from natural experiments**. Examples:
- the US-persons restriction of Oct 2022 and what happened at YMTC;
- China's 2023 gallium/germanium controls, the Dec 2024 ban to the US, and the 2025 rare-earth license regime;
- the April 2025 magnet shortages and auto-line stoppages;
- the Oct 2025 controls and the Nov 2025 truce or suspension.

## Background: the debate this comes from
**MATCH Act** (H.R. 8170 / S. 4281, introduced Apr 2, 2026):
- Countrywide controls on covered SME, including DUV immersion lithography and cryogenic etch.
- License-with-denial for **servicing** (in-person and remote) and for parts to covered facilities.
- Allies get 150 days to align before the US extends controls via the FDPR.
- Five-year sunset.

Reports from Aug 2026 say it may ride on the NDAA and that the final text dropped the broad etch provision. Verify status if relevant.

**SKEPTIC prior** (Quinn's view; argues MATCH is misguided):
- Western flow dependencies turn over faster than China's: grid gear, transformers, minerals, magnets, components.
- China has stockpiled tools and spares, retains ASML-trained technicians, can cannibalize, and localizes and ramps fast (pilot to volume) once given a forcing function.
- Beijing's levers sit lower in the stack and reach more widely.
- Conclusion: the West's pain is front-loaded and lands in the same "decisive" AI window MATCH is meant to win, so it should invest first and fight later.

**ADVOCATE prior** (argues for MATCH):
- Chinese fabs depend on Western consumables flows on a cycle of weeks to months: chamber parts, ESCs, RF, light-source modules, photoresist.
- Lithography and HBM supplier tiers are tacit-knowledge chokepoints that resist China's copy-and-scale playbook (SMEE has slipped for two decades).
- Western exposure is increasingly non-China (US transformer and switchgear imports are mostly non-China) and substitutable via allies.
- Beijing calibrates retaliation (the 2025 truce).
- Conclusion: the lever is decisive but expiring.

## Rules
- **Your prior steers WHERE you search, not WHAT you record.** Log every relevant data point you find, including ones that hurt your side. Grade honestly. A ledger that hides inconvenient data loses the debate.
- Prefer primary sources:
  - company filings, IPO prospectuses (招股说明书), annual reports (cninfo, SSE STAR);
  - government data (USITC DataWeb, China customs, UN Comtrade, USGS MCS, DOE, EIA, BIS, MOFCOM);
  - earnings calls;
  - regulatory text.
- Search in **Chinese** as well as English. Japanese sources are welcome where relevant.
- Paywalled reports (TechInsights, SEMI, Yole, Wood Mackenzie, BNEF) are usable only via secondhand citation. Mark them `secondhand`.
- Watch dates. 2026 data beats 2023 data. Note when a figure is a projection.
- Stay on data gathering. No essays about grand strategy.
- Tools: use WebSearch (standard mode; extended only if standard comes back thin) and WebFetch. The shell cannot reach most websites, so don't retry with curl.

## Files (per pair folder)
- `ledger_skeptic.csv` and `ledger_advocate.csv`: each agent owns its own ledger and appends to it.
  - Columns: `id,item,parameter,value,unit,as_of,source_title,url,source_type,quality,helps,status,notes`
  - `id`: P1S-001 / P1A-001, etc. (pair number, then S or A).
  - `parameter`: one of stock | flow | substitution | share | lead_time | localization | natural_experiment | policy | other.
  - `source_type`: primary | secondary | secondhand.
  - `quality`: A (primary, recent, specific), B (credible secondary), C (weak, vague or old).
  - `helps`: skeptic | advocate | neutral.
  - `status`: open | contested | upheld | downgraded | retracted.
  - Quote fields containing commas. Write it with Python's csv module if that's easier.
- `debate/rN_skeptic.md` and `debate/rN_advocate.md`: each agent's swap note for round N.
- `notes_skeptic.md` and `notes_advocate.md`: optional running working notes (leads, dead ends).

## Round structure (6 rounds)
- **Round 1:** gather in parallel. Aim for 20–35 solid ledger rows.
- **Rounds 2–5 (search and swap):**
  1. Read the opponent's ledger (focus on rows added since the last round) and the opponent's previous debate note.
  2. Write `debate/rN_<you>.md` with two sections:
     - **(a) Responses** to challenges made against your rows last round. Max 3 sentences each. Then update those rows' `status` in your own ledger: upheld, downgraded or retracted.
     - **(b) Up to 6 new challenges** to the opponent's rows. Each names the row id, picks one type (source reliability | misread number | stale date | inference overreach | missing context), and says in at most 3 sentences what's wrong and what data would settle it.
  3. Do targeted gathering: settle the disputes, fill the gaps the opponent's ledger reveals, and keep expanding coverage. Aim for 10–20 new rows.
- **Round 6 (final):**
  1. Respond to the last challenges.
  2. Then write `final_<you>.md` (max ~600 words): best parameter ranges per item from your side's reading, the 3 data points you're most confident in, the 3 you think the opponent over-weights, and open unknowns.

Debates are bounded and about data only: is this number right, current, well-sourced, and does it measure what it claims? Do not argue overall MATCH strategy.
