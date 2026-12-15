# Definition card (redacted for the verifier): `etch.rf_gen.delta_q`

- **Definition.** The lag, in quarters, between the start of a cut on imported RF generators (the US-made generators in China's etch tools; the part's import shortfall begins when the cut takes effect) and the arrival of extra domestic supply replacing that shortfall at China's fabs.
- **What the model does with it.** model/china.py (parts): domestic supply rises by alpha x the import shortfall, lagged by this many quarters from the shortfall (a_path = base + alpha x lagged(shortfall, delta_q)). Clock: from the cut's start (the shortfall), not from a supplier's first sample. Population: replacement generators for the installed etch fleet at China's fabs. Unit: quarters (days / 91.25; the verifier's unit factors are those evkit allows).
- Current values are withheld from the verifier.
