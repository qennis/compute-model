# Definition card: `west.electronics.dc_share`
Card written 2026-10-22 from `model/west.py:_sites` (lines 183-185, 314-319, 512-526; batched twin `model/bwest.py` lines 556-557,
701), `configs/toy.yaml` (`west_outbid_form: cut`, line 85; `phase6.retaliation` TC/TCf/R4) and `params/west.csv:85`.

- **What the model does with it.** `others = (1 - dc_share) / dc_share` is other buyers' supply per unit of data centres'
  supply of the input (line 512). Under `west_outbid_form cut` (default) data centres get back the share `outbid`
  (0 | 0.3 | 1, after `outbid_lag_q` if that flag is on) of their own lost supply, but never more than other buyers still
  receive: `met = normal x (keep + outbid x min(1 - keep, others x keep))` (line 526). So dc_share caps outbidding only when
  `keep < dc_share`, i.e. a deep loss with data centres a large part of the market. It also caps the priority channel under
  `west_slack` (off). Unit: share of the input's whole market. Current 0.1 | 0.3 | 0.6, placeholder, no source.
- **Acts only where electronics is cut or loses node supply.** With no cut on electronics `keep = 1` and the row drops out.
  No retaliation set of the decision pairs (TC, TCf, R0) names `electronics`, and the node channel needs a direct cut, so in the
  headline it does nothing in any draw. A one-at-a-time probe at central (2026-10-22) moved summed West compute by exactly 0 in
  the baseline, TC, TCf and R4.
- **Observable.** Data centres' share (Western AI and other data-centre builds, new and replacement) of the supply of the same
  items that other buyers draw on: server-grade printed circuit boards and laminate, MLCCs, server power supplies, in the
  same physical units, in the market a Western builder buys from.
- **Denominator.** Total consumption of those items in that market (all end uses: phones, PCs, autos, industrial, telecom,
  servers), by value only if the mix by value matches the mix by unit.
- **As-of.** 2026-2027 (the cut date); data centres' share is rising.
- **Records, most primary first.** MLCC and passive makers' investor materials with end-market splits (Murata, TDK, Taiyo Yuden,
  Samsung Electro-Mechanics, Yageo); PCB makers' revenue by application (TTM, Gold Circuit, Unimicron annual reports); PSU makers
  (Delta, Lite-On) segment reporting; Prismark and IPC market reports by end market (secondary).
- **Known traps.** "Server" share includes non-AI and China-bound servers; a share of revenue overstates a share of units for
  high-value AI boards. High-layer-count AI boards and HVLP/T-glass laminate are a tight separate market from ordinary boards
  (`spare_china` note): one share for the mix hides that. Electronics in power gear (transformers, switchgear) is a different
  buyer group.

### For Quinn
- Inert in every decision pair, and not in any copula group: its value of information (rank 63, the policy decision only; the
  claims decision is below its noise floor) has no channel in the model and is most likely estimator noise above the floor by
  chance among ~970 parameters. Worth a check of the permutation floor before any research here.
- One share for boards, laminate, MLCCs and power supplies mixes markets where data centres are a small buyer (MLCCs) with
  ones where they dominate (high-layer AI boards).
