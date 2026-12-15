# Interview questions (Q7: China's HBM back end)

These target the gaps that desk research could not close (GAPS_r2 for Teams A, B and C). Each question names who to ask, what number the answer fills, and which model row it changes. Ask for ranges and dates; "planned", "installed" and "running" are different answers.

## A. Throughput and tool counts (fills `hbm_*.N_W0`, `hbm_bond.headroom`)
1. **HBM process engineer at an HBM maker or a TC-bonder applications engineer (Hanmi, ASMPT, Hanwha, SEMES, K&S).**
   - For 8-high and 12-high HBM3/3E, what is the effective die attaches per hour per bonder, for TC-NCF and for MR-MUF placement?
   - How many bonders does a 10k wafer-starts-per-month HBM line need?
   - *Fills:* the UPH input in Q7-A-052/085, today unsourced (D). It moves `hbm_bond.N_W0` between 10 and 150.
2. **Same people, plus a DISCO or Accretech field engineer.**
   - Grinders, temp bonders/debonders and TSV etchers per 10k wpm on an HBM line.
   - Is TSV etch time or TSV Cu-fill time the slowest front-side step?
   - *Fills:* `hbm_thin`, `hbm_tsv` and `hbm_depo` N_W0 (today D).
3. **OSAT equipment lead (Tongfu, JCET, Huatian) or a former Tongfu Nantong engineer.**
   - On the Nantong 高带宽存储芯粒 line, are the five 热压键合机 run as thermocompression bonders (TC-CUF) or as placement heads before mass reflow?
   - Which vendor made them? Is the line accepted (验收) and running at its 3,000 wafers/month design?
   - *Fills:* the bonding mode and vendor (Q7-A-104, C); the line's status (Q7-A-001).

## B. Who supplies and services the tools (fills vendor/lever shares, `hbm.pre_cut.US`, KR lever)
4. **Hanmi or ASMPT China sales / field-service manager, or a Korean equipment-industry analyst (Hana, Merrill).**
   - How many TC bonders were shipped to Chinese customers in 2024, 2025 and 2026, and to whom: CXMT directly, via a distributor, or to Tongfu?
   - Who services them, and from where?
   - *Fills:* the Hanmi-CXMT conflict (Q7-A-090); `hbm_bond` KR share (proposed 0.1 | 0.4 | 0.85, grade D); the customs upper bound of at most 40-190 TCB-equivalents in 2025 (Q7-A-091).
5. **Hanmi / ASMPT / DISCO product-compliance staff, or export-control counsel advising them.**
   - Do your TC bonders and grinders contain US-origin controlled parts, software or ICs?
   - Have you classified them (3B991.b.3 vs EAR99)?
   - *Fills:* whether today's FN5 FDP / zero de minimis hooks already reach these tools at XMC, SwaySure and advanced-node facilities (Q7-B-039..043, Q7-B-053), and whether the bills' US-content limb reaches them without ally action (Q7-B-023..026). That sets the current-law sub-case and the KR lever's timing.
6. **US toolmaker China service manager (Lam, AMAT, KLA).**
   - Since Dec 2024, have US persons serviced tools at CXMT or at Chinese OSAT HBM lines under licence, or stopped?
   - What share of the US-vendor HBM-relevant fleet in China is already without OEM service?
   - *Fills:* `hbm.pre_cut.US` (proposed 0.3 | 0.7 | 1.0, C).

## C. Capacity and headroom (fills `hbm.headroom`, `hbm.growth_q`)
7. **CXMT investor relations, Shanghai Pudong officials, or a SemiAnalysis or TrendForce memory analyst.**
   - Is the Pudong 芯浦天英 HBM packaging plant (2024 plan) built and running? At what capacity in wafers per month, and who owns it? Is it the 'existing Shanghai HBM packaging facility' Reuters describes (Q7-A-098), or a different site?
   - What HBM DRAM wafer starts did CXMT run in 2026Q3?
   - *Fills:* stacking capacity (Q7-A-098/100/103, C/A); W in N_W0; the documented stacking/front-end ratio (Q7-A-054, D).
8. **Same people.**
   - Which constraint currently limits CXMT's HBM output: wafer allocation, front-end die yield, TSV yield, stacking yield, bonder count, or test?
   - *Fills:* the direction and level of `hbm.headroom` and the per-step multipliers. No evidence exists today on which step is tightest.
9. **ChosunBiz reporter (Hwang Min-gyu) or the SemiAnalysis author.**
   - What do "front" and "back" cover in the 30%/70% and 35%/70% yield splits?
   - Why is the headline 25% when 30% × 70% gives 21%?
   - *Fills:* Q7-A-092/095 (C).

## D. Domestic substitutes (fills `A_rel_*`, `alpha_tool`, `qual_lag_q`)
10. **Process-integration or equipment engineer at CXMT, XMC or Tongfu (or an AMEC / NAURA / Hwatsing / KingSemi sales engineer).**
    - Which domestic tools run on HBM lines today (TSV etch, liner, plating, CMP, temp bond, thinning, dicing, bonders, AOI)?
    - What are their throughput and yield relative to the foreign incumbents?
    - *Fills:* the readiness rows in `domestic_substitutes.csv`. No filing names an HBM-line qualification except Hwatsing CMP as a "baseline tool" (Q7-C-027).
11. **Quick / PrecixioNext / Qinghe management.**
    - Has any domestic TC bonder passed qualification on an HBM 8-high line? When, and for which customer type?
    - *Fills:* `hbm_bond.alpha_tool` +1 yr central 0.1 (C) and `qual_lag_q`.
12. **Hwatsing (thinning).**
    - Status of GH300 acceptance for HBM-grade thinning (≤30 µm, TTV), and of the XMC validation.
    - *Fills:* `hbm_thin` +1 yr central 0.3 (verifier-lowered) and the low end of `A_rel_start` (s = 3-8%).
13. **ACM Research / ACM Shanghai.**
    - Since the Entity Listing, which US-origin parts do your Shanghai ECP tools still need?
    - *Fills:* the `tsv_fill` low case (0.2) and ACM's lever assignment.

## E. Consumables (Team A, not pursued in round 2)
14. **Materials buyer at a Chinese OSAT.**
    - Suppliers and stock cover (months) for NCF or underfill, MUF compound, temporary-bond adhesive, grinding wheels and dicing blades on HBM lines.
    - *Fills:* `hbm_thin.wheel_blade.cover_scale` and the stock rows. NCF is Resonac (JP, Q7-A-074), MUF is Namics (JP, Q7-A-071), adhesive is Brewer (US, Q7-A-078) or Phichem small-batch (Q7-C-117).
