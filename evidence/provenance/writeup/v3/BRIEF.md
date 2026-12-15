# v3 brief: Quinn's decisions and feedback on v2 (2026-11-04)

Everything in v3 follows this file. v2 lives in `docs/writeup/v2/` (OUTLINE_TREE.md, NUMBERS.md, figures/, runs/, data/mdata.py).

## Decisions (binding)
- **Bill scenarios: only three, everywhere.**
  - (1) S. 4281 as introduced ("MATCH as a standalone bill").
  - (2) The Senate NDAA as written: SA 6691 sec. 6040 + Chip Security Act + AI OVERWATCH, no RASA. In v2 this is
    `ndaa_text_measures`, rung 2.
  - (3) **The headline: the NDAA as written + RASA (rule issued)**, which is v2's `ndaa_all_measures`.
  - Never show or discuss "MATCH alone in the NDAA" (`vehicle_sa6691`). Wherever it appears, replace it with the NDAA as
    written.
- **Headline China response: "AI work first in each fab" (M-mix).** Make no judgement about which response is most likely.
  The other two responses ("changes nothing", M; "first call on every tool", M-full) are conditions beside it, never
  averaged.
- **Time axis: 0-4 years after the cuts begin, leading with years 1-2** (the cuts begin 2027-28, so year 2 is about 2029).
  Quinn's view: the AI race is likely decided within about 2 years, certainly before 7, and the article should say so.
  Years past 4 belong in an appendix at most.
- **Quarterly lines, no dots at years.** Bands on every line (keep them light: 25-75% in the line's own colour). Re-run
  quarterly wherever a series exists only yearly.
- **Always "months of additional compute gap"**, never an absolute gap. Underclaim.
- **Spine S1** ("two pieces, or a bet on how China's fabs respond"). Quinn will write the title. The direction: it nods to
  betting with China and says more strongly that betting on how China's fabs respond is not something the US wants to do.
- Outline nodes approved:
  - 0.H-A (Quinn will reword).
  - Why-now must also mention the 2026 midterms just held.
  - G2-A.
  - The structure of P1 (Quinn will not use P1.0's sentence).
  - P1.1-A.
  - P1.3-A, but the ladder is the three bills above.
  - P2.V-A, P2.4-A, every ★ in section 3.
  - The close: more of a policy argument, but essentially the same.
- P1.1 (fig 02): it shows the no-bill mix, so rented compute is not lower there. Relabel it so it says which slice each act
  reaches.
- P1.2 (fig 03) mixed scenarios. Redo the internals on the headline: NDAA + RASA, AI work first.
- **P2.1 must be stronger.** Focus on what the US is betting on about China's response, and what the US must be willing
  to do to lessen the severity of Chinese retaliation (invest in those supply chains). Be explicit about the consequences
  of bad Chinese retaliation. Discuss retaliation more throughout.
- P2.2 is good but is far too many numbers for text. It must be readable.
- **Allies, more and stronger:**
  1. Do they have the legal ability to comply?
  2. What does not complying look like in the model's scenarios?
  3. What does it cost them?
  4. Why does the US need them, if it does?
  5. If the US forces them (the zero de minimis / FDPR route), what does it lose directly?

  The model today draws `scenario.eff.imposed` and `scenario.eff.aligned` from the same unsourced 0.2-1 range, so it
  cannot say the route matters. Give them their own sourced ranges.
- **China's cost of putting AI first** (its non-AI fleet's lost output, `rest_loss` / `rest_cost6`, in $) goes into the
  story beside "the bet".

## Approved model changes (Quinn: "yes on all model changes and research")
1. **RASA phase-out.**
   - Today the rule removes the covered share of the rented pool at once (`model/bchina_jit.py` ~l.946, `model/china.py`
     ~l.1750). That lets the delay jump by more than the time elapsed, which Quinn flagged in fig 07 ("not possible").
   - Change: covered rental contracts run off over months, with the distribution sourced from contract terms.
2. **A "West reduces its exposure to retaliation" scenario:** a supply-chain investment that blunts China's retaliation
   on the West's side.
3. **Sourced, separate ranges for `scenario.eff.imposed` and `scenario.eff.aligned`** (and their service-denial twins),
   from research on Dutch and Japanese law and practice.

All three go behind flags or as variants, keeping the old rule as a named variant (CONVENTIONS.md rule 4). The range rule
(CONVENTIONS.md rule 2) applies, and each change gets a D-HC entry in docs/hillclimb/DECISIONS.md.

## Approved research
- The allies' legal ability to comply, what non-compliance looks like, and the costs to them (Netherlands and Japan
  separately).
- US exposure to Chinese retaliation from filings and official data: rare earths and magnets, gallium, germanium,
  antimony, graphite, legacy chips, MOFCOM export-control announcements. Include what investment buys back. A dollar
  estimate, separate from the model, labelled as such.
- An estimate of the US cost of retaliation, beside the allies' cost (fig 05).
- Whether the 2026-11-03 US midterm elections affect the model: the NDAA conference / lame duck, RASA, MATCH, the
  executive's stance, any model rows.

## Figure feedback (Quinn; apply as general rules wherever it fits)
- **Fig 1:** "wayyy too much text. read chinatalk styleguide." Why is the West plot a single flat blue line? Its median is
  0. Show its spread, or say it in one label without a panel.
- **Fig 2:** liked a lot, but too much text.
- **Fig 3:** good, but too much text and noise. Must pass the style guide.
- **Fig 4:**
  - Never MATCH alone in the NDAA; use the NDAA as written.
  - Seven years is silly; use 0-4.
  - Still far too much text.
  - Put shading on the other lines too without getting busy.
- **Fig 5:**
  - Good, but what about the costs of retaliation to the US?
  - Separate Japan and the Netherlands.
  - The ranges are ridiculously wide. They are corner cases; replace them with a simulated interval.
- **Fig 6:**
  - Good but busy.
  - The headline line should be the full NDAA + RASA.
  - The full-priority panel is so compressed it is useless.
  - AI work first is the headline response.
- **Fig 7:**
  - Too much text, and the table is useless; the plot is good.
  - The jump from ~0 to 4 months in under a quarter is impossible; this is fixed by model change 1.
- **Fig 8:** good story but ugly, and "wayyy" too much text.
- **Fig 9:**
  - The premise is good but must be much clearer.
  - Why only 3 points at years 2, 4 and 7? Run it quarterly.
  - Not usable as it stands.
- **Fig 10:**
  - Why no bands on AI work first?
  - No dots at years; this was run quarterly.
  - Explain installed vs in use: "in use" applies a share of chips kept busy, and idle chips can be brought into use when
    supply is cut.
- **Fig 11:**
  - "The plan's full test" is undefined jargon.
  - The right plot is good; the left is not understood. Simplify it to the lowest design vs the 90% line.
- General: the story could discuss retaliation more. Focus more on the allies: why they are needed, and what forcing them
  loses directly.

## Style
- `~/Projects/OpticalTransceivers/ChinaTalk Graph Style Guide.md`, with the theme in `chinatalk_theme.py` beside it.
  Read the whole guide, especially sections 0, 3, 5 and 10.
- "One colour carries the story; everything else grey."
- "The title is an argument." The subtitle is quiet and gives units.
- Source line bottom-left.
- Target: a title, a one- or two-line subtitle, the plot, at most 2-3 direct labels, and one source line. Caveats go to
  the caption in FIGURES.md, not the chart.
