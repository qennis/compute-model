# CTS DUV report: does it reproduce, internally and in our model? (research team B)

Brown and Khan (2026), *DUV Immersion Lithography: The Foundation of the US AI Advantage* (CTS; sourcing/CTS_DUV_2026.pdf). A comparison,
not evidence: nothing here changes params/, derivations or the model. Comparison model: phase 8's canonical run p6-66109b1a0114 (the
code at the end of the performance work, outputs identical). Researchers R1 (extraction, re-implementation, Appendix audit) and R2 (our
model on their assumptions, decomposition), each checked by an independent verifier (verification_R1.md, verification_R2.md); the
verifier's corrections are applied.

**Naming.** The forecast the outside reviewer calls "Appendix E" is the report's **Appendix F** (pp.108-121); Appendix E (pp.87-107) is
the installed base. Both are audited.

## 1. Their model (assumptions.csv: 68 assumptions, each quoted and paged; verified against the PDF)
27 of the 68 have a nearest parameter of ours that derives from the report, 18 only an analogue that does not, 23 no counterpart (most
are normalised away in our model). **Of the 10 where our parameter measures the same quantity, none is independent of CTS**: agreement
there is by construction. 63 of our derivations read CTS-derived evidence (27 directly, 32 through other rows, 4 by their reason text);
the "37" in the brief counts only the derivations whose reason text names CTS, and misses 26 (cts_derivations.csv).

## 2. Internal reproduction (cts_reimpl.py, reproduction.md)
- **Appendix D** (Tables 15, 19, 22, 23): all 20 P10/P50/P90 rows reproduce with no fitting (within 2.3% / 3.7% / 1.4%).
- **Appendix F medians** (Table 45, Physical ceiling): within 4.1% (stockpile) and 2.4% (new imports), but only with two choices the text
  does not state: 0.613 H100-eq per 910C-equivalent (the text implies 0.809: with it every Chinese output is 32% too high) and a ramp
  shape to "mature" (a fit).
- **Does not reproduce or is inconsistent:** the P10-P90 spreads (ours 22-43% narrower in logs); every "Total" is the sum of component
  quantiles, not the quantile of the sum, and so is the headline 87 / 153 / 321 (p.108), which therefore cannot be conditional on the
  indigenous case the text attaches to it; Table 47's 2028 Diminished value (50 published, the stated rule gives 55); the Mobilization and
  Baseline AI-share paths are nowhere derived; the published Baseline raises the AI share 6.0x from 2027 to 2035 where its stated rule
  gives 7.2x; equations are images missing from the text; the reference chip switches from the 910C to the Ascend 950.

## 3. The reviewer's three flags, tested
- **A single GPU performance-scaling factor:** it alone moves 2035 outputs by 0.74x-1.49x (0-8% a year), but in our model it moves the
  ban's *ratio* not at all and the delay by 1.6-2.9 months (Shapley, below): it matters for levels, not for the policy's effect.
- **Appendix F's forecasting assumptions** (appendixE_audit.md, 24 rows against our evidence database): 5 supported, 7 contradicted, 12
  unsupported. Supported: near-term inputs (the installed base, 2026 imports, ASML capacity to 2028, the indigenous ramp). Contradicted:
  the single performance factor, the 910C as the only reference chip, new tools entering advanced fabs at the fleet share, a 70% China
  share for ten years, new tools productive at once, lithography as the only constraint, logic and HBM balanced. Convergence by 2031 is
  their largest forecasting lever (no convergence: the 2035 ceiling falls to 0.28x).
- **No effect of a service cutoff:** confirmed by construction (p.121). In our model it is the largest single block (below).

## 4. Our model on their assumptions, and the gap (measure_mapping.md, decomposition.csv; runs registered with role `comparison`)
Their outcome is a flow (M H100e a year of litho-bounded fab output in 2035); ours a delay. Mapped: fab output in 2035 with and without a
Dutch-lever import ban at 2027Q1 (stylised: no leakage, lag, West or retaliation). On their assumptions our model gives **32.2 vs their
33** (banned) and **113.6 vs 93** (no ban), but these absolute figures are circular (the unit is calibrated on their 2027 output); what
tests our structure is the **ratio, 0.289 vs 0.355**, and the **delay, 60 vs 55 months**. The no-ban gap (+22%) is the report's own 6.0x vs
7.2x inconsistency. "All theirs" still contains three pieces of our model; with them at their old rules the ratio is 0.256.

**Shapley decomposition**, all theirs -> all ours, 8 blocks, 256 configurations x 1,000 draws, medians (full-priority reallocation):

| block | ratio banned/no-ban (0.289 -> 0.149) | installed-compute delay at 28 q (23.5 -> 17.0 months) |
|---|---|---|
| servicing and spares denial | **-0.513** | **+26.7** |
| reallocation | +0.227 | -22.7 |
| tools (fleet, imports, allocation) | +0.125 | -6.6 |
| complementary bottlenecks | +0.022 | -3.2 |
| performance factor | 0.000 | +1.6 |
| non-fab streams; stock definition | 0; 0 | -2.2; -0.2 |
| conversion level | 0 | 0 |

**Servicing denial is the largest single difference**, negative in every draw, and reallocation offsets about half of it; without
reallocation (our headline reading) servicing is -0.30 on the ratio and +31 months on the delay. Caveats: both blocks rest on parameters
whose derivations cite CTS; 9.2% of all-ours draws (30.6% without reallocation) have censored 2035 delays (lower bounds).

## 5. What their structure does better (appendixE_audit.md)
An absolute physical chain in H100-eq a year; explicit tool types with a logic/HBM split; an import scenario space tied to ASML's
capacity; a Shapley split of output by source. Our model is relative to China's own baseline and normalises these away.

## 6. For Quinn
- **Possible double count in our model (a question, not a finding):** litho.N_W0 includes the late-2026 imports while the import
  qualification pipeline (import_qual) releases imports in transit at t=0; the ban path may count them twice (~3.5 M H100e a year in this
  comparison). Taken up in phase 8b.
- **proposals.csv:** none. No model change is proposed from this comparison.

**After phase 8b: the service-cutoff finding shrinks by about three quarters and is no longer the largest block.** All 256
configurations rerun on phase 8b's model (runs/duvi-8b-decomp-1000, role comparison; same 1,000 draws and seed; decomposition_8b.csv;
phase 8's rules replayed on five configurations reproduce duvi-r2 to 3e-4). "Theirs" still has no servicing denial (p.121); "ours" is
now the Q8 reach. SERVICE's Shapley value, median, before -> after: ratio banned/no-ban **-0.513 -> -0.095** with full-priority
reallocation, **-0.30 -> -0.125** without; installed-compute delay at 28 q **+26.7 -> +5.9 months** with, **+31.3 -> +9.8** without
(means: -0.49 -> -0.14 on the ratio, +27.3 -> +6.6 months). It is still negative in every draw. With reallocation, REALLOC (+0.46) and
TOOLS (+0.32) are now larger. Censoring of all-ours 2035 delays falls from 9.2% to 0% (30.6% to 1.4% without reallocation). Why: the
Q8 reach factor (model.service_reach q8, model/reach.py). The stylised ban is a certified, no-leak Dutch lever, so its servicing reads
the ally's-own-law column. That column applies only the bill's increment over today's coverage, and only on ASML's home staff and
its China subsidiaries' staff. The factor's median is 0.23 (5-95%: 0.11-0.39), so about a quarter of the servicing denial phase 8
applied now bites. The other two 8b switches do not move this block. cert_scenario acts only on mirror-family levers (with leak:NL),
which this ban is not. FIX-046 (import_backlog once) moves all-theirs instead: ratio 0.289 -> 0.267, delay at 28 q 23.5 -> 24.5
months. That answers the double count asked in section 6: the probe gave 0.256 with arrival. With full reallocation the ban now
leaves 2035 fab output unchanged in 53.5% of all-ours draws: the all-ours ratio median is 1.000 (mean 0.85), and the median
Shapley values sit on that mass point, so the means are the safer reading. If the US imposes 3(c)(3) on the Dutch tools (the cb
column, as C-B-fast does after its rule date; runs/duvi-8b-decomp-1000-cb, factor median 0.33), SERVICE is -0.129 / +7.5 months with
reallocation and -0.152 / +12.2 without. The comparison's verdict on the reviewer's third flag stands: the report has no service
cutoff, and in our model one is a real, all-draws-negative effect. But in our 8b model it is a mid-sized block, not the dominant one.
