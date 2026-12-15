# B1 notes: bill-text reach for HBM back-end tools (running log)
Started 2026-10-15. Method: re-opened all four texts in Chrome (govinfo xml/CREC html; docs.house.gov PDFs via pdf.js) on 2026-10-15; passages stored verbatim in work/scripts/B1_passages.py, excerpts built into work/sources/B1-###.txt by B1_build_excerpts.py (map B1_map.txt).

## Log of pages opened
- S4281 govinfo xml: opened, full text (17k chars) via get_page_text. HIT. Definitions (g)(1)-(13): "specified items" and "semiconductor manufacturing equipment" are NOT defined.
- SA 6691 sec 6040 (CREC pt1 PgS3947): opened, sec. 6040 text. HIT.
- House ANS (BILLS-1198170ANSih-U1.pdf) + Amendment no.1 (BILLS-119-8170-B001322-Amdt-1.pdf): opened via pdf.js. HIT. Amendment 1 verified: comparator "global market leader" -> "United States and allied supplier countries" (two places), waiver concurrence struck.
- HR8170 IH govinfo xml: opened. HIT.
- eCFR 15 CFR part 774 (version 2026-01-01): 3B001.c.3/c.4 (TSV), 3B001.d, 3B991 (AT only), 3B992 (AT only), 3B993 headings; 734.4(a)(8)-(9); 772.1 advanced-node IC. HIT (printed); get_page_text on raw XML pages dumped 50k chars once (lesson: wrap result into a new element before get_page_text).
- Pub. L. 117-263 sec. 5949 (govinfo PLAW html): covered semiconductor product definitions (CXMT/YMTC named). HIT. Subsection letter "(j)" not printed in my extract; paragraph numbering (2)-(3) matches MATCH cross-reference.
- 10 USC 4872(f) covered nation (LII): PRC, DPRK, Russia, Iran; no Hong Kong mention. HIT.
- Ricketts discussion draft HLA26393 (pdf.js): searched for packag/assembl/bond/wafer/test: nothing on packaging; "specified items" appears once and is undefined there too. HIT (negative).
- WebSearch x4 (law-firm readings of MATCH Act back-end reach): no law-firm client alert found; only press (Reuters via idahobusinessreview, opened; TrendForce DataTrack redirected to a login wall, not opened; Yahoo redirected). DEAD END for 2-independent-law-firm grade B readings.

## Leads and structure of the answer (added end of pass)
- Two independent layers. (1) Countrywide controls on "covered SME" (floor + sufficiency test). (2) Covered-facility layer: all "applicable items" barred from covered facilities and servicing licensed there; no sufficiency test, no tool list. For the HBM back end the facility layer (B1-017..B1-020, B1-028..B1-031) is the main channel, not the SME floor.
- The only back-end tools named in a floor are TSV etch and TSV deposition (S4281, SA6691, HR8170). HouseSub drops the named list and keeps only the 3B001/3B002 floor. TC bonders, hybrid bonders, mass reflow, grinders, CMP, temp bond, dicing, molding, metrology and test are in no floor in any text and depend on the sufficiency test (B1-007..B1-016).
- Sufficiency wording differs: S4281/SA6691 = 75% of CoC demand AND customer-indifference (per tool function); HR8170 = "high volume", comparator global leader, frozen at enactment; HouseSub = "high volume", comparator the pooled US and allied supplier countries (Amdt 1), no as-of date (B1-013..B1-016).
- Any-IC threshold for foreign-made items: zero de minimis plus IC hook (B1-023..B1-027). Korean/Japanese tools are reached on a zero threshold, but only after the per-ally trigger (certification of non-alignment in S4281/SA6691; failure to certify all allies in HouseSub/HR8170).
- Hong Kong: House texts name it in "country of concern"; S4281/SA6691 do not (B1-033).

## Evidence that would decide the sufficiency test per tool type (for Team C / A)
Need per tool function: (a) Chinese-made units shipped to Chinese users per year vs total Chinese demand (domestic + imports), to test the 75% bar; (b) any HVM qualification of the Chinese tool by Samsung, SK hynix, Micron or another non-Chinese advanced-node maker (S4281/SA6691 customer-indifference limb). Priority tools: TC-NCF bonder, mass-reflow, HBM grinder/thinning, temp bond/debond, hybrid bonder (C2: W2W repeat orders, D2W in validation), CMP (Hwatsing C2-012), dicing, molding. Also for the facility layer: identity and ownership of CXMT's HBM stacking site(s) and whether any OSAT does HBM for CXMT/Huawei (A/B3).

## Verification items still open
- 5949 subsection letter "(j)" inferred from the MATCH cross-references; not printed in my extract (B1-021). B2 to confirm via 41 USC 4713 note.
- Whether each bill imports 15 CFR 772.1 for "advanced-node integrated circuits" by cross-reference or restates it; I read printed headings only (B1-022).
- HBM TSV etch parameters vs 3B001.c.4 (AR >=10:1, >7 um/min, WIW <=2%); HBM TSV count per die and stack footprint (Team A inputs).
- ASMPT HQ (Hong Kong vs Singapore) for the Hong Kong wrinkle (B3).
- HR8170 paragraph number for country of concern, taken from TEXT_DIFF (B1-033).
- Whether CXMT counts as "restricted by end-user or end-use U.S. controls as of January 1, 2026" for HouseSub limb (B); B2-015 says not Entity-Listed but under 744.23 (B1-019).
- The trigger events (allied certifications) are policy events, not text-determined.

## Other-team inputs read (THREAD, B2 and B3)
- B2-008/B2-009: current 734.9(e)(3) and 734.4(a)(9) already include 3B991/3B992/3B993 items; confirms B1-027 point. B2-015: CXMT not Entity-Listed at 2026-10-13.
- B3-001: K&S advanced packaging products self-declared EAR-subject; B3-005 Nova US subsidiary restricted; B3-007 Hanmi purchases show no US content; Besi/SUSS/DISCO silent (B3-010..014). So the zero-threshold "applicable item" test cannot be checked from public vendor documents for Hanmi, DISCO, Besi, SUSS; the IC hook will likely carry the result.
- A1: ACM Research US-incorporated, Shanghai-made (A1-012); SPTS UK-site KLA-owned (A1-013).

## Conflicts (recorded, not averaged)
- None between sources. Internal divergences between the texts are in the CSV. One reading tension: Reuters (relay) says the bill targets CXMT's facilities and ASML-type servicing; the House text limb (B) for CXMT is conditional (B1-019, B1-034).

## End summary
FOUND: verbatim text and chains for all four bills (34 candidates, B1-001..B1-034); floor lists per bill; sufficiency wording per bill; facility definitions and servicing clauses; zero-threshold applicable-item test; 772.1 HBM-stack link; 734.4 comparison.
NOT FOUND: any law-firm or official second reading of back-end reach (so no grade B reach readings); US-content evidence for Hanmi/DISCO/Besi/SUSS; HBM tool parameters.
CONFLICTS: none between sources; see above.
