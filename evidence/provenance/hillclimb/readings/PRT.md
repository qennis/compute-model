# Block PRT (convergence round 5, 2026-11-02/03): parts and service rows with no graded evidence

Brief: docs/hillclimb/briefs/R5.md (ranking validation/results/worth_learning.csv, run p6-5a4a7e266cbc). Rows:
`service.scanner.cover_max` (rank 8), `litho.dom_jp_part.r_keep` (9), `hbm_tsv.chamber_kit.r_keep` (10), `litho.light_src.dom_end_yr`
(16), `hbm_tsv.beta` (23). Files: `docs/hillclimb/rederive/PRT/claims.csv` (RPRT-001..010; dry-run 10 valid, 0 errors, 10 warnings,
all free-text units), `proposals.csv` (5 rows: 1 move central, 1 re-base, 1 flag, 2 keeps), the verifier's files in the same folder.
Nothing ingested or committed. Unblock credits: 0. Captures (plain http): C-93220b7741fe6f54 (Fulede 2024 annual report, used),
C-2575aab279257e6c (its summary, unused).

## Definition fit (code read first)
- `*.r_keep` (`model/china.py` 993-997, `bchina.py` 1248): repaired share = r x (1 - cut(lever, part, service) x (1 - r_keep)) under
  repair_mode cut_dependent (default). The share of the part's repair the lever's service cut does not reach.
  `hbm_tsv.chamber_kit` follows its tool vendor's lever (toy.yaml 1201); `litho.dom_jp_part` is the Japanese subsystem in domestic
  scanners (vintage D, JP lever, toy.yaml 1185).
- `hbm_tsv.beta` (`china.py` 1103-1115, `bchina.py` 1685-1691): capacity = raw / (kappa0 (1 + beta x down)), `down` the LOGIC litho
  group's shortfall (ASML immersion tools, litho.N_W0). Not a "substitution exponent" as the register says.
- `service.scanner.cover_max` (`china.py` 836-841, `bchina.py` 1076): ceiling of the non-OEM-covered share of the scanner fleet.
- `litho.light_src.dom_end_yr` (`china.py` 988-992): end year of the domestic share ramp of the light source's baseline replacements
  on Western scanners; dom_share_end 0|0|1 (mode 0). Not under rf_ramp pace (no dom_pace row).

## Changes and keeps (one line each)
- `hbm_tsv.chamber_kit.r_keep` 0.05|0.5|0.95 -> **0.05|0.7|0.95 (move central)**: chamber-part regeneration (cleaning, anodising,
  spray re-coating, ESC regeneration) in China is done mostly by third parties outside the US OEM: Fulede covers most operating
  6/8/12-inch lines and re-coats etch liners, ESCs, GDPs (RPRT-001/002, A), customers include CXMT and YMTC (RPRT-004, B); after the
  warranty fabs are not tied to the OEM for parts/cleaning (RPRT-005/006, A, Zhenbao); the other cleaners are Korean, Taiwanese,
  Japanese, Chinese (RPRT-007, B). Caveats kept in the low end: Fulede works with Lam/AMAT/TEL (RPRT-003, A); CINOS China is partly
  UCT's (RPRT-008, A); no row names TSV etch chambers. Qualitative A rows, no measured share: the verifier should weigh this
  against block ERF keeping its central on qualitative A rows.
- `litho.dom_jp_part.r_keep` **keep** 0.05|0.5|0.95: the July 2026 Aishengna reports still say "critical parts from Japan" without
  naming them (P2A-016-q1, P2A-040-g1, P2S-017-q1).
- `hbm_tsv.beta` **keep values, flag**: reason corrected (what beta does); no recorded mechanism couples TSV etch passes to the logic
  scanner shortfall (RPRT-010 XMC flow, Q7-A-075/076).
- `service.scanner.cover_max` **re-base, values kept** 0.3|0.7|0.95: cites the trained pool (W3-110, W3-067-q1, RFL-016, B13b-006),
  non-OEM work on NXT:1980i (W3-061) and the Chinese litho servicers on record (BNE, Tanyue, Dongwei, JSGMT; W3-*/W1-242/243).
- `litho.light_src.dom_end_yr` **keep** 2029|2031|2036, **no dom_pace row**: no dated domestic share of replacement modules on
  Cymer/Gigaphoton sources; JSGMT's chamber refurbishment is repair, BNE's chamber reverse-engineering is development.

## Query matrix (section B; hit = something used, empty = run, nothing new, skipped = not applicable or not run)
| Class | zh | en | ja | ko |
|---|---|---|---|---|
| Filings/IR (corpus incl. evkit captures) | hit (零部件清洗, 精密洗净, 熔射再生, 富乐德: Zhenbao reply and prospectus; Fulede 2024 AR captured; 硅通孔 光刻: XMC prospectus) | hit (KoMiCo, cleaning China: UCT 10-K/10-Q; TSV lithography: Lam 10-K product table only) | skipped (Ferrotec yuho in corpus, not opened: Fulede's own AR used instead) | empty (코미코: 0 in corpus) |
| Government | skipped (no regulated quantity) | skipped | skipped | skipped |
| Teardown | skipped | empty (no teardown names the domestic scanner's Japanese part) | - | - |
| Industry analysts | empty (no OEM-vs-third-party share of China's parts-cleaning market found) | empty (TrendForce relays of Aishengna; SMEE-RSLaser item seen in a search summary only) | - | - |
| Sell-side | not run | not run | not run | not run |
| Think tanks | - | hit via record (CTS fleet count in litho.N_W0; FT relay W3-061) | - | - |
| Trade press | empty (ASML 第三方 维保; 科益虹源 2025 出货: only 2021 items) | empty (FT/Tom's relays already W3-061; Reuters Aishengna already P2S-017) | empty (日本製部品 液浸 露光装置 国産: relays only) | not run |
| Academic | skipped | skipped (TSV flow from filings instead) | - | - |
| Procurement / jobs | not run this block (W3 job rows from earlier blocks reused) | | | |
| Trade data | skipped (repair and cover are not customs flows) | | | |
Old absences re-run: LI/RLI "the record does not name the Japanese subsystem" (still true, July-Sept 2026 reports); MISS "no coverage
share" (still true); RHB "no HBM-step figure for beta" (still true; flow descriptions only).

## What the record does not state (and what would settle it)
- chamber_kit.r_keep: which TSV etch chamber parts Chinese/foreign-non-US cleaners regenerate without the OEM; the OEM-program share of
  Fulede's or KoMiCo China's revenue.
- dom_jp_part.r_keep: the identity of the Japanese subsystem (supplier disclosure, tender), then its maker's China service footprint.
- cover_max: a count of ASML immersion tools under non-OEM service contracts in China; ASML China field-staff attrition to Chinese firms.
- light_src.dom_end_yr: two dated counts/shares of Chinese-made chambers or line-narrowing modules fitted to Cymer/Gigaphoton sources
  (would justify a `litho.light_src.dom_pace` row).
- hbm_tsv.beta: any statement tying HBM back-end tool passes to scanner availability.

## Mechanism findings (no code changed)
1. **HBM groups' beta.** All five HBM groups' capacity is divided by (1 + beta x down), `down` the logic ASML-immersion litho
   shortfall. No mechanism is recorded for why TSV etch, deposition, bonding, thinning or metrology passes per unit would rise when
   SMIC-class scanners are short; the logic etch/depo reading (multipatterning substitution) does not carry over. Suggest a variant
   with HBM betas at 0, or a stated reason. The register's description ("substitution exponent") is wrong for all five rows.
2. **dom_jp_part.r is 0|0|0.9 (mode 0)**, so `litho.dom_jp_part.r_keep` acts only in draws with sizeable r; its VoI rank (9) comes
   through that interaction.
3. **chamber_kit.r (0|0.5|0.9) rests on an ESC analogue (P1A-049)**; the Fulede/Zhenbao record suggests routine regeneration of
   etch chamber parts is widespread, so r may be low-biased. Not in this block's list; for a later pass.
4. **core.ramp with dom_end_yr <= dom_start_yr** (start up to 2032, end from 2029 in the light-source and other part rows) jumps to
   dom_share_end at the start year: a step, not a ramp, in those draws.
5. Fulede is controlled via Shanghai Shenhe by Japan's Ferrotec: under a JP lever reaching Japanese-owned service firms the cleaning
   channel could be touched; the model's JP lever on parts does not read it (the TSV kit is on its tool vendor's lever).

## Verification (Fable 5.1)
Claims: 4 accept, 6 amend (locators only: printed vs PDF page numbers on the Zhenbao documents and XMC), 0 reject; use
claims_verified.csv (dry-run 10 valid, 0 errors). Proposals: hbm_tsv.beta accept (flag); four amends:
- hbm_tsv.chamber_kit.r_keep: the central move 0.5 -> 0.7 is **rejected**; re-based with values kept 0.05|0.5|0.95. The A rows say who
  cleans etch chamber parts in China, not what share of this kit's repair survives; none names TSV etch chambers; consistent with ERF.
  The record leans above 0.5 (stated in the verifier's reason).
- service.scanner.cover_max: re-base kept; "mostly Nikon and Canon fleets" reworded (only Tanyue names Nikon).
- litho.dom_jp_part.r_keep: keep; the uncaptured TrendForce SMEE/RSLaser lead removed from the reason (it stays here as a lead to
  capture: SMEE at SEMICON China 2026 reportedly said its 28 nm immersion tool uses an RSLaser source).
- litho.light_src.dom_end_yr: keep; RPAT2-006 attributed to AOE (RSLaser's parent).
Use the verdicts' reason columns. Verifier's points for the lead: the wrong "substitution exponent" wording also sits in
hbm_depo/bond/thin/metro.beta; printed-vs-PDF page confusion is systemic in Chinese filings.
