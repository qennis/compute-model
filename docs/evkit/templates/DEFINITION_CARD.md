# Definition card: `<param id>`

Written before any search for a parameter that `evkit preflight` flags (placeholder, counterfactual, model-internal).
Claude Code fills it from the model code (`grep -rn "<param id>" model/`) and the parameter's note; Quinn reviews cards
for the parameters that matter most. The verifier sees the card (never the range).

- **What the model does with it** (one or two sentences, from the code): e.g. "`west.goes.supply_own`
  (model/west.py, west_supply = own|own_net|own_gate): the input's supply capacity from every origin divided by
  baseline demand; below 1 the input is short before any cut. The Chinese share of spare capacity is a separate row
  (`west.goes.spare_china`). So an import-reliance share does not measure it; a shortage or lead-time record does."
- **Observable**: the quantity a record could state, with unit, population, geography and period.
  If the parameter is counterfactual (a design-out share after a cut, a substitution date), name the observable
  proxies instead (announced capacity and its dates, qualification times, past substitution episodes) and how each
  maps onto the parameter.
- **Denominator** (for shares and ratios), stated exactly.
- **As-of**: the date the value should refer to.
- **Records that would measure it**, most primary first (filings, statistics, customs data, procurement notices,
  standards, patents), and where they are.
- **Known traps**: look-alike quantities that are not this one (e.g. "transformer import share" vs "electrical-steel
  supply"; "data-centre share of electricity" vs "data-centre share of steel demand").
