# Research brief Q8: a close read of the MATCH Act's text

## Context
You're supporting a ChinaTalk analysis of the MATCH Act. The model estimates how far China's AI compute falls behind the West's under the bill. Q5 has already read the bill for fold risk and legal ceilings (`inputs/legal_ceiling.csv`, `inputs/Q5_model_handoff.md`). It did **not** assess whether the Netherlands or Japan could meet the certification test, and it assumed the servicing ban bites broadly.

A conversation with a CSET export-control researcher raised five claims. **Treat them as hypotheses to test, not conclusions. Don't steer toward them or away from them.**
1. **Certification is very unlikely.** For BIS to certify an ally as aligned, the ally would need all three of:
   - countrywide controls on the specified items, which the Netherlands and Japan could probably impose;
   - servicing controls on all those items, which they could impose but may not;
   - end-use and end-user controls on any item the US could control, which they likely lack the authority for without new legislation from their parliaments.

   If any prong fails, certification fails.
2. If certification fails, BIS would "almost certainly" have to impose extraterritorial controls, not item by item. **But the wording may not actually oblige BIS to do so.** Everything may depend on what BIS chooses.
3. **Servicing.** Nothing in the wording makes BIS cut off servicing by non-US individuals. "All" doesn't appear in every place a reader assumes it does.
4. **Timing.** When does each obligation take effect, and does the executive add time on top of the statutory dates?
5. **A partial world** is plausible, in which the Netherlands imposes controls that exist but aren't tight.

## Texts
Read these from `inputs/`:
- `bill_S4281.txt`: the headline text;
- `bill_HR8170.txt` and `bill_HSUB.txt`: the House bill and its committee substitute;
- `bill_SA6691_sec6040.txt`: the Senate NDAA amendment version;
- `ecra_sections.txt`: the parts of ECRA it builds on.

**S. 4281 is the headline. Report the other texts only where they differ on a point this brief covers.** Archived originals are in the project's `raw/bills/`.

## Team: one Opus verifier, three Sonnet researchers, each paired with a Sonnet adversary
- **R1: the text.** Go through S. 4281 clause by clause:
  - What exactly must be certified, and by whom.
  - What follows if certification fails. For each consequence: is it mandatory ("shall") or discretionary ("may")? Does it depend on findings the executive makes about itself? Does it have a date?
  - Where "all", "any" and "each" do and don't appear.
  - The definition and reach of "servicing".
  - Effective dates, deadlines and waivers.
  - Differences in the other texts on these points.
- **R2: the US authority behind the text.** What BIS can actually reach under the EAR as the bill would use it:
  - the foreign direct product rule and de minimis;
  - the US-person rules (§744.6);
  - whether servicing of tools in China by non-US persons is reachable at all, and through what. List each category of servicer separately:
    - US persons;
    - non-US employees of US firms;
    - Dutch or Japanese staff of ASML/TEL;
    - Chinese-national staff of foreign toolmakers' China subsidiaries;
    - Chinese third-party servicers;
    - servicing that uses US-origin parts or software vs servicing that doesn't.
  - **The executive's track record on timing:** how long BIS took from a mandate or announcement to an effective rule (e.g. October 2022, October 2023, December 2024 rules, ECRA-mandated rules), and the lag before enforcement.
- **R3: whether the Netherlands and Japan can meet each prong.** Check each certification prong against current law:
  - **Netherlands:** the 2023 ministerial regulation and its later extensions, including any servicing or spare-parts licensing; the EU dual-use regulation (2021/821), especially Articles 4, 5, 9 and 10 on catch-all and national measures; and whether a catch-all end-use or end-user control on non-listed items is possible without new legislation.
  - **Japan:** FEFTA, the METI ordinances and their catch-all scope.

  For each prong and country, give one of three answers: possible under existing authority; possible but not done; or needs new legislation. Cite the provision.

**Adversaries.** Each adversary reads its researcher's draft and tries to break it:
- alternative readings of the same words;
- contrary authority, such as other clauses, definitions, ECRA provisions, agency practice, or EU law that cuts the other way;
- claims that rest on a summary rather than on the text.

The researcher must answer every objection in writing, by conceding, revising or rebutting with a citation. **Unresolved disagreements are kept as two readings, not settled by fiat.**

**Verifier.** The verifier opens every cited source and checks every quote against the text. It grades each finding (A/B/C/D), and labels each reading:
- **plain text:** the words compel it;
- **interpretation:** a reasonable reading that the words don't compel;
- **contested:** the pair didn't converge.

Then it adjudicates and writes the outputs. **Search snippets and secondary summaries are not sources for what a statute or regulation says.** Open the text itself.

## What you may touch
- Write only inside `research/Q8/`.
- Don't open, print or copy any `*apikey.txt` or `.env` file.
- Web and non-English sources are fine (Dutch and Japanese government texts especially).

## Outputs (in `research/Q8/`)
- **`clause_matrix.csv`**, one row per operative clause, with these columns:
  - text, section, verbatim, obligation (shall / may / certification-conditional);
  - actor;
  - trigger, deadline and consequence of missing it;
  - quantifier scope;
  - reading, reading_type, alt_reading;
  - model_parameter(s) it governs;
  - grade, claim_ids, adversary_objection, resolution.
- **`cert_feasibility.csv`**: country × prong, with status, legal provision, verbatim quote, what would be needed, grade and notes. Then the joint verdict per country: can certification lawfully be granted on current law?
- **`servicing_reach.csv`**: servicer category × legal route. For each: reachable under the bill as written (yes / only if BIS chooses / no), the provision, and grade.
- **`timing.csv`**: each obligation's statutory date, the waiver room, the historical lag from rule to effect, and a proposed low/central/high for months from enactment to effect.
- **`bis_discretion.md`**: the branches that follow a failed certification. For each: what the text compels, what it permits, and what it leaves to BIS. Include the partial-controls world (Dutch controls that exist but aren't tight) as a branch.
- **`claims.csv`**: the same schema as Q5.
- **`model_handoff.md`**: proposed changes as proposals (never edits), covering:
  - the probability of certification per country, or why it should be a reported scenario instead;
  - the share of servicing the bill reaches, by servicer category;
  - the timing parameters;
  - the BIS-response scenarios;
  - which Q5 `legal_ceiling` rows this supersedes or confirms.
- **`questions_for_counsel.md`**: the readings marked contested or interpretation that move a parameter, written so a trade lawyer can answer them in an hour.
- **`SUMMARY.md`** (under two pages) and **`LOG.md`**.

## Rules
- **No prior.** Don't steer toward a strong or a weak bill.
- Every reading is traceable to quoted text.
- Keep conflicting readings side by side.
- Checkpoint as you go.
