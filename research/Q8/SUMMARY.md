# Q8 summary: close read of the MATCH Act (S. 4281)

**Scope.** The verifier adjudicated R1 (bill text), R2 (US authority) and R3 (Netherlands and Japan) and their adversaries. All bill quotes were matched exactly against `inputs/`. Regulations, Federal Register rules, the U.S. Code, Small v. United States, EU Reg. 2021/821, the Dutch texts and the 8 March 2023 Kamerbrief were re-opened at source. Japanese statutes could not be opened: e-Gov and japaneselawtranslation.go.jp were in maintenance on 2026-10-21, so all Japanese statutory points are capped at grade C. Reading labels: plain text / interpretation / contested.

## CSET hypotheses: final verdicts
| # | Hypothesis | Verdict | Basis (quoted text) |
|---|---|---|---|
| H1 | Certification very unlikely. It needs three prongs (countrywide; servicing; end-use on any US-controllable item). NL and JP could do the first two but likely lack authority for the third without new legislation. | **Partly supported; reframed.** (a) Structure: (A) has two enumerated prongs joined by "and". Servicing enters prong (i) through the definition of "countrywide controls" ("export, reexport, in-country transfer, or servicing"). Whether servicing is required depends on a contested distributive reading. (b) Formal match: neither NL nor JP meets (A) today (no denial policy; no facility end-user control). (c) Authority: *not supported* for NL goods (ministerial regulation under BSG Art 4 / Reg. 2021/821 Art 9(1)) or for JP (Cabinet Order; grade C). *Supported* for NL on-site servicing labour and JP non-resident servicing. (d) "Very unlikely" is not a textual matter. A certification is mandatory, and (A) is lawfully available if "same practical effect" is read broadly (contested). | 3(c)(2): "shall jointly certify ... that either-- (A) ... or (B)"; (A)(i) "or policies that have the same practical effect, on all semiconductor manufacturing equipment"; (A)(ii) "for the export of all applicable items to any covered facility, or other policies with the same practical effect" |
| H2 | If certification fails, BIS almost certainly must impose extraterritorial controls, not item by item; but the wording may not oblige BIS. | **Second half supported; first half not.** (c)(3) is "shall" only "for which the covered agency heads submitted a certification described in paragraph (2)(B)". That filing rests on self-findings, including "continued delay would materially undermine the national security". The rule has no date. The means include "indirectly restricting the end-use of essential components", which is item by item in substance. If nothing is filed, no consequence is stated. | 3(c)(2)(B)(ii)-(iv); 3(c)(3)(A)-(C) |
| H3 | Nothing makes BIS cut off servicing by non-US individuals; "all" missing where readers assume it. | **Contested: the words do not decide it.** The "all" sub-claim is partly true: (c)(3)(B) says "any applicable item"; (g)(7) says "specified items" (undefined); (c)(2)(A)(ii) omits servicing. But "any" is as broad as "all". The real limits are qualifiers: "also subject to the jurisdiction of the allied supplier country" and the "excluding exports" carve-out. No person is named. Reach to non-US servicers turns on Readings A, B and C (counsel Q5). For US-produced tools, (c)(1) compels a servicing licence with a denial policy. Today the EAR reaches non-US servicers only through items or GP10, and US-person servicing of non-EAR tools only at Chinese-HQ advanced fabs (744.6(c)(2)(i), verified). | (g)(13) "any servicing ... whether in-person or remote"; 3(c)(3)(B) |
| H4 | When does each obligation take effect; does the executive add time? | **Supported.** Statutory deadlines are 60, 90, 150 and 180 days. One 90-day waiver applies to the certification only. (c)(3) has no date. The bill sets no effective date anywhere. BIS SME rules went from release to effect in 0–31 days, with compliance delays of up to +29 days (+122 for AI Diffusion), one TGL of ~25 months, and 124 days for the VEU revocation (all re-verified on the FR). | 3(c)(1), (c)(2), (c)(4); FR 87/62186, 88/73424, 89/96790, 90/42321 |
| H5 | A partial world in which NL controls exist but are not tight is plausible. | **Supported on text and facts.** Verified Dutch facts: a bounded list (e.g. 3B801.f.6 DCO 1.50–2.40 nm); country-neutral, case-by-case licensing ("exportcontrole geen exportverbod is", 15 Jun 2026); software, "use" technology and parts are licensable; no on-site servicing control; no facility end-user list. The bill allows three lawful paths: (A) via equivalence; (B) and later (e)(1) "modify"; or neither limb fits, so nothing is filed. | 3(c)(2)(B)(i); 3(e)(1) |

## Three parameter-moving findings
1. **Certification is an executive choice, not a function of ally law, so model it as a scenario.**
   - (A) turns on an undefined "same practical effect".
   - (B) and the (c)(3) mandate it triggers are opt-in, through findings the certifiers make about themselves.
   - (c)(3) has no date, and filing nothing has no stated consequence.
   - Formal match fails for both NL and JP. Lawful certifiability is contested.
   - This supersedes Q5 `legal_ceiling` row 2 (`model_handoff.md` §1).
2. **The servicing reach the bill compels is narrower than Q5 assumed, except for US-produced tools.**
   - (c)(1) compels licensing with a denial policy for US-produced covered SME, unconditionally (on the distributive reading).
   - Allied-tool servicing is reached only in (B) worlds, and is then narrowed by "also subject to the jurisdiction of the allied supplier country" and by the licence-holder readings.
   - The carve-out for grandfathered foreign-owned fabs says "exports" only (contested).
   - At ally level, NL can already license remote, software, technology and parts servicing, but on-site labour needs an Act of Parliament. JP Art 25(6) reaches residents only (C).
   - Reach factors are in `model_handoff.md` §2.
3. **Timing (months from enactment to effect).**
   - US rules: 4.9 / 6 / 12.
   - Allied rules after (B): 4.9 / 9 / 24. The prompt-issuance reading caps this at ~10.
   - NL measure: 3 / 7 / 18. JP measure: 4 / 6 / 12.
   - S. 4281 alone among the four texts does not apply ECRA §1762, so Q5's APA-exemption assumption is interpretation. The APA would add at most ~1 month even if it applies.

## Verification
| Item | Count / detail |
|---|---|
| Researcher claims | 235 |
| Quotes re-checked | 219: 126 by exact string match to bill inputs, 93 re-opened at primary source |
| Not re-opened | 16: 7 Japanese statute (maintenance), 9 secondary or non-parameter |
| Corrections | 10 |
| Corrections: URLs | R1-044/045 cited the wrong section (4821 for 4812/4813) |
| Corrections: R2 Frame 1 | 744.6 US-person servicing control reaches only Chinese-HQ advanced fabs |
| Corrections: R3-045 | METI quote was a paraphrase |
| Corrections: Small v. US | The Court applied "a similar assumption", not the extraterritoriality presumption itself |
| Corrections: Japan | 5 Japanese grades capped B→C |
| Upgrades | 7, including the EU "use" definition (covers maintenance and repair), now incorporated into the Dutch annex, and the 8 Mar 2023 Kamerbrief (kst-22054-384) |
| New verifier claims | 10 |
| Merged claims file | 239 rows after deduplication |

Not opened: FEFTA Arts 10, 25 and 48 and the Export Trade Control Order (Japanese originals and JLT translation); Sanctiewet 1977; CJEU Werner/Leifer; govinfo version history for S. 4281 (not re-checked).

Files: `clause_matrix.csv`, `cert_feasibility.csv`, `servicing_reach.csv`, `timing.csv`, `bis_discretion.md`, `claims.csv`, `model_handoff.md`, `questions_for_counsel.md`, `verification_log.csv`, `LOG.md`.
