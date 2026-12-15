# Definition card: `west.nd_magnet.soften_full_q`
Card written 2026-10-22 from `model/west.py:_sites` (lines 225-241, 389-405, 529-542; batched twin `model/bwest.py` lines 520,
704-711), `configs/toy.yaml` (model flags lines 100-119; `west.sites_p3.soften_delayed`, line 813; `phase6.retaliation` TC) and
`params/west.csv:248-249, 323, 336-341`.

- **What the model does with it.** `nd_magnet` (NdFeB magnets beyond the Dy grades: EC fans, pump and chiller motors) is a site
  input under `west_inputs p3` (default). Under `west_soften_cap supply` and `west_soften_path typed` (defaults) its own row
  replaces `west.soften_full_q`: k quarters into a cut, alpha (supply response), outbidding and spare capacity outside China
  together make up at most the share `clip((k / soften_full_q - d) / (1 - d), 0, 1)` of the Chinese supply the cut takes from
  normal demand after rerouting, with `d = west.soften_delay` (0 | 0.25 | 0.5) because nd_magnet is in `soften_delayed`
  (lines 532-534). Under `west_sub_budget limit` planned diversification (`sub_cover`) counts inside the same limit (the loss is
  read on the Chinese share at the cut date, line 538). Redesign (`design_out`) is outside it (`west_design outside`). From
  `soften_full_q` on there is no cap. Unit: quarters after the cut begins. Current 16 | 28 | 60, copied from
  `west.dy_magnet.soften_full_q`; grade C, judgement (B3-002, B3-001).
- **Effect.** TC (the headline) cuts nd_magnet at `retal.TC.depth` (0.1 | 0.9 | 1). A one-at-a-time probe at central
  (2026-10-22): summed West compute under TC +0.02% at the low end (16), about 0 at the high end; under R4 +2.7% / -2.0%.
- **Observable.** Quarters after a loss of Chinese NdFeB magnet supply at which non-Chinese supply (new or expanded magnet,
  alloy and NdPr metal and oxide capacity, spare capacity at existing makers, and data centres outbidding other buyers) has
  replaced the whole of the lost Chinese supply to normal demand. Proxies: the dated path of non-Chinese sintered NdFeB output
  and capacity after the April and October 2025 controls; non-Chinese rare-earth output after 2010 (USGS 2010-16, the Dy row's
  basis); each plant's decision-to-output time.
- **Denominator.** The Chinese NdFeB supply (direct and embedded) that the cut removes from the West's normal demand, after
  rerouting; the share made up is extra non-Chinese supply over that.
- **As-of.** Recovery paths from 2010 and 2025; projects known at the cut date.
- **Records, most primary first.** Producers' filings with capacity and dates (MP Materials 10-K/8-K, Fort Worth magnets;
  Neo Performance Materials, Narva; VAC/eVAC, South Carolina; Proterial, Shin-Etsu, TDK; Lynas annual reports for NdPr oxide;
  USA Rare Earth, Noveon); USGS Mineral Commodity Summaries; DOE Rare Earth Permanent Magnets deep dive (Feb 2022); customs
  imports of NdFeB magnets by origin (HS 8505.11; US Census, Eurostat, Japan); Sprecher et al. 2017 (peer-reviewed).
- **Known traps.** Heavy rare-earth (Dy/Tb) separation is a different, slower stage than NdPr metal and magnet making. Mine
  output is not magnet output; nameplate is not qualified supply. Time to *first* output is closer to `resp_lag_q`
  (2 | 8 | 16) than to this full time. Magnets for EVs and wind dominate the market and are not data-centre supply.

### For Quinn
- The row's note (shared by every nd_magnet row) says nd_magnet "is cut only in the R4 stress test". Since phase 4 the headline
  TC and TCf cut it at `retal.TC.depth`, so it is in the headline; the note is stale.
- Copied from the Dy row, whose basis is rare-earth *mining and separation* (USGS 2010-16). The nd_magnet resp_lag_q note
  already says light rare earths are less scarce outside China; if magnet making is the binding stage, the Dy evidence
  measures a different, likely slower path.
