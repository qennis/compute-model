# RASA: the Remote Access Security Act as of 28 Oct 2026 (block RASA)

Brief: `docs/hillclimb/briefs/DAN.md` (after Dan Kim's reply) and `REDERIVE_COMMON.md`. This is research and a design only. No
code, config, parameter or evidence file was edited. Nothing was run except small parsers and the claims dry-run.

Files:
- this reading;
- `docs/hillclimb/rederive/RASA/claims.csv`: RRASA-001..034. The ingest `--dry-run` gives 34 valid, 0 errors and 5 warnings: one
  negative finding with no quote, and four units kept as text. Every quote was checked against its capture.
- `docs/hillclimb/rederive/RASA/proposals.csv`: 13 rows: 3 widen, 3 new (variant rows), 2 keep, 1 re-base, 4 flag.

New evkit captures (all plain http, no unblock credits used):

| what | capture |
|---|---|
| H.R. 2683 BILLSTATUS (updated 2026-01-15) | C-76274e44e50be3cf |
| S. 3519 BILLSTATUS (updated 2026-08-05) | C-38d112723971b1f4 |
| H.R. 2683, engrossed in House | C-cadb2ae4ed720aff |
| H.R. 2683, as introduced | C-7e136a2a180691c7 |
| S. 3519, as introduced | C-991e71dcb480b33f |
| CREC 2026-06-24, Senate Text of Amendments (SA 6211 = RASA to S. 4784) | C-bee16daf5250a05a |
| House Rules, H.R. 8800 amendment list (no. 150 = RASA) | C-d36f224a1ee9ea28 |
| H.R. 9546 (Cloud Security Act) text and BILLSTATUS | C-de807d4593504965, C-e3c1718cee24bef6 |
| 50 U.S.C. 4819 (ECRA penalties), 10 U.S.C. 4872, 50 U.S.C. 4821 (LII) | C-ee1562d6c96b4e49, C-5db81cf7811c574f, C-ef986c4ab0f79228 |
| IFP, "How to Increase America's AI Lead Over China" (19 Oct 2026) | C-980f7b8670a49bcf |
| Holland & Knight (9 Oct 2026); MOAA (5 Oct 2026) on NDAA status | C-b8db0bba286c4cd5, C-d1d3707aa4cbe947 |
| Freshfields on RASA (30 Jul 2026); FDD Action coalition letter (17 Jun 2026); ARI (14 Jul 2026) | C-c2a94e8145ae9d42, C-0013545907332f9d, C-d3acb41cd419545e |

Reused from block NDA: the S. 4784 BILLSTATUS updated 2026-10-27 (C-ae36caa0346f12da), the H.R. 8800 engrossed text
(C-605753f0ed49bd62), the S. 4784 reported text (C-375861fc0512eae2) and the CREC granule for 2026-07-14 with SA 6691
(C-d953f9bf2a790429).

## 1. Status: what was missed before, and where RASA stands

The earlier searches found only snippets (SOURCING_LEADS lines 152 and 556). The official records are captured now.

| date | action | source |
|---|---|---|
| 2025-04-07 | H.R. 2683 introduced (Lawler) and referred to House Foreign Affairs | RRASA-001 |
| 2025-04-09 | HFAC ordered it reported, amended, 51-0 | RRASA-001; RRASA-016 |
| 2025-12-17 | S. 3519 introduced (McCormick; Wyden, Cotton, Coons) and referred to Senate Banking | RRASA-002 |
| 2026-01-12 | H.R. 2683 passed the House under suspension, 369-22 (Roll no. 13) | RRASA-001 |
| 2026-01-13 | H.R. 2683 received in the Senate and referred to Banking. **No action since**: the record was last updated 2026-01-15 and captured 2026-10-29 | RRASA-001 |
| 2026-06-12 | Punchbowl, via Newsquawk: Banking was "weighing" an export-control markup. No markup of S. 3519 is in the record | RRASA-002 (note) |
| 2026-06-17 | **House NDAA**: Lawler's Rules amendment no. 150 to H.R. 8800, "the text of H.R.2683", was **submitted and not made in order** | RRASA-016 |
| 2026-06-18, 08-04 | S. 3519 cosponsors added: R. Scott, then Banks and Slotkin (six in all). **No committee action** | RRASA-002 |
| 2026-06-24 | **Senate NDAA**: SA 6211 (McCormick, Wyden, Cotton, Banks) was submitted to S. 4784 as "Subtitle F--Remote Access Security Act" and ordered to lie on the table. It is a **new, narrower text** (section 2 below) | RRASA-010 |
| 2026-07-14 | The SASC chairman's manager's package SA 6691 carries AI OVERWATCH, the Chip Security Act and MATCH, **not RASA**. Its only remote-access words are a KYC licence condition on chip exports. Cloture on S. 4784 failed 50-46 | RRASA-015; RNDA-001 |
| 2026-07-22 | H.R. 8800 passed 216-212. The engrossed text has **no** remote-access export-control section | RRASA-017; RNDA-003 |
| 2026-10-05 / 10-09 | The NDAA has not reached the Senate floor. The chambers are reconciling in an "informal process", not a conference. Enactment is expected in the lame duck ("highly likely") | RRASA-018, RRASA-019 |

How the Senate search was done: the S. 4784 BILLSTATUS gives the submission date of all 884 amendments (19 dates, 16 Jun to 29
Sep 2026). Every one of those dates' CREC "TEXT OF AMENDMENTS" granules was fetched and searched. "Remote Access Security" occurs
only in SA 6211. Other amendments mention remote access in passing: Shaheen's SA 6484 (a diplomatic strategy against "hubs for
remote access") and Banks's SA 6451 (security standards).

**Current status, 28 Oct 2026.** RASA is not law. It is not in the text either chamber passed or reported, nor in the Senate
manager's package. Both bills sit in Senate Banking with no markup, and none is scheduled in any record found.

The live routes:
1. A negotiator adds RASA to the final FY2027 NDAA in the lame duck. RASA passed the House 369-22, and the Senate sponsors filed
   SA 6211. A text negotiated between the houses is not limited in scope.
2. The FY2028 NDAA, in Dec 2027.
3. A standalone Senate vote.
4. Executive action without RASA. A Commerce draft was reported in Aug 2026, with no sign since. IFP (Oct 2026) says BIS has
   the authority (RRASA-029); Baker McKenzie says it does not (Q6-1-004).

Related measure: the Cloud Security Act (H.R. 9546, Gottheimer, Moolenaar; 30 Jun 2026) is in House Judiciary with no action. It
is a safe harbour that lets cloud providers report suspect customers, not a control (RRASA-032).

The "measures" Dan Kim refers to: the coalition letter of 17 Jun 2026 asks for five in the FY2027 NDAA. They are AI OVERWATCH,
RASA, the Chip Security Act, MATCH and the Deterring American AI Model Theft Act (RRASA-031). Three are in SA 6691. RASA is not.

## 2. What the texts do (quoted in claims)

| element | H.R. 2683 (House-passed) | S. 3519 (Senate bill) | SA 6211 (Senate NDAA amendment, June 2026) |
|---|---|---|---|
| "remote access" | access by **any foreign person** "through a network connection, including the internet or a cloud computing service, from a location other than where the item is physically located" (RRASA-003). It needs a purposeful, knowing, reckless or negligent basis | access to a **CCL item** by a **foreign person of concern** "through a cloud infrastructure service" (IaaS, NIST SP 800-145) "from a location outside the United States" (RRASA-006) | access to a CCL item from another location. Control is allowed **only** for foreign persons of concern, accessing from outside the US, through IaaS (RRASA-011) |
| items | any item subject to US jurisdiction | CCL items | (i) IaaS chips "allocated to a single cloud infrastructure service customer that is interconnected so as to enable coordinated frontier model training", with aggregate TPP (as defined under **3A090**) above a standard the Secretary sets; (ii) offensive-cyber or surveillance software; (iii) any other purpose the Secretary sets (RRASA-011) |
| trigger | the Secretary determines the use "could pose a serious risk" | "has demonstrated a serious risk ... through the use of software", e.g. CBRN uplift, offensive cyber, evading human control (RRASA-007) | the TPP standard, set "after receiving the advice of the advisory committee" of cloud providers, chipmakers and AI labs (RRASA-013). No licence below the standard (RRASA-012) |
| persons and destinations | any foreign person (BIS chooses) | governments of the 10 U.S.C. 4872 covered nations (North Korea, China incl. Hong Kong and Macau, Russia, Iran; RRASA-022); entities located, headquartered, or with an **ultimate parent** headquartered there (RRASA-008); persons subject to those governments | the same (A) and (B), plus **Entity List** persons (RRASA-014) |
| licence policy | none stated | none stated | none stated |
| rulemaking deadline and effective date | none. Authority on enactment; Congress is to be kept informed (RRASA-004) | none. One-year report; **sunset 10 years** after enactment (RRASA-009) | none. One-year report; advisory committee; 10-year sunset |
| penalties | ECRA 1760 extended to remote access (RRASA-005): criminal fine up to $1,000,000 and up to 20 years; civil fine up to $300,000 or twice the transaction value (RRASA-021) | the same | the same |
| procedure | ECRA rules are outside the APA (Q8-R2-006), so an interim final rule can take effect on publication | the same | the same |

Two readings matter for the model:
- **No version controls anything by itself.** BIS must write a rule, the texts say "may", and nothing is dated. So Dan Kim's
  second assumption (that the President enforces) decides whether RASA does anything at all.
- **The newest text is aimed at training.** SA 6211 reaches training-scale clusters allocated to one Chinese customer. Inference
  rentals and clusters below the threshold stay legal. That matches Dan Kim's point that RASA matters most for training capacity.
  The model counts rented compute in the frontier-usable stock at share 1, so the model's quantity is the training-relevant one.

## 3. Offshore rented compute: how much

| estimate | stock | source |
|---|---|---|
| IFP (19 Oct 2026), new | **1.05M H100e at end-2026** (P10-P90: 0.68-1.46M); **2.83M at end-2027** (1.97-3.91M) | RRASA-023 |
| IFP composition, 2027 | 1.97M in Chinese hyperscaler leases (SemiAnalysis scope) plus 0.86M in identified clusters at Western clouds and neoclouds; Tencent x Oracle is about 452k H100e by itself | RRASA-024, RRASA-025 |
| IFP, by region (leased AI MW, 2026) | Southeast Asia 505.8 of 748 MW (0.68; about 75% with the clusters), EMEA 55.7, US + Latin America 100.4, rest of Asia-Pacific 86.0 | RRASA-027 |
| IFP, arrangements | the dominant form is dedicated hardware owned by intermediaries such as Megaspeed and kept off the hyperscaler's balance sheet. Renting from a non-Chinese owner can fall outside today's licence rule | RRASA-026 |
| IFP, share of China's total | 1.05 / 4.6 = 0.23 (end-2026); 2.83 / 8.8 = 0.32 (end-2027) | RRASA-030 |
| ChinaTalk (Apr 2026) | 1.03M (0.6-1.8M) | EVK32-Q6-1-028 |
| The Substrate (May 2026) | at least 0.67M, mostly ByteDance's disputed $7bn budget | Q6-1-022 |
| SemiAnalysis (Sep 2026) | about 2 GW of Chinese hyperscaler leases abroad in 2026, doubling by 2029 | Q6-1-023 |
| Named deals | Tencent-Oracle about 100k chips over 5 years for $7bn (Q6-1-002); ByteDance-Aolani 36k B200 in Malaysia; ByteDance (Spring) 2,304 B200 at Nscale in Norway (Q6-1-003); Moonshot about 20k Hopper through Alibaba Cloud; Megaspeed about $2bn of chips | Q6-1-002/003; SOURCING_LEADS |

Middle East: no quantified Chinese rental was found. Alibaba Cloud has Dubai sites and Tencent a Saudi cloud commitment (news
snippets, not captured). IFP's EMEA figure (55.7 MW in 2026 to 135 MW in 2027) bounds Europe and the Middle East together.

**IFP vs the model.** IFP's 2027 additions are 1.78M H100e, 0.445M a quarter. In the non-fab unit (0.30M H100e a quarter) that is
1.48x, or 1.17x on IFP's bandwidth basis (RRASA-033). Both lie above `nonfab.rented.share`'s high of 1.1, so the high widens. IFP
is not independent of SemiAnalysis, which is already behind the current range, so the central stays.

## 4. Proposals (`proposals.csv`)

| key | now | proposed | action | basis |
|---|---|---|---|---|
| `nonfab.rented.rule_prob` | 0.03 / 0.1 / 0.25 | **0.03 / 0.1 / 0.35** | widen | Two NDAA vehicles fall in the window 2027Q1-2028Q1, and the sponsors filed RASA to both FY2027 bills; the earlier 0.25 was set when the status was "no Senate action". Central kept: a probability has no A/B source |
| `nonfab.rented.rule_reach` | 0.2 / 0.5 / 0.85 | **0.2 / 0.5 / 0.9** | widen, re-based | The three texts' scope plus IFP's composition: Western clouds 0.30 at reach 0.7-1.0, intermediaries 0.70 at 0.3-0.85, giving 0.42 / 0.69 / 0.90 (RRASA-034). Central kept (one B source); **0.69 flagged** |
| `nonfab.rented.cut_lag_q` | 2 / 4 / 8 | keep | re-based | No deadline in any text; APA exemption; SA 6211's advisory-committee step |
| `nonfab.rented.rule_enact_q` | 0 / 2 / 4 | keep, **flag** | | The statute paths are bimodal: the FY27 NDAA at about 0 and the FY28 NDAA at about 3.7. A PERT peaked at 2 puts weight where Congress has no vehicle |
| `nonfab.rented.rule_enact_q.RASA` (new) | | **0 / 0 / 1** | variant | The FY2027 NDAA in the lame duck: before 2027Q1, or in early 2027 if it slips |
| `nonfab.rented.cut_lag_q.RASA` (new) | | **1 / 3 / 8** | variant | Authority in hand, no APA, and a draft existed in Aug 2026; the advisory committee comes first |
| `nonfab.rented.rasa_lag_q` (new; `lag:CHIPS_rented`) | | **0 / 1.33 / 6.33** | variant, bill arm | cut_lag_q.RASA minus the 1.67 q from enactment to day 150 (scenario.cut_start_q), floored at 0 |
| `nonfab.rented.share` | 0.17 / 0.55 / 1.1 | **0.17 / 0.55 / 1.5** | widen (range_of_values) | IFP 2027 additions 1.48x (RRASA-033) |
| `conv.rent_stock0` | 0 / 0.2 / 0.5 | keep | re-based | IFP 1.054 / 4.6 = 0.23 |
| `nonfab.rented.reach` | 0 / 0.05 / 0.2 | keep | | Today's rules: renting from a non-Chinese owner is outside them (IFP note 120) |

### The RASA variant (answers to the brief's 3(a) and 3(b))

**(a) "RASA enacted"**
- **Both arms** (`rented_rule: enacted`, which the lead has in progress): RASA is law in the baseline and in the scenario. Read
  `rule_enact_q.RASA` 0/0/1, `cut_lag_q.RASA` 1/3/8 and `rule_reach` 0.2/0.5/0.9. This measures MATCH's effect in a world where
  RASA is already law.
- **Bill arm** (`CHIPS_rented`): RASA rides in the same NDAA as MATCH. Read `reach:CHIPS_rented` = `nonfab.rented.rule_reach`
  and `lag:CHIPS_rented` = `nonfab.rented.rasa_lag_q` (0/1.33/6.33). The lead's draft test uses `rule_enact_q`, whose origin
  is 2027Q1, not the cut start. The baseline keeps the drawn rule.
- Neither version implies enforcement. RASA is permissive. **Pair the variant with the executive-non-enforcement switch**:
  "enacted but ignored" equals `rented_rule none` (flag:rasa.enforcement).

Reach, and what escapes it:
- **Inside:** the SA 6211 and S. 3519 texts reach Chinese firms' overseas subsidiaries through the ultimate-parent test, US
  clouds such as Oracle directly, and foreign intermediaries through the EAR's jurisdiction over the chips.
- **Outside:** PaaS, SaaS and model APIs (the IaaS-only texts); allocations below the Secretary's TPP standard, which covers
  inference and fragmented clusters; lessees with no Chinese parent that are not on the Entity List (shells); detection limits at
  non-US providers; and the existing pool, if BIS grandfathers as it did in May 2026. The House text is broader on paper (any
  foreign person, any network) but leaves everything to BIS.

**(b) The default `rule_prob`:** widen the high to 0.35 and keep the central and low (above). The evidence-based central is
plausibly higher (0.15-0.2), but no A/B source exists for a probability. Quinn's call.

**(c) How much offshore compute:** about 1.05M H100e at end-2026, 23% of China's total, rising to about 2.8M at end-2027, 32%
(IFP). About two-thirds to three-quarters of it is in Southeast Asia. The arrangements are mostly intermediary-owned dedicated
hardware, plus large leases at US clouds (Tencent-Oracle).

## 5. Mechanism findings (flags)

1. **Pool vs flow.** One `rule_reach` applies at once to the leased pool and to the stream. A grandfathered pool is the likelier
   first rule: May 2026's "until further notice", and SA 6211's threshold. The suggestion is a separate pool share, or a
   run-off over the lease term (five years for Tencent-Oracle).
2. **`rule_enact_q`** cannot place a rule after 2028Q1. The window is the FY2027 and FY2028 NDAAs only.
3. **Enforcement.** RASA has no deadline and no mandate. The variant must be read as "law plus implementation"; Dan Kim's "the
   executive ignores it" equals the rule being off.
4. **Which arm.** RASA in the same NDAA belongs in the bill's arm. RASA already law belongs in both arms. The headline must say
   which.

## 6. Not found, and where I looked
- No official record of a Banking markup or hearing on S. 3519 or H.R. 2683 exists (the BILLSTATUS records). No hotline,
  unanimous-consent request or Senate floor action exists (BILLSTATUS; CREC amendment texts). There is no conference or
  compromise NDAA text (BILLSTATUS for S. 4784 and H.R. 8800 to 2026-10-27; H&K and MOAA, October).
- I could not confirm that Commerce circulated or published the remote-access draft reported in August. Searches for
  Sept-Oct 2026 found nothing; CNBC returned 403 and The Information is paywalled.
- No Chinese firm's own disclosure of overseas rented compute was found. The corpus was not searched this round, because the
  earlier Q6 work found none in filings. No quantified Middle East figure was found.
- No primary text gives the H100e mix of the chips in leased halls. IFP assumes Epoch's installed-base mix.
- **What would settle the open rows:**
  - `rule_prob`, `rule_enact_q`: the final FY2027 NDAA text (BILLSTATUS for S. 4784 / H.R. 8800, and the House Rules Committee
    print of the final amendment).
  - `cut_lag_q`, `rule_reach`: a BIS rule or Federal Register notice on remote access.
  - The intermediary share, the pool and termination rows: Oracle's or Tencent's disclosure of the lease, and SemiAnalysis's
    methodology.
