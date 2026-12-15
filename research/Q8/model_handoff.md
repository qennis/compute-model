# Q8 model handoff: certification, servicing reach, timing, BIS response

These are proposals only. The model and the Q5 files are unchanged. Readings are labelled plain text, interpretation or contested. Numbers labelled "judgement" are grade C unless stated otherwise. Claim IDs refer to `claims.csv`.

## 1. Certification: model it as a reported scenario, not a probability

**Proposal.** Replace any per-country P(certification) with a scenario switch that is reported side by side. Do not draw it.

**Why.**
1. **The outcome is chosen, not determined by ally law.** Sec. 3(c)(2) makes some certification mandatory ("shall jointly certify ... either (A) ... or (B)"). Which limb is filed turns on two things the text does not settle:
   - "same practical effect", which is undefined (Q8-R1-011) and contested (counsel Q1);
   - the (B)(ii) and (B)(iv) findings, which the certifiers make about themselves ("continued delay would materially undermine the national security").
2. **Ally legal capacity does not settle it.** On formal match, neither NL nor JP meets (A) today (`cert_feasibility.csv`). On the broad-equivalence reading, both can be certified lawfully. Capacity data cannot move the answer between those readings.
3. **There is no base rate.** No precedent exists for a statutory alignment certification of this kind. A probability would be a prior dressed as evidence, and the brief rules out priors.

**Scenarios (per ally; NL and JP can differ).**

| ID | Filed | Allied layer in the model | US-tool layer (3(c)(1)) | Textual basis |
|---|---|---|---|---|
| C-A | (A) | Ally's own controls only. No US backstop on allied tools. No (e)(2) reimposition | on | broad equivalence (contested) |
| C-B-fast | (B) | (c)(3) rules effective about 9 months after enactment (range 5–10) | on | prompt-issuance reading |
| C-B-slow | (B) | (c)(3) rules effective at 12–24 months, or a narrow "essential components" version | on | no-date reading; undefined "essential components" |
| C-B-partial | (B), then (e)(1) "modify" | (c)(3) layer later scaled back to the ally's level ("may"; undated) | on | (B)(i) reading 2 + (e)(1) |
| C-none | nothing (joint disagreement or inaction) | none | on | no consequence stated |

If the model needs a single run, use C-B-fast and C-A as the two bounding cases. Report C-none, because it is lawful-in-effect: the duty is breached but no remedy is stated. If a weighting is ever imposed, it should be labelled judgement grade D and kept out of the central estimate.

**Country list.** "Allied supplier country" means "any country that-- (A) is not a country of concern; and (B) is engaged in the production of covered semiconductor manufacturing equipment" (3(g)(2)).
- Read literally, the definition includes component producers beyond NL and JP (for example Korea, Taiwan, Germany) and even the US.
- Korea and Taiwan are not in Supp. No. 4 to part 742 (verified, Q8-V-003), so their exporters already lack the FDP licence exclusion.
- **Proposal:** carry NL and JP explicitly and add a "rest-of-allies" switch (default: as NL scenario). Do not assume the certification workload is two countries.

## 2. Share of servicing the bill reaches, by category

**Definition.** The "reach factor" is the fraction of that category's servicing of covered tools in China that would fall under a licence requirement with a denial policy once the bill's rules are in force. It averages over the contested readings: Readings A/B/C on the licence holder, J1/J2 on "also subject to the jurisdiction", and the existing-fab carve-out. All values are judgement, grade C. Headcount weights per category are not researched here and should come from the servicing-market parameter file.

| Category | Current EAR | Bill: US-produced tools (compelled, 3(c)(1)) | Bill: allied tools, only in C-B scenarios (3(c)(3)) | Allied tools in C-A / C-none |
|---|---|---|---|---|
| US persons (US firms) | Non-EAR tools: only at Chinese-HQ advanced fabs (744.6(c)(2)(i), (d)(5); verifier correction to R2). EAR tools: items only. 0.3 / 0.5 / 0.7 | **0.85 / 0.95 / 1.0** (low = carve-out read loosely) | 0.6 / 0.85 / 1.0 | as current |
| US natural persons at A:5 firms | 0 (exempt, 744.6(d)(4)(i)) | 0 / 0.3 / 1.0 (only if BIS drops (d)(4) or Reading A/C) | 0 / 0.3 / 1.0 | 0 |
| Non-US staff of US firms | items only: 0.2 / 0.4 / 0.6 | **0.3 / 0.7 / 1.0** (B / A–C) | n/a | — |
| Dutch/Japanese staff of ASML/TEL | items/FDP only; Supp. 4 licence exclusion: 0.05 / 0.15 / 0.3 | n/a | **0.1 / 0.4 / 0.9** | NL: data-borne servicing licensable but case by case; on-site labour 0. JP residents: 0 until a Cabinet Order |
| Chinese staff of foreign toolmakers' China subsidiaries | 0.05 / 0.15 / 0.3 | as US-firm row | **0.1 / 0.35 / 0.85** | NL/JP law: parts and know-how flows only; JP non-residents outside Art 25(6) |
| Chinese third-party servicers | 0.05 / 0.15 / 0.3 | 0.2 / 0.5 / 0.9 | **0.05 / 0.25 / 0.7** | ~0 beyond items |
| Remote and software servicing using US-origin software | 0.6 / 0.8 / 0.95 | 0.8 / 0.95 / 1.0 | 0.8 / 0.95 / 1.0 | as current |
| Any servicer at grandfathered foreign-owned fabs | low (744.6 does not apply) | **0 / 0.5 / 1.0 (contested carve-out; counsel Q3)** | 0 / 0.2 / 0.6 ((c)(3)(B) reaches covered facilities only) | — |

**NL split (ally law, today, case by case, no denial policy).**
- Licensable without new law: remote, software, firmware and technology servicing (3D806–809, 3E806–808 "gebruik", with the EU "use" definition covering maintenance and repair), and spare and upgrade parts (Art 1; 3B801.f.7).
- Needs an Act of Parliament or an EU act: on-site labour carrying nothing listed.
- Proposed `NL.service_reach_if_NL_adopts_denial`: 0.3 / 0.5 / 0.7. This is the data- and parts-borne share (judgement).

**JP split.** Resident servicers could be covered by a Cabinet Order under Art 25(6). Non-resident local staff are outside it. Proposed `JP.service_reach_if_JP_acts`: 0.2 / 0.4 / 0.6 (grade C; Japanese text not opened).

**Effect on Q5.** Q5 assumed "the servicing ban bites broadly". That holds for the policy on US-produced tools, where a denial policy is fixed by statute. It overstates reach in three places:
- allied tools outside C-B scenarios;
- non-US servicers under Reading B;
- grandfathered foreign-owned fabs, if the carve-out is read loosely.

## 3. Timing parameters (months from enactment to effect)

| Parameter | Low / central / high | Basis |
|---|---|---|
| `t.us_rule` (3(c)(1)) | **4.9 / 6 / 12** | Day 150 is plain text. BIS release-to-effective lag for the SME rules was 0–31 days and compliance delays ran up to +29 days (verified FR; Q8-V-009). High covers late issuance (no remedy) and phased compliance. Tail: TGL-style carve-outs (~25.5 months for US/A:5/A:6 producers in 2023) for named classes only. |
| `t.cert` | 4.9 / 5.5 / 7.9 | 150 days, plus a one-time 90-day waiver for the certification only. |
| `t.allied_rule` given (B) | **4.9 / 9 / 24** | No date (plain text). The prompt-issuance reading caps high at about 10. The 24 is a judgement cap, not a legal one. |
| `t.NL_measure` given NL acts | 3 / 7 / 18 | 2023 precedent: 177 days from the 8 Mar 2023 Kamerbrief to entry into force (primary verified). High = statute needed for on-site servicing. |
| `t.JP_measure` given JP acts | 4 / 6 / 12 | 2023: about 114 days (effective date verified via eCFR; announcement grade C). 2025 catch-all: 183 days. |
| APA overlay | +0 / +0 / +1 | Even if the APA applies, 553(a)(1) foreign-affairs exemption and good cause are available. |

Mapping to existing rows:
- `fold.cert_extra_q` 0 / 1 / 4 (Q5): **confirm** the low and central values (one 90-day waiver = 1 q, certification only).
- Separately, add `t.allied_rule` as a lag after certification: 0 / 1.3 / 6.3 q from day 150. This is not part of the certification delay.

## 4. BIS-response scenarios after (B) (see `bis_discretion.md`)

- **R-direct.** Direct jurisdiction over allied covered SME (FDP or zero de minimis), plus a servicing licence binding any servicer (Reading A/C).
- **R-component.** "Indirectly restricting the end-use of essential components" with a narrow component list. Item by item in substance. Servicing is reached through items (Reading B).
- **R-slow.** Rules issued late or with phased compliance (`t.allied_rule` high).
- **R-modify.** (B), then (e)(1) modification to the ally's level (partial world).

Suggested coupling: R-component with servicing reach at the low end of the allied column; R-direct with the high end.

## 5. Q5 `legal_ceiling.csv`: rows superseded or confirmed

| Q5 row | Verdict | Note |
|---|---|---|
| 1 S4281 goods: US-origin | **Confirmed** (mandatory, 150 days, no waiver of (c)(1)); **litigation-risk text superseded in part** | Q5 says "ECRA sec. 1762 (50 USC 4821(a)) takes MATCH functions out of APA review". For S. 4281 that is **interpretation (contested)**. S. 4281 alone among the four texts has no 1762 clause (verified). Counsel Q6. |
| 2 S4281 goods: allied via US rules | **Superseded** | Replace the ceiling framing with the scenarios in section 1. Q5's premise that "both lack a servicing rule" is wrong for NL (parts, software and technology servicing are licensable today) and partly wrong for JP. (c)(3) is opt-in through a (B) self-finding. |
| 3 S4281 servicing | **Confirmed as to policy** for US-produced tools ("policy of denying" is fixed). **Superseded as to reach** | Use the section 2 reach factors. The lawful-ceiling 0.05 applies to the review standard, not to how much servicing is covered. Carve-out contested (counsel Q3). |
| 4 S4281 certification timing | **Confirmed** (90-day waiver, certification only); **refined** | (c)(3) has no date: two readings. APA adds ≤1 month. Use section 3. |
| 5 S4281 certification revocation | **Confirmed** | (e)(2) applies only after an (e)(1) termination or modification, so it cannot catch an (A)-certified ally (plain text). |
| 6 S4281 licensing for existing fabs | **Superseded in part** | Whether the carve-out excludes servicing at grandfathered fabs is contested. Q5 treats the carve-out as settled. |
| 7 S4281 other | **Confirmed** | Exceptions power (4813(a)(14), verified) vs a specific mandate: two readings. |
| 9 SA6691 allied; 16 HSUB allied; 23 HR8170 allied | **Confirmed as vehicle contrasts** | HR8170 and HSUB extension is default-on. SA 6691 allied rules are dated to the certification. |
| 10, 17, 24 servicing (other texts) | **Confirmed** | HSUB: licence only, no denial policy. SA 6691: carve-out includes servicing. HR8170: "all servicing". |
| 8, 11–15, 18–22, 25–28 | Not re-examined | No Q8 finding bears on them. |
