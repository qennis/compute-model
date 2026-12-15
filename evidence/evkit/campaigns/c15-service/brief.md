# Campaign brief: service fade and parts substitution at China's AI fabs (c15-service)

Chosen by the lead after block SB (docs/hillclimb/readings/SB.md): in both historical replays (SMIC 2023-25, YMTC 2022-26) the
model's loss deepens through the OEM service fade and parts depletion, while the record shows recovery; together these channels
carry about 5 months of the headline's 10.5. Rows (values in params/; derivations in evidence/tables/derivations.csv):

- `service.etch.cover`: share of the etch fleet that Chinese and third-party servicers can cover without the OEM, at the cut
  (0.2 | 0.8 | 1, grade C). Observable: third-party and domestic servicing of Lam/AMAT/TEL etch tools at Chinese fabs since the
  October 2022 US-person rule (firms, contracts, headcount, statements of coverage).
- `svc.etch.chamber.drift_q` and the svc.scanner_q1.*.drift_q rows (grade D; "no measured drift rate exists"): share of a subsystem's
  contribution lost per quarter without OEM service. Observable: reports of yield or uptime loss at SMIC/YMTC/CXMT attributed to the
  loss of US service, with dates; utilisation and yield disclosures 2023-2026.
- `etch.rf_gen.delta_q` (2 | 4 | 10 q) and `etch.rf_gen.alpha` (0.05 | 0.3 | 1): lag and share of the RF-generator import shortfall
  replaced by domestic supply. Observable: 恒运昌 (Hengyunchang) STAR-market IPO prospectus and replies (domestic share of RF
  generators at Chinese fabs, qualification times, customers), 英杰电气, 北方华创's in-house RF; certification times.
- `litho.light_src.delta_q` (2 | 6 | 16 q) and `litho.light_src.cover_scale` (0.1 | 1 | 3): lag of a domestic substitute for
  scanner light-source parts and months of spares. Observable: 科益虹源 (RSLaser) ArF light-source shipments and qualification,
  Cymer service in China after 2023, spare-parts stockpiling reports.
- `litho.gen_spares.cover_scale` (0.1 | 1 | 3): scanner general spares cover. Observable: stockpiling reports 2023-2025 (customs
  imports of scanner parts HS 8486.90 to China; company statements).
Earlier campaigns c2-process, c3-scanner, c8-stock and c11-domcons touched some of these: read their notes and ledgers first.
