# R2: how fast freed clusters re-let, and the financing chill (RASA's cost to US cloud firms)

Block R2, 2026-11-13. This fills the draft's bracket "freed clusters will be re-leased within a quarter or two — [historical
backtest/analog]" (PLAN_TONIGHT_v2 item 10). It builds on `rasa_freed/FREED.md` (freed compute about 0.5-1% of US AI compute) and
`five_checks/rasa_cost.md` (net cost to US firms about $1.5bn a year). Nothing here is a model output.

Files in this folder:
- `claims.csv`: 34 rows in the template form. There are 32 sourced claims, each quote checked as a substring of its evkit capture,
  and 2 derived rows. None has been ingested or verified yet.
- `relet_analogs.csv`: one row per analog, with what was freed, the outcome, the lag and a grade.
- `finance.csv`: the arithmetic for the financing-chill corners.

Build scripts are in `../_scratch/R2/` (`build_claims.py`, `finance.py`). All 31 usable captures came from the http tier.
No Bright Data credits were used (logged in `research/credits.log`).

## Bottom line

- **Months to re-let a freed, Western-usable cluster: 1 / 3.5 / 9 (low / mode / high), grade C.** In a supply-short market like
  2026, the measured analogs take weeks to about two quarters. The 9-month tail is the glut regime of 2024, or friction from
  location and permits. This is slightly tighter than the current 1 / 4.5 / 9 in `rasa_cost.py`. The change hardly moves the
  dollar result: the US net loss in year 1 goes from $1.49bn to $1.43bn (re-run in scratch). The re-letting lag explains 5% or less
  of the spread in `rasa_cost`.
- **"Very temporary" overstates it.** The capacity re-lets fast, but the revenue cost does not vanish. About $1.5bn a year
  (0.5-4.4) persists in year 2, because new Chinese leases are barred and re-let capacity earns a little less.
  - The fair line is "a modest cost, mostly a transition".
  - Freed capacity re-let to a firm with China operations (the one measured case, Zenlayer) may not reach Western labs at all.
- **Financing chill: real, observed before RASA passed the House, and small for US firms.** Bankers had already pulled back from
  deals that give Chinese end users remote access, in late 2025 and in January 2026 (B). The cost to US firms of re-pricing
  China-tenant-backed debt is about **$0.02-0.9bn a year, central about $0.2bn (grade D)**, anchored on a 225 bp spread between
  an investment-grade customer and a non-investment-grade one (A/C).
  - The chill falls mainly on new capacity built for Chinese tenants abroad, which is what the bill aims at. It does not fall on
    Western build-out financing: a non-investment-grade GPU facility was oversubscribed, and the Malaysian operator that dropped
    its China-linked tenant went on to seek a larger loan.

## Findings

### 1. Re-absorption analogs (see `relet_analogs.csv`)

| # | finding | date | source | grade | implication |
|---|---|---|---|---|---|
| 1a | Nvidia said chips cut off by the Oct 2023 rule (China and affected destinations, 20-25% of Data Center revenue) would be "more than offset by strong growth in other regions". The next quarter, China DC sales "declined significantly" while DC compute revenue rose 27% quarter on quarter. | 2023-11-21; 2024-02-21 | Nvidia 10-Q (R2-022), CFO commentary 8-K (R2-023) | A | Hardware displaced from Chinese buyers in a short market was absorbed within one quarter. These are chips, not built clusters, so it is a lower bound on the lag. |
| 1b | The China-specific H20 had no other buyers: a "$4.5 billion charge ... associated with H20 excess inventory and purchase obligations". | 2025-05-28 | Nvidia CFO commentary (R2-024) | A | Hardware made for the Chinese market strands. H20 is a small share of the rented pool in H100e terms, which supports `strand` at 2-30% (unchanged). |
| 1c | Bridge Data Centres told its lenders in Feb 2026 that "all the 68.4MW of capacity earmarked for Megaspeed" had gone to Zenlayer. The US probe of Megaspeed was reported in late 2025. | 2026-02 (memo); reported 2026-04-08 | Bloomberg via FMT (R2-018) | B | This is the closest direct analog: **about 2-5 months** from the probe reports to a full re-let. It is unclear how much of the capacity was energised. Zenlayer is headquartered in Los Angeles with an office in Shanghai (R2-019, B), so a re-let need not mean Western use. |
| 1d | Exsim ended Aperia's lease before any servers went in and claimed a Japanese Fortune 500 anchor tenant. No later report names that tenant. | 2025-03 | TechNode (R2-020) | C | A company's claim. Weak support for a fast re-let. |
| 1e | After Microsoft walked away from about 2 GW of leases, "Google had taken over some leases in Europe, while Meta had claimed some freed capacity". | 2025-03-26 | DCD on TD Cowen (R2-021) | B | Freed shells and power found takers. The share taken and the lag were not measured. |
| 1f | The neocloud H100 index fell 6% to $2.47 on 8 Apr 2026 and had recovered most of that by 30 Apr. Neocloud capacity is rented "on commitments of weeks or months" and freed capacity "clears at the prevailing weekly rate". | 2026-06 | Silicon Data (R2-026) | B | In 2026 conditions, slack re-clears in weeks. |
| 1g | The neocloud H100 rent rose from $2.00 (9 Dec 2025) to $2.75 (early Jun 2026) and $2.88 (24 Oct 2026), up 44%. The H200 rent went from $2.70 to $3.09 between May and Jul 2026. AWS: "2027 is largely sold out". | 2026-10 | Silicon Data (R2-025, B); FourWeekMBA relay (R2-027, C) | B/C | Rents are rising, so the market is short. This supports the low-to-central end of months and a small `disc` (0-30%, mode 10%; unchanged). |
| 1h | The glut regime: the H100 rent fell from about $8/h in early 2024 to $1.50-3.00/h by late 2025, and in Oct 2024 one could "rent it at near cost ... with the current oversupply". | 2024-10; 2026-01 | Silicon Data (R2-025), Latent Space (R2-028) | B/C | If RASA lands in a glut, freed capacity re-lets only at a deep discount. This sets the 9-month tail and argues for keeping `disc` high at 0.30. |
| 1i | Ethereum Merge: of 860 TH/s, "less than 200 TH/s" moved to other chains and "660 TH/s was shut down". Used GPUs fell 40-60%. A year later Hive had about 500 of its roughly 38,000 GPUs in AI work, earning about $1m a year: "older GPUs ... are of little value in the AI compute business". | 2022-10; 2023-07 | Cointelegraph (R2-029), TechSpot (R2-030), Tom's Hardware (R2-031) | C | **This is not a backtest for RASA.** It shows what happens when freed hardware does not fit the demand: mostly never re-absorbed. RASA's clusters (H100/H200/Blackwell, 10k+ GPUs) do fit Western demand. The analog's lesson is the H20 tail, not the centre. |
| 1j | The AI Diffusion rule's rescission (May 2025) freed nothing. It widened the Chinese-tenant market abroad, and no series of re-absorption exists for it. | 2025-05 | GDS 20-F context (R2-004) | D | Not usable as an analog. |

### 2. The financing chill

| # | finding | date | source | grade | implication |
|---|---|---|---|---|---|
| 2a | "At least nine bankers at global lenders" privately worried about financing remote access for Chinese end users. "A Western bank declined to finance a Malaysia-based data centre operator late last year due to a China link." A roughly $300m GPU loan for a Xiaohongshu end user in Tokyo (PaleBlueDot) had stalled for at least four months. | 2026-01-09 | Bloomberg via The Star (R2-012..014) | B | The chill predates the House vote of 12 Jan 2026. Part of RASA's effect on the growth of the Chinese rented pool abroad is already under way without any rule. |
| 2b | Banks fear that a site serving Chinese end users means "this co-location contract might go down the drain". ByteDance is a major tenant of DayOne and Bridge. Banks are asking for higher occupancy before approving credit. | 2025-12 | Nikkei via KrASIA (R2-015) | B | Lenders price the tenant, and a China-linked tenant now counts as a risk to the contract. |
| 2c | Bridge's loans "hinge on its ability to demonstrate steady cash flows from tenants". After dropping Megaspeed it sought to roughly double its Malaysian loan, to about $6.6bn. | 2026-04; 2026-10 | FMT (R2-016), w.media (R2-017) | B | The lender channel is what moved the operator to swap the tenant quickly, and financing continued once the tenant was gone. |
| 2d | Rating follows the customer: CoreWeave's DDTL 5.0 ($3.1bn, two non-investment-grade customers) is rated Ba2/BB+ at SOFR+4.50%. DDTL 4.0 (one investment-grade customer, A3) is at SOFR+2.25%, so the two are 225 bp apart. Moody's rates AI data-centre debt on "contracted cash flows ... tenant concentration". | 2026-03 to 05 | CoreWeave 8-K (R2-009, A); Friedman (R2-010, C); Moody's (R2-011, B) | A/B/C | The 225 bp gap anchors the spread a lender would add to a book backed by China-linked tenants. No note from Moody's, S&P or Fitch on concentration in Chinese tenants was found. |
| 2e | Disclosures: Nscale names RASA and says export-control ownership rules "could require us to ... modify or terminate existing contracts, or decline new business". Nvidia says RASA "could prohibit the provision of cloud services to any company with an ultimate parent headquartered in China". GDS and Alibaba flag RASA. CoreWeave flags only the BIS know-your-customer rule for cloud (IaaS) providers, and its top two customers are 54% of Q3 2026 revenue, with no China-linked customer disclosed. | 2026 | S-1/A, 10-Q, 20-F x2, 10-Q (R2-001..008) | A | Among US-listed operators, the exposure disclosed sits with the operator planning in Asia-Pacific (Nscale) and with Chinese-founded operators (GDS/DayOne), not with CoreWeave. This fits `rasa_cost`'s US-operated share of 0.15/0.30/0.50, which is mostly Oracle and intermediaries. No filing found quantifies revenue from Chinese tenants. |
| 2f | The practitioner reading "lenders treat RASA as grandfathering old contracts and blocking new ones" was not found in any captured source. The note itself is not on disk. Nscale's wording ("modify or terminate existing contracts") reads the other way. | n/a | (R2-002) | D | No change to `nonfab.rented.runoff_gf_prob` 0.1/0.3/0.5: what lenders expect is not what BIS will do, and the statute (ECRA s.1753(c) as amended) gives contracts no shield. |

**Size of the financing effect (R2-D02, `finance.csv`, grade D).**
- Debt at risk = the US-operated Chinese-tenant pool (0.22 / 0.47 / 1.06 M H100e) x capex per H100e ($20k / $27k / $35k) x debt
  share (0.5 / 0.7 / 0.85). That gives $2.2 / $8.8 / $31bn.
- A spread pickup of 100 / 200 / 300 bp on that debt (anchored on the 225 bp gap) gives **$0.02 / $0.18 / $0.94bn a year**.
- These are corners stacked from all-low and all-high inputs, not percentiles.
- If lenders do expect grandfathering, they leave the existing book alone and the true figure sits below the centre. Either way it
  is small next to the roughly $1.5bn a year net revenue loss. It overlaps with that loss in part, so do not add the two outright.

## Article lines

1. The re-letting evidence supports the draft's direction but not "very temporary". When the October 2023 rule cut off roughly a
   fifth to a quarter of Nvidia's data-centre sales, other buyers more than made up the gap within a quarter. When a Malaysian
   operator dropped a China-linked tenant suspected of chip smuggling in 2026, it re-let all 68 MW within a few months.
2. In a market where H100 rents have risen about 40% since December 2025, freed clusters should find new tenants in roughly one
   to six months. Hardware built for the Chinese market, such as the H20, is the exception: Nvidia wrote off $4.5bn of it. The
   capacity comes back fast, but US firms would still forgo something like $1-2bn a year of rental revenue from Chinese labs.
3. Lenders are already ahead of Congress. Before the House passed RASA, bankers at global lenders were backing away from deals
   that give Chinese users remote access to US chips, and at least one Western bank declined such a loan. The chill falls mainly
   on new capacity built for Chinese tenants abroad, which is the bill's target, not on financing for the US build-out.

## What we could not find

- The practitioner note on lenders reading RASA as grandfathering (the Nanos note): not on disk and not found online.
- Any covenant text in GPU-backed debt that names Chinese tenants or export-control termination events. Neither CoreWeave's
  covenant ratios nor its "material contract adverse event" clause was in a captured primary source.
- Any note from a rating agency (Moody's, S&P, Fitch, KBRA) on concentration in Chinese tenants.
- How much revenue any US cloud firm gets from Chinese tenants: Oracle (Tencent), Lambda, IREN and Nebius were not opened. No
  disclosure was found in the filings searched (EDGAR full text for "Remote Access Security Act": 21 hits, none quantify it).
- A measured utilisation series for rented GPUs (as opposed to price). The Ornn indices were only seen relayed (H200 about +160%
  in 2026 by an a16z chart, not captured as a claim).
- What happened to Megaspeed's servers after the swap. Also whether the Exsim anchor tenant ever signed.
- Blocked or robots-excluded: The Register and Bloomberg Government (robots); StreetInsider's TD Cowen note, BeInCrypto and
  Blockworks (403).

## Proposed rows

| row | current | proposed low / central / high | unit | grade | narrows or widens | basis |
|---|---|---|---|---|---|---|
| `rasa_cost.py` `relet_m` (separate estimate, not a model row) | tri 1 / 4.5 / 9 | 1 / 3.5 / 9 | months idle before re-letting | C | narrows the centre; tails kept | 1a, 1c, 1f, 1g; 1h for the tail. Effect: US net loss in year 1 $1.49bn → $1.43bn |
| `rasa_cost.py` `disc` | tri 0 / 0.10 / 0.30 | keep | share of price | C | unchanged | 1g (tight) vs 1h (glut) |
| `rasa_cost.py` `strand` | tri 0.02 / 0.08 / 0.30 | keep | share | C (H20 is A) | unchanged | 1b, 1i |
| New separate estimate `finance_cost_us` | none | 0.02 / 0.18 / 0.9 | $bn a year | D | new (overlaps the net loss in part) | 2a-2d, `finance.csv` |
| `nonfab.rented.runoff_gf_prob` (model, hillclimb_v3) | 0.1 / 0.3 / 0.5 | keep | probability | C/D | unchanged | 2f: what lenders expect is not BIS practice; the statute gives contracts no shield |
| `nonfab.rented.growth_q` (model) | PERT -0.05 / 0.05 / 0.12 | keep for now; flag for review | per quarter | C | n/a | 2a: the financing chill already slows new Chinese-tenant capacity abroad in the baseline, before any rule. If a later block measures it, the low end may move down. That would shrink RASA's marginal effect on additions slightly |
| FREED.md "time to re-lease" line | lag of about 1-2 quarters (C) | 1-6 months, central about a quarter | months | C | narrows | as for `relet_m` |
