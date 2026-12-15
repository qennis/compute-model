# Q6 summary: non-fab compute flows into China (verified 2026-10-15)

**Scope.** Forward flows of compute China gets from outside its own fabs: rented abroad, licensed imports, smuggling. 111 candidates checked by re-opening every source in Chrome: **93 accepted, 9 corrected, 9 rejected** (8 duplicates or relays of an opened original, 1 not found); **6 added** (3 claims, 3 derivations). Units: x = multiple of domestic output per quarter (0.30M H100e).

## What is known, by grade
**A (primary, opened).** Nvidia: Hopper to China under 1% of Data Center revenue in the July 2026 quarter; Q3 FY27 guide assumes no China Data Center compute; sales "restricted by the PRC government"; $0.4bn H200 charge. AMD: MI308 China revenue ~$390M (Q4 2025), ~$100M guided (Q1 2026); MI325 imports still unknown (Jun 2026). Tencent: FCF -RMB 13.8bn, RMB 37.6bn excluding compute prepayments (Q2 2026). BIS 31 May 2026 guidance: licence test on Chinese-HQ buyers anywhere; installed systems run "until further notice"; no mention of cloud or leasing. RASA: House passed 369-22 (12 Jan 2026), Senate committee since; both texts act only after a Secretary determination of serious risk. Chip Security Act: ordered reported 42-0, not passed; 180 days after enactment. DOJ cases (six releases). UN Comtrade: China's HS 847150 imports from Taiwan $4.7bn (2024) to $10.7bn (2025); Malaysia $1.9bn to $2.4bn. Huawei roadmap: 960DT Q1 2027, 960PR Q3 2027, 970 2028, 980 2029; >1,000 910C supernodes deployed.

**B.** Epoch site estimates: DayOne Nusajaya 584k and Kempas 481k H100e (Oct 2026), Bridge MY06 221k; Epoch smuggling 480k H100e in 2025 (189k-1.3M); Malaysia route -80% after the July 2025 permit; Taiwan B300 case 56 of 130 servers seized; Tencent says leased compute is first for training Hunyuan.

**C/D.** SemiAnalysis: overseas leased capacity doubles 2026-29 to ~4 GW (excludes Western-cloud rentals). Tencent-Oracle lease ~100k chips, ~$7bn, 5 years (FT, one story). ~20k H200 delivered by mid-Aug 2026 (FT). B300 grey price ~4M to ~7M yuan (Reuters). All growth rates and probabilities are judgement (D).

## Proposed rates (detail in `model_handoff.md`, `flows.csv`)
- **Rented:** additions 0.3 / 0.65 / 1.3M H100e a year entering 2027, share **0.25 / 0.55 / 1.1**; growth to 2027 **-0.05 / 0.03 / 0.10** a quarter, 2028-34 **-0.10 / 0 / 0.08**. Reach today **0 / 0.05 / 0.2**; with a remote-access rule **0.2 / 0.5 / 0.85**, P(rule by end-2027) **0.03 / 0.10 / 0.25**, 2-8 quarters from enactment to effect. Most revocable stream in law, least revoked in practice.
- **Licensed:** two states. Ration **0.005 / 0.03 / 0.07**; fill **0.1 / 0.4 / 0.83** until a cumulative cap of **0.4 / 0.85 / 1.0M H100e**, then zero; `fill_prob` **0.03 / 0.12 / 0.3**; reach 0.9-1.0 within a quarter.
- **Smuggled:** level **0.10 / 0.30 / 0.80**; growth to 2027 **-0.10 / -0.02 / 0.06**, 2028-34 **-0.12 / -0.02 / 0.08**; reach **0.15 / 0.30 / 0.55**.
- **Concessions:** licensed add under rationing **0 / 0.02 / 0.07**; rented and smuggled show no direct response to any concession.

## Corrections that matter
- Nvidia's $7.88bn China-HQ revenue: the $0.68bn non-Edge floor can be met by Hopper shipments alone, so it does not show offshore Data Center sales (Q6-2-011).
- H200 arrived in one quarter, not spread over two; the ration rate is 0.0-0.07, central 0.03 (Q6-2-038).
- Fill probability: the third gate double-counted Beijing's reasons; 0.15 before rounding (Q6-2-040).
- Moonshot's 20,000 Alibaba GPUs have no reported location; not counted as offshore (Q6-1-017).
- Epoch's ByteDance tenant tags sit in the chip file only; the site table leaves owner and user blank (Q6-1-009/010).

## Biggest uncertainties
1. Rented additions: 2026 Epoch ramp (1.06M/yr) vs SemiAnalysis conversion (0.33-0.80M/yr); whether the Johor ramp repeats in 2027.
2. Whether offshore capacity trains frontier models (no measurement).
3. Any 2026 smuggling volume; where the Malaysia flow went.
4. Whether Beijing lifts the NDRC gate (the licensed state switch) and whether a remote-access rule passes; both are judgement.
5. Overlaps: Megaspeed (rented vs smuggled), Oracle Batam vs Tencent-Oracle, offshore stock vs Q4's starting stock.
