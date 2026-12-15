# Allies: law, non-compliance, and the route (v3, stage A, after verification)

Author: allies agent, 2026-11-04. Revised the same day after two adversarial verifications (`verify_1.md`, legal sources;
`verify_2.md`, route and ranges). Sources: `allies_sources.csv` (50 rows, claims-template schema, ids `AL-*`). Grades follow
`docs/templates/RESEARCH_BRIEF_TEMPLATE.md`: A primary; B credible secondary citing primary; C weak or inferred; D judgement.
I edited nothing outside this folder and ran no model. Model numbers are from `docs/writeup/v2/NUMBERS.md` and are traceable
there. The legal ground builds on `research/Q8/` (verified 2026-10-21) and `sourcing/B17.md`, `sourcing/B12.md`.

**Bottom line.**
- **The Netherlands** can already deny new tools, specially designed parts, the 1970i/1980i spare parts, and software and
  technology sent from the EU, by ministerial regulation (A).
- **Japan** can already deny new tools by Cabinet Order and ordinance (A/B). Whether its 2023 entries cover spare parts was not
  checked (C). It has no rule on spare parts or servicing for installed tools (B12, B).
- **Hands-on servicing of tools already in China:** neither country has an instrument on its books today that reaches it.
  - The Netherlands: nothing under its export-control law. A sanctions-law route (Sanctiewet 1977) exists on paper, is
    untested for this use, and may be pre-empted by EU trade competence (C).
  - Japan: a METI notice could bring ordinary maintenance *technology* under licence. METI has used that notice power for arms
    and nuclear technology, never for chip tools (B). It has no practical hold on Chinese-national staff of a Chinese
    subsidiary (C).
- Neither ally has denied servicing in the period since the US asked (C: the record is an absence, not a document).
- **The route** (the ally denies under its own law, or the US imposes its rule on the ally's items): the sources do **not**
  separate the two on tools and parts. What decides binding there is the item (whole tools from a few firms against fungible
  parts) and the form (a ban against case-by-case licensing), not who writes the rule. The route shows up in three other
  places: servicing, timing, and the costs to the US of forcing.

---

## 0. What the model actually reads (read this before section 3)

`scenario.eff.aligned`, `scenario.eff.imposed`, `scenario.service_denial.aligned` and `scenario.service_denial.imposed` are
read only in the phase-2 `S4281` variant (`configs/toy.yaml` l.1653-1658) and in `M-NLimposed-p2` (l.1666). In that variant
`eff:<L>` is a constant from the lever's start: no window, no run-off (`model/china.py` non-leak branch, l.1424-1426). They are
not read in the headline family (`M`, `M-mix`, `M-full` and the three bill specs). There the route is carried by other rows:

| What | Under imposition (cert C-B: (c)(3) rules on the ally's items) | Under the ally's own law (C-A) |
|---|---|---|
| Tools | `ally.leakage.<L>` raised by `ally.imposed_extra.<L>` (0 / 0.3 / 0.7), **only until the grandfather window ends** (`ally.leakage.window_q` 1.0 / 1.3 / 4 q). After that the tool cut binds in full (`model/china.py` l.1392-1420). | `ally.leakage_ca.<L>` (NL 0.8 / 0.9 / 1; JP 0.2 / 0.9 / 1), no run-off (`model/cert.py` l.137-142). Under `ca_layer: mirror` (the NDAA specs) it uses the mirror rows instead. |
| Parts | `scenario.cut_effectiveness.part` (0.1 / 0.7 / 1) under `ally_leak_scope: part`, the **same on both routes** | same |
| Servicing | reach factor `reach.cb.*` (S. 4281) or `reach.cb.*.SA6691` (the NDAA); compliance with what is reached is 1.0 from the lever's start (`ally_leak_class`, china.py l.345-348) | `reach.ca.*` and the ally splits `NL.service_reach_if_NL_adopts_denial`, `JP.service_reach_if_JP_acts` |

Three consequences for the MODELER:
1. Giving the four `scenario.*` rows separate ranges changes no headline number unless the route is wired into the
   machinery above. Section 3 concludes the evidence does not support a route split on tools and parts, so I do not propose
   wiring one (see "For the model").
2. **Double count in the `S4281` variant.** Where `model.service_reach` is `q8`, `china.simulate` multiplies `service:<L>` by
   the reach factor (l.1424-1432, `model/reach.py` `imposed_service`). The row note on `scenario.service_denial.imposed`
   ("below 1: enforcement on foreign engineers abroad without the host government") then counts again what `reach.cb.*`
   already counts. The fix is structural (a new row; see "For the model"), not a narrower range on the old one.
3. **The headline as wired leans high on the imposed route.** Whole tools bind at 1.0 after the window, which the whole-tool
   evidence (section 3a) does not contradict. But servicing compliance on the reached share is also 1.0 from the start, and the
   one quantified compliance datum on an imposed US rule (Seagate, A) is far below 1. Any fix moves the allied layer at years
   1-2 **down**. I have not run it and make no claim about its size.

---

## 1. Legal ability to comply

What the texts ask (S. 4281 re-read in full by verify_1 from govinfo; SA 6691 from `docs/hillclimb/readings/NDA.md`):
- **Limb (A), both texts, covers servicing with a denial policy.**
  - S. 4281 sec. 3(c)(2)(A) asks for "countrywide controls, or policies that have the same practical effect" on all SME, and
    sec. 3(g)(7) defines countrywide controls as licensing with a denial policy "for the export, reexport, in-country
    transfer, or servicing" (AL-BILL-01).
  - SA 6691 sec. 6040(b)(3)(A) asks for presumption-of-denial licensing for applicable items to covered facilities and for
    their servicing (AL-BILL-03, B until the Congressional Record page is cited).
  - The real difference: S. 4281's "or policies that have the same practical effect" gives an administration room to certify
    present case-by-case licensing anyway. On a plain reading present Dutch and Japanese practice qualifies under neither
    text. (`NDA.md` l.118 records S. 4281's limb (A) as "no servicing"; that reading misses (g)(7).)
- **Limb (B)** needs four findings by the certifiers, including that diplomatic channels were "prioritized and exhausted"
  (AL-BILL-01). It then triggers US rules that "establish jurisdiction over" the ally's SME (AL-BILL-02).

### 1a. The Netherlands

| What the bill wants | Instrument | Without a new Act? | Grade |
|---|---|---|---|
| Deny new tools countrywide | Ministerial regulation under Besluit strategische goederen art. 4 and EU Reg. 2021/821 art. 9(1): the 2023 Regeling (AL-NL-07), amended Sep 2024, Jan 2025 and Nov 2025 (AL-NL-08, -17, -19). The top class (DCO ≤ 1.50 nm) has been on the EU list since 15 Nov 2025 (AL-NL-19, AL-EU-02): its licence requirement is Reg. art. 3(1), issued as art. 12 authorisations. A denial *policy* is a licensing choice ("considerations of national foreign and security policy", art. 15(1)(c); AL-NL-02). | Yes | A (text); denial-as-practice is interpretation |
| Deny spare parts | "Speciaal ontworpen onderdelen" licensable since 1 Sep 2023; "specifieke reserveonderdelen" for the 1970i/1980i since 7 Sep 2024 (AL-NL-07, -08, -09) | Yes | A |
| Deny software updates and technology | Software (3D007) and technology (3E005) licensable since 1 Sep 2023 (AL-NL-07); legal basis tidied to cite Wet strategische diensten art. 2(5) from 1 Apr 2025 (AL-NL-06). Reaches what is *sent from the EU* (Reg. art. 2(2)(d)); does not reach work done in China with software and data already there. | Yes, for transfers from the EU | A |
| Deny on-site servicing labour that carries nothing listed | Not under the dual-use framework: EU technical assistance (art. 8, including the Member-State extensions in 8(4)-(5)) is tied to WMD or military uses (AL-NL-03); the Dutch Act's technical-assistance bans are CBRN and arms-embargo only (AL-NL-05). The Sanctiewet 1977 lets the government set rules on "diensten" by order in council to implement "internationale afspraken" on international peace and security (AL-NL-20). Whether a US-NL arrangement qualifies is untested, and no use for a non-UN, non-EU measure was found. A national measure may also be challenged as pre-empted by EU trade competence (art. 207 TFEU), which makes an EU act the safer route. | **No instrument on the books today.** A new one is needed; whether a national one is open under EU law is contested | A for the texts; C for the conclusion |
| Remove the maintenance carve-out | The General Technology Note and art. 8(3)(f) exempt "the minimum necessary for the installation, operation, maintenance (checking) or repair" (AL-NL-04). For the national-list class (1.50-2.40 nm) the Netherlands can amend its own Regeling. For the class now on the EU list the carve-out and control text are EU law; the Netherlands still licenses that class and can deny under art. 15(1)(c). | Partly | A text; C reading |
| Facility end-user list (limb (A)(ii)) | No Dutch facility list. Art. 9(1) allows measures on non-listed items for public security; whether a fab list propagates to other member states is unclear (art. 10(1), Q8-R3-012) | Probably, by regulation; untested | C |

**Can The Hague stop servicing of tools already installed?**
- Parts, and software and technology sent from the EU: yes, by regulation. China licences run for one year with value caps
  (AL-NL-13), so non-renewal bites within a year.
- Hands-on work by ASML China's 800-plus customer service engineers (2023; over 2,000 staff by Nov 2025; AL-US-09): not
  with any instrument it has. Even with a new one, reach to Chinese nationals employed by a Chinese subsidiary would run only
  through ASML in Veldhoven. No source tests this.

**Timelines** (AL-NL-17; B17 sec. 4e):
- Round 1: US rule 7 Oct 2022; Dutch rule in force 1 Sep 2023 (10.8 months); hard stop about 1 Jan 2024 (14.8 months).
- Round 2: US rule 25 Oct 2023; Dutch rule 7 Sep 2024 (10.5 months).
- Round 3: Dutch rule announced 15 Jan 2025, in force 1 Apr 2025, 4 months after the US rule of 2 Dec 2024. The Dutch texts
  name no US rule and cite "increased security risks"; pairing it with the US rule is inference (C).

Each Dutch rule was narrower in effect than the US rule before it: case by case, with no end-user list and no rule on persons.

### 1b. Japan

| What the bill wants | Instrument | Without a Diet law? | Grade |
|---|---|---|---|
| Deny new tools | FEFTA art. 48(1) with the Export Trade Control Order and the METI goods ordinance (AL-JP-01). The 23 items of 2023: promulgated 23 May, in force 23 Jul 2023 (AL-JP-05). The 31 Mar draft date and individual licensing for China rest on news relays (B, snippet). | Yes, by Cabinet Order or ordinance | A (statute), B (dates) |
| Deny spare parts | Japanese entries control parts only where the entry says so (部分品). Whether the 2023 SME entries do was not checked. B12 finds no rule on spare parts for installed tools (AL-JP-13). | Unknown | C |
| Deny servicing as technology (know-how, software, technical data) | FEFTA art. 25(1): permission for providing specified technology in a specified country, by residents **or non-residents** (AL-JP-02); its scope is set by 外為令 art. 17(1) and the 別表 entry, which were not shown to cover use-technology for the 2023 tools with China as destination. The maintenance exemption (貿易外省令 art. 9(2)(xii); AL-JP-04) covers only the "minimum necessary", provided with the export, and already **excludes** repair technology that upgrades the tool or equals design or manufacturing technology. METI can narrow the rest by public notice; it has done so for arms and nuclear use-technology (告示 307; AL-JP-10), never for SME. | **Yes: by METI notice**, no Diet law | B |
| Deny on-site labour as a service | FEFTA art. 25(6): residents' service transactions with non-residents, on grounds including "international peace" (AL-JP-03) | Yes for residents (TEL in Japan) by designation. Chinese-national staff of TEL's China subsidiary only through the parent's contracts | B (text), C (reach) |
| Facility list | METI's End User List is informational; it triggers catch-all, not a denial | Needs a new list design; probably by ordinance | C |

On paper Japan's servicing powers are **larger** than the Netherlands': the technology route needs only a METI notice, and a
standing rule already licenses upgrade and design-level repair technology. Japan has never used the notice for chip tools.

**Timelines.**
- Round 1: US rule 7 Oct 2022; Japanese rule in force 23 Jul 2023 (9.5 months).
- 8 Sep 2024: the Japanese scanner item narrowed to the same 2.4 nm line as the Dutch (AL-JP-12).
- 2025 round: public comment 31 Jan 2025; Cabinet Order No. 102 of 28 Mar; in force 28 May 2025, 5.8 months after the US rule
  of 2 Dec 2024 (AL-JP-11, B; pairing is inference).

---

## 2. What not complying looks like, by model scenario

China's response is not involved here. These are allied and US-executive conditions, not ranked.

| Model scenario | What it means | Real precedent | Grade |
|---|---|---|---|
| **C-A**: (A) filed, the ally's own case-by-case licensing (`ally.leakage_ca`, no run-off) | The ally keeps doing what it does now and the US certifies it as "same practical effect" (possible under S. 4281's wording, not on a plain reading) | **NL:** "De aankondiging van een vergunningplicht betekent niet dat vergunningen ook niet meer verstrekt worden" (Klever, 4 Oct 2024; AL-NL-10). Dutch lithography into China ran at 0.88 then 0.95 of the pre-rule flow in the 8 quarters after the 1980i licence (B17 4b, A). ASML's China service revenue rose every year: about EUR 0.9bn (2023), 1.3bn (2024), 1.4bn (2025) (AL-NL-14). **JP:** Japanese-origin front-end tools into China ran 1.50 to 1.57 times their pre-control level (AL-JP-06). TEL sold USD 1.23bn to US-restricted entities in 2024 (AL-JP-07). | A |
| C-A **under SA 6691** (`ca_layer: mirror`) | SA 6691 gives no "same practical effect" language, so present practice would not qualify; the model reads C-A there as a full mirror | None: no allied servicing denial on record (AL-NL-18, C) | B (text), C (behaviour) |
| **C-none**: nothing filed | A US executive choice, not an allied act | In Dec 2024 BIS excluded the 33 Supplement No. 4 countries (Japan and the Netherlands among them) from the Footnote 5 FDP rule and from the SME FDP licence requirement. The quoted reason, that their governments "have the authority to control key SME items of concern", is given for the Footnote 5 exclusion (AL-US-02). The US also suspended the affiliates rule in Nov 2025 (B17 sec. 7). | A |
| **C-B-partial**: imposed, then eased to the ally's level (`cert.modify_*`) | The US reaches the ally's items, the ally adopts a weaker rule, and the US steps back | **The closest precedent on record.** Zero de minimis on the 1970i/1980i at advanced fabs from 17 Nov 2023, "except when the country ... has the item listed" (AL-US-01). The Netherlands listed the class on 7 Sep 2024 and took licensing back (AL-NL-16): 10.5 months, and what replaced the US rule was case-by-case licensing. | A |
| **Late** (`late_cert`, `impose_lag_q`) | Allied controls arrive quarters after the US rules | 9.5 to 14.8 months in round 1; 4 to 10.5 months later (sections 1a, 1b) | A |
| The one **real denial** (in the model's tool-window rows) | An allied ban with a grandfather window | The Dutch partially revoked the 2050i/2100i licence at end-2023 (AL-NL-15). Deliveries went 22 (2023), then 0 (2024). | A / B |
| **allyfold follow** (`allyfold.<L>.follow_prob`: NL 0.15 / 0.5 / 0.9, JP 0.1 / 0.4 / 0.85) | The ally eases when the US executive folds | Nexperia: the Dutch order was suspended on 19 Nov 2025, 18 days after China's exemptions, following the Busan deal and the US suspension of the affiliates rule (B17 sec. 7, A). One case, not an SME control. | A for the case, C for the probability |
| **allyfold solo** (NL 0.02 / 0.1 / 0.35, JP 0.02 / 0.1 / 0.45) | The ally eases alone under Chinese pressure | Japan had held 11 months under the deepest live targeted cut (R3) when the row was written, with no easing. China threatened Japan with "severe" retaliation over tool curbs and servicing in 2024 (AL-JP-08). The Netherlands has never been targeted over SME. | B / C |

The fold probabilities rest on one Dutch case and on Japanese non-events. They stay C; no change proposed. New and graded A:
- The Dutch cabinet opposes the bill's extraterritorial reach ("tegen de extraterritoriale werking"), has lodged objections
  with Congress and the administration, and notes the bill would reach maintenance "ook voor reeds geleverde machines"
  (AL-NL-11). It does not say it opposes a servicing stop as such; the objection is to sovereignty.
- Its minister lobbied Commerce Secretary Lutnick in person on 23 June 2026 (Dutch press date; AL-NL-12, B).
- No Japanese government statement on MATCH was found (AL-JP-09).

---

## 3. The route: allies deny under their own law, or the US imposes

### 3a. Evidence on how well US extraterritorial controls bind

| Case | Item type | What happened | Grade |
|---|---|---|---|
| Huawei FDP rule, 2020 | Wafers from TSMC (whole items, one large firm; Taiwan had no matching rule, so a pure imposed-route case) | TSMC stopped new orders from 15 May and shipped nothing after 14 Sep 2020 (AL-US-03) | B |
| Same rule | Hard drives (fungible, high volume) | Seagate kept shipping for 13 months: 7.4 million drives, about USD 1.1bn; penalty USD 300m (AL-US-04) | A |
| Same rule, 2023-24 | Logic dies via a front company | TSMC-made dies reached Huawei's Ascend 910B through Sophgo, by one estimate nearly 3 million (AL-US-05) | B |
| Russia FDP rule and coalition controls, 2022-23 | Components (fungible) | Battlefield items "almost fully-rebounded in 2023"; about half from coalition-country producers via third countries (AL-US-06). Covers aligned and imposed controls alike. | B |
| Zero de minimis on ASML's 1970i/1980i, Nov 2023 to Sep 2024 | Whole scanners (serialised, vendor-installed) | ASML applied the US rule; the Netherlands then took the class back (AL-US-01, AL-NL-16). No diversion case on record. | A / B |
| Allied ban: 2050i/2100i, end-2023 | Whole scanners | Deliveries 22 (2023), then 0 (2024) (AL-NL-15). No EUV has ever shipped to China. | A / B |
| US rules on servicing, 2022 to 2026 | Servicing of ASML tools | Binding on US persons and US content only (AL-US-08). Wennink: "We can service them, but not with U.S. content ... for a limited number of systems" (AL-US-07). ASML's China service revenue rose throughout (AL-NL-14). | A / B |
| Field engineers | Who does the work | 800-plus customer service engineers (2023), about 0.93 local by proxy (AL-US-09). The EAR reaches them only through items and General Prohibition 10, not as persons (`research/Q8/servicing_reach.csv`). | B / C |

**What the evidence says, and does not.**
- Whole tools from a few large firms were stopped under **either** route (TSMC 2020 imposed; 2050i/2100i allied; 1970i/1980i
  imposed). Fungible parts and components leaked under **either** route (Seagate, Sophgo imposed; Russia coalition both).
  Allied case-by-case licensing passed about 0.9 of the flow. So binding on tools and parts follows the item and the form of
  the control, not who writes it. No source gives an SME-specific leak rate for either route.
- On **servicing**, the route does matter, but through reach, not compliance: the US rule reaches items and US persons; the
  ally's law (if it acted) reaches its own residents and transfers from its territory. Neither reaches the local engineers.
- The route also matters for **timing** (allied rules have come 4 to 15 months after US rules) and for the **costs of
  forcing** (section 4a).

### 3b. The four rows: what the evidence supports

Units: share of the cut that binds. In the `S4281` variant this applies from the lever's start (section 0). The range rule
(CONVENTIONS.md rule 2): narrow, or move a central, only on a primary source or two independent A/B sources on that
parameter's own quantity; a judgement move enters only through the handoff clause (PERT mode, widen-only union, logged).

| Row | Now | Proposed | Why |
|---|---|---|---|
| `scenario.eff.aligned` | 0.2 / 0.7 / 1.0 | **held** | The one allied denial (2050i/2100i, AL-NL-15) and the absence of EUV are already the source of the tool-window rows (`ally.leakage.NL`, `ally.leakage.window_q`). This row is "tools and parts under a countrywide denial policy", which no ally has run. Using the same episode again would double-use one datum on a broader quantity. |
| `scenario.eff.imposed` | 0.2 / 0.7 / 1.0 | **held** | A/B facts point both ways (TSMC, ASML comply on whole items; Seagate, Sophgo leak on fungible items). No SME leak rate exists. The rows stay identical because the evidence does not separate the routes on tools and parts. |
| `scenario.service_denial.aligned` | 0 / 0.5 / 1.0 | **0 / 0.25 / 1.0 as a logged judgement move** (handoff clause: union range unchanged, PERT mode 0.25, grade C/D) | ASML's China service revenue rose every year (AL-NL-14, A); the Dutch ministry discloses no refused licences (AL-NL-13, A); no allied servicing denial on record (AL-NL-18, now C). `derivation_links.csv` l.387 already flags 0.5 as high against B17-040 (0 / 0 / 0.5). Not two independent A/B sources on the quantity itself, so it enters as judgement. Central not 0: an ally that adopts the controls can deny the parts-, software- and data-borne share by regulation (NL, A) or by METI notice (JP, B). High held at 1. |
| `scenario.service_denial.imposed` | 0.2 / 0.8 / 1.0 | **held** | Compliance with an imposed rule: ASML complies with the US-person limits (A, a statement, not a measured share); Seagate's compliance was about 0 for 13 months (A). Nothing narrows it. The double count with `reach.cb.*` (section 0) is fixed by a new row, not by changing this one. |

**Per ally.** The legal reach differs by ally (sections 1a, 1b), but no source gives a number for either. The per-ally
differences already sit in `ally.leakage_ca.NL/.JP`, `NL.service_reach_if_NL_adopts_denial` and `JP.service_reach_if_JP_acts`.
One row per route serves both allies because there is nothing per ally to put in it.

**What this means for the brief's question** ("give them their own sourced ranges so the model can say the route matters"):
the honest answer is that on tools and parts the sources do not let the model say the route matters. It matters through
servicing reach (already in the reach rows), timing (`late_cert`, `impose_lag_q`, `ally.imposed_extra` and the window), and the
costs of forcing, which are outside the model.

---

## 4. What forcing them loses, and why the US needs them

### 4a. Direct costs of forcing (each outside the model)
- **Diplomatic.** The Dutch cabinet opposes the bill's extraterritorial reach and has objected to Congress and the
  administration (AL-NL-11, A); its minister lobbied in Washington in June 2026 (AL-NL-12, B). The Sep 2024 precedent shows
  the Dutch answer to a US imposition: take the item back under Dutch law and license it case by case (AL-NL-16). Forcing the
  allies produced a Dutch rule, but a weaker one than the US rule it replaced.
- **Legal challenge.**
  - Under SA 6691 (scenarios 2 and 3): sec. 6040(h) applies ECRA 1762, so the APA exemption (50 U.S.C. 4821(a); AL-US-10, A)
    covers the rules. Not contested.
  - Under S. 4281 (scenario 1): the bill has no ECRA 1762 clause, so whether its rules are exempt ECRA functions is contested
    (Q8 counsel Q6).
  - A WTO case by an ally against the US would meet GATT XXI. No ally has brought one over export controls (C).
- **EU anti-coercion instrument.** In force since 27 Dec 2023; covers a third country that "seeks to pressure the European
  Union or an EU Member State into making a particular choice"; response measures include export controls (AL-EU-01, A). No
  use against the US is on record. Whether MATCH's pressure on The Hague would qualify is untested (C). The Netherlands can
  ask Brussels for it; Japan has no equivalent.
- **Cooperation on other controls.** In Dec 2024 the US relied on these governments' "authority to control key SME items of
  concern" when it carved them out of the Footnote 5 FDP rule (AL-US-02, A). Every later round of allied tool controls has come
  through allied regulation (section 1). Forcing trades that channel for jurisdiction claims that bind mainly on whole tools
  (section 3a). No source puts a number on the lost cooperation (D).
- **China's retaliation against the ally**, which rises with any servicing denial whichever the route:
  - China threatened Japan with "severe" retaliation over tool curbs and servicing in 2024 (AL-JP-08, B).
  - Nexperia shows China can hit a Dutch firm within days (B17 sec. 7, A).
  - The model's R3 rows carry Japan's 2025-26 retaliation.
- **Money:** in `docs/writeup/v3/ally_cost/` (another agent's file), not repeated here.

### 4b. Why the US needs them (the model, v2 numbers)
Headline in the article is scenario 3 (NDAA as written + RASA) with China putting AI work first (M-mix). Stage B ran that
cell (f06, 2026-11-04; `figures/f06/numbers.json`, `allied_layer`, US rules imposed minus nothing filed):
- **Headline (scenario 3), M-mix:** allied layer 0.0 / 0.6 at years 1-2 and 3.8 at year 4, months of additional compute gap.
- **Same, if China changes nothing (M), a condition beside it:** 1.2 / 5.5 at years 1-2, 14.8 at year 4.
- *(Stage-B fix: the earlier bullets here quoted f06's stage-A stand-in, the NDAA's MATCH section without RASA, as
  "scenario 2": 3.4 at year 4 under M-mix; 1.1 / 4.8 / 12.7 under M. Do not quote those.)*
- **S. 4281 (scenario 1), M:** 0.0 / 0.5 at years 1-2, 7.0 (1.6-12.9) at year 4 (NUMBERS C5, C6; AL-M-01).
- **Lever decomposition (300 draws, year 4, M, S. 4281):** the US alone gives 1.8; the Dutch add 3.7 given the US, the
  Japanese 2.0 (AL-M-02).
- **Why:** the Netherlands is 92.5% of China's lithography imports (B17 sec. 2a, A); Japan is 33% of tool imports other than
  lithography (B12 l.9, A). There is no US substitute for scanners or for most Japanese deposition, etch and track tools.
- **Underclaim.** The model was too pessimistic about China in both backtests, and section 0 point 3 says the imposed route is
  wired at the high end. Read these as upper-leaning.

---

## Verifier points taken (summary)
verify_1: B1 (Sanctiewet hedge, AL-NL-20), B2 (EU-list move sourced, AL-NL-19, AL-EU-02; three amendments; art. 3(1)), B3
(AL-US-02 reattributed), B4 (Japanese proviso and 告示 307, AL-JP-10), B5 (both limbs (A) reach servicing), B6 (software power
dated 2023, no remote-diagnostics claim), B7 (Dutch round 3 pairing C), B8 (Japan 2025 round, AL-JP-11), B9 (4821(a) clause),
B10 (800-plus engineers), B11 (dates; AL-BILL-03 to B; "response measures"; Japanese parts unchecked).
verify_2: H1 (no route split on tools and parts; "aligned binds more" dropped), H2 (no narrowing of `service_denial.imposed`;
new row instead), M1 (`eff.aligned` held), M2 (servicing half added to section 0), M3 (AL-NL-11 reading), M4 (claims split by
ally; Japanese parts C), M5 (AL-NL-18 to C; central move as logged judgement), M6 (per-ally answered in 3b), M7 (Dutch hedge
carried into the bottom line and article), L1-L8.

## Verifier points not taken
- verify_1 B11, NOS as the source for the Dutch lobbying date: date changed to 23 June and NOS noted, but I did not open the NOS
  page myself, so the row stays B on the verifier's search.
- verify_2 H1, "split by item type instead": not proposed as a model change, because the model already splits tools
  (window rows) from parts (`cut_effectiveness.part`).
- verify_2 M5, cite AL-NL-13 as a second primary to make the 0.25 central an A/B move: AL-NL-13 says the ministry discloses no
  refusals, which is not evidence that none occurred, so the move stays judgement.

## Open items
- The Japanese 2023 goods entries (部分品 coverage) and the 外為令別表 use-technology entry for them were not opened.
- The Congressional Record page for SA 6691 sec. 6040 was not found in the saved CR issue (it holds SA 6398, an earlier text).
- EUR-Lex and federalregister.gov refused fetches; those rows are carried from Q8's verified opens or verify_1's govinfo copies.
- The headline cell's allied layer (scenario 3, M-mix, years 1-2) needs a stage-B run.
- Post-election status of sec. 6040 in the lame-duck NDAA: see `docs/writeup/v3/election/`.

---

## For the article
1. The Netherlands can already block new chipmaking tools, their spare parts and the software it sends, by ministerial
   regulation; Japan can block new tools the same way. Both have done so in rounds since 2023, each between 4 and 15 months
   after the US moved. (AL-NL-07/-08/-09/-17, AL-JP-05/-11)
2. Neither country has stopped the servicing of tools already in China, and neither has a law on its books today that reaches
   the engineers who do that work. Japan could bring maintenance know-how under licence by ministerial notice, as it has done
   for arms and nuclear technology, but never for chip tools. (AL-NL-03/-05/-20, AL-JP-04/-10, AL-NL-14)
3. The last time the US imposed its rule on a Dutch machine, The Hague took the machine back under its own law within a year
   and licensed it case by case. (AL-US-01, AL-NL-16, AL-NL-10)
4. US rules have stopped whole machines from big firms and leaked on small, interchangeable parts, whether or not the host
   government joined in; they have never reached the local engineers who keep the tools running. (section 3a)
5. Avoid: any probability that an ally complies, any figure for lost cooperation, and any claim that the allies' own rules
   bind better or worse than imposed US rules.

## For the model (proposals for the MODELER; rows in `params/scenario.csv` format via `derivations.csv`)
1. **No value change** to `scenario.eff.aligned` and `scenario.eff.imposed` (both 0.2 / 0.7 / 1.0). Note text to replace:
   `"Phase 2. Share of an ally's cut on tools and parts that binds. Held equal to scenario.eff.imposed: on tools and parts the
   evidence does not separate the routes (whole tools bind under either: AL-US-03, AL-NL-15; fungible items leak under either:
   AL-US-04, AL-US-05, AL-US-06). No SME-specific rate. Grade C. Review 2026-11-04, docs/writeup/v3/allies/ALLIES.md sec. 3."`
   (same note, mirrored, on `.imposed`).
2. **Judgement move, handoff clause:**
   `scenario.service_denial.aligned,scenario,0,0.25,1,share,y,,"Phase 2. Share of an aligned ally's OEM servicing its own
   licensing denies. Before: 0/0.5/1. Judgement (C/D) under the handoff clause: union range unchanged, PERT mode 0.25. Evidence:
   ASML China service revenue up each year (AL-NL-14, A); no refused licences disclosed (AL-NL-13, A); no allied servicing
   denial on record (AL-NL-18, C); B17-040 0/0/0.5. Not 0: parts, software and data-borne share deniable by regulation (NL,
   AL-NL-06/-08) or METI notice (JP, AL-JP-04/-10)."`
   Effect: only the `S4281` variant and `M-NLimposed-p2`; no headline number moves.
3. **Hold** `scenario.service_denial.imposed` at 0.2 / 0.8 / 1.0, and add to its note: "Seagate compliance about 0 for 13
   months (AL-US-04, A); ASML complies with US-person limits (AL-US-08, A). In the S4281 variant under service_reach: q8 this
   row also counts the reach shortfall that reach.cb.* counts (double count)."
4. **Structural, behind a flag (rule 4, D-HC entry):** to remove the double count, a new row
   `scenario.service_compliance.imposed,scenario,0.2,0.8,1,share,y,,"Share of the legally reached servicing (after reach.cb.*)
   that is actually denied under an imposed US rule. New row; range carried from scenario.service_denial.imposed (D), not
   narrowed: AL-US-04 (A) against AL-US-08 (A)."`, read in place of `service_denial.imposed` when `service_reach: q8`; old
   reading kept as the named variant.
5. **Sensitivity variant for the headline (rule 4, named variant, default off):** apply
   `scenario.service_compliance.imposed` to `service:<L>` on the C-B route in the headline family too (today compliance is 1.0
   from the lever's start, china.py l.345-348). Expected direction: allied layer at years 1-2 down; size unknown until run.
   This is the one route-related change the evidence supports, and it moves the model toward underclaiming.
