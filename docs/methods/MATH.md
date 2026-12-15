# MATCH: model mathematics (technical notes for the methods section)

Canonical run `runs/p6-4199c1bd08bb`. Read from `model/*.py`; code wins over docs (disagreements: section 12).
Order: 0-4 core, draws, clocks, scenarios; 5 China A (cut machinery, certification, reach, tool groups, servicing, yields, parts, HBM chain helpers); 6 China B (setup and quarterly loop, streams, stock, compute; **6.5 near_need**, **6.11a the IFR rule**); 7 West; 8 retaliation (West inputs); 9 the metric; 10 outputs; 11 batch layer; 12 code vs docs (re-verified); **13 the retaliation dollar step (pipeline/retal/)**; 14 changes since the draft of 2026-11-16.

## 0. Conventions used in these notes

- Code is the repo at `/Users/q/Projects/MATCH` as of the canonical run `runs/p6-4199c1bd08bb` (commit 6c63bae8, clean tree, per `evidence/tables/runs.csv:205`). All line numbers refer to commit d41bc8fd (2026-11-17), whose `model/`, `configs/`, `params/`, `params_retal/` and `pipeline/retal/` are identical to 6c63bae8. Exception (mini integration, 18 Nov 2026): explicit `file.py:N` cites to the files the integration changed (model/china, bchina, core, west, bwest, sides, cert, phase2, scenarios, bseries; pipeline/retal/dollar, params, stockout) are remapped to the integrated code; bare line numbers that follow such a cite (e.g. "(1643-1740)", `[b:...]`) are not yet remapped.
- Two implementations exist for each block: the per-draw reference (`model/china.py`, `model/west.py`) and the batch twin used by the canonical run (`model/bchina.py` + `model/bchina_jit.py`, `model/bwest.py`; `model/bseries.py` for the delay layer). The batch twin computes the same thing; `model/batch.py:1-9` states it and `tests/test_batch_*.py` check it draw by draw, leaf by leaf. Equations below cite the per-draw code first and give the batch location where useful.
- Notation: $t$ = step index ($t=0$ is 2027Q1); $\Delta t$ = `grid.dt_q` = 1 quarter (canonical); $y_t$ = decimal year at the start of step $t$; $p[\cdot]$ = a parameter row (name in `code font`); $\mathbb{1}[\cdot]$ indicator. Superscript $0$ = baseline (no-policy) run, $S$ = scenario run.
- "Canonical value" = the value in `runs/p6-4199c1bd08bb/config.yaml` (the frozen copy of `configs/toy.yaml` the run used). A flag missing from a config reads the default the code's `.get(flag, default)` gives (usually "the rule before"); the canonical config sets every flag explicitly.

## 1. Execution order (model/run.py)

Canonical command (evidence/tables/runs.csv:205):
`python -m model.run --steps audit,p6,p6robust,p6sens,p8bheadline,p8bcounsel,hcdepth,hcheld --run-id p6-4199c1bd08bb`
(run by `workflow/Snakefile:211-229` as two jobs: `CANON_FIRST` then `CANON_REST --continue`).

| # | Step | Code | What it does |
|---|---|---|---|
| 0 | load | model/run.py:390-428 | read config; `--set`; `variant_cfg` (model/scenarios.py:41-46) merges a named variant's model flags; parameter table = all `params/*.csv` (model/core.py:23-31) with config `overrides` (model/core.py:34-40); grid (model/core.py:479-487) |
| 1 | audit | model/run.py:513-519; model/scenarios.py:379-416 | RANGE_AUDIT.csv: every ranged row, grade, width check, regime span |
| 2 | p6 | model/run.py:621-623; model/p6out.py:78-98 | 6 slices (`setup_p` ∈ {low, central, high} × `smic_op` ∈ {defect, litho}; model/p6out.py:17-18) each running phase-5 tables (model/p5out.py) on the phase6 pairs, plus the chain steps (`phase6.chain`) |
| 3 | p6robust | model/run.py:625-632, 721-762 | every (bottleneck rule ∈ {min, ces, yield}) × (spec ∈ phase6.specs, 168 in ROBUSTNESS.csv) on the same draws; claim shares; verdicts (model/verdicts.py) |
| 4 | p6sens | model/run.py:634-654 | Morris then Sobol on phase6 scalars (model/phase2.py:650-717) |
| 5 | p8bheadline | model/run.py:668-670; model/p8bout.py | S.4281 pair under 5 certification scenarios × BIS responses (model/reach.py:239) |
| 6 | p8bcounsel | model/run.py:672-674; model/p8bout.py | counsel readings Q1-Q12 |
| 7 | hcdepth | model/run.py:677-679; model/depthslices.py | headline at held `retal.TC.depth` |
| 8 | hcheld | model/run.py:681-683; model/heldslices.py | headline with one row held |

Inside every step the unit of work is `phase2.series` (per draw; model/phase2.py:223-296) or `bseries.series` (batch; model/bseries.py:330-398): for one parameter vector, run the China baseline and the West baseline, then each allied text against the China baseline and each retaliation text against the West baseline (model/phase2.py:193-207), then compute delays (section 9).

## 2. Parameters and draws (model/core.py)

### 2.1 Parameter table
- Rows: `param, block, value_low, value_central, value_high, unit, placeholder, ledger_id, note` (model/core.py:19-20). Canonical: 1,438 rows (`runs/p6-4199c1bd08bb/params_used.csv`), 1,187 with a range (PARAMS_APPENDIX.csv).
- A row is *ranged* iff low < high after a missing bound is set to the central (model/core.py:50-66).
- `values(table)` gives centrals (model/core.py:377-404) and attaches `p["_rows"]` = (low, central, high) for `*.drift_q`, `reach.cb.*`, `svc.severity.*` rows, which the model re-reads as quantiles (model/core.py:393-397).

### 2.2 Marginal families
For a ranged row with $(l, m, h)$ and uniform quantile $u$ (model/core.py:101-111):

$$x = l + (h-l)\,u \qquad\text{(uniform)}\tag{2.1}$$

$$x = l + (h-l)\,F^{-1}_{\mathrm{Beta}(\alpha,\beta)}(u),\quad \alpha = 1+4\frac{m-l}{h-l},\ \beta = 1+4\frac{h-m}{h-l}\qquad\text{(PERT, }\lambda=4\text{; model/core.py:73-77)}\tag{2.2}$$

$$x = \exp\!\big(\mathrm{PERT}(u;\ \ln l, \ln m, \ln h)\big)\qquad\text{(log-PERT; model/core.py:107-108)}\tag{2.3}$$

$$x = \begin{cases} l + \sqrt{u(h-l)(m-l)} & u \le \frac{m-l}{h-l}\\ h - \sqrt{(1-u)(h-l)(h-m)} & \text{else}\end{cases}\qquad\text{(triangular; model/core.py:110-111)}\tag{2.4}$$

$$x = \begin{cases} l + (m-l)\sqrt{2u} & u<\tfrac12\\ h-(h-m)\sqrt{2(1-u)} & \text{else}\end{cases}\qquad\text{(split triangular: median = mode = }m\text{; model/core.py:108-109)}\tag{2.5}$$

Family selection (model/core.py:133-150, 86-98, 299-318), first match wins:
1. pattern in `stochastic.uniform` (canonical: `scenario.cut_start_q`, read only under `model.cut_start_draw: uniform`) → uniform;
2. pattern in `stochastic.split` (`svc.severity.*`) → split triangular;
3. pattern in `stochastic.triangular` (`svc.*.dev`, `svc.*.drift_q`, `svc.scanner_q1.setup.*`, `svc.scanner_q1.coupling.*`, `curve.*`, `fold.q_fast`, `fold.q_slow`) → triangular;
4. otherwise "judged": under `stochastic.distribution: pert` and `model.draws: pert` → event draws (name matches `(^|\.)(u|\w+_u)$`, model/core.py:65) uniform; central at the midpoint (|m-(l+h)/2| ≤ 1e-6 (h-l), model/core.py:69-70) → uniform unless `model.midpoint: pert`; else PERT (log-PERT if `model.wide_scale: log` and $l>0, h/l>10, h>1$, model/core.py:80-83). `model.draws: uniform` (variant draws_uniform) makes every judged row uniform (model/core.py:310-311).

### 2.3 Streams, common random numbers, prefix consistency
Each ranged row $r$ has its own generator `numpy.random.default_rng([seed, crc32(r)])` (seed first; uniforms by `.random(n)`) (model/core.py:214-221); seed = `stochastic.seed` = 1. So:
- adding/removing a row leaves other rows' draws unchanged;
- draw $i$ is identical for any sample size $n \ge i$ (prefix consistent; `rows=` argument, model/core.py:207-212);
- every scenario, variant, slice and held setting of a run reads the *same* $X$ (common random numbers). `phase2.robustness` asserts every spec draws as the base does (model/phase2.py:489-492).

### 2.4 Copula (stochastic.common)
Four one-factor Gaussian copula groups (config 7124-7188): `west_adjust`, `china_soften`, `ally`, `fold`. Member rows match `up` (sign $s=+1$) or `down` ($s=-1$) patterns; first matching group wins (model/core.py:171-185). For member quantile $u$, group factor quantile $g$ (the drawn quantile of `sample.<group>.factor`) and correlation $\rho$ (the drawn *value* of `sample.<group>.corr`: 0|0.5|1, uniform, for `west_adjust`, `china_soften`, `ally`; `sample.fold.corr` is 0|0.5|0.9, central off the midpoint, so PERT):

$$u' = \Phi\!\left(\sqrt{\rho}\, s\, \Phi^{-1}(g) + \sqrt{1-\rho}\,\Phi^{-1}(u)\right)\qquad\text{(model/core.py:188-192, applied at 230-231)}\tag{2.6}$$

so any two members have latent correlation $\rho$ (same sign) or $-\rho$. $u'$ is then mapped through the member's own family (2.1-2.5).

### 2.5 Ties (comonotone rows)
`tied_rows(cfg)` (model/core.py:329-357): a tied row takes its anchor's (post-copula) quantile $u_{\text{anchor}}$ and maps it through its own range/family (model/core.py:232-238). Canonical ties:
- `model.tc_depth_draw: comonotonic`: `retal.TC.depth.metals`, `retal.TC.depth.ree`, `retal.TC.depth.cells`, v4 group rows → `retal.TC.depth` (FIX-051);
- every `<row>.derisk` → `<row>` (D-HC-63); `<row>.v4`, `<row>.fcc` → `<row>` (core.v4_ties, model/core.py:782-789);
- `scenario.service_compliance.imposed` → `scenario.service_denial.imposed` (D-HC-64).
A held anchor (override) still yields the quantile its draw would have had (model/core.py:234-237), so holding it moves nothing else.

### 2.6 Drift copula (model.drift_draws: copula)
For each subsystem drift row `svc.<table>.<sub>.drift_q` with severity row `svc.severity.<china.severity[table]>` (model/core.py:158-168):

$$u_{\text{drift}}' = \Phi\!\left(\sqrt{\rho_d}\,\Phi^{-1}(G_{\text{sev}}) + \sqrt{1-\rho_d}\,\Phi^{-1}(F_{\text{drift}}(x_{\text{drift}}))\right),\quad \rho_d = \texttt{model.drift\_corr} = 0.5\tag{2.7}$$

$F$, $G$ = the rows' own CDFs (model/core.py:114-130). Read inside the China block (china.drift_rate; see MATH_china_A).

### 2.7 Derived rows (core.derived, model/core.py:407-438)
Called at the top of china.simulate, west.simulate and phase2.series, so every reader sees the same value:
- `fold_timing: mixture`: $\texttt{fold.q} = \texttt{fold.q\_fast}$ if $\texttt{fold.q\_fast\_u} < \texttt{fold.q\_fast\_share.<TEXT>}$ else `fold.q_slow` (model/core.py:423-424); TEXT = `model.bill_text` = S4281.
- `fold_ceiling: text`: `fold.relief_goods`, `fold.relief_service`, `concession.relief_goods` ← their `.<TEXT>` rows; `fold.cert_extra_q`, `concession.relief_service`, `fold.prob` ← `.<TEXT>` rows where present (model/core.py:425-430).
- `nl_joint: sensitivity`: `allyfold.NL.solo_prob_fold` ← `.sens` (canonical `as_drawn`: unchanged).

### 2.8 Event draws
Discrete events are Bernoulli via a uniform row against a probability row, e.g. fold happens iff `fold.u < fold.prob` (model/phase2.py:282); brick iff `brick.u < brick.possible` (266); ally follow/solo iff `allyfold.<L>.<k>_u < allyfold.<L>.<k>_prob` (268-270); concession in the China block (model/china.py:1533) and retaliation relief in the West block (model/west.py:80) use the same uniform `fold.u`, so the US fold, the China-side relief and the West-side TCf relief happen in the same draws.

### 2.9 Draw generation for screens
Morris/Sobol (model/core.py:1290-1316; model/phase2.py:650-717): `morris.design: quantile` → designs on the unit cube, each column mapped through its row's family; copula applied (`coupled`); tied and unread rows are not factors (model/core.py:1254-1287). Unread rows come from `unread_rows` (model/core.py:963-1251), returned sorted by row name since FIX-085 (D300; model/core.py:1250-1251), so the screens' factor order no longer follows the hash seed; this changed the run id and no number.

## 3. Grid and clocks

### 3.1 Grid (model/core.py:441-487)
$T$ = number of steps = 36 (2027Q1..2035Q4, `steps_per_quarter` 1). $\Delta t_q = 1/\text{spq}$, $\Delta t_{yr} = 0.25/\text{spq}$, $y_t = y_0 + (q_0-1)/4 + t\,\Delta t_{yr}$ (model/core.py:457-461).

### 3.2 The bill's clock (cut start)
$$t_{\text{cut}} = \mathrm{round}(p[\texttt{scenario.cut\_start\_q}])\cdot\text{spq}\qquad\text{(model/core.py:469-471)}\tag{3.1}$$
`scenario.cut_start_q` = −0.49 | 2 | 5.49 quarters after 2027Q1 (params/scenario.csv:2), drawn uniform (`cut_start_draw: uniform`, FIX-079), so $t_{\text{cut}} \in \{0,\dots,5\}$ (2027Q1..2028Q2) with equal weight 1/6.

Cut window (model/core.py:490-496):
$$[t_{\text{first}}, t_{\text{end}}) = \big[t_{\text{cut}},\ t_{\text{cut}} + \mathrm{steps}(p[\texttt{scenario.sunset\_q}])\big)\ \text{if sunset else}\ [t_{\text{cut}}, T)\tag{3.2}$$
`model.sunset: true` in the canonical model block, but every phase6 allied text sets `sunset: false` (config phase6.allied.M), which overrides it (the scenario's own key wins, model/core.py:493-495), and the paired retaliation inherits the text's sunset (model/phase2.py:201-204).

All lags in scenario keys (`lag:<lever>`, `impose_q`, `deadline_q`, `concession_q`, `end_q`, ...) count quarters from $t_{\text{first}}$, i.e. on the bill's drawn clock, not the calendar.

### 3.3 Reporting clock
Every delay series is reported on quarters since the draw's own cut: $k = 0..K$, slice $[t_{\text{cut}}, t_{\text{cut}}+K]$ of the quarter steps, with
$$K = n_q - 1 - \mathrm{round}(h[\texttt{scenario.cut\_start\_q}]) = 35 - 5 = 30\qquad\text{(model/phase2.py:245, 318-320; model/bseries.py:347-353)}\tag{3.3}$$
so every draw has the same $K$. Claims are read at $k \in \{4,8,\dots,28\}$ (`phase6.claim_quarters`). Calendar-time series appear only in the `central` diagnostic step (not canonical).

## 4. Scenarios and pairing

- `phase2.specs(cfg)` (model/phase2.py:29-45): allied texts (`phase6.allied`) and retaliation texts (`phase6.retaliation`) with `base:` inheritance resolved (child keys override parent). Phase 8b certification-report entries `<allied>~<scenario>` add `cert_scenario` (model/phase2.py:40-44, 60-69).
- A *pair* is (allied text $a$, retaliation text $r$). For each draw: one China baseline $Z^0$, one West baseline $W^0$; one China run per allied text $Z^{a}$ (against $Z^0$: `base=base_z` replays baseline paths), one West run per (retaliation, sunset) $W^{r}$ (model/phase2.py:193-207). A retaliation text with no key but `sunset` is the West baseline itself.
- Allied texts act only on the China block (c_A); retaliation texts act only on the West block (c_Z). There is no feedback between the two blocks: the gap is the difference of two independently computed delays on the same draw.
- Headline pair: (M, TC) "hold" and (M-fold, TCf) "fold"; reported for policies none | mix | floor | full (config phase6.report.headline; model/p6out.py:36-40).
- Canonical allied texts (config 5615-5954, phase6.allied): M (S. 4281; US, NL, JP, KR, SG levers = 1; `service:US` 1.0; ally leakage, run-off, certification lags, imposition/deadline keys; `hbm_kr_sg`; `realloc: none`), M-mix/-floor/-full, M-fold (concession keys: `concession_q: fold.q`, `concession_u: fold.u`, `concession_prob: fold.prob`, `relief_levers: US`, `relief:goods/service`, `cert_extra:<ally>: fold.cert_extra_q`), M-fold-allies (`ease_*:NL/JP` keys), NLsolo, JPimposed, NLimposed, noJP, noNL variants, and the cert-report entries. Their mechanics are in MATH_china_A (cert, leakage, concession) and MATH_china_B (loop).
- Canonical retaliation texts (config 5955-6050): see section 8.


## 5. China block A (helpers, cuts, certification, reach)

**MATH notes, China block A: helpers of `model/china.py` (lines 1-1413), `model/cert.py`, `model/reach.py`**

Technical notes, not prose. Canonical run `runs/p6-4199c1bd08bb` (config `runs/p6-4199c1bd08bb/config.yaml`, `variant: default`;
headline family is `phase6`, headline scenario `M`, policies none | mix | floor | full). Every "canonical" value below is read from
that config (`model:` block lines 8-201, `measures:` 3600, `china:` 3612-3947, `phase6.allied.M` 5626-5655) and from
`runs/p6-4199c1bd08bb/params_used.csv` for row ranges (low | central | high).

Conventions in this file.
- $t$ is the step index ($t = 0$ is 2027Q1, one step per quarter: `steps_per_quarter: 1`, so $\Delta t = $ `grid.dt_q` $=1$ quarter,
  `grid.dt_yr` $=0.25$). $T = $ `grid.n` $= 36$.
- $t_0 = $ `first` = `grid.cut_step(p)` $= \mathrm{round}(p[\texttt{scenario.cut\_start\_q}])$ (core.py:469-471), the step at which the cuts
  begin; $k(t) = (t - t_0)\Delta t$ is quarters since the cut (`k_cut`, china.py:1055).
- `grid.steps(x)` $=\mathrm{round}(x\cdot \mathrm{spq})$ (core.py:466-467) uses Python's `round` (banker's rounding: 2.5 -> 2). Every
  lag below written $\lfloor x \rceil$ is this rounding. Continuous rows such as `cert.rule_q.slow` (2.4 | 4.35 | 6.3) are therefore
  quantised to whole quarters, except where noted (the leak window, the surge window, the run-off windows are read continuously).
- `L` is a lever: US, NL, JP, KR, SG, JPX (Japanese ArF resist), CHIPS and the `CHIPS_<stream>` measure levers; `OTHER` is a vendor
  share on no lever (never cut: `c_A` has no `OTHER` key, so `frac` returns 0).
- Batch twins: `model/bchina.py` imports most helpers from `china.py` directly (bchina.py:65-106: `active`, `ageing_rows`,
  `ageing_use`, `ally_leak_class`, `buildout_on`, `buildout_pace`, `combine_rows`, `covered_share`, `dom_kit`, `dom_pace_on`,
  `dom_pace_share`, `drift_weight`, `fade_floor`, `hbm_beta_read`, `hbm_curve_share`, `import_pace`, `kr_sg`, `licensed_cap_mode`,
  `near_cxmt_share`, `per_tool_gain`, `pre_cut_ai`, `realloc_derate`, `realloc_policy`, `runoff_classes`, `runoff_mode`,
  `runoff_table`, `runoff_weights`, `service_cover`, `setup_yield_rate`, `split_cover`, `with_measures`, `_curve`), so for those the
  per-draw and batch code are the same function called on (N,) / (N,1) arrays. Where bchina re-implements, the twin is cited.
  `cert.py` and `reach.py` are shared by both paths (reach.py:59-60: "the same operations in the same order ... bit for bit").

Equation numbering: (E1) ... ; count at the end.

---

### 0. Entry: scenario keys, measures, certification rewrite (china.py:1446-1486; cert.py)

#### 0.1 `with_measures` (china.py:1446-1456)
Measures (D261) are lever-key sets in the config's `measures:` block (RASA: `CHIPS_rented: 1`, `reach:CHIPS_rented:
nonfab.rented.rule_reach`, `lag:CHIPS_rented: nonfab.rented.rasa_lag_q`; CSA: `CHIPS_smuggled`; OVERWATCH: `CHIPS_licensed`; config
3600-3611). If `model.measures` is non-empty and the scenario's US lever is on ($c_A[\mathrm{US}]\notin\{\text{None},0\}$), each key of
each named measure is added with `setdefault` (scenario keys win). **Canonical `model.measures: []`** (config line 91), so this is a
no-op in the canonical run; the measures appear only in variants `rasa_bill`, `measures_all`, `ndaa_all_measures`,
`ndaa_text_measures` (config 369-400). The remote-access rule in the canonical run is the *drawn baseline rule* (`rented_rule: drawn`,
D287 IFR rows), handled in `simulate`, with its run-off by `runoff_*` (section 12).

#### 0.2 KR/SG key handling (china.py:1467-1483)
- If `c_A["hbm_kr_sg"]` and not `kr_sg(cfg)` (i.e. not `hbm_kr_sg` true and `hbm_vendors b21`): drop every key whose suffix after the
  last `:` is KR or SG (bonders never cut).
- Else if `hbm_kr_sg` and `kr_sg_scenarios == "mirror"`: drop the KR/SG `cert_extra:` keys and remove KR, SG from `relief_levers`
  (and, for `hbm_kr_sg: extend`, all KR/SG keys).
- Canonical: `hbm_kr_sg: true`, `hbm_vendors: b21`, `kr_sg_scenarios: all` -> KR and SG carried everywhere NL/JP are.

#### 0.3 `cert.apply` (cert.py:210-251) - certification paths
Called at china.py:1486 (and bchina) after the KR/SG step. Pipeline:
1. `follow` (cert.py:194-207): under `model.resist: bill` (canonical), a scenario with `JP` on, `leak:JP` present and no `JPX` key
   gets `JPX := c_A[JP]` and every key `<k>:JP` copied to `<k>:JPX`; `cert_fixed` naming JP also names JPX. So resist (part
   `resist_w`/`resist_d`, lever row `litho.resist.lever = JPX`) takes Japan's route, timing, leakage, folds, easing.
2. `kr_sg_imposed: jp_copy` would add `leak_extra:KR/SG = ally.imposed_extra.KR/SG`; canonical `equal`: nothing.
3. For each $L\in\{\mathrm{NL,JP,KR,SG,JPX}\}$ that is *switched* (`_switched`, cert.py:181-183: $c_A[L]$ truthy, `leak:L` present,
   `imposed:L` not truthy, $L\notin$ `cert_fixed`), with scenario $s=$ `scenario_of(cfg, L, c_A)` (cert.py:103-119: scenario key
   `cert_scenario:L`, else `cert_scenario`, else `model.cert_scenario[NL|JP|rest]`, `rest: as_NL` -> NL's; JPX follows JP):
   - always pop `impose_q:L`, `deadline_q:L` (so **`late_cert` has nothing to act on for a switched lever**);
   - C-A: also pop `reimpose_q/u/prob:L`; under `ca_layer own` set `leak:L := CA_LEAK[L]` (`ally.leakage_ca.NL` for NL, KR, SG;
     `.JP` for JP, JPX), `leak_decay_q:L := None`, `leak_window_q:L := None` (no run-off).
   - C-none: $c_A[L] := 0$.
   - C-B-*: `imposed:L := True`, `lag:L := rule_rows(cfg, s)`; C-B-partial additionally (if no `ease_q:L`) `ease_q:L :=
     <rule>+cert.modify_q`, `ease_goods:L = ease_service:L := cert.modify_relief` (an undrawn easing: `ease_u:L` absent).
   - legacy: unchanged keys.

`rule_rows` (cert.py:89-92): `"<RULE_Q[s]>+<APA>"` with, for `bill_text S4281`, RULE_Q = {C-B-fast: `cert.rule_q.fast`, C-B-slow:
`cert.rule_q.slow`, C-B-partial: `t.allied_rule`} and APA = `t.apa_overlay`; for SA6691, `cert.rule_q.fast.SA6691` (fast and
partial), `cert.rule_q.slow` (slow), APA `t.apa_overlay.SA6691`. The lag is in quarters after the US cut ("after day 150").

$$\text{lag}_L^{\text{C-B-slow}} = p[\texttt{cert.rule\_q.slow}] + p[\texttt{t.apa\_overlay}] \quad (2.4|4.35|6.3) + (0|0|0.333)\ \text{q}\tag{E1}$$
(cert.py:74,79-80,89-92,239-241)

Canonical: `cert_scenario: {NL: C-B-slow, JP: C-B-slow, rest: as_NL}`, `ca_layer: own`, `resist: bill`, `bill_text: S4281`. In the
headline `M` (config 5626-5655): US 1, NL 1, JP 1, KR 1, SG 1, `service:US: 1.0`, `leak:NL/JP/KR/SG`
(`ally.leakage.NL` 0.6|1|1, `.JP` 0.2|0.9|1, `.KR` for KR and SG 0.6|1|1), `leak_extra:NL/JP` (`ally.imposed_extra.*` 0|0.3|0.7),
`leak_window_q: ally.leakage.window_q` (1.0|1.3|4), `leak_decay_q` (unused under `leak_runoff step`), `lag:NL/JP: ally.cert_q`,
`lag:KR/SG: ally.cert_q.KR/SG`, `impose_q:*`, `deadline_q:*`, `sunset: false`, `realloc: none`. After `cert.apply`: every mirror lever
(NL, JP, KR, SG, JPX) is `imposed: True` with `lag = cert.rule_q.slow + t.apa_overlay`, and impose/deadline keys gone.
Note: `leak_extra:KR/SG` are absent and `kr_sg_imposed: equal`, so for KR and SG imposed leakage = certified leakage.

`allied_layer` (cert.py:122-129) returns {scenario, layer (C-A|C-B|C-none|legacy), rule_q, partial}: an interface; the reach module
uses `scenario_of` and `imposed:L` instead. `BOUNDING = (C-B-fast, C-A)` is documentation only.

---

### 1. The cut machinery (simulate prelude, china.py:1521-1702; batch twin `bchina._Cuts`, bchina.py:698-915)

Not in lines 1-1413 but it is where certification, late_cert, folds/concessions, leakage, run-off and the MATCH goods/parts/servicing
cuts become numbers; every helper of this part (cert.py, reach.py, `ally_leak_class`) feeds it. Values: `val(x)` = number, parameter
name, or `"a+b"` sum of parameter names (china.py:1521-1522; bchina.py:736).

#### 1.1 Timing window
$$\text{started}(t)=\mathbb 1[t_0\le t<t_{\text{end}}],\quad t_{\text{end}}=\begin{cases}t_0+\lfloor p[\texttt{scenario.sunset\_q}]\rceil & \text{sunset}\\ T&\text{else}\end{cases}\tag{E2}$$
(core.py:490-496 `cut_window`; china.py:1523-1525). `sunset` from the scenario key (M: false) overrides `model.sunset` (canonical true;
irrelevant to M).

Fold draw (concession): 
$$\text{concedes}=[\texttt{concession\_q}\in c_A]\wedge\big(\texttt{concession\_u}\notin c_A \ \vee\ p[c_A[\texttt{concession\_u}]] < \mathrm{val}(c_A[\texttt{concession\_prob}])\big)\tag{E3}$$
(china.py:1533). In `M-fold`: `concession_q: fold.q`, `concession_u: fold.u`, `concession_prob: fold.prob`. `fold.q` is replaced in
`core.derived` (core.py:407-439) under `fold_timing: mixture` (canonical) by `fold.q_fast` if `fold.q_fast_u < fold.q_fast_share.S4281`
else `fold.q_slow`; under `fold_ceiling: text` (canonical) `fold.relief_goods`, `fold.relief_service`, `concession.relief_goods` are the
`.S4281` rows and `fold.cert_extra_q`, `concession.relief_service`, `fold.prob` too where an `.S4281` row exists.

Certification slip with the fold (`fold_cert`, FIX-014):
$$\text{cert\_extra}_L=\begin{cases}\mathrm{val}(c_A[\texttt{cert\_extra:}L]) & \text{concedes}\ \vee\ \texttt{fold\_cert}=\text{always}\\ 0&\text{else}\end{cases}\tag{E4}$$
$$\text{certified}_L(t)=\mathbb 1\big[t\ge t_0+\lfloor \mathrm{val}(\text{lag}_L)+\text{cert\_extra}_L\rceil\big]\tag{E5}$$
(china.py:1536-1538; bchina.py:750-752). Canonical `fold_cert: fold`. Under C-B-slow, `lag_L` is (E1), so the fold slips the (c)(3)
rule date by `fold.cert_extra_q` (0|1|4) in the draws where the US folds.

Late certification (`late_cert`, A6; Quinn decision 9):
$$\text{win}_L(t)=\text{started}(t)\wedge\Big(\text{certified}_L(t)\ \vee\ \big[\text{late}\wedge \kappa_L\in c_A \wedge t\ge t_0+\lfloor\mathrm{val}(c_A[\kappa_L])\rceil\big]\Big)\tag{E6}$$
with $\kappa_L=$ `deadline_q:L` if `late_cert == deadline` and present, else `impose_q:L`; late = mode in {imposed, deadline}
(china.py:1529-1544; bchina.py:753-763). Canonical `late_cert: deadline`, but `cert.apply` removes both keys for every switched mirror
lever, so in M under C-B-slow `win_L = started ∧ certified_L`. `late_cert` acts only on unswitched levers (legacy, `cert_fixed`,
scenarios that set `imposed:L` themselves).

US concession (relief) and ally easing:
$$\text{eased}(t)=\text{concedes}\wedge t\ge t_0+\lfloor \mathrm{val}(\texttt{concession\_q})\rceil,\qquad \rho_k(t)=1-\text{eased}(t)\,\mathrm{val}(c_A[\texttt{relief:}k]),\ k\in\{\text{goods},\text{service}\}\tag{E7}$$
(china.py:1545-1546). `relief_levers` (e.g. `US` in M-fold) restricts $\rho$ to those levers (china.py:1548, 1575).

Ally easing `ally_easing(L)` (china.py:1557-1571; bchina.py:764-789) returns (e_L, r_L): e_L the easing indicator, r_L the US
reimposition indicator.
- No `ease_q:L` -> both zero.
- joint = `ease_joint_prob:L` present and the US fold happened (`eased.any()`).
- If `ease_u:L` present and $p[\texttt{ease\_u:}L]\ \ge$ (joint ? `ease_joint_prob:L` : `ease_prob:L`) -> no easing. Without `ease_u:L`
  (C-B-partial's modification) the easing is certain.
- `ease_after_us:L` and no US fold -> no easing.
- $e_L(t)=\mathbb 1[t\ge t_0+\lfloor q\rceil]$, $q$ = `ease_joint_q:L` if joint else `ease_q:L`.
- If `reimpose_q:L` and $p[\texttt{reimpose\_u:}L]<$ `reimpose_prob:L`: $r_L(t)=e_L(t)\wedge t\ge t_0+\lfloor q+\mathrm{val}(\texttt{reimpose\_q:}L)\rceil$.

$$\text{relief}_{\text{kind},L}(t)=\underbrace{\big(\rho_k(t)\ \text{if } L\in\text{relief\_levers or no list, else }1\big)}_{\text{US fold}}\cdot\Big(1-(e_L\wedge\neg r_L)(t)\,\mathrm{val}(c_A[\texttt{ease\_}k\texttt{:}L])\Big)\tag{E8}$$
$k=$ service for kind service, goods for tool and part (china.py:1573-1579; bchina.py:790-795).

#### 1.2 The bite of a cut by kind (tool | part | service)
Leak scope: `scope = model.leak_scope if model.leaky_cuts else None` (china.py:1587). Canonical `leaky_cuts: true`, `leak_scope: class`.

`bite0(kind)` (china.py:1672-1677; bchina.py:796-803):
$$\text{bite0}(\text{kind})=\begin{cases}p[\texttt{scenario.service\_denial}] & \text{kind=service}\wedge\texttt{service\_text}=\text{substitute}\\ 1 & \text{scope}=\text{None}\ \vee(\text{scope=goods}\wedge\text{kind=service})\\ p[\texttt{scenario.cut\_effectiveness.}\text{kind}]&\text{scope=class}\\ p[\texttt{scenario.cut\_effectiveness}]&\text{else}\end{cases}\tag{E9}$$
Canonical `service_text: introduced`, scope class: tool 0.2|0.8|1, part 0.1|0.7|1, service 0.2|0.9|1 (D239).

**Non-mirror lever** (no `leak:L`; e.g. US, CHIPS) (china.py:1662-1671):
$$\text{bite}(\text{kind},L)=\begin{cases}\mathrm{val}\big(\texttt{own\_service\_row}(c_A[\texttt{service:}L])\big)\cdot \text{relief} & \text{kind=service},\ \texttt{service:}L\in c_A\\ \mathrm{val}(c_A[\texttt{eff:}L])\cdot\text{relief}& \text{kind}\ne\text{service},\ \texttt{eff:}L\in c_A,\ \text{scope}\neq\text{None}\\ \text{bite0(kind)}\cdot\text{relief}&\text{else}\end{cases}\times\phi_{\text{kind},L}\tag{E10}$$
with $\phi$ the servicing reach factor (section 2): $\phi = f_{us}$ for US; for an allied lever $f_{cb}$ if `imposed_service(c_A, L)`
(reach.py:210-213: `imposed:L` or `service:L == scenario.service_denial.imposed`), else $f_{ca}$; $\phi=1$ for kind ≠ service, other
levers, or reach off. In M: US service $=1.0\cdot\text{relief}\cdot f_{us}$; US tools $=$ `cut_effectiveness.tool`; US parts
`cut_effectiveness.part`.

`own_service_row` (reach.py:197-202): under reach on and `imposed_service_row: compliance` (canonical), the entry
`scenario.service_denial.imposed` is read as `scenario.service_compliance.imposed` (0.2|0.6|1; drawn comonotonic with the denial row,
`core.tied_rows`). Affects only scenarios whose servicing entry is that row (e.g. `M-NLimposed-p2`).

**Mirror lever** (`leak:L` present: NL, JP, KR, SG, JPX in M) (china.py:1611-1661; bchina.py:821-874):
$$\ell^m_L=\mathrm{val}(\texttt{leak:}L),\qquad \ell^i_L=\ell^m_L+\mathrm{val}(\texttt{leak\_extra:}L)\,(1-\ell^m_L)\tag{E11}$$
$$\text{imp}_L(t)=\texttt{imposed:}L\ \vee\ \big(\text{win}_L(t)\wedge\neg\text{certified}_L(t)\big),\qquad \ell_L(t)=\begin{cases}\ell^i_L&\text{imp}_L(t)\vee r_L(t)\\ \ell^m_L&\text{else}\end{cases}\tag{E12}$$
$$\text{since}_L(t)=\Delta t\cdot\begin{cases}\max(0,\textstyle\sum_{s\le t}r_L(s)-1)& r_L(t)\\ \max(0,\sum_{s\le t}\text{win}_L(s)-1)&\text{else}\end{cases}\tag{E13}$$
(the run-off clock restarts at a US reimposition).

Class of the leak (`ally_leak_class`, china.py:504-529): returns None (row and window apply), `"none"` (bites in full) or `"class"`:
- `ally_leak_scope all`, or kind = tool, or not `leaky_cuts` -> None;
- `leak_window_q:L` present and None (C-A own licensing) -> None;
- `service`: service -> "none", else None;
- `part` (canonical, D251): service -> "none", part -> "class";
- `class`: "class".

$$\text{bite}(\text{kind},L)=\phi\cdot\text{relief}_{\text{kind},L}(t)\cdot\begin{cases}1&\text{how}=\text{none}\\ \text{bite0(kind)}&\text{how=class}\\ 1-\ell_L(t)\,\mathrm{clip}\!\left(\frac{W_L-\text{since}_L(t)}{\Delta t},0,1\right)&\text{how=None},\ \texttt{leak\_runoff}=\text{step}\\ 1-\ell_L(t)\,e^{-\text{since}_L(t)/\max(\tau_L,\epsilon)}&\text{how=None, exponential}\end{cases}\tag{E14}$$
$W_L=$ `leak_window_q:L` else `leak_window_q` (None -> $\infty$: leak forever); $\tau_L=$ `leak_decay_q:L` else `leak_decay_q` (None ->
$10^9$). The window is read continuously: the step in which it ends lets through the share of the step inside it (D215, D-HC-13).
Service reach factor for a mirror lever:
$$\phi=\begin{cases}f_{us}&\text{US}\\ f_{cb}&\text{imp}_L(t)\vee r_L(t)\\ f_{ca}&\text{else}\end{cases},\qquad \text{and if how=none}\wedge\texttt{cb\_service\_compliance}=\text{drawn}: \ \times\begin{cases}p[\texttt{scenario.service\_compliance.imposed}]&\text{imp}\vee r\\1\end{cases}\tag{E15}$$
(china.py:1654-1660). Canonical `cb_service_compliance: full` -> no compliance factor. Since D299 (D-HC-74, ADJ-01) the variant `cb_service_compliance`
(`drawn`, config 548-549) is in the robustness set (config 6450) as a live state; the default stays `full` until the evidence meets the
pre-registered bar (one primary record or >= 2 independent grade-B sources).

Canonical reading for M under C-B-slow: tools on NL/JP/KR/SG/JPX: $1-\ell^i_L\,\mathrm{clip}((W-\text{since})/\Delta t,0,1)$ from the
(c)(3) rule date, i.e. the imposed leakage passes for `ally.leakage.window_q` (1.0|1.3|4) quarters, then the cut bites in full;
parts: `scenario.cut_effectiveness.part` from the rule date, no window; servicing: $1\cdot f_{cb}$ from the rule date.

#### 1.3 Partial levers, items, and the cut
`partial_cut` (china.py:1683-1684): bent kinds linear: (), service: (service), convex: (service, tool); $\text{partial}(c,\text{kind}) =
c^{p[\texttt{scenario.partial\_exponent}]}$ for bent kinds, else $c$. Canonical `linear` (exponent unread).

`whole(L, item) = max(frac(L), frac(item))` (plus `frac(tool:<group>)` for vendor sub-items under `tool_vendors != lever`)
(china.py:1685-1688); `frac(key)` = $p[c_A[key]]$ if the value is a string else $c_A.\text{get}(key, 0)$ (china.py:1583).

$$\text{cut}(L,\text{item},\text{kind})(t)=\mathbb 1[\neg\texttt{off:item}]\cdot\text{win}_L(t)\cdot\text{bite}(\text{kind},L)(t)\cdot\text{partial}(\text{whole}(L,\text{item}),\text{kind})\tag{E16}$$
(china.py:1689-1693; bchina.py:888-909). kind defaults to the item prefix (`tool`, `part`); servicing is requested with
kind = `service` on a `tool:` or `part:` item.

#### 1.4 Controls already in force (`china_pre_cut`)
$$\text{new}(\text{chain},L,\text{kind})=\begin{cases}1-p[\texttt{<chain>.pre\_cut.}L] & \text{kind}\in\text{pre\_kinds}\\1&\text{else}\end{cases}\tag{E17}$$
pre_kinds: none (), service (service), installed (service, part), all (service, part, tool) (china.py:1700-1702; bchina.py:910-915).
Canonical `china_pre_cut: service`: `logic.pre_cut.US` 0.1|0.6|1, `hbm.pre_cut.US` 0|0.7|1, `logic.pre_cut.NL` 0 (point). So only the
service kind is reduced for already-denied tools. `hbm_backend_pre_cut: none` would set new = 1 for `china.uncut_today` (hbm_bond,
hbm_thin); canonical `chain` (china.py:894).

---

### 2. Servicing reach (`model/reach.py`, D198, D199; Q8)

`on(cfg)` = `service_reach == q8` and `bill_text` in {S4281, SA6691} (reach.py:83-86). Canonical q8, S4281 -> on.

Categories: US set (`us_firm`, `a5_us`, `us_firm_nonus`, `third_party`, `remote`); ally set (`us_firm`, `a5_us`, `ally_home`,
`ally_china_sub`, `third_party`, `remote`) (reach.py:68-69). Weights `reach.w.<set>.<cat>`.

Cell (reach.py:115-125):
- column cb: `_cb` (below); column ca: `reach.cur.<cat>` for `us_firm`, `third_party`, `remote`; the ally's split row
  (`NL.service_reach_if_NL_adopts_denial` for NL, KR, SG; `JP.service_reach_if_JP_acts` for JP) for `ally_home`, `ally_china_sub`;
  `reach.ca.<cat>` otherwise (`a5_us`); other columns `reach.<column>.<cat>`.

BIS response map of a cb cell drawn $x$ on row range $(lo, c, hi)$ (reach.py:96-112):
$$x'=\begin{cases}lo+(x-lo)\frac{c-lo}{hi-lo}&\text{R-component}\\ c+(x-lo)\frac{hi-c}{hi-lo}&\text{R-direct}\\x&\text{unspecified, R-slow, R-modify}\end{cases}\tag{E18}$$
under a text other than S4281 with an own row `reach.cb.<cat>.<text>`, that row, no map. Canonical `bis_response: unspecified` ->
$x' = x$.

Effective reach and base (reach.py:128-158):
$$R_{col,set}=\frac{\sum_{c\in set} w_c\,\text{cell}_{col}(c)}{\sum_c w_c},\qquad B_{set}=\frac{\sum_c w_c\,\mathbb 1[c\notin\text{FAB\_SPECIFIC}_{set}\vee \text{increment\_all}]\,p[\texttt{reach.cur.}c]}{\sum_c w_c}\tag{E19}$$
FAB_SPECIFIC = {us: (`us_firm`,), ally: ()} (reach.py:144): the US-person servicing control is already in the US pre-cut shares, so its
base is 0 on the US lever. Canonical `service_reach_base: by_category`.
$$f=\mathrm{clip}\!\left(\frac{R-B}{1-B},0,1\right)\tag{E20}$$
(reach.py:161-163). `factors` (reach.py:166-179): US -> $\{f_{us}\}$ with $R_{us,US}$, $B_{US}$; allied (NL, JP, KR, SG) ->
$\{f_{cb}, f_{ca}\}$ on the ally set, the same base. JPX, CHIPS -> None (no factor; JPX is a material lever, `reach_of` returns
None). Order of summation fixed for bit-for-bit batch equality.

`check`/`coherent`/`combinations` (reach.py:216-247): reporting only (R-slow only with C-B-slow, R-modify only with C-B-partial;
R-component contradicts SA6691); not enforced in the model.

---

### 3. Tool groups (`_groups`, china.py:882-1196; batch `bchina._group_static` 890-947 and `bchina._groups` 998-1232)

#### 3.1 Groups (canonical config 3614-3699)
| group | chain | vintage rows | tool lever row (central) | vendor split | subsystems table | cover | other |
|---|---|---|---|---|---|---|---|
| litho | logic | `litho_cn` (foreign_fix) | `litho.tool_lever` = NL | none | `scanner_q1` (scanner_table q1) | scanner | `countrywide: true`, `brick: true` |
| etch | logic | litho | `etch.tool_lever` = US | `vendors` US: `etch.us_vendor_share` (0.5\|0.62\|0.8), JP: 1 - it | etch | etch | `service_levers` same split |
| track | logic | litho | `track.tool_lever` = JP | none | etch | etch | `flag: japan_items` (canonical true) |
| hbm_tsv | hbm | litho | US | `vendors_b21` US `hbm.tsv.share_us`, JP `.share_jp` | tsv | hbm | `headroom_scale: hbm.headroom`, `growth: hbm`, countrywide under SA6691 |
| hbm_depo | hbm | litho | US | b21 US/JP | hbm_other | hbm | as above |
| hbm_bond | hbm | litho | KR | b21 US/JP + `vendors_kr_sg` KR `hbm.bond.share_kr`, SG `hbm.bond.share_sgnl` | bond | hbm | uncut_today |
| hbm_thin | hbm | litho | JP | b21 US/JP | hbm_other | hbm | uncut_today |
| hbm_metro | hbm | litho | US | b21 US/JP | hbm_other | hbm | |

`active(cfg)` (china.py:345-356) keeps groups/parts with `flag: <name>` only if `model.<name>` truthy, `unless: <name>` only if falsy.

`vendors(p, cfg, g)` (china.py:366-385): with `tool_vendors != lever` the group's `vendors` (and `vendors_hbm` under `share_hbm`);
under `hbm_vendors b21` the group's `vendors_b21` replaces it, plus `vendors_kr_sg` under `kr_sg(cfg)`. Shares from
`_fleet_share` (number, row, or `1-<row>`; china.py:326-330), zeros dropped,
$$\sigma_L\leftarrow \sigma_L/\textstyle\sum\sigma \ \text{ only if }\ \sum\sigma>1\tag{E21}$$
so for the HBM groups the remainder $1-\sum\sigma$ is on no lever and never cut (B21, Quinn decision 7). Canonical `tool_vendors:
share`, `hbm_vendors: b21`, `hbm_kr_sg: true`.

#### 3.2 Calibration and throughput
Fleet acquired by t=0: $N^{acq}_g = p[\texttt{<g>.N\_W0}]$ (china.py:895). Group rows are read through `_get` (own row, else
`default.group.<key>`; china.py:271-274).

Throughput unit and per-tool rate (china.py:897-901, 938):
$$u_g = \texttt{conv.cap0}\cdot\begin{cases}\texttt{conv.d}\,\texttt{conv.y\_L}\,\texttt{conv.h}/\texttt{conv.y\_H}&\text{chain hbm}\\1&\text{logic}\end{cases},\qquad \tau^W_g=\frac{H_g\,u_g\,\kappa^0_g}{n^0_g},\qquad \tau^D_g=\tau^W_g\,\tau^{D}_{rel,g}\tag{E22}$$
$H_g$ = `<g>.headroom` x `headroom_scale` (x `p[gc.slack]` if the group has a `slack` key and `scanner_slack`; no canonical group has
`slack`, so scanner slack is SMIC-backtest only, configs/smic.yaml:105). `core.headroom_scale` (core.py:868-888): 1 without a
`headroom_scale` key; under `hbm_headroom: binding` (canonical, D231) for the HBM chain
$$\text{scale}_g=\frac{p[\texttt{hbm.backend\_headroom}]}{\min_{g'\in\text{HBM}}p[\texttt{<g'>.headroom}]}\tag{E23}$$
so the tightest HBM step's capacity at t=0 is `hbm.backend_headroom` (0.12|0.44|1.6); `common`: `hbm.headroom` itself.
With $\kappa$ and per-chip need of section 9 this gives every group $\text{chips}_g(0)=H_g\cdot\texttt{conv.cap0}\cdot\texttt{conv.d}\cdot\texttt{conv.y\_L}$
at full fleet (logic: $u_g/(1/(d\,y_L))$; HBM: $u_g/(h/y_H)$, same).

#### 3.3 Baseline imports (Western tools)
`import_pace` (china.py:763-774; D212):
$$m^0_g=\begin{cases}p[\texttt{<g>.M0}]&\text{row exists (litho)}\\ p[\texttt{<g>.rate\_q}]\,N^{acq}_g & \texttt{import\_rate}=\text{own}\wedge\text{row exists (etch: 0.024\textbar 0.033\textbar 0.05)}\\ \texttt{M0\_rel}_g\,\frac{p[\texttt{litho.M0}]}{p[\texttt{litho.N\_W0}]}\,N^{acq}_g&\text{else (track, HBM under flat)}\end{cases}\tag{E24}$$
Canonical `import_rate: own`.

HBM build-out (`buildout_on`, china.py:777-786; `buildout_pace`, 753-778; D277): on iff `hbm_import_pace buildout` (canonical),
chain hbm, no `<g>.M0`, `<g>.A_rel_start` exists, group has `growth`, `baseline_growth` in {True, chain} (canonical true). Then
$$G(q)=\texttt{\_grown}(\texttt{hbm.growth\_q},q),\quad \text{adds}(t)=\frac{G(q_{t}+\Delta t)-G(q_t)}{\Delta t},\quad a_{rel}(t)=\mathrm{ramp}(q_t;0,A^{ramp}_q,A^{rel}_{start},A^{rel}_{end})\cdot A_{scale}\tag{E25}$$
$$\text{rate}(t)=\texttt{build\_rel}_g\cdot\text{adds}(t),\quad n^{work}=\max\!\Big(\frac{N^{acq}_g}{1+\text{pipe}_q\,\text{rate}(0)/(1+a_{rel}(0))},(1-0.9)N^{acq}_g\Big),\quad m^0_g(t)=\frac{\text{rate}(t)\,n^{work}}{1+a_{rel}(t)}\tag{E26}$$
$\text{pipe}_q = q_{share}\cdot\Delta t\cdot\min(\text{qual},T)$ under `import_backlog once` and a pipeline, else 0 (china.py:918).
Western imports are $1/(1+a_{rel})$ of the additions: rising domestic share displaces imports. `M0_rel` unread; pullforward off on
this pace.

`_grown` (china.py:333-342):
$$G(q)=(1+r)^q\cdot\left(\frac{1+r\,s_{late}}{1+r}\right)^{\max(0,\ q-\max(0,\ y_{break}-y_0)\cdot \Delta t_q/\Delta t_{yr})}\ \ (\texttt{growth\_phase two}),\qquad G(q)=(1+r)^q\ \text{(constant)}\tag{E27}$$
$y_{break}=$ `conv.growth_break_yr` (2029|2031|2033), $s_{late}=$ `conv.growth_late_share` (0|0.33|1), $y_0=2027$; $\Delta t_q/\Delta t_{yr}=4$.
Canonical `growth_phase: two`. `hbm.growth_q` 0|0.16|0.22.

Pull-forward (china.py:927-928; not on a build-out pace):
$$m^0_g(t)\leftarrow m^0_g(t)\left(1-s_{pf}\,\mathrm{clip}\!\left(\frac{q_t}{\max(d_{pf},\Delta t)},0,1\right)\right)\tag{E28}$$
$s_{pf}$ = `import.pullforward_share` (0|0.1|0.4), $d_{pf}$ = `import.pullforward_decay_q` (4|8|16). Canonical `pullforward: true`.
Applies in the baseline and every scenario.

#### 3.4 Import qualification pipeline and backlog
qual $=\lfloor$`fleet.import_qual_lag_q`$\rceil$ (1|5|9) steps under `import_qual: pipeline` (canonical), else 0 (china.py:908).
$q_{share}$ = `ai_import_share` (china.py:749-760) under `import_qual_scope: ai` (canonical): `fleet.<g|chain>.ai_inflow_share` if
`ai_inflow: own` (canonical) and the row exists (logic groups), else `fleet.<g|chain>.ai_fab_share` (HBM), else 1.

`_pipeline` (china.py:700-708; bchina.py:265):
$$\text{pipe}(x)(t)=(1-q_{share})\,x(t)+q_{share}\begin{cases}\text{fill}&t<k\\x(t-k)&t\ge k\end{cases},\qquad k=\min(\text{qual},T)\tag{E29}$$
`import_backlog` (china.py:716-727; bchina.py:589; FIX-046), under `import_backlog: once` (canonical):
$$b=q_{share}\cdot\text{fill}\cdot\Delta t\cdot\min(\text{qual},T),\quad \text{if } b>0.9N^{acq}: \text{fill}\leftarrow\text{fill}\cdot\frac{0.9N^{acq}}{b},\ b\leftarrow0.9N^{acq};\qquad n^0_g=N^{acq}_g-b\tag{E30}$$
fill $=m^0_g(0)$. $n^0_g$ is the working fleet used everywhere (per-tool throughput E22, vendor fleets, part slots).
`twice` (variant `fix046_old`): $n^0 = N^{acq}$, backlog added on top.

#### 3.5 Baseline growth (`growth_basis`, FIX-050)
Gain path (china.py:950-955):
$$\text{fleet}_g(t)=1+\frac{\mathrm{lag}_1\!\Big(\Delta t\,\big[\sum_{s\le t}\text{pipe}(m^0)(s)+\tau^D_{rel}\sum_{s\le t}A^{0,q}(s)\big]\Big)}{n^0_g}\tag{E31}$$
(`fleet_growth`, china.py:730-735; $A^{0,q}=\mathrm{lag}_{\lfloor \texttt{qual\_lag\_q}\rceil}(A^0)$; no tool retirement)
$$\text{gain}_g(t)=\begin{cases}\max\big(1,G(q_t)/\text{fleet}_g(t)\big)&\text{floor}\\ G(q_t)/\text{fleet}_g(t)&\text{build-out (FX17, D277)}\end{cases}\tag{E32}$$
(`per_tool_gain`, china.py:738-746). Only groups with `growth` (the HBM groups) under `baseline_growth`; other groups gain 1.
`per_tool` (variant `growth_per_tool`): gain $=G$.

#### 3.6 Cuts on tool imports, vendor shares, surge
$$\text{lost}_g(t)=m^0_g(t)\cdot\begin{cases}\sum_L\sigma_L\,\text{cut}(L,\texttt{tool:}g\texttt{:}L)(t)\,\text{new}(ch,L,\text{tool})&\text{vendor split}\\ \text{cut}(L_g,\texttt{tool:}g)(t)\,\text{new}(ch,L_g,\text{tool})&\text{else}\end{cases}\tag{E33}$$
(china.py:963-970). Vendors not cut keep their baseline volume (no re-capture of lost orders). Per-vendor imports
$m^{L}_g = m^0_g\sigma_L(1-\text{cut}\cdot\text{new})$ (china.py:970).

Surge (stockpiling before the cut; D-HC-49; china.py:971-979; `surge_multiple` 811-818, `surge_share` 821-827, `surge_at` 830-843;
batch bchina.py:186-213, 1062-1069):
$$\mu^{tool}=\min(p[\texttt{surge.multiple}],p[\texttt{surge.delivery\_cap}]),\qquad \mu^{part}=\begin{cases}p[\texttt{surge.parts.multiple}]&\texttt{surge\_parts}=\text{own}\\\mu^{tool}&\text{tool}\end{cases}\tag{E34}$$
$$\text{share}=\begin{cases}\mathrm{clip}\big(\max_t \text{lost}(t)/m^0(t),0,1\big)&\texttt{surge\_scope}=\text{cut}\\1&\text{all}\end{cases}\tag{E35}$$
$$(\text{at},w)=\begin{cases}(t_0,\ p[\texttt{surge.window\_q}])&\text{cut}\\(t_0,\ p[\texttt{t.us\_rule}])&\text{us\_rule}\\(t_g,\ p[\texttt{t.us\_rule}]+(t_g-t_0)\Delta t)& \text{group},\ t_g=\max(\arg\max_t[\text{lost}>0],t_0)\end{cases}\tag{E36}$$
$$S_g=(\mu-1)\,w\,\text{share},\qquad \text{lost}_g(\text{at}-1)\mathrel{-}=S_g\,m^0_g(\text{at})/\Delta t\tag{E37}$$
(index $\max(\text{at}-1,0)$). So imports $M=\text{pipe}(m^0-\text{lost})$ rise by $S_g m^0(\text{at})$ in the step before the cut. Since the
domestic response reads $\max(\text{lost},0)$, the negative entry triggers no response (if at = 0 and the cut is already on at step 0
the surge would offset a positive loss: edge case, unlikely since `scenario.cut_start_q` low is -0.49 -> round 0 possible).
Canonical: `surge: true`, `surge_scope: cut`, `surge_parts: own`, `surge_window: us_rule`; rows `surge.multiple` 1|1.1|2.4,
`surge.delivery_cap` 1|1.3|2.6, `surge.parts.multiple` 1|1.02|1.8 (D304, block RT14: widened from 1.3, low confidence), `t.us_rule` 1.633|2|4 (window read continuously).

#### 3.7 Domestic tools (by group)
Baseline deliveries (china.py:939-943):
$$A^0_g(t)=A_{scale}\cdot\begin{cases}\mathrm{ramp}(q_t;0,A^{ramp}_q,A_{start},A_{end})&\texttt{<g>.A\_start}\text{ exists}\\ m^0_g(t)\,\mathrm{ramp}(q_t;0,A^{ramp}_q,A^{rel}_{start},A^{rel}_{end})&\text{else}\end{cases}\tag{E38}$$
`core.ramp` (core.py:1324-1332): linear $v_0\to v_1$ over $[x_0,x_1]$, flat outside; $x_1\le x_0$ is a step at $x_0$.

Brick teardown (china.py:981-988): bricked $=$ `c_A.brick` $\wedge$ `gc.brick` $\wedge\ p[\texttt{brick.u}]<p[\texttt{brick.possible}]$;
open $=1-$`brick.teardown.already_captured`;
$\alpha'=\min(1,\alpha_{tool}(1+(\text{rate\_mult}-1)\text{open}))$, $\delta'=\max(0,\delta_{tool}-\text{lag\_cut\_q}\cdot\text{open})$.

Response and domestic-toolmaker parts (china.py:989-991):
$$A_g(t)=\Big[A^0_g(t)+\alpha'_g\,\mathrm{lag}_{\lfloor\delta'_g\rceil}\big(\max(\text{lost}_g,0)\big)(t)\Big]\cdot\text{dk}_g(t),\qquad A^{q}_g=\mathrm{lag}_{\lfloor\texttt{qual\_lag\_q}\rceil}(A_g)\tag{E39}$$
`dom_kit` (china.py:548-579; MT2, FE6-2/9), under `dom_tool_parts: lever` only:
$$w(t)=\mathbb 1[\text{since}\ge s_q]\cdot\mathrm{clip}\!\Big(1-\frac{\text{since}-s_q}{\max(l_q,\epsilon)},0,1\Big),\ \text{since}=q_t-t_0\Delta t;\qquad \text{dk}_g(t)=\prod_{L\in\{US,JP,NL,KR\}:\ \texttt{<g>.dom\_imp.}L}\big(1-p[\texttt{<g>.dom\_imp.}L]\cdot\text{cut}(L,\texttt{part:dom\_}g,\text{part})(t)\cdot w(t)\big)\tag{E40}$$
($s_q$ = `dom_imp.stock_q`, $l_q$ = `dom_imp.loc_q`). Note $w$ falls to 0 after $s_q+l_q$ (localisation), i.e. a transient hit.
Canonical `dom_tool_parts: none` -> dk = 1 (the dom_imp rows are not even in params_used).

Group outputs (china.py:1186-1195): $M_g=\text{pipe}(m^0_g-\text{lost}_g)$ (E29), $A_g$, $A^q_g$, $\tau$, fade, gain, $\kappa^0$,
$\beta$ (`hbm_beta_read`, china.py:817-826: 0 for chain hbm under `hbm_beta: none`, canonical; else `<g>.beta`), `tool_ages`
$=y_0-(y+0.5)$ for vintage years $y$ with $y+0.5\le y_0$, weights `<vint>.vintage.<y>`, vint = `<vintage>_cn` under `foreign_fix`
(canonical true) when such rows exist (china.py:995-997).

Domestic tools "by node": there is no node roadmap. Node enters only through (i) the fleet split (AI subfleet at SMIC N+2-class
lines, CXMT, Huawei fabs vs the rest at mature nodes), (ii) the yield curves `curve_ai` n2, `curve_hbm` g4, `curve_rest` n28
(section 5), (iii) `node_x` for uncurved yield rows on the rest. Domestic tools carry no modelled parts except `dom_jp_part` (litho,
vintage D) and `resist_d`, and do not fade ($\tau^D$ has no fade factor in `_raw`, E61).

---

### 4. Servicing loss: fade vs brick (china.py:998-1185; batch bchina.py:1087-1270)

Runs only under `service_mode: decay` (canonical). Otherwise fade = 1.

#### 4.1 Which tools lose service: scope and pre-cut
`service_cover` (china.py:294-299): $\text{cov}_g=1$ under `service_scope fleet` (canonical) or (`facility_named` and `countrywide`);
else `covered_share` (china.py:284-291: `<g>.covered_share.<text>`, `<g>.covered_share`, `default.group.covered_share.<text>`,
`default.group.covered_share`). `split_cover` (china.py:302-308; FIX-081), under fleet_split:
$$\text{cov}^{ai}=1,\quad \text{cov}^{rest}=\mathrm{clip}\!\Big(\frac{\text{cov}-s_0}{1-s_0},0,1\Big),\quad \text{cov}^{fleet}=s_0+(1-s_0)\text{cov}^{rest}\tag{E41}$$
($s_0=s(0)$ the AI subfleet share; fleet scope gives all three = 1).

Pre-cut remainder (`rest`/`rest_of`, china.py:1006, 1020-1030):
without fleet split $\text{rest}(L)=\max(0,1-(1-\text{new}(ch,L,\text{service}))/\text{cov})$. With fleet split, $\pi=1-\text{new}$ (pre-cut
share), $c$=`fleet.pre_cut_conc` (0|0.7|1):
$$\pi^{ai}=\min\!\Big(1,\ \pi(1-c)+c\min\big(1,\pi/\text{fab}(0)\big)\Big),\qquad \pi^{rest}=\mathrm{clip}\!\Big(\frac{\pi-s_0\pi^{ai}}{1-s_0},0,1\Big),\qquad \text{rest\_of}(L,w)=\max\!\Big(0,1-\frac{\pi^{w}}{\text{cov}^{w}}\Big)\tag{E42}$$
`pre_cut_ai: row` (china.py:532-542) replaces $\pi^{ai}$ by `<chain>.pre_cut_ai.<L>` where the row exists; canonical `conc`.
Note: the concentration uses the AI-fab share fab(0), the split uses the AI subfleet share $s_0$ (the "first call" of already-denied
tools: the share $c$ of them is placed at the AI fabs first, so a new denial reaches less of the AI subfleet and more of the rest).

#### 4.2 Lever components (who withdraws service)
(china.py:1034-1046) Default: one component $(\text{cut}(L_g,\texttt{tool:}g,\text{service}), L_g)$. Under `service_vendors share`
(canonical): a group with `service_levers` uses $(\sigma_L\,\text{cut}(L,\texttt{tool:}g,\text{service}),L)$; a group with a vendor split
uses the evolving fleet shares
$$F_L(t)=n^0\sigma_L+\mathrm{lag}_1\!\Big(\Delta t\sum_{s\le t}\text{pipe}(m^L_g)(s)\Big),\qquad \text{whole}(t)=\sum_L F_L+\Big(1-\sum_L\sigma_L\Big)\Big(n^0+\mathrm{lag}_1\big(\Delta t\textstyle\sum\text{pipe}(m^0)\big)\Big)\tag{E43}$$
$$c_L(t)=\frac{F_L(t)}{\text{whole}(t)}\,\text{cut}(L,\texttt{tool:}g\texttt{:}L,\text{service})(t)\tag{E44}$$
(the pipeline fill for vendor L is fill·σ_L). Canonical: litho one component on NL (so the scanner fade starts at the NL lever's
start: under C-B-slow, (E1) quarters after the US cut); track on JP; etch and the HBM groups by vendor fleet shares.

#### 4.3 Subsystem fade (`service_fade: subsystems`, canonical)
Table: `gc.subsystems`, a dict for litho resolved by `scanner_table` (canonical q1 -> `scanner_q1`, 22 rows); etch/track -> `etch`
(chamber yield, rf uptime, software uptime); hbm_tsv -> `tsv` (profile yield); hbm_bond -> `bond` (alignment yield);
depo/thin/metro -> `hbm_other` (process yield). Entry `[sub, channel, alias]`; alias row `svc.<alias>` gives `recal` and `node_x`
(Q1's rows share B13b's correction).

**Chinese service cover** (china.py:1059-1064), `cv = service.<gc.cover or table>`:
$$\text{cover}(t)=\mathrm{clip}\Big(\min\big(c_0+g\max(k(t),0),\ \max(c_{max},c_0)\big)+\ell\,\mathbb 1[k(t)\ge \ell_q]\cdot\mathbb 1_{\texttt{service\_local}},\ 0,1\Big)\tag{E45}$$
Scanner (`service.scanner.*`): $c_0$ 0.02|0.1|0.3, $g$ 0|0.04|0.15 /q, $c_{max}$ 0.3|0.7|0.95. Canonical `service_local: false`.
$k$ is quarters since the cuts began ($t_0$), not since this lever's start.

**Service channel of reallocation** (china.py:1065-1074), under fleet split and policy $\lambda>0$:
$$o(t)=\text{reached}(\texttt{realloc.service.lag\_q},\texttt{ramp\_q},k)\cdot\lambda\cdot p[\texttt{realloc.service.reach}],\quad D=\begin{cases}1-s(t)&\text{far}\\ \text{near}^{svc}(t)&\text{mix}\end{cases}\tag{E46}$$
$$\text{want}=\min\!\Big(1,\text{cover}\big(1+o\,D/s\big)\Big)\ \ [\wedge\ \le \text{cover}+(1-\phi_f)\text{cover}(1-s)/s\ \text{under floor}],\qquad \text{cov}^{ai}=\text{want},\ \ \text{cov}^{rest}=\max\!\Big(0,\frac{\text{cover}(1-s)-(\text{want}-\text{cover})s}{1-s}\Big)\tag{E47}$$
$\phi_f$ = `realloc.rest_floor`. `_reached` (china.py:693-697): $\mathrm{clip}((k+\Delta t-\text{lag})/\max(\text{ramp},\Delta t),0,1)$ for
$k\ge0$, else 0. FX11: servicers are not firm-specific, so under mix the donors are the whole near pool (`near_svc`), CXMT included.

**Per-row drift rate** (china.py:1112-1128):
$$r_j^{w}(t)=\begin{cases}\lambda_{su}\,\psi(v,p_{su})&j=\text{setup (yield)},\ \texttt{setup\_mode event}\\ \lambda_{su}\,\frac{h}{h_q}\,p_{su}&j=\text{setup\_up (uptime)}\\ \dfrac{d_j\,\gamma_j(t)+L_j(t)}{x_j^{w}}\big(1-\text{recal}_j\,\text{cov}^{w}(t)\big)&\text{else}\end{cases}\tag{E48}$$
for $w\in\{ai, rest\}$.
- $d_j$ = `drift_rate(p, cfg, table, sub)` (china.py:442-463): `copula` (canonical, D246): `core.drift_copula` (core.py:158-168):
  $$u_j=F_j(p[\texttt{svc.<table>.<sub>.drift\_q}]),\ g=F_{sev}(p[\texttt{svc.severity.<mech>}]),\ d_j=F_j^{-1}(\text{couple}(u_j,1,g,\rho))\tag{E49}$$
  with $\rho$ = `model.drift_corr` 0.5 (one-factor Gaussian copula: each row keeps its triangular marginal on Q1's range); mechanism
  from `china.severity` (scanner tables -> scanner; etch, tsv, bond, hbm_other -> process). `common` (D238): $\mathrm{clip}(s\,c_j\,\text{dev}_j, lo, hi)$;
  else the row as drawn.
- $\gamma_j(t)=1+p[\texttt{svc.gate.coupling\_q}]\max(k,0)$ for `gate.coupled` rows and $\text{recal}_j=0$ for `gate.no_recal`, only
  under `scanner_gate: fails` and table = `china.gate.table`. Canonical `holds`; also `china.gate.table` is `scanner` (B13b) while the
  canonical table is `scanner_q1`, so the gate is inert even under `gate_fails` unless `scanner_table: b13b`.
- Coupling (R2; `coupling: true` canonical, table `scanner_q1`, rows grid, lens_ageing, reticle, alignment, level):
  $$L_j(t)=U\cdot\frac{c_j}{\sum_{i\in\text{rows}}c_i}\cdot r_c\cdot\max(k(t),0)\tag{E50}$$
  $c_j$ the row's table central (`p["_rows"][...][1]`), $U$ = `svc.scanner_q1.coupling.U` (0.13|0.5|1), $r_c$ = `.coupling.r`
  (0|0.02|0.05). Convex loss in time.
- Node factor $x_j^{w}$ = `svc.<table>.<sub>.node_x` (else alias's) only if channel ≠ uptime, not curved, $w$ = rest, fleet split,
  and not `same` (`process_node_x q7` and table in `china.same_process` = tsv, bond, hbm_other); else 1. Canonical `q7`: the HBM tables
  drift the same on the rest; etch/track yield rows drift `node_x` times slower on the rest; scanner curved rows use the n28 curve
  instead.
- Set-up event (R3; `setup_mode: event` canonical, `china.setup`: table scanner_q1, yield row `setup`, uptime row `setup_up`):
  $p_{su}$ = `svc.scanner_q1.setup.p_<setup_p>` (canonical `central` 0.4; a slice, never drawn), $\lambda_{su}$ = `.lambda_q`
  (0.1|0.2|0.3), $h$ = `.hours` (0|160|500), $h_q$ = 2184. `setup_yield_rate` (china.py:466-475; D256):
  $$\psi(v,p)=\begin{cases}-\ln\big(1-\min(v\,p,0.999)\big)&\texttt{setup\_loss share}\\ v\,p&\text{exponent}\end{cases},\quad v=\texttt{setup.yield\_loss}\ (0|0.2|0.8)\tag{E51}$$
  Canonical `share`. These rows get no Chinese correction ($p$ replaces recal).
- Ageing with use (D259; `ageing_basis: pulses` canonical, `china.ageing`: table scanner_q1, rows [lens_ageing]); `ageing_use`
  (china.py:311-317):
  $$\nu(t)=\exp\!\Big(-\sum_{s<t}\mathbb 1[k(s)\ge0]\,R^{up}(s)\,\Delta t\Big),\quad R^{up}=\sum_{j\in\text{uptime}}r_j,\qquad r_{aged}\leftarrow r_{aged}\,\nu(t)\tag{E52}$$
  (lagged one step; uptime lost to parts or idling is not counted).

**Channels** (china.py:1129-1139): a `split` row contributes $\omega$ = `svc.<table>.overlay_share` (0.25|0.5|0.75) to overlay and
$1-\omega$ to focus; uncurved non-uptime channels collapse to `yield`:
$$\rho_{ch}^{w}(t)=\sum_j r^{w}_j(t)\,\omega_{j,ch},\qquad D^{w}_{ch}(t)=\sum_{s\le t}\rho^{w}_{ch}(s)\,\Delta t\tag{E53}$$
Curved channels (overlay, focus, cd) exist under `yield_map: curves` (canonical); `node_x` variant: every yield channel one exponent.
Under `drift_combine: drawn` the per-row cumulative drifts $D_{j,ch}$ are kept too.

**Kept output of an unserviced tool from step b** (`kept`, china.py:1141-1157):
$$\Delta^{w}_{ch}(t;b)=\max(0,D^{w}_{ch}(t)-D^{w}_{ch}(b)),\qquad P=\exp\!\big(-\Delta_{uptime}-\Delta_{yield}\big)\tag{E54}$$
$$K^{rest}=P\prod_{ch\in\{ov,fo,cd\}}Y_{rest}(\tilde\Delta_{ch}),\qquad K^{ai}=P\cdot\begin{cases}\prod_{ch}Y_{logic}(\tilde\Delta_{ch})&\texttt{front\_end\_split split}\\ (1-h)\prod Y_{logic}+h\prod Y_{hbm}&\text{pooled}\end{cases}\tag{E55}$$
with $h$ = `fleet.logic.ai_hbm_share` (`hbm_curve_share`, china.py:633-645) and $\tilde\Delta$ the combined drift (E58). Canonical
`front_end_split: split`: CXMT's DRAM scanners drop out of the logic chain (block SPL); the AI subfleet is read on the logic curve alone.
Note the increment at $t=b$ is 0, so output loss starts the step after a lever's first service-cut step.

**Yield curves** (`_curve`, china.py:606-619; `on_curve`, 586-594; batch bchina.py:577):
node = {ref: n2, logic: `curve_ai`, hbm: `curve_hbm` (ai -> curve_ai), rest: `curve_rest`}; op = defect for ref, else `smic_op`;
overlay -> `overlay_rss` (or `overlay_lin` under `overlay_mode linear`); D50 row `curve.<node>.<ch>_<op>.d50` for n2/n3 overlay, else
`curve.<node>.<ch>.d50`; beta `curve.<node>.<ch>.beta`.
$$\Delta=D50_{ref}\Big(\frac{\max(D,0)}{\ln 2}\Big)^{1/\beta_{ref}},\qquad Y_{seg}(D)=\exp\!\Big(-\ln2\Big(\frac{\Delta}{D50_{seg}}\Big)^{\beta_{seg}}\Big)\tag{E56}$$
On the reference curve itself $Y=e^{-D}$:
$$Y_{ref}(D)=\exp\!\Big(-\ln2\cdot\frac{D}{\ln2}\Big)=e^{-D}\tag{E57}$$
Canonical `curve_ai: n2`, `smic_op: defect` -> the AI logic lines are exactly on the reference curve ($Y=e^{-D}$, curve rows cancel);
`curve_rest: n28` shapes the rest; `curve_hbm: g4` is read only under `front_end_split pooled`. `overlay_mode: rss`.

**Row combination** (`combine_rows`, china.py:669-680; `drift_weight` 627-630; block LB):
$$\tilde\Delta_{ch}=(1-w)\,D_{ch}+w\,\ln2\Big(\sum_j\big(D_{j,ch}/\ln2\big)^{2/\beta_{ref,ch}}\Big)^{\beta_{ref,ch}/2}\tag{E58}$$
(applied to increments since $b$), $w$ = `svc.drift_combine` (0|1|1) under `drift_combine: drawn` (canonical); `sum` -> $\tilde\Delta=D$.
The second term is the RSS of the rows' physical errors put back on the reference curve.

**Fade loss and floor** (china.py:1166-1185):
$$\text{loss}^{w}(t)=\sum_{L}c_L(t)\cdot\text{rest\_of}(L,w)\cdot\text{cov}^{w}_{svc}\cdot(1-\phi^{floor})\cdot\big(1-K^{w}(t;b_L)\big),\qquad b_L=\min\{t:c_L(t)>0\}\tag{E59}$$
$$\text{svc}^{w}(t)=1-\text{loss}^{w}(t),\qquad \text{fade}_g(t)=\text{svc}^{ai}(t)\cdot\text{brick}(t)\tag{E60}$$
$\phi^{floor}$ = `fade_floor(p, cfg, table)` (china.py:493-501) = `svc.<table>.floor` under `fade_floor: row`, else 0 (canonical none).
One clock per lever ($b_L$); losses add across levers. Note the drift rates themselves use $k$ since $t_0$ (cover growth, coupling,
ageing), and only the increment is taken from $b_L$.

Single-multiplier fade (`service_fade: single`, variant `fade_single`; china.py:1178-1183):
$\text{loss}\mathrel{+}=c\,(1-e^{-\text{since}/\tau_s})\,\text{left}\,\ell_s$, left $=1-r_{rec}(1-e^{-\text{since}/\tau_{learn}})$ under
`service_shape: recover` (canonical plateau: left = 1); `<g>.service_tau_q`, `.service_loss`, `.service_recover`, `.service_learn_q`.

#### 4.4 Brick (china.py:1158-1165)
Scenario key `brick` (none of phase6's M family sets it). brick_group = `c_A.brick` ∧ `gc.brick` (litho only). In a brick scenario
the brick group does not fade at all (the `for which in svc` loop is skipped), whether or not this draw is bricked. If bricked
($p[\texttt{brick.u}]<p[\texttt{brick.possible}]$, 0|0.2|0.6):
$$\text{brick}(t)=1-p[\texttt{brick.exposed\_share}]\cdot\mathbb 1\big[c_1(t)>0\ \wedge\ (\textstyle\sum_{s\le t}\mathbb 1[c_1(s)>0]-1)\Delta t\ge p[\texttt{brick.delay\_q}]\big]\tag{E61a}$$
($c_1$ the first lever component). Teardown speeds the domestic response (3.7) and parts (6.3).

---

### 5. (merged into 4.3: yields, drift, defect vs litho op)
Operating point: `smic_op` (defect | litho) selects SMIC's overlay D50 (`curve.n2|n3.overlay_rss_<op>.d50`); the reference curve is
always defect (china.py:615). Under `litho`, the AI logic lines sit on a more sensitive curve at the same physical error (E56 with
$D50_{seg}<D50_{ref}$). The canonical run carries `slice_p-*_op-defect|litho` output dirs: setup_p x smic_op are reported slices
(analysis plan `never_average`); the canonical model value is `defect`, `central`.

---

### 6. Parts (`part_specs` 385-412, `_parts` 1154-1211, `_repairs` 1214-1216, `_step_cohort` 1219-1256, `_receive_flow` 1259-1269; batch `bchina._part_specs` 484, `_part_static` 1233, `_parts` 1270, jit `_cohort_block` 470, `_slots_block` 551)

#### 6.1 Specs and vendor following
Canonical parts (config 3842-3947 with `japan_items: true`, `esc_follow_vendors: true`): `light_src_us` (lever row US, share
`litho.light_src.us_share` 0.15|0.525|0.9), `light_src_jp` (JP, 1-share), `stage_optics` (NL), `gen_spares` (NL), `dom_jp_part`
(vintage D, JP), `sic_ring` (JP, share `etch.sic_ring.jp_share`), `resist_w`, `resist_d` (JPX, share `litho.resist.jp_share`,
`reach: covered`), `esc` (follow_vendors), `rf_gen` (US), `tsv_chamber_kit` (follow_vendors), `depo_kit` (follow_vendors),
`bond_head` (follow_kr_sg), `wheel_blade` (JP), `metro_module` (US).

`part_specs`:
- `follow_kr_sg` and `kr_sg(cfg)`: split over `vendors(group)` levers, all of them under `bond_head_vendors: all` (canonical) or only
  KR/SG under `kr_sg`; one alternative per lever (`name_<lever>`, `lever_name`, `fleet_share` σ), plus `_other` on lever OTHER with
  $1-\sum\sigma$ if the split sums below 1 (OTHER never cut).
- `follow_vendors`: if the group's split has more than one lever, or its one lever differs from the part's own lever row, one
  alternative per vendor lever plus `_other`; so the etch chucks follow etch's US/JP split (etch.esc.lever JP is not read), and the
  HBM kits follow the B21 shares with an uncut remainder.

#### 6.2 Static set-up (`_parts`)
$$\text{slots}_0=n_p\cdot\sigma_p\cdot\begin{cases}n^0_g&\text{vintage W}\\0&\text{vintage D}\end{cases},\qquad \text{flow}=\big[\texttt{mean\_yr}_p<\texttt{consumable\_threshold\_yr}\big]\tag{E61}$$
(china.py:1205-1207; threshold canonical 0.5 yr). Part rows via `_get(p, pre, key, "part")` (own, else `default.part.<key>`).
$\omega_p=\max(\lfloor\omega_q\rceil, 1\ \text{if flow else }0)$ (repair return lag). Failure rate per slot per step at full use
$\text{rate}=\Delta t_{yr}/\texttt{mean\_yr}$.

Domestic share of replacements (china.py:1213-1215):
$$\delta_p(t)=\begin{cases}s_0+\mathrm{sgn}(s_e-s_0)\min\big(|s_e-s_0|,\ \pi_d\max(0,y_t-y_{st})\big)&\texttt{rf\_ramp pace}\wedge\texttt{<p>.dom\_pace}\\ \mathrm{ramp}(y_t;y_{st},y_{end},s_0,s_e)&\text{else}\end{cases}\tag{E62}$$
(`dom_pace_on` 793-798, `dom_pace_share` 801-808). Canonical `rf_ramp: pace`; only `etch.rf_gen` has a pace row (0|0.025|0.08 share
points a year).

Repair share and the servicing cut (china.py:1217-1223):
$$r_p(t)=r_p\Big(1-\text{cut}(L,\texttt{part:}p,\text{service})(t)\,(1-r^{keep}_p)\cdot\text{rest}(L)\cdot[\text{cov}^{fleet}\ \text{if scope}\ne\text{fleet}]\Big)\tag{E63}$$
under `repair_mode: cut_dependent` (canonical); repair is servicing, so it reads the service bite (with reach factor and relief).

Scenario import and domestic paths (china.py:1224-1241), from the baseline's recorded $m^0_p$, $a^0_p$:
$$G_p(t)=m^0_p(t)\cdot\text{cut}(L,\texttt{part:}p)(t)\cdot\text{new}(ch,L,\text{part})\ [\times\ \text{covered\_share}_g\ \text{if resist\_reach facility and reach covered}]\tag{E64}$$
$$m_p(t)=m^0_p(t)-G_p(t),\qquad a_p(t)=a^0_p(t)+\alpha'_p\,\mathrm{lag}_{\lfloor\delta'_p\rceil}(G_p)(t)\tag{E65}$$
(teardown modifies $\alpha'$, $\delta'$ as for tools). Canonical `resist_reach: fleet`. Under `china_pre_cut: service`, new = 1 for
parts. Surge for parts: $m_p(\text{at}-1)\mathrel{+}=(\mu^{part}-1)\,w\,\text{share}\,m^0_p(\text{at})/\Delta t$ (E34-E36).

Spares (china.py:1242-1254):
$$S_p(0)=\underbrace{\frac{\text{cm}_p}{12}\cdot\frac{1}{\texttt{mean\_yr}}}_{\text{pool\_per\_slot}}\text{slots}_0,\qquad D_p(0)=\underbrace{\frac{p[\texttt{stock.dedicated\_months}]}{12}(1-\pi_p)\frac{1}{\texttt{mean\_yr}}}_{\text{ded\_per\_slot}}\text{slots}_0\tag{E66}$$
$\text{cm}_p$ = `core.cover_months` (core.py:852-862): `<p>.cover_months` under `consumable_cover: own` (canonical; rows exist for
`hbm_thin.wheel_blade` 2.0|9.8|51 and `litho.resist` 2|4|9), else `stock.cover_months` (3|12|24) x `<p>.cover_scale`.
`stock.dedicated_months` 0|0|6 (central 0). A flow part folds $D$ into $S$ and tracks `tools` = σ·n0 (W).

Cohort parts: `weibull_bins` (core.py:1340-1355):
$$\lambda=\frac{\texttt{mean\_yr}}{\Gamma(1+1/k)},\quad H(a)=(a/\lambda)^k,\ a_i=(i+\tfrac12)\Delta t_{yr},\quad q_0=1-e^{-H(a_1)},\ q_i=1-e^{-(H(a_{i+1})-H(a_i))}\tag{E67}$$
$$n_{bins}=\min\big(\texttt{max\_age\_bins},\lceil\lambda\,18^{1/k}/\Delta t_{yr}\rceil+1\big),\qquad w_i\propto\prod_{j<i}(1-q_j)\tag{E68}$$
`initial_ages` (core.py:1358-1369): for each tool age $A$ with weight $\omega_A$, $b=\min(n-1,\mathrm{round}(A/\Delta t_{yr}-0.5))$;
$\text{inst}_i\mathrel{+}=\omega_A w_i$ for $i<b$, $\text{inst}_b\mathrel{+}=\omega_A\sum_{i\ge b}w_i$; times slots0 (a part is no older than its
tool). Canonical `max_age_bins` 600.

#### 6.3 Per-step dynamics
`_repairs` (china.py:1259-1261): $\text{rep}(t)=r_p(t)\,f(t-\omega_p)$, or $r_p(t)f_0$ before history.

`_step_cohort` (china.py:1264-1301; jit `_cohort_block`):
$$f_i=\text{inst}_i\,q_i\,e_p,\quad f=\textstyle\sum_i f_i\tag{E69}$$
($e_p$ exposure = the group's utilisation; optional Poisson total with `rng`, not used in the batch/canonical run).
$$b^{np}\leftarrow b^{np}+(1-\pi)f,\quad b^{p}\leftarrow b^{p}+\pi f,\quad u_d=\min(D,b^{np}),\ D\mathrel{-}=u_d,\ b^{np}\mathrel{-}=u_d,\quad W_d=\max(0,\text{ded}\cdot\text{slots}-D)\tag{E70}$$
Baseline order-up-to (policy):
$$a=\delta_p(t)\max(0,f-\text{rep}),\quad \ell=\text{rep}+a,\quad m=\max(0,b^{np}-\ell)+\max\big(0,W_d+b^{p}+\text{pps}\cdot\text{slots}-S-\max(0,\ell-b^{np})\big)\tag{E71}$$
Scenario: $a=a_p(t)$, $m=m_p(t)$ (E65). Allocation:
$$\text{arr}=\text{rep}+a+m,\ u_{np}=\min(\text{arr},b^{np}),\ x_S=\min(S,b^{p}),\ x_A=\min(\text{arr}-u_{np},b^{p}-x_S),\ \text{left}=\text{arr}-u_{np}-x_A\tag{E72}$$
$$\text{top}=\min(\text{left},W_d),\ D\mathrel{+}=\text{top},\ S\mathrel{+}=\text{left}-\text{top}-x_S,\ b^{np}\mathrel{-}=u_{np},\ b^{p}\mathrel{-}=x_S+x_A\tag{E73}$$
$$\text{inst}'=\big[u_d+u_{np}+x_S+x_A,\ (\text{inst}-f)_{0..n-3},\ (\text{inst}-f)_{n-2}+(\text{inst}-f)_{n-1}\big]\tag{E74}$$
(arrivals serve non-poolable down tools first, the pool then arrivals serve poolable ones, the rest refills dedicated spares then the
pool; replacements enter the youngest bin; last bin absorbs).

`_receive_flow` (china.py:1304-1314; jit `_slots_block`), consumables:
$$\text{full}=n_p\,\text{tools}\,\text{rate};\ \ a=\delta_p(t)\max(0,\text{full}\cdot u-\text{rep}),\ m=\max(0,\text{full}+S^{*}-S-\text{rep}-a)\ \ (\text{baseline});\quad S\mathrel{+}=\text{rep}+a+m;\quad \text{supplyable}=\frac{S}{n_p\,\text{rate}}\tag{E75}$$
Running tools $U=\min$ over part slots (cannibalisation free and complete; main loop, section 6.14).

---

### 7. Fleet split and reallocation helpers

`fleet_shares` (china.py:421-439; batch bchina.py:552), rows `fleet.<g>.<key>` else `fleet.<chain>.<key>`:
$$\text{fab}(t)=\mathrm{clip}\!\Big(\frac{f_0+\big(\iota\,r+\vartheta/N_{W0}^{litho}\big)q_t}{1+r\,q_t},0,1\Big),\ r=\frac{p[\texttt{litho.M0}]}{p[\texttt{litho.N\_W0}]}\ \ (\texttt{ai\_inflow own});\quad \text{fab}=f_0\ \text{(fleet)}\tag{E76}$$
($\iota$ = `ai_inflow_share`, $\vartheta$ = `ai_divert_q`)
$$s(t)=\mathrm{clip}\Big(\text{fab}(t)\min\big(1,\upsilon(1+g_\upsilon)^{q_t}\big),10^{-6},1-10^{-6}\Big),\quad \text{near}=\max(0,\text{fab}-s),\quad \text{far}=\max(0,1-\text{fab})\tag{E77}$$
($\upsilon$ = `ai_use_share`, $g_\upsilon$ = `ai_use_growth_q`). `near_cxmt_share` (china.py:648-660; `near_split: split` canonical, logic
chain only): $\text{near}\leftarrow\text{near}(1-h)$, `near_svc` = the original near (E46). Canonical `fleet_split: true`,
`ai_inflow: own`.

`realloc_policy` (china.py:683-690): $\lambda$ = {none 0, mix 1, floor 1, full 1, drawn `realloc.intensity`}; far = policy ∉ {none, mix};
floor = `realloc.rest_floor` (0.3|0.6|0.9) under floor else 0. Scenario key `realloc` (M: none; M-mix, M-floor, M-full).

`realloc_derate` (china.py:478-490): under `realloc_install: unserviced` and the litho group,
$$\text{derate}'=\text{derate}\,(1-v\,p_{su})\Big(1-\frac{h}{h_q}p_{su}\Big)\tag{E78}$$
(one unrestored set-up event per moved scanner); canonical `oem`: `realloc.tools.derate` (0.1|0.9|1) as drawn.

Allocation itself (`allocate`, china.py:1719-1808; jit `_alloc_block` 603, `_take` 407) is in section 6.5; the channel order, for
reference: (1) idle tools (only under `idle_tools`, canonical false), (2) mix: AI fabs' other products, effect `realloc.mix.yield.hbm`
on HBM groups under `realloc_hbm_yield` (canonical true), (3) parts and consumables from the rest's running tools (cost
1/`realloc.parts.yield`, capped by donors' running tools under `parts_room: donors`, FIX-084), (4) whole tools from the far pool
(effect = derate E78). Each `take` is $x=\max(0,\min(\text{pool},(\text{need}-\text{got})/e,\ \text{ceil}\cdot\text{need}/e,\ \text{budget}/\text{price}))$,
never above the AI subfleet's baseline throughput. "Reprioritisation within fab" = the mix channel; the AI subfleet has first call on
every donor channel under the policy. Lags and ramps per channel via `_reached` with `realloc_lags own` (FIX-008; no `common`
variant in the canonical config's `variants`).

---

### 8. Remote-access run-off of the leased pool (china.py:110-268; batch bchina.py:356-378, jit `_ro_acc` 845, `_ro_w` 862, `_ro_read` 883)

`rented_runoff` (D-HC-61): modes none | mixed | grandfather | wind; canonical `mixed`, `rented_wind_shape: linear`. New leases are barred
by the reach from the rule's step; only the existing covered pool runs off.

`runoff_table` (china.py:135-183):
$$gf=\begin{cases}p[\texttt{runoff\_gf\_u}]<p[\texttt{runoff\_gf\_prob}]&\text{mixed}\\ \text{mode}=\text{grandfather}&\text{else}\end{cases},\quad K=\max\big(1,\mathrm{rint}(\text{term}/\Delta t)\big),\quad q_g=1-\frac{\Delta t}{0.55\,\text{term}}\tag{E79}$$
$$S_g[\tau]=\max(0,q_g^{\tau}),\qquad S_w[\tau]=\mathrm{clip}\!\Big(\frac{F((\tau+1)\Delta t)-F(\tau\Delta t)}{\Delta t},0,1\Big)\tag{E80}$$
$$F(y)=\begin{cases}z-\frac{z^2}{2w},\ z=\min(y,w)&\text{linear}\\ \min(y,w)&\text{cliff}\\ \min(y,\tfrac w2)+z-\frac{z^2}{2(w/2)},\ z=\mathrm{clip}(y-\tfrac w2,0,\tfrac w2)&\text{late\_ramp}\end{cases}\qquad A[\tau]=(1-n)\cdot\begin{cases}S_g[\tau]&gf\\S_w[\tau]&\text{else}\end{cases}\tag{E81}$$
($F$ is the integral of the remaining share; term = `nonfab.rented.contract_term_q` 8|16|24, $w$ = `wind_q` 0.33|1.04|4 (D302), $n$ =
`runoff_now` 0.02|0.08|0.25, gf prob 0.1|0.3|0.5, read since D303 / D-HC-80 as the probability that unlicensed service continues past day 90; see section 6.11a). `age_on = gf ∧ aged` (aged: pool has age columns, retire_mode lifetime/split;
canonical `retire_mode: split` -> aged).

`runoff_access` (china.py:186-198), rule in force on $[s,e_n)$, cohort entered at $e$ with age $a$:
$$\mathcal A(t)=\begin{cases}1&t<s\vee t\ge e_n\\0&e\ge s\ (\text{new lease})\\ (1-n)\mathbb 1[a<K]&\text{age\_on}\\ A[\mathrm{clip}(t-s,0,T)]&\text{else}\end{cases}\tag{E82}$$
`runoff_weights` (china.py:201-221): baseline rule (step $r_s$, reach $r_b$):
$$H_b=\begin{cases}1&e\ge r_s\\1-r_b(1-\mathcal A_b)&\text{else}\end{cases}\tag{E83}$$
Scenario lever $(s,e_n,r_a,\text{nested})$: nested (a measure beside the bill, e.g. RASA's `CHIPS_rented`):
$$x=\min(r_a,r_b),\quad G=1-x(1-\min(\mathcal A_a,\mathcal A_b))-(r_a-x)(1-\mathcal A_a)-(r_b-x)(1-\mathcal A_b),\quad H_s=\begin{cases}G/(1-r_b)&e\ge r_s,\ r_b<1\\0&e\ge r_s,\ r_b=1\\G&\text{else}\end{cases}\tag{E84}$$
not nested: $H_s=H_b(1-r_a(1-\mathcal A_a))$. `runoff_classes` (224-237): under retire_mode constant, three entry classes (before both
steps, between, after) weighted. `_runoff_read` (240-257):
$$\text{rented}^{base}(t)=\sum_j \text{rent}_j H_b,\qquad \text{rented}^{scen}(t)=b_{rented}(t)\frac{\sum_j\text{rent}_jH_s}{\sum_j \text{rent}_jH_b}\tag{E85}$$
(fallback $b_{rented}(1-\text{rent\_cut})$ if the denominator is 0). `runoff_lever` (260-268): (first step reach>0, first step after
it with reach 0 or T, reach there).

---

### 9. Chain output, bottleneck, memory tiers (china.py:1317-1411; jit `_chain_block` 684, `_ces` 421)

`_raw` (china.py:1317-1319):
$$\text{raw}_g(t)=\big(U^W_g\,\tau^W_g\,\text{fade}_g(t)+U^D_g\,\tau^D_g\big)\,\text{gain}_g(t)\tag{E86}$$
Litho shortfall (china.py:1334-1337): `kappa_mode capacity_need` (canonical):
$$\text{down}=\max\!\Big(0,1-\frac{\text{raw}_{litho}}{\text{need}}\Big);\ \ \text{uptime\_ratio: }\ \text{down}=\max\!\Big(0,1-\frac{U^W+U^D}{N^W+N^D}\Big)_{litho}\tag{E87}$$
$$\text{cap}_g=\frac{\text{raw}_g}{\kappa^0_g(1+\beta_g\,\text{down})},\qquad \text{chips}_g=\frac{\text{cap}_g}{\text{pc}_g},\ \ \text{pc}_g=\begin{cases}h/y_H&\text{hbm}\\ 1/(d\,y_L)&\text{logic}\end{cases}\ [\times\,\text{lgain on logic}]\tag{E88}$$
($\beta_g=0$ for HBM groups under `hbm_beta: none`; `lgain` under `chip_growth_hbm logic`, canonical, D243.)
Logic rows (params/china_litho.csv, params/china_etch.csv): `litho.beta` 0|**0**|1.5 (D298, D-HC-74: central 0 on the pre-registered bar,
held slice y4 10.1 -> 8.0, no grade-B source; high end kept), `etch.beta` and `track.beta` 0|0.5|1.5 (kept, D-HC-75: holding them at 0
moves y4 by < 0.2 months). At the central draw the litho shortfall therefore does not amplify the litho group's own capacity
requirement; etch and track still read it at 0.5.

Memory tiers (china.py:1345-1358; `memory_tiers: true` canonical):
$$\text{short}=\max(0,\min_{logic}\text{chips}-\min_{hbm}\text{chips}),\ \text{drawn}=\min(\text{short},\ \text{stock}/\Delta t+\text{flow}_t),\ \text{fitted}=\min(\text{short}-\text{drawn},\ \text{alt}_t\min_{logic}\text{chips})\tag{E89}$$
(`alt_tier_tsv on`: alt x min(1, binding HBM group's share of its baseline); canonical off.) extra = drawn + $v_t\cdot$fitted with
`_alt_value` (china.py:1364-1378), `mem_value: share` (canonical):
$$f=\frac{\text{fitted}}{h+\text{drawn}+\text{fitted}},\ q=\begin{cases}\text{pre}/f&f>\text{pre}\\1\end{cases},\ v_{in}=q+(1-q)\,\text{dec},\ v_{in}\leftarrow v_{in}+\text{better}_t\max(0,b_v-v_{in}),\ v_t=\text{inf}_t v_{in}+(1-\text{inf}_t)t_v\tag{E90}$$
($h=\min(\min_{hbm}, \min_{logic})$ chips). `constant`: $v_t$ = `alt_value[t]`.

`_bottleneck` (china.py:1391-1411):
$$\text{out}=\begin{cases}\min\big(\min_{g\notin hbm}\text{chips}_g,\ \min_{g\in hbm}\text{chips}_g+\text{extra}\big)&\text{min (canonical)}\\ \mathrm{CES}\big(\mathrm{CES}(\text{logic}),\mathrm{CES}(\text{hbm})+\text{extra}\big)&\text{ces}\\ \text{chips}_{litho}\big(y_f+(1-y_f)\min(1,\{x_g/\text{chips}_{litho}\}_{g\ne litho,\notin hbm},(\min_{hbm}+\text{extra})/\text{chips}_{litho})\big)&\text{yield}\end{cases}\tag{E91}$$
$$\mathrm{CES}_\sigma(x)=x_{min}\Big(\frac1n\sum_i (x_i/x_{min})^{\rho}\Big)^{1/\rho},\ \rho=\frac{\sigma-1}{\sigma}\ \ (0\ \text{if}\ x_{min}\le0)\tag{E92}$$
($\sigma$ = `conv.ces_sigma` 0.05|0.3|0.8; $y_f$ = `conv.yield_floor` 0|0.3|0.6.) Utilisation $u_g=\min(1,\text{out}/\text{chips}_g)$ (wear
exposure of parts, E69).

Other helpers in range (chip stock, section 6): `_best_first` (1369-1374: compute run by power $P$ on most-efficient chips
first, $\mathrm{interp}(P;[0,\mathrm{cumsum}(c/\eta)],[0,\mathrm{cumsum}(c)])$); `_cohort_share` (1377-1387: share of step-$c$ chips alive at
$t$, $\prod_{u=c+1}^{t-1}\text{surv}[u,u-c-1]$); `_scattered` (1390-1398: the non-FU pool, $x\leftarrow(1-\rho)^{\Delta t}x+a\Delta t$ or by
survival bins).

---

### 10. Demand response set-up (china.py:53-107; batch `bchina._demand_setup` 128)
Only in scenarios (never the baseline) and only under `demand_response: on` (canonical 'on'). Returns state: lag
$L=\max(1,\lfloor$`nonfab.response.lag_q`$\rceil)$, $\kappa$ = `nonfab.licensed.kappa`, $e_s$ = `nonfab.smuggled.e_short`;
switch iff `licensed_state: mixed` (canonical) and the drawn state is ration; latch iff `licensed_lift: latch` (canonical);
held iff `response_cap: held` (canonical); rcap iff capped and `licensed_cap: all` (canonical). If switch:
$$\text{alt}(t)=s_f\cdot\begin{cases}1&\text{capped}\\(1+g)^{q_t}&\text{else}\end{cases}\cdot\Big(1+\frac{\text{add}\cdot\text{risen}(t)}{s_f}\Big),\qquad \text{cap}(t)=\frac{p[\texttt{nonfab.licensed.cap}]}{p[\texttt{nonfab.x\_unit\_mh100e}]}\big(1+p[\texttt{concession.cap\_rise}]\,\text{risen}(t)\big)\tag{E93}$$
(cap rise under `licensed_cap_rise: concession`, canonical). The lift test (in the loop): $u<\text{fill\_prob}+\kappa\,s$,
$s=\max(0,1-\text{made}/\text{made}^{base})$ at $t-L$. `licensed_cap_mode` (43-50): all | fill | None.

---

### 11. Flags read (scope: china.py 1-1413, simulate prelude 1420-1634 for the cut machinery, cert.py, reach.py, core helpers called)

"code fallback" is the value `.get(key, fallback)` returns with no key: often the rule before (CONVENTIONS sec. 4), so docstrings'
"default" means the canonical config value, not the fallback.

| flag | options (code fallback) | canonical | file:line | ids cited |
|---|---|---|---|---|
| compliant | none, stream (none) | stream | china.py:39 | block CC |
| licensed_cap | all, True, False (False) | all | china.py:49 | FX11, AR11 #3 |
| demand_response | on/True, off (off) | on | china.py:88 | block DR, FE2 F1, FX11 |
| licensed_state | uniform, mixed, ration, fill (uniform) | mixed | china.py:91 | phase 4 |
| licensed_lift | latch, quarterly (quarterly) | latch | china.py:92 | FX13, AR13 F4 |
| response_cap | held, step (step) | held | china.py:93 | FX16, FX15 |
| licensed_cap_rise | none, concession (none) | concession | china.py:104 | |
| rented_runoff | none, mixed, grandfather, wind (none) | mixed | china.py:130 | D-HC-61 |
| rented_wind_shape | linear, cliff, late_ramp (linear) | linear | china.py:143 | review_1 F1 |
| bill_text | S4281, SA6691 (S4281) | S4281 | china.py:281, 287; cert.py:91; reach.py:86,176 | D258, D-HC-50 |
| service_scope | fleet, facility, facility_named (fleet) | fleet | china.py:298, 1221 | D258 |
| ageing_basis | calendar, pulses (calendar) | pulses | china.py:323 | D259, RPAP-028 |
| growth_phase | constant, two (constant) | two | china.py:338 | |
| (any `flag:`/`unless:` entry: japan_items, esc_follow_vendors) | bool | true, true | china.py:354 | phase 3 |
| hbm_kr_sg | bool (False) | true | china.py:363 | phase 7, Q7 |
| hbm_vendors | lever, b21 (lever) | b21 | china.py:363, 375, 1714 | Quinn decision 7, B21 |
| tool_vendors | lever, share, share_hbm (lever) | share | china.py:370, 1686 | |
| bond_head_vendors | all, kr_sg (kr_sg) | all | china.py:400 | Q21 |
| ai_inflow | fleet, own (fleet) | own | china.py:434, 758 | A3, B20 |
| drift_draws | copula, common, uniform_indep/independent (uniform_indep) | copula | china.py:457-459 | D238, D246, FE8-3, MT2 |
| drift_corr | number or row (0.5) | 0.5 | core.py:153-155 | D246 |
| setup_loss | share, exponent (exponent) | share | china.py:473 | D256 |
| setup_p | low, central, high, one (central) | central | china.py:489, 1091 | R3 (slice) |
| realloc_install | oem, unserviced (oem) | oem | china.py:486 | MT2, FE5-8, Q8-R1-033 |
| fade_floor | none, row (none) | none | china.py:499, 1174 | D244, FE1-1, FE1-M1 |
| ally_leak_scope | all, part, service, class (all) | part | china.py:520 | D248, D251, FE7-3 |
| leaky_cuts | bool | true | china.py:521, 1587 | |
| pre_cut_ai | conc, row (conc) | conc | china.py:536 | MT2, FE7-8 |
| dom_tool_parts | none, lever (none) | none | china.py:562 | MT2, FE6-2/9 |
| curve_ai | n2, n3 (n2) | n2 | china.py:613 | R1, Q2 |
| curve_hbm | g4, ai (g4) | g4 | china.py:613 | R1 |
| curve_rest | n28, n16 (n28) | n28 | china.py:613 | R1 |
| smic_op | defect, litho (defect) | defect (slice) | china.py:615 | R1 |
| overlay_mode | rss, linear (rss) | rss | china.py:617 | R1 |
| front_end_split | split, pooled (pooled) | split | china.py:643 | block SPL |
| near_split | split, pooled (pooled) | split | china.py:658 | block TIDY, FX11, AR11 #1 |
| near_need | logic, pool (pool) | logic | china.py:1016; bchina.py:547 | FIX-086, D301, D-HC-75; FIX-086b, D305 (variant `near_need_pool` in the robustness set) |
| drift_combine | drawn, sum (sum) | drawn | china.py:666 | block LB |
| import_qual_scope | ai, all (all) | ai | china.py:755 | Q5 (phase 8) |
| import_rate | own, relative (relative) | own | china.py:772 | D212, block GR |
| hbm_import_pace | buildout, flat (flat) | buildout | china.py:785 | D277, block HIP, FX17 |
| baseline_growth | True, chain, false | true | china.py:786, 951 | |
| hbm_beta | none, logic (logic) | none | china.py:826 | block HBC, PRT |
| rf_ramp | pace, endpoints (endpoints) | pace | china.py:834 | block RFP |
| surge_parts | own, tool (tool) | own | china.py:852 | D-HC-49 |
| surge_scope | cut, all (all) | cut | china.py:861 | D-HC-49 |
| surge_window | us_rule, cut, group (cut) | us_rule | china.py:873 | D-HC-49, block STK |
| hbm_backend_pre_cut | chain, none (chain) | chain | china.py:894 | Q7 |
| scanner_slack | bool (True) | (unset; no group has `slack`) | china.py:900 | Quinn decision 6 |
| import_qual | arrival, pipeline (arrival) | pipeline | china.py:908 | Q3-P39 |
| import_backlog | once, twice (once) | once | china.py:918, 936 | FIX-046, FX15 |
| pullforward | bool | true | china.py:927 | phase 4 |
| growth_basis | total, per_tool (total) | total | china.py:953 | FIX-050, FX17, D277 |
| surge | bool | true | china.py:975, 1238 | D-HC-49 |
| foreign_fix | bool | true | china.py:995 | phase 4 |
| fleet_split | bool | true | china.py:1010, 1711 | phase 4 |
| service_mode | decay, (else none) | decay | china.py:1033 | |
| service_vendors | lever, share (lever) | share | china.py:1037, 1041 | |
| service_fade | subsystems, single (single) | subsystems | china.py:1052 | A0c |
| scanner_table | q1, b13b (q1) | q1 | china.py:1054 | phase 6 |
| service_local | bool | false | china.py:1061 | A0b.4 |
| scanner_gate | holds, fails (holds) | holds | china.py:1079 | Q1, B13c |
| setup_mode | recal, event (recal) | event | china.py:1090 | R3 |
| coupling | bool | true | china.py:1098 | R2 |
| yield_map | node_x, curves (node_x) | curves | china.py:1103 | R1 |
| process_node_x | q7, rows (rows) | q7 | china.py:1108 | Q7 (phase 7, B.2) |
| service_shape | plateau, recover (plateau) | plateau | china.py:1181 | |
| consumable_threshold_yr | number | 0.5 | china.py:1207 | |
| repair_mode | constant, cut_dependent | cut_dependent | china.py:1219 | |
| resist_reach | fleet, facility (fleet) | fleet | china.py:1231 | D-HC-49, block RST M1 |
| max_age_bins | int | 600 | china.py:1252 | |
| measures | list ([]) | [] | china.py:1449 | D261 |
| consumable_cover | own, scaled (scaled) | own | core.py:858 | D226 |
| hbm_headroom | binding, common (common) | binding | core.py:880 | D231 |
| kr_sg_scenarios | all, mirror (mirror) | all | china.py:1477 | Q20 |
| integer_tools / hbm_whole_tools | bool / bool (True) | false / false | china.py:1490, 1496 | Q19 |
| sunset | bool (scenario key overrides) | true (M: false) | core.py:495 | H.R. 8170 3(h) |
| late_cert | none, imposed, deadline (none) | deadline | china.py:1529 | A6, Quinn decision 9 |
| fold_cert | fold, always (fold) | fold | china.py:1537 | FIX-014 |
| leak_scope | goods, all, class (all) | class | china.py:1587 | D239 |
| leak_runoff | step, exponential (exponential) | step | china.py:1648 | D215, D-HC-13 |
| service_text | introduced, substitute (introduced) | introduced | china.py:1673 | |
| partial_cut | linear, service, convex (linear) | linear | china.py:1683 | |
| china_pre_cut | none, service, installed, all (none) | service | china.py:1701 | |
| fold_timing | single, mixture (single) | mixture | core.py:423 | Q5 |
| fold_ceiling | none, text (none) | text | core.py:425 | Q5 |
| nl_joint | as_drawn, sensitivity (as_drawn) | as_drawn | core.py:431 | |
| cert_scenario | str or {NL, JP, rest} of C-A, C-B-fast, C-B-slow, C-B-partial, C-none, legacy (legacy) | {NL: C-B-slow, JP: C-B-slow, rest: as_NL} | cert.py:97 | D194, D253 |
| ca_layer | own, mirror (mirror) | own | cert.py:135 | D-HC-02 |
| resist | bill, companion (companion) | bill | cert.py:188 | D-HC-49, D253 |
| kr_sg_imposed | equal, jp_copy (equal) | equal | cert.py:215 | phase 8 Q1 |
| service_reach | q8, broad (broad) | q8 | reach.py:86 | D198 |
| bis_response | unspecified, R-direct, R-component, R-slow, R-modify (unspecified) | unspecified | reach.py:90 | D199 |
| service_reach_base | by_category, increment_all (by_category) | by_category | reach.py:151 | D198 (Q2 decision) |
| imposed_service_row | compliance, denial (denial) | compliance | reach.py:200 | D-HC-64, D-HC-62 |
| cb_service_compliance | drawn, full (full) | full | reach.py:207 | D-HC-64; D299 (variant in the robustness set) |

Scenario keys (c_A) branched on in this scope: `US, NL, JP, KR, SG, JPX, CHIPS*`, `lag:L`, `eff:L`, `service:L`, `leak:L`,
`leak_extra:L`, `leak_window_q[:L]`, `leak_decay_q[:L]`, `imposed:L`, `impose_q:L`, `deadline_q:L`, `cert_extra:L`, `cert_scenario[:L]`,
`cert_fixed`, `concession_q`, `concession_u`, `concession_prob`, `relief:goods`, `relief:service`, `relief_levers`, `ease_q:L`,
`ease_u:L`, `ease_prob:L`, `ease_joint_prob:L`, `ease_joint_q:L`, `ease_goods:L`, `ease_service:L`, `ease_after_us:L`, `reimpose_q/u/prob:L`,
`off:<item>`, `part:<name>`, `tool:<group>[:L]`, `brick`, `realloc` (none|mix|floor|full|drawn), `hbm_kr_sg` (True|extend), `sunset`,
`licensed_add`.

Flag rows in the table: 95 (the `flag:`/`unless:` row and `integer_tools / hbm_whole_tools` count once each).

---

### 12. Code vs docs disagreements (code wins)

Consolidated and re-verified against the docs of 2026-11-17 in section 12 (items A1-A16 there).


## 6. China block B (setup, quarterly loop, streams, compute)

**China block B: `china.simulate` setup and quarterly loop (technical notes)**

Scope: `model/china.py` `simulate` (lines 1414-2394), the per-draw reference, with the helpers it calls that sit outside the other
agent's range (`nonfab_keys` 37, `licensed_cap_mode` 43, `demand_setup` 53, the run-off functions 110-268, `realloc_policy` 647,
`_reached` 657, `_raw`/`_litho_raw`/`_chain_output`/`_alt_value`/`_ces`/`_bottleneck`/`_best_first`/`_cohort_share`/`_scattered`
1272-1398, `with_measures` 1401) and `core.used` (core.py:1376). The tool groups, servicing fade, parts, yields, `cert.py` and `reach.py`
are covered in part A; they enter here only as the arrays `_groups` and `_parts` return.

Batch twins (tested equal draw for draw): `model/bchina.py` `simulate` 1312 → `_run` 1458 (numpy reference loop at 2204; the kernel
`model/bchina_jit.py` `run_loop` 923 is called at bchina.py:2244 when `jit.ON`). Cross-references are given as `b:<line>` (bchina.py)
and `j:<line>` (bchina_jit.py).

Canonical run: `runs/p6-4199c1bd08bb/config.yaml` (`model:` lines 8-200). Headline scenario `phase6.headline: M` (config 5625-5655):
US, NL, JP, KR, SG levers at 1, `sunset: false`, NL/JP/KR/SG as mirror leak levers, `hbm_kr_sg: true`, `realloc: none`. **M carries no
`CHIPS` key**, and `model.measures` is `[]`, so in the headline the non-fab streams are not cut by the bill at all; they move only
through the baseline-wide remote-access rule (in both arms) and the demand response (scenario arm only). Policies M-mix / M-floor /
M-full set `realloc`; M-fold adds the concession keys; M-fold-allies, M-NLsolo etc. add `ease_*` / `reimpose_*`.

Notation: $t=0,\dots,T-1$ steps ($T=36$, $\Delta t=$ `grid.dt_q` $=1$ quarter); $f$ = first cut step, $e$ = end step (`cut_window`,
core.py:490; $e=T$ when the scenario's `sunset` is false). $p[\cdot]$ = a drawn row. Superscript $0$ = the baseline run of the same draw
(`base[...]`); a scenario call (`base` given) replays baseline paths.

---

### 1. Units

* Fab capacity: `conv.cap0 = conv.d = conv.y_L = conv.h = conv.y_H = conv.p_Z = conv.eta_Z0 = 1` (all normalised, params
  china_conversion.csv). A group's per-tool throughput is calibrated so its t=0 capacity is `headroom` × `unit` (china.py:897-938, part
  A). Chip output is therefore in **normalised chips per quarter**.
* The starting stock is N_Z0_quarters quarters of the baseline's t=0 output chip_rate[0], the chain's minimum with the memory fill (the
  2027Q1 output the stock and the streams are both measured in), so the stock and every stream, multiplied by start = chip_rate[0], are
  in the same chip units; output0, the minimum without the memory input, remains only the memory stock's and flow's basis (FIX-083)
  (FIX-102, D350). $Y_0$ below is this `chip_rate[0]`.
* Chip stock $N_Z$: chips (normalised); with `baseline_growth` the stock is in **compute units** (chips × compute-per-chip growth
  `chip_gain`), comment at 1847-1849.
* Compute $C = $ chips × `conv.p_Z` (=1) at full efficiency; power $P_Z$ in compute/`eta_Z0` units.
* Conversion to H100e: 1 unit of t=0 output-quarter ≈ `conv.output_mh100e_q` M H100e (0.19 | 0.36 | 0.5, drawn), used for the IDC and
  compliant-stock additions (1788, 1796); the licensed cap uses a **fixed** `nonfab.x_unit_mh100e` = 0.3 M H100e (1944). See §12 note.
* Delays (downstream, `phase2.series`): months = 3 × quarters.

---

### 2. State variables

| Symbol | Code | Meaning | Unit |
|---|---|---|---|
| $N_{g,v}(t)$ | `N[g][v]` (1747) | tools of group $g$, vintage $v\in\{W,D\}$ (Western, domestic) | tools (fractional; `integer_tools: false`) |
| $U_{g,v}(t)$ | `U[g][v]` (2078-2110) | running tools after parts | tools |
| $U^{\text{parts}}_{g,v}$ | `U_parts` (2079) | running tools before the litho uptime floor (wear reads it) | tools |
| $UA_{g}$ | `UA` (2113) | AI-subfleet running tools after reallocation, `{W, D}` in whole-fleet units (D carries the reallocated gain) | tool-equivalents |
| part state | `s["inst"], s["S"], s["D"], s["can_run"], s["exposure"]` | cohorts, pool, dedicated spares (part A) | parts |
| $M_\text{stock}$ | `mem["stock"]` (1826) | imported HBM stock | chips' worth |
| $N_Z$ (owned) | `n_z` (1799; owned part from 1982/2021) | owned counted chip stock (constant retirement) | chips/compute units |
| `by_age[a]` | 2008-2021 | owned counted stock by age bin (retire_mode lifetime/split; **canonical split**) | per bin |
| `rent` | 1963, 1981, 2019 | leased pool (compute rented abroad) on the baseline's path; scalar or by age | as stock |
| `pre_b, pre_a` | 1992 | parts of the leased pool that entered before the drawn rule's / the lever's step (retire constant only) | as stock |
| `resp` | 2075 | the demand response's surviving chips by cohort (response_cap held) | as stock |
| `old` | 2047-2049 | pool of chips past life (retire lifetime + scarce_life only; **None canonically**) | per bin |
| `bins` | 1843-1845 | 9 efficiency classes (eta_mode vintage only; not canonical) | chips |
| `streams[k]` | 1896-1948 | non-fab stream rates $k\in$ {licensed, smuggled, stockpile, rented, compliant} | × $Y_0$ per quarter |
| `dr` | 1949 | demand-response state (`cum` licensed cumulative, `lifted` latch) | — |
| `slip` | 1869 | quarters of compute-per-chip growth lost (chip_growth_cut; off) | quarters |
| `mem["drawn"], mem["fitted"]` | 1307, 1312 | HBM drawn from imports, capacity-tier memory fitted | chips/q |
| `realloc[...]` | 1645 | per-group reallocation records | see §5 |
| `entered`, `scattered_in` | 2055-2056 | domestic output entering the FU stock / the scattered pool | chips/q |
| `surv_hist` | 2043 | survival by age bin per step (cohort efficiency) | share |
| `kept_hist`, `kept_share` | 2053-2054 | kept old chips (lifetime) | chips / share |

There is **no tools stockpile in this function**: the pre-control buying-ahead (`surge`, `pullforward`) acts on import paths inside
`_groups` (china.py:923-928, 847-879; part A). The only "stockpile" here is the non-fab stream of foreign-made dies and HBM.

---

### 3. Setup (pre-loop), in code order

1. `with_measures` (1420, def 1401): if `model.measures` non-empty and $c_A[\text{US}]\neq 0$, each measure's `CHIPS_<stream>` keys join
   $c_A$ (bill arm only). Canonical: `measures: []`, no-op. [b:1317]
2. `derived(p, cfg)` (1421, core): fold rows by bill text (part A / core).
3. KR/SG filtering (1426-1438): `hbm_kr_sg` scenario key kept only if `kr_sg(cfg)` (flag `hbm_kr_sg` and `hbm_vendors: b21`);
   `kr_sg_scenarios: mirror` strips KR/SG additions. Canonical: `all`, nothing stripped. [b:1321-1329]
4. `cert.apply` (1441): certification scenario keys (C-B-slow for NL, JP; part A). `active(cfg)` (1442).
5. `whole_tools` (1451): all false canonically.
6. Policy/time windows (1476-1534), `bite`/`cut` (1556-1625), pre-cut `new` (1632-1634) — §4.
7. `_groups`, `_parts` (1635-1636; part A).
8. Fleet split and `allocate` closure (1643-1740) — §5.
9. Baseline-replay exogenous part paths `exog` (1742-1743).
10. t=0 calibration: `_chain_output` with the whole fleet up → `chips0`, `output0`, `util`; part flows `f0` (1746-1755). [b:1767]
11. Stock definition and starting stock (1764-1799) — §8.
12. Memory tiers (1817-1840) — §6.
13. Chip-growth paths (1842-1869) — §7.
14. Non-fab streams (1881-1958) — §9.
15. Rental pool, drain, run-off table (1959-1992) — §10.
16. Retirement set-up (1993-2052) — §11.
17. Outputs dict (2058-2066), litho floor (2073-2076), response cohort tracker (2075).

---

### 4. Policy windows, concessions and the bite (china.py:1521-1702)

Values (1476-1477): a key's value is a number, a row name, or a sum of row names:
$$\operatorname{val}(x)=\begin{cases}x & x\text{ numeric}\\ \sum_{k\in x.\text{split}('+')} p[k] & x\text{ string}\end{cases}\qquad\text{(china.py:1521)}$$

Cut window (1478-1480):
$$\text{started}_t = \mathbb 1[f\le t<e],\quad (f,e)=\text{cut\_window}(\cdot),\ e=T \text{ if not sunset}\qquad\text{(china.py:1523-1525; core.py:490)}$$

Certification of lever $L$ (1493), with the fold's slip only where the fold happens (`fold_cert: fold`, FIX-014):
$$\text{cert}_L(t)=\mathbb 1\big[t\ge f+\operatorname{steps}(\operatorname{val}(\text{lag:}L)+\text{cert\_extra}_L)\big],\quad \text{cert\_extra}_L=\begin{cases}\operatorname{val}(c_A[\text{cert\_extra:}L]) & \text{concedes or fold\_cert}=\text{always}\\0&\text{else}\end{cases}\qquad\text{(china.py:1536-1538)}$$

Window with late certification (`late_cert: deadline`, canonical): imposed from the statutory deadline until certified:
$$\text{win}_L(t)=\text{started}_t\cdot\Big(\text{cert}_L(t)\ \lor\ \mathbb 1[t\ge f+\operatorname{steps}(\operatorname{val}(\text{deadline\_q:}L))]\Big)\qquad\text{(china.py:1539-1544)}$$
(`imposed` mode reads `impose_q:L`; `none` drops the second term.)

Fold / concession (1488, 1500-1501):
$$\text{concedes}=[\text{concession\_q}\in c_A]\wedge\big(\text{concession\_u}\notin c_A \lor p[c_A[\text{concession\_u}]]<\operatorname{val}(c_A[\text{concession\_prob}])\big)\qquad\text{(china.py:1533)}$$
$$\text{eased}_t=\text{concedes}\cdot\mathbb 1[t\ge f+\operatorname{steps}(\operatorname{val}(\text{concession\_q}))],\qquad \text{relief}_k(t)=1-\text{eased}_t\,\operatorname{val}(\text{relief:}k),\ k\in\{\text{goods},\text{service}\}\qquad\text{(china.py:1545-1546)}$$
In M-fold: `concession_q = fold.q` (a mixture of fast/slow modes under `fold_timing: mixture`, via core.derived), `concession_u/prob =
fold.u/fold.prob`, `relief_levers: US`, relief rows `fold.relief_*` (→ `.S4281` under `fold_ceiling: text`). There is no `deal.q` in
the China block: `deal.q` (retal_rt) belongs to the retaliation (West) side. **The China block reads no retaliation (TC, R4) input**
(grep of china.py: no `retal`, `TC`, `R4`, `deal`); retaliation pairs only by sharing the drawn fold (`fold.u`) between M-fold and TCf.

Ally easing (1512-1526): for lever $L$ with `ease_q:L`; with `ease_joint_prob:L` and a US fold the joint probability and `ease_joint_q`
are used; `ease_after_us:L` requires the US fold; easing happens where $p[\text{ease\_u:}L]<$ prob (always if no `ease_u` key):
$$\text{e}_L(t)=\mathbb 1[t\ge f+\operatorname{steps}(q_L)],\qquad r_L(t)=\text{e}_L(t)\,\mathbb 1[t\ge f+\operatorname{steps}(q_L+\operatorname{val}(\text{reimpose\_q:}L))]\ \text{(if reimposition drawn)}\qquad\text{(china.py:1567-1571)}$$
$$\text{relief\_of}(k,L)(t)=\underbrace{\big(\text{relief}_k(t)\text{ if }L\in\text{relief\_levers}\text{ else }1\big)}_{\text{US fold}}\cdot\Big(1-\text{e}_L(t)(1-r_L(t))\operatorname{val}(\text{ease\_}k\text{:}L)\Big)\qquad\text{(china.py:1573-1579)}$$

Bite of a mirror (leak) lever (1557-1593). Leak at start $\ell_m=\operatorname{val}(\text{leak:}L)$, imposed leak
$\ell_i=\ell_m+\operatorname{val}(\text{leak\_extra:}L)(1-\ell_m)$; imposed where `imposed:L` or in the window before certification, or after a
reimposition:
$$\text{imp}_t=\text{imposed:}L\ \lor\ (\text{win}_L(t)\wedge\neg\text{cert}_L(t)),\qquad \ell_t=\begin{cases}\ell_i & \text{imp}_t\lor r_L(t)\\ \ell_m&\text{else}\end{cases}\qquad\text{(china.py:1615-1621)}$$
$$\text{since}_t=\Delta t\cdot\begin{cases}\max(0,\sum_{u\le t}r_L(u)-1)& r_L(t)\\ \max(0,\sum_{u\le t}\text{win}_L(u)-1)&\text{else}\end{cases}\qquad\text{(china.py:1620)}$$
`ally_leak_scope: part` (canonical; `ally_leak_class`, 501): tools keep row and window; parts bite at the US class row; servicing bites
in full:
$$\text{bite}(k,L)=\begin{cases}\big(1\text{ if service, else }p[\text{scenario.cut\_effectiveness.}k]\big)\cdot\text{relief\_of}(k,L) & k\in\{\text{part},\text{service}\}\\ \Big(1-\ell_t\operatorname{clip}\big(\tfrac{W_L-\text{since}_t}{\Delta t},0,1\big)\Big)\text{relief\_of}(k,L) & k=\text{tool},\ \texttt{leak\_runoff: step}\\ \big(1-\ell_t e^{-\text{since}_t/\tau_L}\big)\text{relief\_of}(k,L)& \texttt{leak\_runoff: exponential}\end{cases}\qquad\text{(china.py:1628-1653)}$$
with $W_L$ = `leak_window_q:L` or `leak_window_q` (`ally.leakage.window_q`), $\tau_L$ = `leak_decay_q`. Servicing reach (`service_reach:
q8`, D198): service bites are multiplied by the lever's reach factor (`reach.factors`): $f_{us}$ for the US lever, else $f_{cb}$ where
imposed/reimposed and $f_{ca}$ where certified; with `cb_service_compliance: drawn` the C-B column is further × `scenario.service_compliance.imposed`
(canonical `full`: no factor):
$$\text{bite}\leftarrow\text{bite}\cdot\begin{cases}f_{us}&L=\text{US}\\ f_{cb}\,\mathbb 1[\text{imp}\lor r]+f_{ca}\,\mathbb 1[\neg(\text{imp}\lor r)]&\text{else}\end{cases}\qquad\text{(china.py:1654-1660)}$$
Non-leak lever (US in M): `service:US` → its row (DENIAL_ROW mapped to COMPLIANCE_ROW under `imposed_service_row: compliance`), goods →
`eff:L` if present and `leaky_cuts`, else `bite0`:
$$\text{bite0}(k)=\begin{cases}p[\text{scenario.service\_denial}]&k=\text{service},\ \texttt{service\_text: substitute}\\1&\text{no leaky\_cuts, or goods-scope and service}\\ p[\text{scenario.cut\_effectiveness.}k]&\texttt{leak\_scope: class}\ (\text{canonical})\\ p[\text{scenario.cut\_effectiveness}]&\text{else}\end{cases}\qquad\text{(china.py:1672-1677)}$$
Cut of an item (1615-1625), `partial_cut: linear` (canonical) so $\pi(c)=c$; `tool_vendors: share` adds the vendor-share key:
$$\text{cut}(L,\text{item})(t)=\text{win}_L(t)\cdot\text{bite}(k,L)(t)\cdot\pi\big(\max(\text{frac}(L),\text{frac}(\text{item}),\text{frac}(\text{group key}))\big),\ \ \pi(c)=c^{p[\text{scenario.partial\_exponent}]}\text{ if }k\in\text{bent}\qquad\text{(china.py:1684-1693)}$$
(0 where `off:<item>`). Controls already in force (`china_pre_cut: service`): the share of a cut on service still new is
$$\text{new}(\text{chain},L,k)=1-p[\text{chain.pre\_cut.}L]\ \text{ for }k\in\{\text{service}\},\ 1\text{ otherwise}\qquad\text{(china.py:1700-1702)}$$

---

### 5. Fleet split and reallocation (`allocate`, china.py:1711-1808) [b:1608; j: `_alloc_block` called at 1005]

`fleet_split: true`. Shares by step from `fleet_shares` (china.py:421-439; part A): `fab` (AI fabs), `s` (AI subfleet), `near` (same fabs'
other products, × $(1-h_{\text{CXMT}})$ under `near_split: split`), `far` (rest of China). The chain uses the AI subfleet's running tools
in whole-fleet units; parts, failures and wear stay on the whole fleet (2112).

Policy (`realloc_policy`, 647-654):
$$\lambda=\{\text{none}:0,\ \text{mix}:1,\ \text{floor}:1,\ \text{full}:1,\ \text{drawn}:p[\text{realloc.intensity}]\},\ \ \text{far}=\text{policy}\notin\{\text{none},\text{mix}\},\ \ \phi=p[\text{realloc.rest\_floor}]\ \text{(floor only)}\qquad\text{(china.py:689-690)}$$

**near_need (FIX-086, D301; FIX-086b, D305).** Write $\tilde s$ for the AI side's share the reallocation fills:
$$\tilde s=\begin{cases}\max\big(10^{-6},\,s\,(1-h)\big)&\texttt{near\_need: logic}\ \text{and}\ h\ \text{defined}\\ s&\text{otherwise}\end{cases}\qquad\text{(china.py:1014-1017, 1723)}$$
with $h$ = `near_cxmt_share` = `fleet.logic.ai_hbm_share` on the logic chain under `near_split: split` (china.py:1012; `None` on every
other chain or under `near_split: pooled`, so $\tilde s=s$ there). Canonical `near_need: logic` (config 183; variant `near_need_pool` config 582-583); the flag's code default
is `pool` (china.py:1016, bchina.py:547), the rule before (variant `near_need_pool`, in the robustness set). $\tilde s$ replaces $s$ in the
AI side's terms only: the need, the idle pools' AI share, the parts/consumables `best` and its $sU_W$ offset, and the conversion of
tools moved back into output and domestic-tool equivalents; every rest-of-fleet term keeps $1-s$ (the donors' room, `moved`,
$R_{rest}$), and the service channel keeps the whole near pool (`near_svc`, FX11). Batch twin: `_near_split` sets `s_ai`
(bchina.py:546-549), `realloc_static` stacks it (bchina.py:1568), `allocate` reads it (bchina.py:1650, 1665, 1685, 1694-1701, 1706, 1711);
jit `_alloc_block(..., s_, sai, ...)` (bchina_jit.py:603, 631-632, 641-647, 655, 663, 668, 675-680).

Even split (AI subfleet and rest, each in whole-fleet units; $\tau_W,\tau_D$ per-tool throughput, $b$ brick, $G$ gain, $s_a,s_r$ service
fade on AI / rest):
$$R^{\text{even}}_{AI}=(U_W\tau_W b s_a+U_D\tau_D)G,\qquad R^{\text{even}}_{rest}=(U_W\tau_W b s_r+U_D\tau_D)G\qquad\text{(china.py:1726-1727)}$$
Baseline (`policy`), $k<0$ (before the cut) or $y\le0$: return $U$ unchanged. Otherwise ($k=(t-f)\Delta t$):
$$y=\tau_W s_a G,\quad \text{gap}=R^{0}_{AI}(t)-R^{\text{even}}_{AI},\quad \text{need}=\frac{\text{gap}\cdot \tilde s}{y},\quad \text{work}=U_W b+U_D\frac{\tau_D}{\tau_W}\qquad\text{(china.py:1729-1737)}$$
(no action if gap $\le\epsilon\max(R^{\text{even}}_{AI},1)$). Floor budget (policy floor):
$$B=\max\big(0,R^{\text{even}}_{rest}-\phi R^{0}_{rest}(t)\big)\frac{1-s}{\max(\tau_W s_r G,\epsilon)}\quad(\text{else }B=\infty)\qquad\text{(china.py:1739-1740)}$$
Each channel is a `take(pool, effect, price, ceiling)` (1674-1678), in order, the AI subfleet having first call on each donor pool up to
its own baseline gap ("never above its baseline"):
$$x=\max\Big(0,\min\big(\text{pool},\tfrac{\text{need}-\text{got}}{\text{effect}},\tfrac{\text{ceiling}\cdot\text{need}}{\text{effect}},\tfrac{B}{\text{price}}\big)\Big);\ \ \text{got}\mathrel{+}=x\,\text{effect},\ \text{cost}\mathrel{+}=x\,\text{price},\ B\mathrel{-}=x\,\text{price}\qquad\text{(china.py:1744-1745)}$$
Note the ceiling is per channel (fraction of `need`), not cumulative. Lag/ramp share open (`realloc_lags: own`, the group's row first):
$$\rho_c(k)=\operatorname{clip}\Big(\frac{k+\Delta t-\text{lag}_c}{\max(\text{ramp}_c,\Delta t)},0,1\Big)\ (k\ge0)\qquad\text{(china.py:693-697, 1749-1750)}$$
Channels:
1. Idle tools (`idle_tools`; **false canonically**, so skipped): gross pool $\iota\cdot\text{fab}\cdot(\tilde s/s)\cdot\text{work}$
   (FIX-086b, D305: on the CXMT-free base; $\tilde s/s=1-h$ under `near_need: logic`), or net
   $\big(\max(0,\iota-(1-u^0_g(0)))\tilde s+\max(0,\iota-\tfrac{h}{1+h})\,\text{near}\big)\text{work}$ (1683-1707; gross 1702, net 1707), $\iota$ = `idle.<g>.share`
   (+ warehoused under `idle_kinds`).
2. Mix (the AI fabs' other products; any $\lambda>0$), effect = `realloc.mix.yield.hbm` for HBM groups under `realloc_hbm_yield` (true):
$$\text{pool}_{mix}=\lambda\,r_{mix,g}\,\rho_{mix}\,\text{near}\cdot\text{work},\ \text{price }1,\ \text{ceiling }c_{mix,g}\qquad\text{(china.py:1785)}$$
3. Parts and consumables from the rest (far policies, Western vintage, where $U_W<N_W$), per slot $\sigma$ with $n^{up}_\sigma$ tools
   the slot can keep up and $\psi$ = `realloc.parts.yield`:
$$\text{best}=\min\Big(N_W \tilde s,\ \min_\sigma\big[\tilde s\,n^{up}_\sigma+\lambda r_{c,g}\rho_c(1-s)n^{up}_\sigma\,(\psi\text{ if parts else }1)\big]\Big)\qquad\text{(china.py:1791-1794)}$$
$$\text{room}=\frac{\max(0,(1-s)\text{work}-\text{cost})}{1/\psi}\ (\texttt{parts\_room: donors}),\quad \text{pool}_{parts}=\min(\max(0,\text{best}-\tilde sU_W),\text{room}),\ \text{effect }b,\ \text{price }1/\psi,\ \text{ceiling }\min(c_{parts},c_{cons})\qquad\text{(china.py:1797-1799)}$$
4. Whole tools from the rest (far policies), derate $d_g$ (`realloc_derate`, `realloc_install: oem` → the row):
$$\text{pool}_{tools}=\lambda r_{tools,g}\rho_{tools}\max(0,\text{far}\cdot\text{work}-\text{cost}),\ \text{effect }d_g,\ \text{price }1,\ \text{ceiling }c_{tools,g}\qquad\text{(china.py:1802)}$$
   (note: `cost` here includes what the mix channel took from the near pool.)

Records and return (1735-1740):
$$R_{AI}=R^{\text{even}}_{AI}+\frac{\text{got}\,y}{\tilde s},\quad R_{rest}=R^{\text{even}}_{rest}-\frac{\text{cost}\,\tau_W s_r G}{1-s},\quad \text{moved}=\frac{\text{cost}}{(1-s)\text{work}},\quad\text{short}=\max\big(0,1-\tfrac{\text{got}}{\text{need}}\big)\qquad\text{(china.py:1803-1806)}$$
$$UA_g=\Big\{W:U_W,\ D:U_D+\frac{\text{got}\,y}{\tilde s\,\tau_D G}\Big\}\qquad\text{(china.py:1808)}$$
Rest output after the loop (`rest_headroom: true`, $h$ = `fleet.rest.headroom`):
$$\text{rest}(t)=\min\Big(1,(1+h)\min_{g\in\text{logic}}\frac{R_{rest,g}(t)}{R^{0}_{rest,g}(t)}\Big),\qquad \text{rest\_even}\text{ likewise with }R^{\text{even}}_{rest}\qquad\text{(china.py:2381-2388)}$$
"Reprioritisation within the fab" = the mix channel (near pool); "M" (`realloc: none`) is the even spread.

---

### 6. Chain output, bottleneck, memory tiers (`_chain_output`, china.py:1326-1361) [b:1720-1765; j: `_chain_block` at 1014]

Throughput of running tools (Western fade × gain):
$$R_g(t)=\big(U_{g,W}\tau_{g,W}\,\text{fade}_g(t)+U_{g,D}\tau_{g,D}\big)G_g(t)\qquad\text{(china.py:1319)}$$
(with the split, $U_{g,D}$ is $UA_{g,D}$ and fade $=s_a b$.) Litho shortfall (`kappa_mode: capacity_need`, canonical):
$$\text{down}=\max\Big(0,1-\frac{R_{lg}(t)}{\text{need}(t)}\Big),\ \ \text{need}(t)=\begin{cases}R_{lg}(t)&\text{baseline}\\ R^0_{lg}(t)\,u^0_{lg}(t)&\text{scenario}\end{cases}\qquad\text{(china.py:1337, 2197, 2240)}$$
(`uptime_ratio`: $\text{down}=\max(0,1-\frac{U_{lg,W}+U_{lg,D}}{N_{lg,W}+N_{lg,D}})$, 1290.) So in the baseline down $=0$ and $\eta=\eta_0$.
$$\text{cap}_g=\frac{R_g}{\kappa_{0,g}(1+\beta_g\,\text{down})},\qquad \text{chips}_g=\frac{\text{cap}_g}{\text{pc}_g},\ \ \text{pc}_g=\begin{cases}h/y_H&\text{HBM}\\ 1/(d\,y_L)&\text{logic}\end{cases}\qquad\text{(china.py:1338-1341)}$$
($\beta_g=0$ for HBM groups under `hbm_beta: none`, 1143-1144.) `chip_growth_hbm: logic`: logic chips in grown units, $\text{chips}_g\leftarrow\text{chips}_g\,\gamma(t)^{s_y}$, $s_y$ = `conv.chip_growth_tool_share` (1297-1298, 2118).

Memory tiers (`memory_tiers: true`), $L=\min_{\text{logic}}\text{chips}$, $H=\min_{\text{HBM}}\text{chips}$:
$$\text{short}=\max(0,L-H),\quad \text{drawn}=\min\big(\text{short},\tfrac{M_\text{stock}}{\Delta t}+M_\text{flow}(t)\big),\quad \text{fitted}=\min(\text{short}-\text{drawn},\ a(t)\,L)\qquad\text{(china.py:1349-1357)}$$
$$\text{extra}=\text{drawn}+v(t)\cdot\text{fitted}\qquad\text{(china.py:1358)}$$
$a(t)$ = `mem.alt_share_max`, × $\min(1,\min_{g\in HBM}\text{chips}_g/\text{chips}^0_g)$ under `alt_tier_tsv: on` (off canonically). Stock and flow
basis (`mem_basis: logic`): $o_{mem}=\min_{\text{logic}}\text{chips0}_g$ (1824), so
$$M_\text{stock}(0)=p[\text{mem.import\_stock\_q}]\,o_{mem},\quad M_\text{flow}(t)=p[\text{mem.import\_flow}]\,o_{mem}(1-\text{chips\_cut}_t)\qquad\text{(china.py:1893)}$$
$$M_\text{stock}\leftarrow\max\big(0,M_\text{stock}+(M_\text{flow}(t)-\text{drawn})\Delta t\big)\qquad\text{(china.py:2204)}$$
Value of a capacity-tier chip, `mem_value: share` (canonical; `_alt_value` 1319-1333), $\iota(t)$ inference share (ramp 2027→2035,
1819), $\beta(t)$ better-tier ramp (1820), $\pi$ = `mem.alt_prefill_share`, $r$ = `mem.alt_decode_value`:
$$\phi=\frac{\text{fitted}}{\min(H,L)+\text{drawn}+\text{fitted}},\quad q=\begin{cases}\pi/\phi&\phi>\pi\\1&\text{else}\end{cases},\quad v_{in}=q+(1-q)r,\quad v_{in}\leftarrow v_{in}+\beta(t)\max(0,v_b-v_{in})\qquad\text{(china.py:1373-1377)}$$
$$v(t)=\iota(t)\,v_{in}+(1-\iota(t))\,v_{tr}\qquad\text{(china.py:1378)}$$
(`mem_value: constant`: $v(t)=\iota(t)[v_0+\beta(t)\max(0,v_b-v_0)]+(1-\iota(t))v_{tr}$, 1821, 1827.)

Bottleneck (`bottleneck_mode: min`, canonical; `_bottleneck` 1346-1366):
$$Y=\min\Big(\min_{g\notin HBM}\text{chips}_g,\ \min_{g\in HBM}\text{chips}_g+\text{extra}\Big)\qquad\text{(china.py:1411)}$$
CES variant ($\sigma$ = `conv.ces_sigma`, $\rho=(\sigma-1)/\sigma$, scaled so equal inputs return themselves):
$$\text{CES}(x)=x_{\min}\Big(\tfrac1n\sum_i (x_i/x_{\min})^{\rho}\Big)^{1/\rho},\quad Y=\text{CES}\big(\text{CES}(\text{logic}),\ \text{CES}(\text{HBM})+\text{extra}\big)\qquad\text{(china.py:1381-1404)}$$
Yield variant: $Y=\text{chips}_{lg}\,[y_f+(1-y_f)\min(1,\ \text{chips}_g/\text{chips}_{lg}\ (g\ne lg,\text{non-HBM}),\ (\min HBM+\text{extra})/\text{chips}_{lg})]$ (1360-1365).
Utilisation (drives wear and `litho_need`):
$$u_g=\min(1,Y/\text{chips}_g)\qquad\text{(china.py:1360)}$$
Per-step diagnostics (2128-2130):
$$W_L=\min_{\text{logic}}\text{cap}_g,\quad H_{out}=y_H\min_{\text{HBM}}\text{cap}_g,\quad \eta(t)=\eta_{Z0}\,(1-\gamma\,\text{down})\qquad\text{(china.py:2208-2210)}$$
`hbm_headroom: binding` acts in `_groups` (china.py:899; core.py:863-880): it scales each HBM group's headroom (hence $\tau_W$), not here.

---

### 7. Chip growth: chip output → compute added (china.py:1930-1949, 2198-2202, 2315-2323)

$$\gamma(t)=\operatorname{\_grown}(t\Delta t)=(1+g)^{t\Delta t}\Big(\frac{1+g\,\ell}{1+g}\Big)^{\max(0,\,t\Delta t-q_b)},\ g=p[\text{conv.chip\_growth\_q}],\ \ell=p[\text{conv.growth\_late\_share}]\qquad\text{(china.py:337-342, 1930)}$$
($q_b$ = quarters from start to `conv.growth_break_yr`, floored at 0; `growth_phase: two`.) With `chip_growth_hbm: logic` ($Y_l$ = output
in grown logic units):
$$\text{chip\_rate}(t)=\frac{Y_l}{\gamma(t)^{s_y}},\qquad \text{made}(t)=Y_l\,\gamma(t)^{1-s_y}\qquad\text{(china.py:2200-2202, 2315-2317)}$$
(`all`: $\text{made}=\text{chip\_rate}\cdot\gamma(t)$, 2235.) Roadmap slip (`chip_growth_cut`, **none** canonically):
$\text{made}=\text{chip\_rate}\cdot\text{\_grown}(t\Delta t-\text{slip})$, $\text{slip}\mathrel{+}=s_y\min(1,\text{loss})\Delta t$ (2238-2242).

---

### 8. Starting stock and the frontier-usable (FU) definition (china.py:1824-1920, 2054-2101)

`stock_def: fu`, `fu_threshold: T2k` (2,000-accelerator clusters). Entry weights (FU shares):
$$w_{made}=w_{stockpile}=p[\text{conv.fu.share\_new.T2k}],\ w_{lic}=p[\text{nonfab.licensed.fu\_share.T2k}],\ w_{smug}=p[\text{nonfab.smuggled.fu\_share.T2k}],\ w_{rent}=p[\text{nonfab.rented.fu\_share}]\,(=1),\ w_{comp}=p[\text{nonfab.compliant.fu\_share.T2k}]\qquad\text{(china.py:1835-1840)}$$
(`stock_def: all`: all $w=1$.) Starting stock in quarters of t=0 output (`stock_scope: with_offshore`; `stock_idc: none`, so idc$=0$;
`compliant_stock0: in`):
$$n_0=p[\text{conv.fu.N\_Z0\_quarters.T2k}]+\text{idc}\,w_{lic}+c_{s0}\,w_{comp},\quad c_{s0}=\frac{p[\text{conv.compliant\_stock0}]}{p[\text{conv.output\_mh100e\_q}]}\qquad\text{(china.py:1841, 1856-1866)}$$
$$N_Z(0^-)=n_0\,Y_0\qquad\text{(china.py:1920)}$$
Leased share of the starting stock (`rent_fu_bound: record`), with $r_0$ = `conv.rent_stock0`:
$$r_0'=\min\Big(p[\text{conv.fu.rent\_share\_max.T2k}],\ r_0\frac{p[\text{conv.N\_Z0\_quarters}]\,w_{rent}}{n_0}\Big)\qquad\text{(china.py:2054-2057)}$$
(0 under `stock_scope: in_china`.) Age profile (retire lifetime/split): life $L_b=\operatorname{round}(\text{conv.life\_max\_q}/\Delta t)$ (split),
built over $B=\min(L_b,\max(1,\operatorname{round}(\text{conv.N\_Z0\_quarters}/\Delta t)))$, bins capped at $B+T$; `stock_age: young`:
$$\text{by\_age}[a]=N_Z(0^-)\frac{(1+g_s\Delta t)^{-a}}{\sum_{a'<B}(1+g_s\Delta t)^{-a'}},\ a<B,\quad g_s=p[\text{conv.stock\_growth\_q}]\qquad\text{(china.py:2084-2097)}$$
$$\text{rent}[a]=r_0'\,\text{by\_age}[a],\qquad \text{by\_age}\leftarrow\text{by\_age}-\text{rent}\ \ (\text{owned})\qquad\text{(china.py:2098-2101)}$$
(constant retirement: $\text{rent}=r_0'N_Z$, $N_Z\leftarrow N_Z-\text{rent}$, 1980-1982.) Under fu the excluded chips form the
**scattered pool** (§13).

"Installed" stock / compute in the downstream vocabulary = `out["N_Z"]` / `out["C"]` on this FU stock (headline); `out["installed"]` in
the dict is a **parts** quantity (installed parts by slot), not chips. The all-chips stock is a separate run with `stock_def: all`
(`phase2.series`, `report_stock_all: headline`).

---

### 9. Non-fab streams (china.py:1961-2038, 2265-2314) [b:1853-1917, 2404-2450; j:1110-1172]

`chip_imports: true`, `nonfab: components` (so `conv.import_share` is not read; `import_shape: absolute` only affects the merged path).
Streams $k\in$ (licensed, smuggled, stockpile, rented, compliant) (`compliant: stream`, `nonfab_keys` 37-39). $q=t\Delta t$.

Licensed state (`licensed_state: mixed`):
$$\text{state}=\begin{cases}\text{fill}&p[\text{nonfab.licensed.u}]<p[\text{nonfab.licensed.fill\_prob}]\\ \text{ration}&\text{else}\end{cases},\quad \ell=p[\text{nonfab.licensed.share\_state}]\qquad\text{(china.py:1972-1974)}$$
Base rates:
$$x_k(t)=x_{k}^{0}(1+g_k)^{q}\ \ (k\in\{\text{stockpile}\}),\qquad x_k(t)=x_k^0(1+g_k^{near})^{\min(q,4)}(1+g_k^{late})^{\max(q-4,0)}\ \ (k\in\{\text{rented},\text{smuggled},\text{compliant}\})\qquad\text{(china.py:1976-1983, 1997-1999)}$$
($x^0_k$ = `nonfab.<k>.share`; two-phase under `nonfab_growth: two_phase`.) Licensed under the cap (`licensed_cap: all`):
$$x_{lic}(t)=\ell\,(1+g_{ration})^{q}\ \text{(ration)},\qquad x_{lic}(t)=\ell\ \text{(fill, flat)}\qquad\text{(china.py:1988-1989)}$$
$$x_{stockpile}(t)\leftarrow x_{stockpile}(t)\,\mathbb 1[\text{year}_t<p[\text{nonfab.stockpile.end\_yr}]]\qquad\text{(china.py:1990)}$$
Remote-access rule in **both arms** (`rented_rule: drawn`; since D287 `rule_prob` 0.8|1|1, `rule_enact_q` 0, `cut_lag_q` 0|0|0 since D302 (section 6.11a), `rule_reach`
0.2|0.55|0.9):
$$t_r=\operatorname{steps}(p[\text{rule\_enact\_q}]+p[\text{cut\_lag\_q}])\ \text{if } p[\text{rule\_u}]<p[\text{rule\_prob}]\text{ (else }T),\qquad x_{rent}(t)\leftarrow x_{rent}(t)\big(1-p[\text{rule\_reach}]\mathbb 1[t\ge t_r]\big)\qquad\text{(china.py:2005-2009)}$$
(`enacted`: every draw, with `.RASA` timing rows.) Licensing concession (`licensed_add`, M+conc-chips only), on the concession ramp:
$$\varrho(t)=\operatorname{clip}\Big(\frac{\Delta t\sum_{u\le t}\text{eased}_u}{\max(p[\text{concession.licensed\_ramp\_q}],\Delta t)},0,1\Big),\qquad x_{lic}\leftarrow x_{lic}\Big(1+\frac{a\,\varrho(t)}{\ell}\Big)\qquad\text{(china.py:2013-2015)}$$
($a$ = `concession.licensed_add_<state>`.) US cap, cumulative over the run, in both states under `licensed_cap: all`, raised by a
concession under `licensed_cap_rise: concession`:
$$K(t)=\frac{p[\text{nonfab.licensed.cap}]}{p[\text{nonfab.x\_unit\_mh100e}]}\big(1+p[\text{concession.cap\_rise}]\varrho(t)\big)\qquad\text{(china.py:2024-2026)}$$
$$x_{lic}(t)\leftarrow\min\Big(x_{lic}(t),\ \frac{\max\big(0,K(t)-\sum_{u<t}x_{lic}(u)\Delta t\big)}{\Delta t}\Big)\qquad\text{(china.py:2027-2028)}$$
Reach of a lever on stream $k$ (`import_cut: true`): lever = `CHIPS_<k>` if that measure key is in $c_A$, else `CHIPS`:
$$\chi_k(t)=\text{win}_{\text{lever}(k)}(t)\cdot\text{frac}(\text{lever}(k))\cdot p[\text{reach:lever}(k)\ \text{or}\ \text{nonfab.}k\text{.reach}],\qquad \chi_{comp}\equiv0\qquad\text{(china.py:2030-2032)}$$
(In M: no CHIPS key → $\chi_k\equiv0$.) With a rented measure beside the bill (`CHIPS_rented`, RASA) and the drawn rule
$b_t=p[\text{rule\_reach}]\mathbb 1[t\ge t_r]$, the scenario's cut relative to the baseline:
$$\chi_{rent}(t)\leftarrow1-\frac{1-\max(\chi_{rent}(t),b_t)}{1-b_t}\qquad\text{(china.py:2036-2038)}$$
HBM-import cut (memory tiers): $\text{chips\_cut}_t=\text{win}_{\text{lever(mem)}}\text{frac}\cdot p[\text{scenario.import\_reach}]$ (1807-1808).

Per step (after the demand response, §10):
$$F_k(t)=x_k(t)\,Y^0_{rate}(0)\,(1-\chi_k(t)),\qquad \text{leased}(t)=x_{rent}(t)\,Y^0_{rate}(0)\qquad\text{(china.py:2308-2310)}$$
$$I(t)=\sum_{k\ne rent}F_k(t),\quad I_{in}(t)=\sum_{k\ne rent}w_kF_k(t),\quad L_{in}(t)=w_{rent}\,\text{leased}(t)\qquad\text{(china.py:2311-2313)}$$
$$\text{inflow}(t)=I(t)+\text{leased}(t)(1-\chi_{rent}(t))\qquad\text{(china.py:2314)}$$
(`nonfab: merged` variant: $I=\text{import\_share}\cdot Y_{rate}\cdot(1-\text{chips\_cut})$ less the leased share, 2187-2190.)

---

### 10. Demand response (`demand_response: on`, scenario arm only; china.py:53-107, 2278-2307) [b:128, 2418-2445; j:1123-1162]

Set-up (`demand_setup`): lag $\Lambda=\max(1,\operatorname{steps}(p[\text{nonfab.response.lag\_q}]))$; `switch` = mixed state drawn
ration; fill-state alternative flow and cap:
$$A(t)=p[\text{share\_fill}]\big(1+a_{fill}\varrho(t)/p[\text{share\_fill}]\big),\qquad K_{dr}(t)=K(t)\ \ (\text{capped})\qquad\text{(china.py:94-106)}$$
Per step, shortfall of domestic output $\Lambda$ steps earlier and stock gap:
$$s_t=\max\Big(0,1-\frac{\text{made}(t-\Lambda)}{\max(\text{made}^0(t-\Lambda),\epsilon)}\Big)\ (t\ge\Lambda),\qquad \text{gap}_t=\max(0,N_Z^0(t)-N_Z(t))\qquad\text{(china.py:2281-2284)}$$
Lift test with latch (`licensed_lift: latch`):
$$\text{on}_t=\big(p[\text{nonfab.licensed.u}]<p[\text{fill\_prob}]+p[\text{nonfab.licensed.kappa}]\,s_t\big)\ \lor\ \text{lifted}_{t-1}\qquad\text{(china.py:2290-2292)}$$
Ration flow within the cap ($\text{cum}$ = cumulative licensed): $x_l=\min\big(x_{lic}(t),\max(K_{dr}(t)-\text{cum},0)/\Delta t\big)$ (2206-2208). Switched
flow, capped so the response never over-restores the stock:
$$\tilde x_l=\begin{cases}\max\big(x_l,\ \min(A(t),\max(K_{dr}(t)-\text{cum},0)/\Delta t)\big)&\text{on}_t\\ x_l&\text{else}\end{cases},\quad d_l=w_{lic}Y^0_{rate}(0)(1-\chi_{lic})\Delta t,\quad \tilde x_l\leftarrow\min\big(\tilde x_l,\ x_l+\text{gap}_t/d_l\big)\qquad\text{(china.py:2293-2298)}$$
$$\text{gap}_t\leftarrow\max(0,\text{gap}_t-d_l(\tilde x_l-x_l)),\quad \text{cum}\mathrel{+}=\tilde x_l\Delta t,\quad x_{lic}(t)\leftarrow\tilde x_l\qquad\text{(china.py:2299-2302)}$$
Smuggled response ($e_s$ = `nonfab.smuggled.e_short`, $d_s=w_{smug}Y^0_{rate}(0)(1-\chi_{smug})\Delta t$):
$$x_{smug}(t)\leftarrow\begin{cases}x_s+\text{gap}_t/d_s& x_s e_s s_t>\text{gap}_t/d_s\\ x_s(1+e_s s_t)&\text{else}\end{cases}\qquad\text{(china.py:2303-2307)}$$
$\text{added}=d_l(\tilde x_l-x_l)+d_s(x_{smug}-x_s)$ goes to the response cohort tracker. The response acts before the lever's reach, so a
measure that closes a channel carries no response. Rented compute has no response (scenario reads its pool from the baseline).

`response_cap: held` (china.py:2220-2234): after retirement, with $\tilde N_Z$ = owned + rented in reach,
$$\text{excess}=\tilde N_Z(t)-N^0_Z(t)>0\ \Rightarrow\ \text{remove } \min(\text{excess},\textstyle\sum\text{resp})\ \text{from resp (and by\_age), youngest cohort first}\qquad\text{(china.py:2220-2234)}$$
$$\text{add}_{in}=\min\big(\text{added},(\text{made}_{in}+I_{in})\Delta t\big),\quad \text{resp}\leftarrow\text{shift}(\text{resp}\cdot f_t)+\text{add}_{in}\qquad\text{(china.py:2340, 2355-2356)}$$

---

### 11. Rented compute: leased pool, termination, run-off (china.py:2039-2072, 2211-2219, 2335-2338, 2345-2358) [b:1918-1955, 2328-2339; j:1026-1048, 1204-1212]

`rental = chip_imports ∧ (components ∨ import_rental: access)` → true canonically (`import_rental: owned` is irrelevant under
components). Operators' drain (`rented_termination: true`):
$$\delta=(1-p[\text{nonfab.rented.termination\_yr}])^{\Delta t_{yr}},\qquad \text{rent}\leftarrow\delta\cdot\text{rent}\ \text{each step}\qquad\text{(china.py:2065, 2335-2336)}$$
Pool update (split): $\text{rent}\leftarrow[L_{in}\Delta t,\ (\text{rent}\cdot S_0)_{0..A-2}]$ with the **unstretched** survival $S_0$ (2277-2278);
(constant: $\text{rent}\leftarrow(1-\rho)^{\Delta t}\text{rent}+L_{in}\Delta t$, 2269; lifetime: shift, 2286-2287).

Read of leased compute in reach. Without run-off (`rented_runoff: none`):
$$\text{rented}(t)=\begin{cases}\sum\text{rent}\ \ (\text{rent}\leftarrow(1-p[\text{rule\_reach}])\text{rent at }t=t_r)&\text{baseline}\\ \text{rented}^0(t)\,(1-\chi_{rent}(t))&\text{scenario}\end{cases}\qquad\text{(china.py:2216-2218)}$$
With run-off (`rented_runoff: mixed`, canonical; D-HC-61): run-off table (`runoff_table` 135-183), $n$ = `runoff_now`, branch G drawn
where `runoff_gf_u < runoff_gf_prob`, term $K=\max(1,\operatorname{round}(\text{contract\_term\_q}/\Delta t))$, window $w$ = `wind_q`,
shape `linear`:
$$F(y)=z-\frac{z^2}{2w},\ z=\min(y,w);\qquad S_W[\tau]=\operatorname{clip}\Big(\frac{F((\tau+1)\Delta t)-F(\tau\Delta t)}{\Delta t},0,1\Big)\qquad\text{(china.py:165-180)}$$
$$S_G[\tau]=\Big(1-\frac{\Delta t}{0.55\,\text{term}}\Big)^{\tau},\qquad A[\tau]=(1-n)\begin{cases}S_G[\tau]&\text{G}\\S_W[\tau]&\text{W}\end{cases}\qquad\text{(china.py:156-182)}$$
Access of a covered cohort entered at step $e$, age $a$, under a rule in force on $[s,e_n)$ (`runoff_access` 186-198; `age_on` = G and
the pool has ages, true under split):
$$\mathcal A(t)=\begin{cases}1&t<s\ \lor\ t\ge e_n\\0&e\ge s\ (\text{new lease, barred})\\ (1-n)\mathbb 1[a<K]&\text{age\_on}\\ A[t-s]&\text{else}\end{cases}\qquad\text{(china.py:197-198)}$$
Weights, baseline ($r_b$ = rule reach, step $t_r$) and scenario (lever $(s_a,e_a,r_a)$ from `runoff_lever`, 260-268):
$$H_b=\begin{cases}1&e\ge t_r\\1-r_b(1-\mathcal A_b)&\text{else}\end{cases},\qquad H_s=\begin{cases}H_b\big(1-r_a(1-\mathcal A_a)\big)&\text{CHIPS lever}\\ \text{nested: }G/(1-r_b)\ \text{or}\ G&\text{CHIPS\_rented}\end{cases}\qquad\text{(china.py:208-220)}$$
$$G=1-x(1-\min(\mathcal A_a,\mathcal A_b))-(r_a-x)(1-\mathcal A_a)-(r_b-x)(1-\mathcal A_b),\ x=\min(r_a,r_b)\qquad\text{(china.py:215-216)}$$
Read (`_runoff_read` 240-257; cohort $j$ entered at $t-1-j$, age $j+1$):
$$\text{rented}(t)=\begin{cases}\sum_j\text{rent}_jH_{b,j}&\text{baseline}\\ \text{rented}^0(t)\frac{\sum_j\text{rent}_jH_{s,j}}{\sum_j\text{rent}_jH_{b,j}}&\text{scenario (den}>0;\ \text{else }\text{rented}^0(1-\chi_{rent}))\end{cases}\qquad\text{(china.py:244-257)}$$
In M ($\chi_{rent}\equiv0$, no lever) the scenario reads the baseline's leased compute bit for bit. Under constant retirement the pool
is split into three entry classes via `pre_b`, `pre_a`:
$$\text{pre}_b\leftarrow(1-\rho)^{\Delta t}\text{pre}_b+L_{in}\Delta t\,\mathbb 1[t<t_r],\qquad \text{pre}_a\leftarrow(1-\rho)^{\Delta t}\text{pre}_a+L_{in}\Delta t\,\mathbb 1[t<s_a]\qquad\text{(china.py:2345-2348)}$$
RASA/IFR: the drawn rule *is* the Commerce IFR (D287) in both arms; RASA as a bill measure is `measures: [RASA]` (variant `rasa_bill`;
`CHIPS_rented`, reach `nonfab.rented.rule_reach`, lag `nonfab.rented.rasa_lag_q`) or the rule in every draw (`rasa_enacted`). CSA =
`CHIPS_smuggled` (reach `nonfab.smuggled.reach.NDAA`, lag `csa_lag_q`); OVERWATCH = `CHIPS_licensed` (reach `nonfab.licensed.reach.NDAA`,
no lag key) (config 3600-3611). None is on in the canonical headline.

### 11a. The IFR rule as now parameterised (D287, D-HC-69; D302-D304, D-HC-76; D-HC-80)

The drawn remote-access rule (`rented_rule: drawn`) *is* the Commerce IFR (FR Doc. 2026-23529, 15 CFR 744.24), in **both arms**. No
code changed in fix round 3; rows and one row's meaning did. Rows (params/china_phase7_q4q6.csv, params/hillclimb_v3.csv,
params/hillclimb_dan.csv):

| row | low \| central \| high | role |
|---|---|---|---|
| `nonfab.rented.rule_u` | 0 \| 0.5 \| 1 | the draw's uniform |
| `nonfab.rented.rule_prob` | 0.8 \| 1 \| 1 | the rule is in force in the draw iff $u<\text{prob}$ |
| `nonfab.rented.rule_enact_q` | 0 \| 0 \| 0 | quarters after 2027Q1 |
| `nonfab.rented.cut_lag_q` | 0 \| 0 \| 0 | D302 (was 0\|0\|1): the rule is in force before the model starts; slow enforcement is the reach's leakage |
| `nonfab.rented.rule_reach` | 0.2 \| 0.55 \| 0.9 | share of the rented stream and of the covered leased pool the rule removes |
| `nonfab.rented.runoff_now` | 0.02 \| 0.08 \| 0.25 | share of the covered pool cut at once |
| `nonfab.rented.runoff_gf_u` | 0 \| 0.5 \| 1 | the branch draw's uniform |
| `nonfab.rented.runoff_gf_prob` | 0.1 \| 0.3 \| 0.5 | values kept; **meaning since D303 / D-HC-80**: P(unlicensed service by legacy data centres continues past day 90) (was: P(grandfathering)) |
| `nonfab.rented.wind_q` | 0.33 \| 1.04 \| 4 | D302 (central was 1.33): window of the linear wind-down; central = 2 x 0.52 q (day 90 after publication on 19 Nov 2026 is 0.52 q after 2027Q1; the linear shape's mean exit time is $w/2$) |
| `nonfab.rented.contract_term_q` | 8 \| 16 \| 24 | branch G: contracts run to term |
| `nonfab.rented.rule_enact_q.RASA`, `.cut_lag_q.RASA` | 0 \| 0 \| 0 | `rasa_enacted` variant only (D302 set `.cut_lag_q.RASA` to 0) |
| `nonfab.rented.rasa_lag_q` | 0.33 \| 2.33 \| 6.33 | lag of the bill measure `CHIPS_rented` (config 3604); live only where no rule is drawn (note corrected, D302) |

Rule draw and step (china.py:2005-2008):
$$\text{rule}=\mathbb 1[u_{rule}<\pi_{rule}],\qquad t_r=\begin{cases}\operatorname{round}\big((q_{enact}+q_{lag})\cdot\text{spq}\big)&\text{rule}\\ T\ (\text{never})&\text{else}\end{cases}\qquad\text{(china.py:2005-2008; core.py:466-467)}$$
With the current rows $t_r=0$ in every rule draw (both arms): the rule acts from 2027Q1, before any bill cut. $P(\text{rule})=\pi_{rule}$,
which is 1 at the central, so the median draw has the rule.

Rented stream, both arms (china.py:2009):
$$\text{stream}_{rent}(t)\leftarrow\text{stream}_{rent}(t)\,\big(1-r_b\,\mathbb 1[t\ge t_r]\big),\qquad r_b=p[\texttt{rule\_reach}]$$
Bill lever and rule on the same compute (scenario arm; china.py:2035-2038):
$$\chi_{rent}(t)\leftarrow1-\frac{1-\max(\chi_{rent}(t),\,b(t))}{1-b(t)},\qquad b(t)=r_b\mathbb 1[t\ge t_r]$$
Leased pool, run-off (`rented_runoff: mixed`): the rule's reach on the existing pool is $r_{b}^{ro}=r_b\,\mathbb 1[t_r<T]$ (china.py:2070);
the pool's covered share runs off as E79-E85 (section 5.8 above and section 11) with the branch
$$gf=\mathbb 1[u_{gf}<\pi_{gf}]\qquad\text{(china.py:146-147)}$$
Branch G (probability $\pi_{gf}$; now: service continues past day 90 without a licence) keeps a covered cohort, less $n$ at once, until
its contract term ($(1-n)\mathbb 1[a<K]$ on aged pools, $K=\operatorname{rint}(\text{term}/\Delta t)$; geometric $q_g^{\tau}$ otherwise).
Branch W (probability $1-\pi_{gf}$; now: legacy service stops near day 90) winds the covered cohort down over $w$ quarters, linearly
(`rented_wind_shape: linear`), read as the shape's mean over each step (E80-E81; china.py:160-180). With $w=1.04<\Delta t\cdot2$ the
central wind-down is gone within the second step: $A[0]=(1-n)\,(F(1)-F(0))=(1-n)\cdot0.5192$, $A[\tau\ge1]=(1-n)\cdot\max(0,F(\tau+1)-F(\tau))$,
$F(y)=z-z^2/2.08$, $z=\min(y,1.04)$, so $A[1]=(1-n)\cdot0.00077$ at the centrals ($F(1.04)-F(1)$), 0 after.
The bill's lever in the scenario arm still runs on its own clock (`runoff_lever`, china.py:260-268), and since the rule's step is 0,
the bill adds to the leased pool only $r_a$ beyond the rule's reach (E84 nested, or E84 with $H_b$).

---

### 12. Retirement, ageing and the scarcity response (china.py:2073-2132, 2341-2367) [b:1960-2015, 2489-2525; j:1215-1247]

`retire_mode: split` (canonical), $L_e$ = `conv.life_econ_q`, $L_{max}$ = `conv.life_max_q`, ages $a_i=i\Delta t$:
$$S(a;L)=\frac{1}{1+e^{(a-L)/\varsigma}},\ \varsigma=\frac{L}{4}\frac{\sqrt3}{\pi},\qquad f_i(L)=(1-\rho_{ph})^{\Delta t}\frac{S(a_i+\Delta t;L)}{S(a_i;L)},\ f_{A-1}=0,\ L\leftarrow\min(L,L_{max})\qquad\text{(china.py:2114-2121)}$$
Scarcity (`scarce_life: china`), $k$ = `conv.keep_share`, the stretch only in a scenario short of the baseline at the step:
$$\lambda=\frac{k}{1-k},\quad s^{sc}_t=\max\Big(0,1-\frac{N_Z(t)}{N^0_Z(t)}\Big),\quad f_t=f\big(L_e(1+\lambda s^{sc}_t)\big)\ \text{ if } s^{sc}_t>0\text{ else } f(L_e)\qquad\text{(china.py:2111-2112, 2351-2352)}$$
$$\text{by\_age}\leftarrow\big[(\text{made}_{in}+I_{in})\Delta t,\ (\text{by\_age}\odot f_t)_{0..A-2}\big],\qquad N_Z^{own}=\textstyle\sum\text{by\_age}\qquad\text{(china.py:2353-2354)}$$
Variants: constant, $N_Z\leftarrow(1-\rho)^{\Delta t}N_Z+(\text{made}_{in}+I_{in})\Delta t$ (2264); lifetime, a pure shift with life
$\operatorname{round}(1/(\rho\Delta t))$ and, with scarce_life, an `old` pool of bins beyond life (2280-2283) of which
$$\text{kept}(t)=\min\big(k\max(0,N^0_Z(t)-N_Z(t)),\ \textstyle\sum\text{old}\big)\qquad\text{(china.py:2235)}$$
is counted (0 under split). Efficiency classes (`eta_mode: vintage`, not canonical): bins decay at $(1-\rho)^{\Delta t}$, new chips
split between the two nearest classes of $\text{down}$ (2248-2254).

---

### 13. Stock reading, power and compute (china.py:2211-2241, 2391-2474) [b:2339-2361, 2561-2665]

Stock reported at step $t$ (before this step's additions and retirement; i.e. additions at $t$ first appear in $N_Z(t+1)$):
$$N_Z(t)=N_Z^{own}(t)+\text{rented}(t)-\text{removed}_{resp}(t)+\text{kept}(t)\qquad\text{(china.py:2219-2236)}$$
FU entry and scattered additions:
$$\text{made}_{in}(t)=w_{made}\,\text{made}(t),\qquad \text{scat}_{in}(t)=(1-w_{made})\text{made}(t)+\sum_{k\ne rent}(1-w_k)F_k(t)+(1-w_{rent})\text{leased}(t)\qquad\text{(china.py:2324-2327)}$$
Power (sized on the baseline; scenario reuses it):
$$P_Z(t)=(1+m)\frac{N^0_Z(t)\,p_Z}{\eta_{Z0}},\ m=p[\text{conv.P\_Z\_margin}]\qquad\text{(china.py:2392-2393)}$$
(`power_stock`, off: lagged by `conv.power_lag_q`, 2318-2320.) Compute, `eta_mode: cohort` (canonical; 2334-2363). Chips made below full
efficiency, survival by cohort ($\Sigma$ from `_cohort_share`, 1377-1387: $\Sigma_{t,c}=\prod_{u=c+1}^{t-1}f_u[u-c-1]$):
$$\omega_c=\text{made}_{in}(c)\Delta t\,\mathbb 1[\eta(c)<\eta_0],\qquad O_{t,c}=\Sigma_{t,c}\,\omega_c\qquad\text{(china.py:2424-2428)}$$
$$\text{full}_t=p_Z\max\Big(0,N_Z(t)-\sum_cO_{t,c}\Big),\qquad \text{need}_t=\frac{\text{full}_t}{\eta_0}+\sum_c\frac{p_ZO_{t,c}}{\eta(c)}\qquad\text{(china.py:2436-2439)}$$
$$C(t)=\begin{cases}\min\big(P_Z\eta_0,\ \text{full}_t+\text{BF}(P_Z-\text{full}_t/\eta_0;\ p_ZO_{t,\cdot},\eta(\cdot))\big)&P_Z<\text{need}_t\\ N_Z(t)\,p_Z&\text{else}\end{cases}\qquad\text{(china.py:2440-2443)}$$
with BF = `_best_first` (power to the most efficient cohorts first, 1369-1374). In the baseline $\eta\equiv\eta_0$ so $C^0=N^0_Zp_Z$.
`eta_mode: stock`: $C=\min(N_Zp_Z,\ P_Z\eta(t))$ (2364-2366).

Scattered pool (fu; `_scattered` 1390-1398), same retirement with the unstretched survival, compute $=p_Z\times$ chips:
$$X_0=\max(0,n_{all}+\text{idc}+c_{s0}-n_0)\,Y_0\cdot\text{profile},\qquad X\leftarrow[\text{scat}_{in}(t)\Delta t,\ (X\odot S_0)_{0..A-2}],\quad C_{sc}(t)=p_Z\textstyle\sum X\qquad\text{(china.py:2454-2458)}$$
$$\text{spare}(t)=p[\text{conv.scattered\_usable}]\,(1-p[\text{conv.use\_share\_scattered}])\,C_{sc}(t)\qquad\text{(china.py:2459)}$$
Compute in use (`used_compute: true`, `use_trend: true`; `core.used`, core.py:1376-1389), FU rows `conv.fu.*`:
$$\upsilon(t)=\text{ramp}\big(\text{year};\,y_0,\,\text{use\_share\_end\_yr};\,\upsilon_0,\,\max(\upsilon_0,\upsilon_{end})\big)\qquad\text{(china.py:2466-2467)}$$
$$C_{used}(t)=\min\Big(\upsilon(t)\,C^0(t),\ \big(\upsilon(t)+\mu(1-\upsilon(t))\big)C(t)+\text{spare}(t)\Big),\ \mu=p[\text{conv.fu.idle\_usable}]\qquad\text{(core.py:1386-1389; china.py:2468)}$$
`C_used_flat` uses $\upsilon\equiv\upsilon_0$, `C_used_trend` the ramp, whatever `use_trend` says (2390-2393).

Litho uptime floor (`litho_uptime_floor: record`, off): $U_{lg,W}\leftarrow\max(U_{lg,W},\ p[\text{litho.uptime\_floor}]N_{lg,W})$ for
$t<f+\operatorname{steps}(\text{uptime\_floor\_q})$ (2582-2583).
litho_uptime_floor (robustness only) holds the whole Western scanner fleet's running share, the AI subfleet's and the rest's alike
(the floor acts before the split), at the lowest annual utilisation the row retains from the 2023-26 record (0.935, SMIC 2025;
SMIC's 2023-24 downturn lows left out as demand-driven) for 8 quarters. The record is fab- and company-level utilisation, mostly
non-AI output (YMTC NAND; SMIC consolidated), so the floor mainly sustains non-AI output. The record's fabs ran on supply outside
the modelled channels (stocks, trading-company sourcing, non-US service; D-HC-37), so neither litho's own pools nor the rest's
held output's wear on other groups' pools come from the channels (the AI side's wear still draws on them): the parts' pools read the unfloored count $U^{parts}_{lg,W}$, and the
rest's wear rule reads the litho group's rest throughput from it,
$\text{raw\_rest}_{lg}-(U_{lg,W}-U^{parts}_{lg,W})\,\tau_W\,b\,\text{svc}_{rest}\,\text{gain}$ (D-RS-FLT-03). The AI chain and the
rest's reported output keep the floored count.

---

### 14. Per-quarter update order (china.py:2157-2374) [b numpy 2204-2537; j `run_loop` 923-1258]

For each step $t$:

1. **Tools up by group and vintage** (2080-2110): per slot, tools no part covers; cohort parts `_step_cohort` (failures, repairs,
   arrivals; part A) and `can_run`; `u_pre` = min over cohort slots; flow parts `_receive_flow` (consumables, only for tools otherwise
   up); $U=\min(u_{pre},\min_\sigma \text{up}_\sigma)$; record `U_parts`; litho floor (off); binding slot to `limit`. [j:973-1004]
   $$U_{g,v}(t)=\min\big(N_{g,v},\ \min_\sigma \text{up}_\sigma\big),\ \ \text{up}_\sigma=\max(0,1-\textstyle\sum_{p\in\sigma}\text{share}_p)N_{g,v}+\sum_{p\in\sigma}\text{can\_run}_p\qquad\text{(china.py:2166-2182)}$$
2. **Reallocation** `allocate` for every group → $UA$ (2113). [j:1005]
3. **Litho throughput** `litho_raw` = $R_{lg}$ on $UA$ (2115); `need` = baseline's `litho_need` (2117); `lgain` (2118).
4. **Chain output** `_chain_output` → cap, chips, $Y$, $u_g$, down (2119); un-grow chip_rate (2120-2122). [j:1014]
5. **Imported HBM stock** update; `mem_drawn`, `mem_fitted` (2123-2127).
6. **Diagnostics** $W_L$, $H$, $\eta(t)$ (2128-2130).
7. **Leased compute in reach** `rented(t)` (run-off read or baseline × (1−cut)); add to $N_Z$ (2131-2139). [j:1026-1048]
8. **Response cap held**: remove excess over $N_Z^0(t)$ from the response cohorts (2140-2154). [j:1049-1065]
9. **Kept old chips** (lifetime only), record $N_Z(t)$ and `chip_rate(t)`; strip rented → owned (2155-2159). [j:1072]
10. **litho_need**, binding group `bind`, `util`, `chips` (2160-2163).
11. **Wear**: flow parts consume $\min(S,\ n\cdot\text{running}\cdot\text{rate}\cdot u_g)$; cohort exposure $=u_g\min(1,U^{parts}/\text{up})$; parts
    records; baseline records `exog` (2165-2183). [j:1020]
    $$\text{use}_p=\min\big(S_p,\ n_p\,\text{running}_p\,\text{rate}_p\,u_g\big),\quad \text{exposure}_p=u_g\min\big(1,U^{parts}_{g,v}/\text{up}_\sigma\big)\qquad\text{(china.py:2251, 2256)}$$
12. **Non-fab** (2187-2234): merged inflow (variant) or components: demand response on licensed then smuggled (2198-2227); per-stream
    $F_k$, leased, $I$, $I_{in}$, $L_{in}$; `inflow`. [j:1110-1172]
13. **Domestic compute made** `made` (growth, hbm_logic, slip) and `entered`/`scattered_in` (2235-2247). [j:1177-1203]
14. **Vintage bins** (eta vintage only) (2248-2254).
15. **Drain** of the leased pool (and pre-rule parts under constant) (2255-2258). [j:1204-1212]
16. **Response additions** `add_in` (2259-2260).
17. **Retirement and entry**: constant / split (stretched economic life) / lifetime; response cohorts and leased pool aged alongside
    (2261-2287). [j:1215-1247]
18. **New tools** arrive with parts installed: $N_{g,W}\mathrel{+}=M_g(t)\Delta t$, $N_{g,D}\mathrel{+}=A^{q}_g(t)\Delta t$, cohort bin 0 of each part
    $\mathrel{+}=n_p\,\text{share}_p\cdot\text{new}$ (2288-2294). [j:1248]
    $$N_{g,W}(t+1)=N_{g,W}(t)+M_g(t)\Delta t,\qquad N_{g,D}(t+1)=N_{g,D}(t)+A^{qual}_g(t)\Delta t\qquad\text{(china.py:2369-2371)}$$

After the loop: rest output (2296-2309), `licensed_fill` (2310), $P_Z$ (2312-2320), old-power cost (off), $C$ (2321-2368), scattered
pool and spare (2369-2379), compute in use (2380-2393).

Batch-twin order differences (no numerical effect; equality tested): the kernel runs the wear block before the stock block (j:1020 vs
china.py:2245), and the numpy path computes `litho_raw` inline (b:2300).

---

### 15. Measures, concessions and folds as they act in this block

| Mechanism | Where it acts here | Lines |
|---|---|---|
| MATCH tool/part/service cuts | `cut(...)` passed to `_groups`/`_parts` (part A); `slip_cut` | 1621-1625, 1868 |
| Certification route, deadline imposition | `cert`, `win` | 1493-1499 |
| US fold (M-fold) | `concedes`, `eased`, `relief_k`; `cert_extra` slips allies' certification in fold draws | 1488-1501 |
| Ally easing/following, reimposition | `ally_ease`, `relief_of`, leak restart on reimposition | 1512-1534, 1565-1567 |
| Licensing concession (`licensed_add`) | licensed stream ramp; cap rise | 1933-1946 |
| Remote-access rule (IFR, D287) | rented stream and leased pool, both arms | 1925-1929, 1988-1992, 2131-2138 |
| RASA / CSA / OVERWATCH (`measures`) | `CHIPS_rented/smuggled/licensed` reach via `win` and `reach:` row; RASA nested with the rule | 1805-1806, 1950-1958 |
| CHIPS lever (M+chips, phase-2 A1-A3) | all non-fab reach rows; imported HBM flow; leased pool | 1807, 1950, 1962 |
| Retaliation (TC, R4, `deal.q`) | **not read by the China block** | — |

---

### 16. Outputs returned (`out`, china.py:2139-2146 and after the loop)

| Key | Meaning | Unit | Read downstream by |
|---|---|---|---|
| `C` | installed compute of the counted (FU) stock | compute units (≈ $Y_0$-quarters × $p_Z$) | **delay metric, headline `installed`** (phase2._level, scenarios.delta) |
| `C_used`, `C_used_trend`, `C_used_flat` | compute in use (§13) | as C | delay metric `used_trend`, `used_flat` |
| `N_Z` | counted stock at step start incl. rented in reach and kept | chips/compute units | scenario replay (`base["N_Z"]`: DR gap, response cap, scarcity), run.py |
| `chip_rate` | domestic chip output, ungrown | chips/q | scenario replay (`start`, merged inflow), info |
| `made` | domestic compute added (grown), all chips | units/q | DR shortfall, info (`nonfab_*` shares) |
| `inflow` | non-fab additions (all chips, rented after cut) | units/q | info |
| `nonfab[k]` | each stream after reach | units/q | info |
| `rented` | leased compute in reach | units | scenario replay |
| `P_Z`, `power_bound` | power, power-bound flag | — | replay, info |
| `eta`, `W_L`, `H`, `litho_raw`, `litho_need`, `slip` | diagnostics; `litho_need` replayed for kappa | — | replay, run.py |
| `mem_drawn`, `mem_fitted` | HBM imports drawn, capacity tier fitted | chips/q | info `mem_fitted_share` |
| `U`, `N`, `util`, `chips`, `bind`, `limit`, `A` | tools, utilisation, chips by group, binding group/slot | — | info (`regime`, `bind_hbm`), replay (`util[g][0]` for idle_pool, `chips` for TSV) |
| `Q`, `S`, `a`, `m`, `installed`, `slots`, `exog` | parts pools, arrivals, imports, installed parts, slots; baseline import paths | parts | replay (`exog`) |
| `realloc` | raw_ai, raw_rest, raw_rest_even, moved, short, near_used by group | — | replay (raw_ai/raw_rest), rows `short_*`, `moved_*` |
| `rest`, `rest_even`, `fade` | rest-of-fleet output vs baseline; scanner fade (AI, rest) | share | `rest_loss`, `fade_loss_*` |
| `licensed_fill` | drawn licensed state is fill | bool | p4out |
| `C_scattered` | scattered pool compute (fu) | as C | (spare inside C_used) |

The delay metric (`phase2.series`, `bseries`) reads `C` (installed, headline `HEAD = "installed"`), `C_used_trend`, `C_used_flat`
of scenario and baseline, dates the scenario level on the baseline path (`lag`, `lag_basis: falls_out`) and reports $3\times$ quarters
as months; the all-chips columns come from a second run with `stock_def: all`.

---

### 17. Flags read

Scope: every `cfg["model"]` key and scenario `c_A` key `simulate` and its in-scope helpers branch on. Canonical values from
`runs/p6-4199c1bd08bb/config.yaml` `model:` (absent → code default noted). Flags read only inside `_groups`/`_parts`/`cert`/`reach`
belong to part A and are not repeated, except where `simulate` itself reads them.

| flag | options | canonical | file:line | ids cited |
|---|---|---|---|---|
| measures | list of RASA, CSA, OVERWATCH | [] | china.py:1449 | D261, BILLS, RASA |
| hbm_kr_sg (model) | bool | true | china.py:363 (via 1426) | phase 7, Q7 |
| hbm_vendors | lever, b21 | b21 | 360, 1646 | decision 7 |
| kr_sg_scenarios | all, mirror | all | 1432 | Q20 |
| integer_tools | bool | false | 1445 | Q19 |
| hbm_whole_tools | bool | false | 1451 | Q7, Q19 |
| sunset (and c_A `sunset`) | bool | true (M: false) | 1478; core.py:490 | H.R. 8170 3(h) |
| late_cert | none, imposed, deadline | deadline | 1484-1498 | A6, decision 9 |
| fold_cert | fold, always | fold | 1492 | FIX-014 |
| leaky_cuts | bool | true | 1542; 518 | — |
| leak_scope | goods, all, class | class | 1542, 1607-1609 | — |
| ally_leak_scope | all, part, service, class | part | 517 | MT2, FE7-3 |
| leak_runoff | step, exponential | step | 1580 | D-HC-13, D215, D-HC-02 |
| service_reach (+ bis_response, service_reach_base, imposed_service_row, cb_service_compliance) | q8/broad; …; compliance/denial; full/drawn | q8; unspecified; by_category; compliance; full | 1550-1602 via reach.py:86-207 | D198, D199, D-HC-64 |
| service_text | introduced, substitute | introduced | 1605 | — |
| partial_cut | linear, service, convex | linear | 1615 | — |
| tool_vendors | lever, share | share | 1618 | — |
| china_pre_cut | none, service, installed, all | service | 1633 | — |
| fleet_split | bool | true | 1643 | phase 4 |
| realloc_lags | own, common | (absent → own) | 1681 | FIX-008 |
| idle_tools | bool | false | 1683 | A0b.3 |
| idle_kinds | bool | true (inert: idle_tools off) | 1689 | Q3 handoff |
| idle_pool | gross, net, net_ai | net (inert) | 1699 | FIX-060 |
| rest_headroom | bool | true | 1705, 2305 | decision 8 |
| realloc_hbm_yield | bool | true | 1714 | Q3-P18 |
| parts_room | donors, none | donors | 1730 | FIX-084 |
| realloc_install | oem, unserviced | oem | 483 | MT2, FE5-8 |
| kappa_mode | uptime_ratio, capacity_need | capacity_need | 1746 | — |
| bottleneck_mode | min, ces, yield | min | 1748 | — |
| stock_def | all, fu | fu | 1764 | Q4 handoff |
| fu_threshold | T1k, T2k, T10k | T2k | 1765 | Q4 |
| stock_scope | with_offshore, in_china | with_offshore | 1779 | Q18, Q4-P03/P07 |
| stock_idc | none, high | none | 1788 | Q4 |
| compliant_stock0 | none, in | in | 1796 | block DR item 3, CC |
| import_shape | share, absolute | absolute | 1800 | — |
| import_cut | bool | true | 1808, 1950, 2193 | — |
| memory_tiers | bool | true | 1818 | — |
| mem_basis | output, logic | logic | 1824 | FIX-083, HBM2 |
| mem_value | constant, share | share | 1831 | MEMT, RTL M3 |
| alt_tier_tsv | off, on | off | 1839 | QV |
| chip_imports | bool | true | 1846 | — |
| baseline_growth | bool/"chip" | true | 1850 | — |
| growth_phase | constant, two | two | 338 | — |
| chip_growth_cut | none, shortfall, tools | none | 1856 | — |
| chip_growth_hbm | all, logic | logic | 1867 | CGH, FE4-8, D267 |
| nonfab | merged, components | components | 1881 | phase 3 |
| compliant | none, stream | stream | 39 | block CC, D265 |
| licensed_state | uniform, mixed (ration/fill) | mixed | 1890 | phase 4 |
| nonfab_growth | single, two_phase | two_phase | 1900 | Q6 |
| licensed_cap | false, true, all | all | 49, 1907, 1936 | FX11, AR11 #3 |
| rented_rule | none, drawn, enacted | drawn | 1925 | Q6, RASA D260, D287, D-HC-69 |
| licensed_cap_rise | none, concession | concession | 1945; 104 | Q16 |
| demand_response | off, on | on | 88 | block DR, FE2 F1, D268 |
| licensed_lift | quarterly, latch | latch | 92 | FX13, AR13 F4 |
| response_cap | step, held | held | 93 | FX16 |
| import_rental | owned, access | owned (inert under components) | 1959 | — |
| eta_mode | stock, vintage, cohort | cohort | 1960, 2321-2334 | — |
| retire_mode | constant, lifetime, split | split | 1964 | Q4 handoff |
| rent_fu_bound | one, record | record | 1976 | FX13, AR13 F3(b) |
| rented_termination | bool | true | 1985 | Q6 |
| rented_runoff | none, mixed, grandfather, wind | mixed | 130, 1988 | D-HC-61 (v3 change 1) |
| rented_wind_shape | linear, cliff, late_ramp | linear | 143 | D-HC-61, review_1 F1 |
| stock_age | even, young | young | 2014 | — |
| scarce_life | none, china, both | china | 2032, 2048 | debate 4 |
| old_power | par, cost | par | 2052 | — |
| litho_uptime_floor | off, record | off | 2073 | QV, AR13 F2(c), D-HC-37 |
| power_stock | bool | false | 2318 | phase 3 |
| used_compute | bool | true | 2380 | — |
| use_trend | bool | true | 2386 | D088 |
| c_A: realloc | none, mix, floor, full, drawn | M: none | 652 | phase 4 |
| c_A: concession_q/_u/_prob, relief:*, relief_levers | — | M-fold | 1488-1503 | A4, FIX-014 |
| c_A: cert_extra:L, lag:L, deadline_q:L, impose_q:L, imposed:L | — | M: lag, deadline, impose | 1491-1499, 1564 | FIX-014, A6 |
| c_A: leak:L, leak_extra:L, leak_window_q(:L), leak_decay_q(:L) | — | M: NL,JP,KR,SG | 1557-1585 | A5, D-HC-13, D-HC-02 |
| c_A: ease_*:L, ease_joint_*:L, ease_after_us:L, reimpose_*:L | — | M-fold-allies, M-NLsolo… | 1512-1534 | A4, decision 4 |
| c_A: service:L, eff:L, off:item, part:/tool: keys | — | M: service:US 1.0 | 1594-1625 | — |
| c_A: hbm_kr_sg | true, extend | true | 1426-1438 | Q7, Q20 |
| c_A: CHIPS, CHIPS_<k>, reach:<lever> | — | absent in M | 1805-1808, 1950-1958 | D260, D261 |
| c_A: licensed_add | number/row | M+conc-chips only | 1891-1895, 1933 | phase 3/4 |

Count: 69 model-flag rows (73 flags individually: the service_reach row bundles four reach-module flags read through `simulate`) plus 9
rows of scenario `c_A` key families.

Comment-default vs code-default mismatches (config sets all of them, so no effect on the canonical run): `licensed_cap_mode` docstring
says "all (default from FX11)" but `.get("licensed_cap", False)` (43-50); `stock_def` comment "fu (default)" vs `.get(..., "all")`
(1756, 1764); `response_cap` "held (default)" vs `.get(..., "step")` (76, 93); `rented_runoff` "mixed (default)" vs `.get(..., "none")`
(120, 130); `hbm_whole_tools` comment "false (default)" vs `.get(..., True)` (1446, 1451); `idle_pool` "net (default)" vs "gross" (1695,
1699); `parts_room` "donors (default)" vs "none" (1728-1730); `leak_runoff` "step (default)" vs "exponential" (1568, 1580);
`chip_growth_hbm` "logic (default…)" vs "all" (1858, 1867); `mem_value` / `mem_basis` likewise. "Default" in comments means
`configs/toy.yaml`, not the `.get` fallback.

---

### 18. Code vs docs disagreements (code wins)

Consolidated and re-verified against the docs of 2026-11-17 in section 12 (items B1-B12 there).


### 19. Equation count

LaTeX display equations in this file: **96** (counted as display-math blocks).

## 7. West layer (model/west.py `_sites`; batch model/bwest.py:393-905)

Canonical West configuration: `west_mode: sites`, `west_inputs: p3` (input lists `west.sites_p3`), `west_hardware: true`, `west_nodes: true`, `west_supply: own_gate`, `west_v4: [optics, yttrium, power2, ai_board]`, `storage_mode: ups_bess` (read only by the unused `segments` mode). The `segments` branch (model/west.py:97-171) runs only under `west_mode: segments` (variants spec_v1, west_segments, subtier, storage_as_spec); it is documented at the end of this section for completeness.

### 7.1 Pre-processing of rows (model/west.py:92-99)
In order: `v4_cfg` (merge listed v4 channels into lists/model flags; model/core.py:603-652) → `derived` → `share_rows` (model/core.py:517-534) → `subtier_rows` (model/core.py:820-849) → `derisk_rows` (model/core.py:553-564) → `v4_rows` (model/core.py:766-779).

$$\texttt{west.}j\texttt{.china\_share} = \texttt{exposure}_j \times \texttt{origin\_share}_j\quad j\in\{\text{nd\_magnet}, \text{dy\_magnet}\}\ (\text{split}); \text{ gallium joint}\tag{7.1}$$
(`nd_magnet_share: split`, `dy_magnet_share: split`, `gallium_share: joint`; D219, D221.)

Sub-tier netting (`subtier_shares: net`, for $j \in$ `west.effective_shares` = gallium, inp, germanium, faraday, tungsten), with $k_j = \sum_n \texttt{node.}n.j\texttt{.share}\cdot \texttt{upstream}_{n,j}$ and effective share $E_j$:
$$D_j = \max\!\left(0, \frac{E_j - k_j}{1-k_j}\right),\qquad \texttt{upstream}_{n,j} \leftarrow \texttt{upstream}_{n,j}\cdot \begin{cases}E_j/k_j & k_j>E_j\\ 1 & \text{else}\end{cases}\qquad\text{(model/core.py:838-843)}\tag{7.2}$$
so $D + (1-D)k = E$.

v4 channels (canonical): `optics` (adds input `optics_parts` to hardware.optics, in_gate, outbid_upstream; R4-family texts with `optics_module: 1.0` get `optics_parts: 1.0`; twins `west.optics_module.{supply_own, sub_cover, outbid, stock_months, reroute}`), `yttrium` (sets `west_gas_inputs: true`; yttrium soften_delayed/outbid_upstream; texts with `optics_module: 1.0` and `hf: 1.0` get `yttrium: 1.0`; twins `west.yttrium.{dc_share, outbid, pre_cut}`), `power2` (sets `west_gas_inputs: true`; site inputs switchgear, hvcable, genset, chiller; gas source input gtpart; all in_gate; R4 texts cut them at 1.0), `ai_board` (hardware.chips input `ai_board`, in_gate; R4 texts cut it; twins `west.electronics.{china_share, dc_share}`). Config: runs/p6-4199c1bd08bb/config.yaml `west.v4` (4083-4188). **The twins apply in every run, including the TC texts** (v4_rows does not depend on the text), while the retaliation additions only reach R4-family texts (`optics_tc` and `yttrium_tc`, which would extend TC, are not listed).

### 7.2 Uses, gates, demand
Uses $u$: `site` (site inputs), power sources $k \in$ {grid, gas, solar_storage} (sources' inputs; grid none, gas `gtpart` under `west_gas_inputs`), hardware layers `hw:chips` (tungsten, hf, ai_board), `hw:optics` (inp, germanium, faraday, optics_module, optics_parts), `hw:power_electronics` (gallium) (config `west.sites_p3` + v4). Use per unit: $q_{j,u} = p[\texttt{west.}j\texttt{.q\_}u]$ else $p[\texttt{west.}j\texttt{.q}]$, times `input_dep` for a source's dependent share (model/west.py:390). Rising use: $q_{j,u,t} = q_{j,u}(1+\texttt{q\_growth}_j)^{t\Delta t}$ (model/west.py:593).

Gate path (model/west.py:174-196):
$$G_t = (1+r)^{t\Delta t}\ \text{(constant)};\quad \text{ceiling: } r = \max\{r' \le r_0 : \textstyle\sum_t (1+r')^{t\Delta t} \le \frac{\texttt{gate\_ceiling}-1}{\rho\,\texttt{gate0}\,\Delta t}\},\ \rho=\min(1,\texttt{site\_gate\_ratio})\tag{7.3}$$
(60-step bisection, model/west.py:186-191; canonical `west_gate_shape: ceiling`). Option `two`: $G_t \leftarrow G_t\left(\frac{1+r\,s_{\text{late}}}{1+r}\right)^{\max(0, t - t_{\text{break}})}$.

Per-quarter gates at $t=0$ (model/west.py:391-396), with margin $m = 1+\texttt{west.chip\_margin}$ (or the drift path, model/core.py:808-817; canonical constant):
$$g^0_k = \texttt{gate0}\,P_{W0}\frac{\texttt{src.}k\texttt{.share}}{\sum_{k'}\texttt{src.}k'\texttt{.share}},\quad g^0_{\text{site}} = \texttt{gate0}\,P_{W0}\,\texttt{site\_gate\_ratio},\quad g^0_{\text{hw}} = \texttt{gate0}\,P_{W0}\,m\tag{7.4}$$

`west_demand_base: binding` (model/west.py:405-407): $n^0_{\text{site}} = \min(g^0_{\text{site}}, \sum_k g^0_k)$, $n^0_{\text{hw}} = m\,n^0_{\text{site}}$, else $n^0 = g^0$.

Baseline demand per quarter at $t=0$ (model/west.py:406-407), with hardware life $L$ = steps(`west.hw_life_q`), $\mathrm{ret}_0 = m P_{W0}/(L\Delta t)$, failure share $f_u$:
$$d^0_j = \sum_{u\ni j} q_{j,u}\Big(n^0_u + \mathbb{1}[u\in\text{hw}](\mathrm{ret}_0 + f_u m P_{W0})\Big) + \texttt{upkeep}_j\,q_{j,\text{site}}\,P_{W0}\tag{7.5}$$

### 7.3 Supply capacity and floors
Ratio $\phi_j = \texttt{west.supply\_slack}\cdot\texttt{supply\_ratio0}_j$, replaced by $\texttt{west.}j\texttt{.supply\_own}$ for own-supply inputs under `west_supply` ≠ common (model/west.py:414-421; `own_supply`, model/core.py:894-898: nd_magnet only under `nd_magnet_supply: own`). Spare Chinese share $\sigma_j$ = `west.spare_china_share` or own `west.<j>.spare_china`.

`west_supply_growth: demand` (model/west.py:655-658):
$$\mathrm{cap}_{j,t} = \phi_j\, d^0_j \max\!\big((1+\texttt{supply\_growth}_j)^{t\Delta t}, G_t\big)\,\Delta t\tag{7.6}$$

own_gate floor (model/west.py:458-464, 660-663): for tracked inputs (in_gate, plus every input without a supply_own row and those in `own_floor` under `west_floor: unsourced`), $\mathrm{cap}_{j,t} \leftarrow \max(\mathrm{cap}_{j,t}, \mathrm{need}^0_{j,t})$ where $\mathrm{need}^0$ is the baseline's order (replayed from the baseline run in scenarios). `west_gate_spare: own` → no relative netting (model/west.py:448-453 skipped).

Stocks: $X_{j,0} = \frac{\mu_j}{3} d^0_j$, $\mu_j$ = `stock_own` (if `west_stock: own` and row exists) else `stock_months` (model/west.py:478-482).

### 7.4 Per-quarter order (model/west.py:573-808)
For each $t$:
1. **Record and darken** (model/west.py:592-597): 
$$\mathrm{dark}_t = \min\!\Big(B^{\text{site}}_t, \max_j \frac{\mathrm{owed}_j}{q_{j,\text{site},t}}\Big),\qquad P_{W,t} = \min\big(B^{\text{site}}_t - \mathrm{dark}_t,\ \textstyle\sum_k B^k_t\big)\tag{7.7}$$
2. **Hardware ageing** (model/west.py:598-605): cohort vector $a_u$ (length $L$); retire oldest + failures; shift; new cohort = pipeline arrivals $\mathrm{pipe}_u[t]$:
$$\mathrm{ret}_{u,t} = a_{u,L-1} + f_u\Delta t\textstyle\sum_{i<L-1} a_{u,i},\qquad a_u \leftarrow (\mathrm{pipe}_u[t],\ a_{u,0:L-2}(1-f_u\Delta t))\tag{7.8}$$
Initial fleet "young": $a_{u,i} \propto (1+\texttt{gate0}\Delta t)^{-i}$, total $m P_{W0}$ (model/west.py:473-475).
3. **Hardware in service** (model/west.py:612-614), essentiality $e_u$ = `west.hw.<layer>.essential`:
$$H_t = \min_u\big[(1-e_u)\max_{u'} S_{u'} + e_u S_u\big]\tag{7.9}$$
($S_u$ = built, plus kept old hardware under `scarce_life: both`, not canonical: `scarce_life: china`.)
4. **Asks** (model/west.py:626-642): plan $\Pi_u \mathrel{+}= g^0_u G_t\Delta t$; 
$$\mathrm{ask}_u = \max\!\big(0, \min(\Pi_u - B_u,\ g^0_u G_t \Delta t (1+\texttt{catchup}))\big)\tag{7.10}$$
hardware: $\mathrm{ask}_u = \max(0, \min(R_u + \mathrm{leaving}_u - B_u - \mathrm{coming}_u,\ g^0_u G_t\Delta t(1+\texttt{catchup}) + \max(\mathrm{ret}_u, \dots)))$ with reach $R_u = m(P_{W,t} + \Delta t\sum_{\tau=t}^{t+\ell_u-1} G^{\text{gate}}_\tau)$, $\ell_u$ = lead. Sites not ahead of power: $\mathrm{ask}_{\text{site}} \le \max(0, \sum_k B^k + \mathrm{due}_t - B^{\text{site}})$ (model/west.py:644).
5. **Per input $j$** (model/west.py:645-756):
   - upkeep owed: $\mathrm{owed}_j \mathrel{+}= \texttt{upkeep}_j\,q_{j,\text{site}}(B^{\text{site}} - \mathrm{dark})\Delta t\,(1-\delta_j)$, deferred share $\delta_j$ = `west.hw_keep_share` for refresh inputs (electronics) under `west_upkeep: defer`, accrued to `later` (model/west.py:645-649).
   - wanted $w_j = \sum_u q_{j,u,t}\mathrm{ask}_u + \mathrm{owed}_j + \mathrm{later}_j$.
   - order (model/west.py:659-664): $o_{j,t} = \min\big(\mathrm{cap}_{j,t},\ \max(0, w_j + \frac{\mu_j}{3} d^0_j G_t - X_{j,t})\big)$.
   - Chinese share (model/west.py:666, 678): $\chi_{j,t} = \texttt{china\_share}_j\big(1 - \texttt{sub\_cover}_j\,\mathrm{ramp}(y_t; \texttt{sub\_start}, \texttt{sub\_end}, 0, 1)\big)(1-\texttt{pre\_cut}_j)$.
   - retaliation depth, `retal_depth: total` (model/west.py:667-674): $c^Z_j \leftarrow \max(0, c^Z_j - \pi_j)/(1-\pi_j)$, $\pi_j$ = `pre_cut`; then $c = c^Z_j\,\mathrm{shape}_t$ (section 8).
   - softeners (model/west.py:678-691):
   $$\mathrm{depth} = c\,(1-\pi_j),\quad c_{\text{routed}} = c(1-\texttt{reroute}_j),\quad c \leftarrow c_{\text{routed}}(1-\alpha_j)^{\mathbb{1}[t\ge t_{\text{cut}}+\texttt{resp\_lag}_j]}(1-\texttt{design\_out}_j)^{\mathbb{1}[t\ge t_{\text{cut}}+\texttt{design\_lag}_j]}\tag{7.11}$$
   `held` = $c_{\text{routed}}(1-\texttt{design\_out}_j)$ after the design lag under `west_design: outside`.
   - allied nodes (`west_nodes`, model/west.py:695-705), $\mathrm{dep}_{j,n} = \texttt{node.}n.j\texttt{.share}\cdot\texttt{upstream}_{n,j}$, buffer $b_t = 0$ for $(t-t_{\text{cut}})\Delta t < \texttt{node.stock\_q}$ else $1 - \texttt{node.soften\_ceiling}\cdot\mathrm{clip}\big(\frac{(t-t_{\text{cut}})\Delta t - \texttt{stock\_q}}{\texttt{soften\_full\_q}}, 0, 1\big)$ (model/west.py:564-567):
   $$n^{\text{frac}}_{j,t} = \min\!\Big(1, \sum_n \mathrm{dep}_{j,n}\max(c^Z_{\text{node}:n},\ \texttt{cascade}\cdot c^{Z,\text{net}}_j)\,\mathrm{shape}_t\, b_t\Big)(1-\texttt{design\_out}_j)^{\mathbb{1}[\cdot]},\quad n^{\ell}_j = n^{\text{frac}}_j\cdot \mathrm{nonchina}_j\tag{7.12}$$
   ($c^{Z,\text{net}}_j$ = the netted direct depth under `node_depth: net`; nonchina = $\chi(1/\text{origin}-1)$ or $1-\chi$, model/west.py:704-705.)
   - `west_slack` (false canonical) priority give-back (model/west.py:706-710).
   - market share still arriving $\kappa = \max(0, 1 - c\chi - n^\ell)$ (model/west.py:713); other buyers per DC unit $\omega_j = (1-\texttt{dc\_share}_j)/\texttt{dc\_share}_j$; normal demand $N_{j,t} = \mathrm{need}^0_{j,t}$ if tracked else $\min(\mathrm{cap}, d^0_j G_t\Delta t)$.
   - outbidding (`west_outbid_form: cut`, `west_outbid: always`, no lag; model/west.py:718-720):
   $$\mathrm{met} = N\big(\kappa + ob_j\min(1-\kappa, \omega_j\kappa)\big)\tag{7.13}$$
   - deliverable before the soften clock (model/west.py:721-722): $D = \mathrm{met} + (\mathrm{cap}-N)\max(0, 1 - c(1-\pi_j)\sigma_j - n^{\text{frac}}(1-\sigma_j))$.
   - **soften clock** (`west_soften_cap: supply`, `west_soften_path: typed`; model/west.py:726-739): $\mathrm{room} = (t-t_{\text{cut}})\Delta t / F_j$ (if $c_{\text{routed}}>0$), $F_j$ = own `west.<j>.soften_full_q` else common; for `soften_delayed` inputs (dy_magnet, nd_magnet, gallium, germanium, tungsten + yttrium via v4) $\mathrm{room} \leftarrow \max(0, (\mathrm{room}-w)/(1-w))$, $w = \min(\texttt{west.soften\_delay}, 1-10^{-9})$. If room < 1:
   $$\ell = \min\big(1,\ \mathrm{held}\cdot\chi^{*}(1-\mathrm{room}) + n^\ell\big),\quad \chi^* = \chi_{t_{\text{cut}}}\ \text{for soften\_delayed under west\_sub\_budget: limit, else}\ \chi_t\tag{7.14}$$
   $$\mathrm{in\_use} = \begin{cases}N(1-\ell) & \bar o = N\\ \bar o - N\ell - (\bar o - N)\min(1, c_{\text{routed}}(1-\pi_j)\sigma_j + n^{\text{frac}}(1-\sigma_j)) & \text{else}\end{cases},\ \bar o = \max(N, \min(\mathrm{cap}, o^0_{j,t}))\tag{7.15}$$
   $$\mathrm{spare\_held} = (\mathrm{cap} - \bar o)\max(0, 1 - \mathrm{depth} - n^{\text{frac}}(1-\sigma_j))\tag{7.16}$$
   `west_outbid_cap: outside`, for $j \notin$ outbid_upstream (model/west.py:736-738, 199-205): $\mathrm{in\_use} \mathrel{+}= \min\big(N\,ob_j\min(\ell, \omega_j(1-\ell)),\ ob_j\max(0, N - \mathrm{in\_use} - \mathrm{spare\_held})\big)$; then $D \leftarrow \min(D, \mathrm{in\_use} + \mathrm{spare\_held})$.
   - shortage diagnostic $\max(0, 1 - D/N)$; availability (model/west.py:749): $A_j = \max(0, X_j + \min(o_j, D) - e_j\Delta t)$ ($e_j$ = other draw on the stock per quarter).
   - site alternative (`west_site_alt`; model/west.py:752-756): after `site_alt_lag_q` from the cut, $s_j = \min\big(\texttt{site\_alt}_j(q_{j,\text{site}}\mathrm{ask}_{\text{site}} + \mathrm{owed}_j),\ \max(0, o_j - D)\big)$ added to $A_j$, usable by the site only, not stocked.
6. **Upkeep first call** (model/west.py:757-759): $\mathrm{used} = \min(\mathrm{owed}_j, A_j)$.
7. **Build site, then sources in priority order** (model/west.py:762-782): $\mathrm{cover}_j = \min(1, A_j/(q_{j,u}\mathrm{ask}_u))$, $\mathrm{done}_u = \mathrm{ask}_u\min_j \mathrm{cover}_j$ (dependent sources: $\mathrm{ask}_u(1 - \mathrm{dep}_u(1-\min\mathrm{cover}))$); $A_j \mathrel{-}= q_{j,u}\mathrm{done}_u$; a source's shortfall share `src_flex` moves to free sources after `src_flex_lag_q` ($\mathrm{due}_{t+\text{lag}}$; model/west.py:776-780, 786-788).
8. **Deferred upkeep** from what is left (model/west.py:783-785).
9. **Hardware last** (model/west.py:789-805): powered $= m\min(B^{\text{site}}-\mathrm{dark}, \sum_k B^k)$; $\mathrm{cover} = \min(1, \min_j A_j/(q_{j,u}\mathrm{want}_u))$; started hardware enters $\mathrm{pipe}_u[t+\ell_u]$.
10. `west_idle_stock: banked` → $X \leftarrow A$ (no cap at the baseline's stock).

### 7.5 West compute (model/west.py:811-818)
$$N_{W,t} = H_t\,\frac{\eta_W}{p_W}\ \ (\texttt{west\_hardware}),\qquad C_{W,t} = \min(N_{W,t}\,p_W,\ P_{W,t}\,\eta_W) = \eta_W\min(H_t, P_{W,t})\tag{7.17}$$
($\eta_W$ = `west.eta_W` compute per unit power, $p_W$ = `west.p_W` power per chip.) Without the hardware layer, $N_W = m P_W\eta_W/p_W$ in the baseline and replayed in scenarios. In-use measure (`used_compute`; model/west.py:57-61, model/core.py:1376-1389): $C^{\text{used}} = \min\big(u\,C^0,\ (u + v(1-u))C\big)$ with $u$ = `west.use_share`, $v$ = `west.idle_usable`.

The West path used in the delay is
$$\tilde C_{W,t} = C_{W,t}\cdot (1+\texttt{west.perf\_growth\_q})^{t}\quad(\texttt{west\_perf: fleet};\ \text{model/phase2.py:94-112, 247, 254})\tag{7.18}$$
(embodied variant: cumulative sum of positive increments each at that quarter's perf). The same factor multiplies scenario and baseline, so under `fleet` it cancels in the level ratio but not in the dated delay (it changes the baseline's growth rate that converts a level loss into months).

### 7.6 Segments mode (not canonical; model/west.py:97-171)
$\mathrm{d}P_k = \min(\text{gate}_k, \min_{j\in k} X_j/q_j)$; $P_W = (\text{ups\_only} + \text{both})/(1-s)$ with UPS/BESS split; $N_W = m P_W^0 \eta_W/p_W$ (exogenous chips). Read only under variants spec_v1, west_segments, subtier.

## 8. Retaliation (West inputs)

### 8.1 Texts (config 5955-6050, phase6.retaliation)
| Text | Keys | Role in canonical outputs |
|---|---|---|
| R0 | none | pairs (M-JPimposed, M-NLimposed, M-noJP, M-noNL, M) × R0 |
| TC | dy_magnet, nd_magnet, gallium, germanium, tungsten, inp, faraday, battery = `retal.TC.depth`; cascade 1.0 | headline hold |
| TCf | TC + `end_q: fold.q`, `relief: fold.retal_relief`, `relief_u: fold.u`, `relief_prob: fold.prob` | headline fold |
| TC6 | TC without battery | defined |
| R2w / R2w6 | historical-size package at `retal.R2.depth`, cascade `retal.cascade` | defined |
| R3 / R3NL | `node:JP` / `node:EU` = `retal.R3.depth` | defined |
| R4 | transformer, goes, dy_magnet, battery, electronics, pv, inp, gallium, germanium, faraday, tungsten, nd_magnet, hf, optics_module = 1.0; cascade 1.0 (+ v4 additions) | defined |
| R4opt, R4fab, TCw, R4y | diagnostics | defined |
| TCd / R4d | TC / R4 ended by a deal after `deal.q` quarters, relief 1 | defined |

Only R0, TC and TCf enter the canonical run's pairs (headline_grid6.csv has TC and TCf only; robust_pairs use TC, TCf, R0).

### 8.2 Time shape (model/west.py:64-89; batch model/bwest.py:170-201)
Value of a key: number, parameter, or product `a*b` of parameters. With window (3.2):
$$\mathrm{shape}_t = \mathbb{1}[t_{\text{first}}\le t<t_{\text{end}}]\prod_{k\in\{\cdot,2\}}\Big(1 - \rho_k\,\mathbb{1}\big[t \ge t_{\text{first}} + \mathrm{steps}(\texttt{end}k\texttt{\_q})\big]\,\mathbb{1}[\texttt{relief\_u} < \texttt{relief\_prob}]\Big)\tag{8.1}$$
($\rho_k$ = `relief`k, default 1.) For TCf: the West relief happens exactly in the draws where the US fold happens (`fold.u < fold.prob`), at `fold.q`, lifting share `fold.retal_relief`. For TCd/R4d ("deal.q"): relief 1 at `deal.q` in every draw.

### 8.3 Depth rows (model/core.py:499-510)
`tc_depth: split`: input $j$ whose value is `retal.TC.depth` reads its group row: gallium, germanium → `retal.TC.depth.metals`; dy_magnet, nd_magnet, faraday → `retal.TC.depth.ree`; battery → `retal.TC.depth.cells` under `tc_cells: own` (model/core.py:316-326). Group rows are drawn comonotone with `retal.TC.depth` (2.5), and the `fold` copula group moves `retal.TC.depth*` up with the fold factor.

Then (7.11) with `retal_depth: total`: a retaliation of stated depth $d$ on an input already under a live Chinese control $\pi$ withholds $\max(0, d-\pi)/(1-\pi)$ of what the control leaves, i.e. total withheld $\max(d,\pi)$.

### 8.4 Cascade and nodes
`cascade` = share of each direct cut that China also applies to allied suppliers' Chinese upstream for the same input; `node:<n>` cuts node $n$'s upstream directly (7.12).

## 9. The output metric: compute gap in months

### 9.1 Compute paths
- China: $C_Z$ = `run["C"]` of the China block (installed, frontier-usable: definitions in MATH_china_B; `stock_def: fu`, `fu_threshold: T2k`), `C_used_trend`, `C_used_flat` for the in-use measures. Selected by `_level` (model/phase2.py:22-26).
- West: $\tilde C_W$ (7.18).
Both read at quarter steps `grid.quarter_steps` (model/phase2.py:243, 254).

### 9.2 Delay (model/phase2.py:148-183; batch model/bseries.py:250-288)
Let $x^0_t = \ln\max(C^0_t, 10^{-300})$, $x^S_t = \ln\max(C^S_t, 10^{-300})$, $t = 0..n-1$ (quarters from 2027Q1).

*Falls out* (`lag_basis: falls_out`, model/phase2.py:127-145): if the baseline ever falls, define $\delta_k = x^0_k - x^0_{k-1}$, $\lambda_k$ = the last positive $\delta$ before $k$ ($10^{-3}$ if none), and
$$\mathrm{off}_t = \sum_{k\le t}\mathbb{1}[\delta_k<0](\lambda_k - \delta_k),\qquad x^0 \leftarrow x^0 + \mathrm{off},\ x^S \leftarrow x^S + \mathrm{off}\tag{9.1}$$
so the shifted baseline never falls and the scenario keeps its ratio to the baseline.

Backward/forward growth for extrapolation:
$$g_b = \max\!\Big(\frac{x^0_4-x^0_0}{4},\ \frac{x^0_{n-1}-x^0_0}{n-1},\ 10^{-3}\Big),\qquad g_f = \max\!\Big(\frac{x^0_{n-1}-x^0_{n-5}}{4}, 10^{-3}\Big)\tag{9.2}$$

For each $t$ with $|x^S_t - x^0_t| > 10^{-12}$ (else delay 0):
$$t' = \begin{cases} s + \dfrac{x^S_t - x^0_s}{x^0_{s+1}-x^0_s}, & x^S_t < x^0_t,\ s = \max\{s<t: x^0_s \le x^S_t\}\ \text{exists}\\[2mm] \dfrac{x^S_t - x^0_0}{g_b}\ \ (\text{censored}), & x^S_t < x^0_t,\ \text{no such } s\\[2mm] s - \dfrac{x^0_s - x^S_t}{x^0_s - x^0_{s-1}}, & x^S_t \ge x^0_t,\ s = \min\{s>t: x^0_s \ge x^S_t\}\ \text{exists}\\[2mm] n-1 + \dfrac{x^S_t - x^0_{n-1}}{g_f}, & \text{else}\end{cases}\tag{9.3}$$

$$\mathrm{delay}(t) = \mathrm{clip}(t - t',\ -80,\ 80)\ \text{quarters}\qquad(\texttt{CAP\_Q}=80,\ \text{model/phase2.py:14, 183})\tag{9.4}$$

i.e. $t'$ is found by **log-linear interpolation** between the two baseline quarters bracketing the scenario level, searching backward from $t$ (the *last* earlier baseline quarter at or below the level) when the scenario is below the baseline and forward (the *first* later quarter at or above) when above. Censored = level below everything the baseline showed up to $t$ (`censored` series; `share_censored` in bands).

### 9.3 Months and the gap (model/phase2.py:244-246, 257)
$$D_Z(k) = 3\,\mathrm{delay}_Z(t_{\text{cut}}+k),\quad D_W(k) = 3\,\mathrm{delay}_W(t_{\text{cut}}+k),\quad \mathrm{Gap}(k) = 3\,[\mathrm{delay}_Z - \mathrm{delay}_W](t_{\text{cut}}+k)\tag{9.5}$$
for $k = 0..K$, each measure $m \in$ {installed (headline), used_trend, used_flat}; series names `delay_china_<m>`, `delay_west_<m>`, `relative_<m>`. Positive gap = China falls further behind its own no-policy path than the West behind its own.

Beside it (installed only):
$$\mathrm{approx}(k) = 3\Big[\frac{-(x^S-x^0)}{\max(g^{(4)}_t, 10^{-6})}\Big]_Z - 3\Big[\cdot\Big]_W,\quad g^{(4)}_t = \frac{x^0_t - x^0_{t-4}}{4}\ (t\ge4),\ \frac{x^0_4-x^0_0}{4}\ (t<4)\tag{9.6}$$
(model/phase2.py:186-190), and
$$d_Z = \ln\frac{\max(C^S_Z, 10^{-9}C^0_Z)}{C^0_Z},\quad d_W\ \text{likewise},\quad \mathrm{REL}=100\,(1-e^{d_Z-d_W})\ \%\tag{9.7}$$
(model/phase2.py:83-84, 264-265). The all-chips stock (`stock_def: all`) is re-run for the headline texts (`report_stock_all: headline`) and gives `delay_china_installed_all`, `relative_installed_all` against the same West runs (model/phase2.py:210-220, 229-240, 258-260).

### 9.4 "Installed" and "frontier-usable"
The China block's `C` under `stock_def: fu` counts only compute in clusters of at least the `fu_threshold` (T2k = 2,000 chips) size class; `stock_def: all` counts every chip. The exact construction (which streams are frontier-usable, `rent_fu_bound: record`, `stock_scope: with_offshore`, `stock_idc`) is in MATH_china_B. "Installed" = the stock as built (C); "in use" = `used()` (model/core.py:1376-1389) with a use share path (`use_trend: true`: rising to `conv.use_share_end`; flat reading for `used_flat`).

### 9.5 Ties at thresholds
Every share-of-draws comparison uses `ties.gt/ge/lt/le` with tolerance `model.share_tie_tol` = 1e-9 months (model/ties.py:8-30; FIX-025), e.g. a claim holds iff $\mathrm{Gap} > X + \epsilon$.

## 10. Outputs and checks

| Output | Definition | Code |
|---|---|---|
| bands | quantiles 5/25/50/75/95 % and mean of each series by pair and $k$; slope = $x_k - x_{k-4}$ (months added per year), `share_unbounded` = share with slope ≥ 11 months/yr | model/phase2.py:356-376 |
| exceedance | $P(\text{series} > X)$, $X \in$ phase6.months {1,3,6,12,18,24,36} | model/phase2.py:379-388 |
| paired | $a-b$ on the same draws: bands, $P(d>X)$, $P(d<-X)$ | model/phase2.py:391-399 |
| divergence | $|\mathrm{Gap} - \mathrm{approx}|$ median, 95 %, share > 3 months | model/phase2.py:402-410 |
| headline_grid6.csv | per slice × regime (hold/fold) × policy × series × $k$: quantiles, share over 1/3/6/12 months, sign disagreement | model/p6out.py:78-98; model/p5out.py |
| claims | "relative delay (m) > X months at kq, a, r" for robust_pairs × measures × claim_quarters × months; Japan adopt-vs-imposed; Dutch vs Japanese lever | model/phase2.py:517-540 |
| ROBUSTNESS.csv | share of draws per claim × (bottleneck rule, spec); verdict | model/phase2.py:543-552; model/run.py:721-762 |
| verdict rule | robust iff min share ≥ 0.9; fragile iff min share < 0.7 or (min < 0.5 < max); else in between; robust false iff max share ≤ 0.1 | model/verdicts.py:38-48 |
| verdict sets | full; each certification scenario's specs; live (minus superseded specs, validation/robustness/spec_classes.csv) | model/verdicts.py:81-91 |
| floors | per size cell the largest robust threshold, smallest robust-false threshold, binding specs | model/verdicts.py:133-164 |
| mechanism_effects6.csv | each spec minus default, same draws, min rule | model/run.py:742-757; model/p4out.py |
| MC error | mean: sd/√n, "too close" if |mean−c| < 2 SE; share: binomial SE at the line; quantiles: order-statistic interval | model/mcerror.py:28-91 |
| depth slices | headline at held `retal.TC.depth` (with `.ree`); decisions: enact iff E[Gap at q] > c; flip depth by linear interpolation of the margin | model/depthslices.py |
| held slices | headline with one row held; paired median change | model/heldslices.py |
| cert headline | S.4281 pair × 5 certification scenarios × coherent BIS responses | model/p8bout.py; model/reach.py:216-247 |
| counsel | readings Q1-Q12 as settings; spread = max−min median; paired spread | model/p8bout.py |
| Morris/Sobol | on phase6 scalars, quantile design, screened rows excluded | model/phase2.py:598-717 |

Checks downstream of the run (pipeline, not model): `pipeline/runs/compare.py` (reproduction vs reference run), `pipeline/runs/replication.py` (first `replication_draws` draws on this platform), `make params` (params regenerate from derivations byte for byte), `make plan` (analysis plan hash), `make forecasts`, `tests/` (batch = per-draw, sharing lists).

## 11. Batch layer equivalence and sharing
- `bseries.enabled()` (model/bseries.py:48-56) routes ensembles through batch blocks; `MATCH_BATCH=0` runs the per-draw loop; same numbers.
- `model/sides.py`: lists of settings each side never reads (WEST_ONLY, CHINA_ONLY; `near_need` added to CHINA_ONLY at model/sides.py:50) so a China (West) block run is shared between robustness variants that differ only in West (China) settings; `verified()` drops any setting the other side names (model/sides.py docstring 1-20).
- `bseries.lag` reproduces `phase2.lag` with masks over the $(t,s)$ square (model/bseries.py:250-288): same last/first hit indices, same expressions.

## 12. Code vs docs disagreements (code wins), re-verified 2026-11-17

Docs read at d41bc8fd: docs/ODD.md (335 lines), docs/MODEL_CARD.md (124), docs/ASSUMPTIONS.md (584; its closing section "2026-11-17:
doc check against the code" and the bracketed "Superseded (2026-11-17 doc check)" notes), CONVENTIONS.md, analysis_plan/*.yaml,
params/*.csv notes. Fix round 1 (D-HC-74, item 4) brought the docs into line with the code for the draft's list; each item below was
re-checked by reading the current text. **Resolved** items are listed by number only, so the trail is kept.

### 12.1 Still open

| # | Where | Docs say | Code does |
|---|---|---|---|
| O1 (was B12) | params/phase7_q4q6.csv `nonfab.licensed.cap` note; params/phase8_sta.csv `concession.cap_rise` note | the cap binds in the fill state only | under canonical `licensed_cap: all` the cap binds both drawn licensed states (china.py:2016-2028; ODD:100 states it correctly) |
| O2 (was A16) | docstrings in model/china.py and model/core.py | call the canonical value "default" | the `.get(flag, default)` fallback is usually the rule before (e.g. `near_need` falls back to `pool`, china.py:1016, while canonical is `logic`); `scanner_slack` and `realloc_lags` are unset in the canonical config and read their fallbacks (True, `own`) |
| O3 (new) | docs/ODD.md:96 | the run-off's branches are "a grandfather or a wind-down branch on `nonfab.rented.runoff_gf_prob`" | the code's branch G is unchanged, but since D303 / D-HC-80 the row means P(unlicensed service by legacy data centres continues past day 90 of the IFR), not grandfathering; params note rewritten, ODD wording not |
| O4 (was A10, partly) | analysis_plan/analysis_plan.yaml:62 | lists `late_cert_lagged` among the robustness specs as an informative alternative | `cert.apply` drops `impose_q`/`deadline_q` for every switched mirror lever (cert.py:228-229), so under C-B-slow the spec is close to a no-op; ASSUMPTIONS' doc-check section now says so, the plan does not |
| O6 (was A-core 1; stale again) | docs/ODD.md:232-237 | "1,189 ranged rows among the canonical run's 1,438 ... 894 PERT, 168 uniform, 125 triangular, 2 split triangular" (true of p6-935d6759c35c) | after D302 set `nonfab.rented.cut_lag_q` and `.cut_lag_q.RASA` to 0\|0\|0, the canonical run p6-4199c1bd08bb has 1,187 ranged rows: 892 PERT, 168 uniform, 125 triangular, 2 split triangular (`core.ranged`, `core.family` on params/ under the run config; params_used.csv gives 1,187 too) |
| O7 (new) | docs/ODD.md:305 | "the robustness step runs 165 of them (166 specs with the default)" | after D299 (`cb_service_compliance`) and D301 (`near_need_pool`) the canonical run's ROBUSTNESS.csv has 168 specs (167 variants + default; config 6450-6451) |
| O5 (new) | docs/ODD.md:94 | "about 3.5% of draws have no rule" | PERT(0.8, 1, 1) has mean 0.967, so P(no rule) = 1 - E[prob] = 3.3% in expectation; the stated figure is a sample count, not wrong, but not the model's probability |

### 12.2 Code-internal points (not doc disagreements; unchanged code, still open)
- The licensed cap converts with the fixed `nonfab.x_unit_mh100e` (0.3); the IDC and compliant-stock additions use the drawn
  `conv.output_mh100e_q` (0.19|0.36|0.5) (section 6.9). Possibly an inconsistency.
- `out["N_Z"][t]` is the stock before step t's additions, so a quarter's output first counts at t+1 (section 6.14).
- Lags go through Python `round()` (banker's rounding: 2.5 -> 2) (`Grid.steps`, core.py:466-467).
- Surge at step 0 can offset a real loss if the cut is on at step 0 (section 5; not checked on draws).
- `rest_of` concentrates denied tools on the AI-fab share but splits them on the AI-subfleet share (section 5).
- No mechanism in the code is named "first call"; the nearest is the AI subfleet taking each donor channel first in `allocate`
  (`take`, china.py:1742-1746), plus the concentration of already-denied tools at AI fabs.
- `near_need` (FIX-086) changes only the AI side's terms; the parts channel's donors' room still uses $(1-s)$ while the AI side reads
  $\tilde s=s(1-h)$, so on the logic chain under `near_need: logic` the shares $\tilde s$ and $1-s$ do not sum to 1 (the CXMT share $sh$
  is in neither side's reallocation). This is the stated design (D301: "the rest of the fleet, 1 - s, is unchanged"), recorded here
  because a reader will ask.

- Not stated in these notes (found by the independent recompute, README.md): the definition of `share_sign_disagree` in
  headline_grid6.csv, and the time aggregation of the `nonfab_<k>_2027/2030` shares in draw_info (the data fit a calendar-year sum
  over one common denominator).
- The delay interpolation (9.1-9.4) cannot be recomputed from the committed outputs: no compute path is stored.

### 12.3 Resolved since the draft (re-checked in the current docs)
- Core/West: A-core 1 (ODD row counts were rewritten in round 1, but are stale again after round 3: see O6); 2 (delay: ODD:205-214 now gives log-linear interpolation, `lag_basis: falls_out`, censoring and the +/-80 q clip);
  3 (`sunset`: ODD:156-159); 4 (`west_gas_inputs`: ODD:132-133, ASSUMPTIONS:583); 5 (v4 twins in every West text: ODD:133-136,
  ASSUMPTIONS:584). Draft items 6 and 7 were statements, not disagreements (ODD:177 now says common random numbers); dropped.
- China A: 1 (set-up loss: ODD:187, ASSUMPTIONS:529-530, 573); 2 (CXMT off the HBM curve: MODEL_CARD:120, ASSUMPTIONS:538, 575);
  3 (reach factor: ODD:56, 62, 72, 189); 4 (`chip_growth_hbm`: ODD:310-311); 5 (leakage: ASSUMPTIONS:577); 6 (drift copula:
  ASSUMPTIONS:574); 7 (node_x: ASSUMPTIONS:575); 8 (JPX: ASSUMPTIONS:577); 9 (surge, pull-forward: ASSUMPTIONS:578);
  10 (late_cert, in the docs; see O4 for the plan); 11 (own cover rows: ODD:272-273); 12 (scanner slack: ASSUMPTIONS:575-576);
  13 (`gate_fails`: ASSUMPTIONS:491 note); 14 (omissions: ODD:315-335 now list ageing with use, drift combine, import backlog, HBM
  build-out, `hbm_beta: none`, RF pace, near split, near_need, import qualification scope); 15 (servicing "never refused":
  ASSUMPTIONS:437 note).
- China B: 1 (efficiency by cohort: ODD:84-90, ASSUMPTIONS:569); 2 (five streams, compliant stock: ODD:86, 196, 276); 3 (best-first
  power: ODD:89-90); 4 (idle tools off: ODD:193, 299); 5 (IFR in both arms, licensed cap, demand response, lease drain: ODD:93-100,
  196-197); 6 ("never cut": no longer in MODEL_CARD or ODD); 7-10 (retirement, chip-lever reach, leased-pool run-off, installed
  measure: ASSUMPTIONS:113, 167-169, 360, 408 notes and 567-581); 11 (non-fab ranges: ASSUMPTIONS:403-406 note).

## 13. Retaliation dollar step (pipeline/retal/)

Read at HEAD `d41bc8fd`. Code: `pipeline/retal/{dollar,stockout,magnets,value,draws,params,devparams,build_kint}.py`; fixed spec
files `pipeline/retal/spec/` (each checked against `spec/SHA256SUMS` before it is read, `params.py:134-143`); parameter table
`params_retal/retal_cost.csv` (5,310 rows, generated). Records: deviations D288-D295, D297 (D296 is the repository cleanup, not
this step), decisions D-HC-70, D-HC-72, D-HC-73, plan section `retaliation_cost`. The code wins where they differ (13.11).

**Notation (defined once).** $i$ input (51 rows of `spec/inputs.csv`, plus `turbine` and `tool`); $c\in\{US,JP,NL,KR,TW\}$ country;
$j$ industry of the country's table $\mathrm{tbl}(c)$ (BEA 2017 detail for US, MIC 2020 basic for JP, ICIO 2023 (2019 data) for NL, KR, TW;
`params.py:32`); $w=0,\dots,W-1$ week from the cut, $W=312$; $t_w=w/13$ quarters; $y\in\{1,2,4,6\}$ year; $d=1,\dots,N$ draw (suppressed
where every term is per draw). A row name in `monospace` is a drawn column of $P$; $P[\cdot]$ means its value in draw $d$.

### 13.1 Cases and inputs

`spec/cases.yaml` is read by `params.spec()` (`params.py:160-167`, `yaml.safe_load`) after the hash check; `weeks: 312`, `years: [1, 2, 4, 6]`
(`cases.yaml:3-4`). A case is a country list, an instrument list, a cascade and optionally a `named` variant and a `label`
(`cases.yaml:44-53`):

| case | countries | instruments | cascade | other |
|---|---|---|---|---|
| TCB | US JP NL KR | ann18 ann55 ann56 ann57 ann58 ann46_us graphite_review entity nexperia | `rc.depth.tcb.ann61` | |
| TCB-72 | US JP NL KR | ann46_us graphite_review | `rc.depth.tcb.ann61` | |
| TCB-no72 | US JP NL KR | TCB minus ann46_us, graphite_review | `rc.depth.tcb.ann61` | |
| TAI | +TW | tai_loc tai_own | 0 | |
| TAI-loc / TAI-own | +TW | tai_loc / tai_own | 0 | TAI-own `label: lower bound` |
| TAI-n / TAI-n-narrow | +TW | tai_loc tai_own | 0 | `named: n` / `narrow` |

Each instrument $\ell$ (`cases.yaml:9-31`) carries a depth row $D_\ell$, an input list, countries, `phase_in` $\phi_\ell$ (1 for every
instrument), an optional `channel` (default `border`; `loc`, `own` for TAI) and an optional `times` row family (TAI-own:
`rc.own_abroad`). Input lists: ann18 -> magnet, Sm, Gd, Tb, Dy, Lu, Sc, Y; ann57 -> Ho, Er, Tm, Eu, Yb; ann58 -> synthetic graphite;
ann46_us -> Ga, Ge, Sb (US); graphite_review -> natural and synthetic graphite (US); nexperia -> legacy chips; entity -> `all` (US);
ann55, ann56 -> `[]`; tai_loc, tai_own -> `tai` = the 37 inputs of `cases.yaml:34-37`. `all` resolves to every input of
`inputs.csv` with an `rc.clock.sub_full_q.<i>` row (`dollar.py:327-328`). `plan()` builds the map
$(i,c)\mapsto\{\text{channel}\mapsto[\ell,\dots]\}$ over the case's instruments and countries (`dollar.py:417-430`).
TAI's two channels reach disjoint flows and add (13.3); TCB's instruments share one channel and combine multiplicatively.
TCB-72 and TCB-no72 are separate runs on the same draws; they are not additive parts of TCB (the step is non-linear).

Input attributes (`inputs.csv`): `class` (material, manufactured, capital, firm), `magnet_pool_role` (magnet, element = re_dy, re_tb, re_gd;
none), `stockpile_eligible` (y for 20 materials), read at `dollar.py:521-523`.

### 13.2 Draws

`compute()` loads the table, drops the 19 rows whose note starts "SENSITIVITY ONLY" (`params.headline_table`, `params.py:107-109`;
the rare-earth basket rows and `rc.reroute.yttrium.jp`), and draws once for all cases and methods (`dollar.py:1100-1105`), so every case
shares common random numbers. `draws.draw()` calls `model.core.sample` with `configs/toy.yaml`'s sampling arguments (`draws.py:83-91`):
one RNG stream per ranged row keyed by $(\text{seed},\mathrm{crc32}(\text{name}))$ (`model/core.py:214-219`), family by
`model.core.judged` under `distribution: pert`: Beta-PERT with mode at the central where the central is not the midpoint, else uniform.
On the headline table: 1,814 ranged rows, 1,423 PERT and 391 uniform; no `rc.*` row falls in a `stochastic.common` copula group
(checked with `model.core.common_groups`). Rows with $\text{low}=\text{high}$ are held at the central (`draws.py:88-90`).
Ties added by the step (`draws.py:32-41`, merged at `draws.py:86`): each `<row>.loo_rb<k>` twin takes its row's quantile $u$ and maps
it through its own range,
$$x_{\text{twin}} = F^{-1}_{\text{twin}}\!\big(u_{\text{row}}\big),\qquad x_{\text{row}}=F^{-1}_{\text{row}}(u_{\text{row}})$$
(`model/core.py:233-239`), and the three US telecom optical-module rows (`draws.py:24`) take the first one's quantile. 23 ties
on the headline table (21 of the 22 twins: `rc.reroute.yttrium.jp.loo_rb2`'s anchor is a SENSITIVITY ONLY row, dropped).
Defaults: $N=1000$, seed 1, chunk 250 (`dollar.py:1123-1129`); `run()` evaluates draws in chunks (`dollar.py:450-454`).
`devparams.py` only writes a development params directory from the S3 harvests (`devparams.py:102-117`); with
`params_retal/retal_cost.csv` present, `params.default_dir()` returns `params_retal/` (`params.py:36-41`) and devparams is not used.

Row families in `retal_cost.csv` (counts by prefix): `rc.enduse` 2065, `rc.capg` 616, `rc.go` 382, `rc.vago` 382, `rc.upva` 382,
`rc.named` 260 (130 `n`, 130 `narrow`), `rc.reroute` 259, `rc.stock` 255, `rc.clock` 159 (53 each of `reroute_q`, `sub_full_q`,
`sub_delay`), `rc.share` 143, `rc.import_share` 118, `rc.imports_supply` 118, `rc.k` 53 (incl. 2 twins), `rc.capg_level` 38,
`rc.price` 21, `rc.depth` 15 (incl. 3 twins), `rc.own_abroad` 15, `rc.tool` 10, `rc.mem` 7, `rc.bt` 4, `rc.backend` 3,
`rc.stockpile` 3, `rc.kint.tau` 1, `rc.sub` 1. Twins `*.loo_rb*`: 22.

### 13.3 Stock-out per input and country

**Depth.** For channel $h$ of $(i,c)$ (`dollar.py:658-666`):
$$\delta_{ich} = 1-\prod_{\ell\in h}\big(1-D_\ell\,\phi_\ell\,\theta_{\ell ic}\big),\qquad
\theta_{\ell ic}=\begin{cases}P[\texttt{rc.own\_abroad}.i.c] & \ell=\text{tai\_own, row exists}\\ 0 & \ell=\text{tai\_own, no row}\\ 1&\text{else}\end{cases}$$
Depth rows: `rc.depth.tcb.ann18` 0.35|0.495|0.925; `ann57`, `ann58` (and the unread `ann55`, `ann56`) 0.35|0.495|0.925;
`rc.depth.tcb.ann46.us` 0.8|0.95|1; `graphite_review` 0.24|0.79|0.99; `entity` 0|0|0.01; `nexperia` 0.5|0.7|0.8;
`rc.depth.tai.loc` = `rc.depth.tai.own` = 1|1|1. `rc.own_abroad` exists only for optics_module (0.73|0.7895|0.849), pcb (0|0.15|0.5)
and power_supply (0|0.1|0.3), in each of the five countries; for every other TAI input $\delta_{ic,\text{own}}=0$ and the channel is
skipped (`dollar.py:667-668`).

**China share** $\chi_{ic}$ (`dollar.py:205-214`): `rc.share.<i>.<c>` if present, else
$P[\texttt{rc.import\_share}.i.c]\cdot P[\texttt{rc.imports\_supply}.i.c]$; back-end reads `rc.backend.dc_chips_china_share`
(0.02|0.08|0.25). No row: $(i,c)$ is "not computed" (`dollar.py:628-631`).

**Rerouting and cascade.** $r_{ic}$ = `rc.reroute.<i>.<c>` or its fallback token (`cases.yaml:73-77`), else 0 (`dollar.py:227-229`); set
to 0 for `yttrium.JP` and under the zero-rerouting option (`dollar.py:645-646`). The cascade $\kappa$ removes part of the rerouted flow
(`dollar.py:647-656`):
$$\tilde r_{ic}=r_{ic}\,(1-\kappa_i),\qquad \kappa_i=\begin{cases}P[\texttt{rc.depth.tcb.ann61}] & \text{TCB cases},\ i\in\text{cascade\_inputs\_tcb}\\0&\text{otherwise (TAI: cascade 0)}\end{cases}$$
`rc.depth.tcb.ann61` 0|0.3|1; `cascade_inputs_tcb` = the 13 Ann. 18/57 inputs (`cases.yaml:42`). Rerouting is not applied on
channel `own` (`cases.yaml:83`, `dollar.py:669`).

**Clocks** (`stockout.py:14-35`), rows `rc.clock.{reroute_q,sub_full_q,sub_delay}.<i>` (fallback `hre` for JP Dy/Tb, `dollar.py:231-233`):
$$R(t)=\operatorname{clip}\!\Big(\frac{t}{q^{r}_i},0,1\Big),\qquad
A(t)=\operatorname{clip}\!\Big(\frac{t-\omega_i F_i}{F_i-\omega_i F_i},0,1\Big),\qquad \omega_i\in[0,1-10^{-6}]$$
(`stockout.py:16-18`, `stockout.py:24-27`), $q^r_i$ = `reroute_q`, $F_i$ = `sub_full_q` (quarters), $\omega_i$ = `sub_delay`
(share of $F_i$); e.g. `rc.clock.reroute_q.magnet` 1|2|6, `rc.clock.sub_full_q.magnet` 6|28|60, `rc.clock.sub_delay.magnet` 0|0|0,
`rc.clock.sub_delay.gallium` 0|0.25|0.5. Cover:
$$\mathrm{cov}_{ic}(t)=1-\big(1-\tilde r_{ic}R(t)\big)\big(1-A(t)\big)\qquad(\texttt{stockout.py:35})$$

**Missing share of normal use** (`stockout.py:45`, summed over channels `dollar.py:669-670`):
$$m_{icw}=\min\Big(1,\sum_h \operatorname{clip}\big(\delta_{ich}\,\chi_{ic}\,(1-\mathrm{cov}_{ich}(t_w)),0,1\big)\Big)$$
with $\mathrm{cov}_{ic,\text{own}}=A$. So TAI $= \min(1, m^{\text{loc}}+m^{\text{own}})$, $m^{\text{own}}=\theta\,\chi\,(1-A)$.

**Stock** in weeks of normal use (`dollar.py:673-677`):
$$S_{ic}=S^{\text{chain}}_{ic}+\mathbb 1[c=\text{KR},i\in E]\,P[\texttt{rc.stockpile.kr}]+\mathbb 1[c=\text{JP},i\in E,i\notin\{\text{re\_dy},\text{re\_tb}\}]\,P[\texttt{rc.stockpile.jp}]$$
$S^{\text{chain}}$ = `rc.stock.<i>.<c>` or fallback (`hre.jp`, `ree.tw`), else 0; $E$ the stockpile-eligible inputs.
`rc.stockpile.kr` 0|7|26, `rc.stockpile.jp` 0|4|26 weeks; `rc.stockpile.us` is never read.
**Draw-down** (`stockout.py:51-55`): with $M_w=\sum_{v\le w}m_v$,
$$s_{icw}=\operatorname{clip}\big((M_w-S_{ic})^+-(M_{w-1}-S_{ic})^+,\,0,1\big).$$
In continuous time the shortfall share is
$$s_{ic}(t)=m_{ic}(t)\;\mathbb 1\Big[\textstyle\int_0^t m_{ic}(\tau)\,d\tau> S_{ic}\Big]$$
(zero until the stock is spent, then the full missing rate; a shallower cut spends the same stock more slowly). The stock is
not rebuilt once spent. With constant $m$ (cover held at 0), stock-out comes at $t^\ast=S/(\delta\chi)$ weeks; this is a limiting case only: at the central rows rerouting lowers $m$ before the stock is spent (gallium, US, TCB-72: 122 weeks by the formula, 204 by the weekly rule; independent recompute, 2026-11-17).

### 13.4 Rationing and output loss

**End-use shares** (`dollar.py:241-249`): drawn shares $\sigma_{ick}$ of category $k$ are rescaled per draw
$$\tilde\sigma_{ick}=\sigma_{ick}\,\frac{\min\big(1,\sum_k \bar\sigma_{ick}\big)}{\sum_k\sigma_{ick}}$$
($\bar\sigma$ centrals). Users (`dollar.py:252-294`): $u_{icj}=\sum_k\tilde\sigma_{ick}\,a_{kj}$, with $a_{kj}=1$ for an `io_<j>` row,
the concordance weight for a category (NAICS codes split equally over BEA detail codes, `params.py:170-184`), and the element's
`re_magnets` share to the magnet pool; `other`, categories with no concordance row, and $1-\sum_k\tilde\sigma$ are written to
`dollar_unpriced.csv`. The 95% threshold is not applied in code: the registered rows are already the first 95% of each split plus
D293's named industries; the dropped remainder appears as the unpriced remainder.

**Pro rata** (default, `stockout.py:77-81`): every user with $u_{icj}>0$ gets the country shortfall,
$$sh_{icj}=s_{ic}\,\mathbb 1[u_{icj}>0].$$
End-use shares decide membership only; they do not scale the loss.

**Named first (TAI-n, TAI-n-narrow)** (`stockout.py:58-97`): $n_{ic}$ = `rc.named.<v>.<i>.<c>` (e.g. `rc.named.n.pcb.us` 0.36|0.64|0.9025,
`rc.named.narrow.pcb.us` 0.18|0.4|0.665); named set $\mathcal N$ = `named_industries[v][tbl(c)]` (`cases.yaml:58-66`).
$$L^{n}=\min(1,s/n),\quad L^{o}=\frac{(s-n)^+}{1-n},\quad U=\sum_{j\in\mathcal N}u_j,\quad T=\sum_j u_j,$$
$$w_j=\begin{cases}\min(1,n/U)&j\in\mathcal N\\ \min\big(1,(n-U)^+/(1-U)\big)&j\notin\mathcal N\end{cases},\qquad sh_{j}=\mathbb 1[u_j>0]\big(w_jL^n+(1-w_j)L^o\big)$$
(`stockout.py:62-63`, `89-95`); $nL^n+(1-n)L^o=s$. Named use outside the user rows, $(n-U)^+(1-T)/(1-U)$, is reported unpriced
(`stockout.py:96-97`). An $(i,c)$ with no `rc.named` row is "not computed" under TAI-n (`dollar.py:637-642`): 11 TAI inputs
(ceria, fused quartz, lasers, neon, optics, phosphoric acid, Si wafers, tantalum, tool parts, vacuum pumps, WF6).

**Output loss, registered method** (`dollar.py:540-555`, `495`), $k_i$ = `rc.k.<i>`:
$$f_{cjw}=1-\prod_{i}\big(1-\min(1,\,k_i\,sh_{icjw})\big)$$
the product running over every priced input reaching $(c,j)$, the magnet pool counted as input `magnet`. `rc.k.legacy_chips`
0.59|0.82|1; `rc.k.magnet` 0|0.5|1; every other `rc.k.*` 0|0.5|1 (untested, grade D).

**kint (D297)** (`dollar.py:552-553`):
$$f^{\text{kint}}_{cjw}=1-\prod_i\big(1-e_{icj}(\tau)\,\min(1,k_i\,sh_{icjw})\big),\qquad 0\le e\le1\Rightarrow f^{\text{kint}}\le f.$$
$e$ is read from `spec/kint_exposure.csv` (6,069 rows = 2,023 cells x 3 ends) as a step function of the drawn $\tau$ =
`rc.kint.tau` 0.0001|0.001|0.01 (`dollar.py:101-107`):
$$e_{icj}(\tau)=e_{icj}\big(\tau_{\ell}\big),\quad \tau_\ell=\max\{\tau_e\in\{10^{-4},10^{-3},10^{-2}\}:\tau_e\le\tau\};\qquad e=1\ \text{for a cell not in the table}\ (\texttt{dollar.py:93,107}).$$
`build_kint.py` computes, with $a_{si}=\sum_{r\in\text{rows}(i)}\mathrm{use}_{rs}/GO_s$ (`build_kint.py:181-191`):
manufactured inputs (rule a, D294 list `build_kint.py:69-70`), detail industry $j$: $e=\mathbb 1[a_{ji}\ge\tau]$ (`build_kint.py:231`);
ICIO industry $J$: $e=\sum_{s\in J,a_{si}\ge\tau}GO_s/\sum_{s\in J}GO_s$ on US 2017 BEA detail (`build_kint.py:218`); materials
(rule b): $e=1$ for detail rows, $e=\sum_{s\in J\cap\mathcal U_i}GO_s/\sum_{s\in J}GO_s$ for ICIO with $\mathcal U_i$ the US-detail
users by concordance (`build_kint.py:220-221`); $e=1$ for definitional mappings, Japan's compound wafers and the 18 cells with no
US-detail user (`build_kint.py:205-208`, `222-224`). kint scales only the industry lines; the capital, turbine and toolmaker lines
are the same under both methods.

### 13.5 Magnet pool

Imported magnets (role `magnet`) are not rationed to industries; their shortfall $s^{\text{imp}}_c$ goes to the pool
(`dollar.py:685-687`). $\chi$ for magnets is `import_share x imports_supply` (no `rc.share.magnet` row), so $s^{\text{imp}}_c$ is already
a share of the country's whole magnet supply. Elements Dy, Tb, Gd send their `re_magnets` user share to the pool user, whose rationed
share $sh^{\text{pool}}_{el,c}$ (pro rata: $s_{el,c}$; under TAI-n the "others" weight since the pool is not in $\mathcal N$) is collected
(`dollar.py:699-700`). Makers' loss and pool shortfall (`magnets.py:20-35`):
$$g_c=1-\prod_{el\in\{Dy,Tb,Gd\}}\big(1-sh^{\text{pool}}_{el,c}\big),\qquad
s^{\text{pool}}_c=\operatorname{clip}\big((1-I_c)\,g_c+s^{\text{imp}}_c,0,1\big)$$
$I_c$ = `rc.imports_supply.magnet.<c>` (default 1 if absent, `magnets.py:32-33`; US, NL, KR 0.5|0.8|1, JP 0.3|0.7|1, TW 0.9|1|1).
No $k$ enters $g$. Pool users (`dollar.py:297-321`): Roskill `rc.enduse.magnet.<c>.mag_*` shares rescaled as in 13.4, total $\Sigma$,
"other NdFeB" spread pro rata,
$$u^{\text{pool}}_{cj}=\sum_{k\in\text{mag}}\tilde\sigma_{ck}\Big(1+\alpha\frac{(1-\Sigma)^+}{\Sigma}\Big)a_{kj},\qquad \alpha=P[\texttt{rc.enduse.magnet.all.other\_alloc}]\ (0|1|1)$$
(`dollar.py:307-308`, `253`); $(1-\Sigma)(1-\alpha)$ is unpriced. The pool is rationed (named-first if `rc.named.<v>.magnet.<c>` exists)
and enters $f$ with $k$ = `rc.k.magnet` (`dollar.py:725-741`). Chaining: element -> makers -> pool -> applications; each magnet
is priced once, never also with the element's own $k$.

### 13.6 Value: value added, 2025 prices

Lost gross output by week in table currency (millions), year sums $Y$ (`value.py:46-48`, `dollar.py:486-491`, `495`):
$$\Delta GO_{cjw}=\frac{GO_{cj}}{52}f_{cjw},\qquad Y^{\text{in}}_{cjy}=\sum_{w=52(y-1)}^{52y-1}\Delta GO_{cjw},\quad Y^{\text{cum}}_{cjy}=\sum_{w=0}^{52y-1}\Delta GO_{cjw}$$
$GO_{cj}$ = `rc.go.<c>.<j>` (e.g. `rc.go.us.334413` 64183 USD mn 2017). An industry with no `rc.go` row is unpriced
(`dollar.py:789-793`). Lines (`dollar.py:896-904`), USD bn at 2025 prices, no multiplier:
$$GO^{\$}=Y\,\varphi^{go}_c/1000,\qquad VA^{\$}_{\text{direct}}=Y\,v_{cj}\,\varphi^{va}_c/1000,$$
$v_{cj}$ = `rc.vago.<c>.<j>` (e.g. `rc.vago.us.334413` 0.755403, `rc.vago.nl.c26` 0.198398). Price factor, route A (headline,
`value.py:22-28`):
$$\varphi^{x}_{US}=p^{x}_{us},\qquad \varphi^x_{JP}=\frac{p^x_{jp}}{X^{25}_{jp}},\qquad \varphi^x_{c}=\frac{X^{tb}_c\,p^x_c}{X^{25}_c}\ (c\in\{NL,KR,TW\})$$
$p^{va}$ = `rc.price.va_defl.<c>`, $p^{go}$ = `rc.price.go_defl.<c>` (also used for capital, `value.py:16`), $X^{25}$ = `rc.price.fx2025.<c>`,
$X^{tb}$ = `rc.price.fx_table.<c>` (ICIO USD back to national currency). Values: `va_defl.us` 1.21316, `go_defl.us` 1.29662;
`va_defl.jp` = `go_defl.jp` 1.12288, `fx2025.jp` 149.5686; `va_defl.nl` = `go_defl.nl` 1.184812, `fx_table.nl` 0.893336, `fx2025.nl`
0.884486; KR 1.180169, 1165.8016, 1421.3963; TW 1.153897, 30.9049, 31.1663 (all point values). Route B (sensitivity,
`value.py:29-31`):
$$\varphi^{B}_c=\frac{\pi_{T(c)}}{\xi_c},\qquad \xi_c=\begin{cases}P[\texttt{rc.price.fx\_table.jp}]&c=JP\\1&\text{else}\end{cases}$$
$\pi_T$ = `rc.price.routeb_us_defl.y<T>` (y2017 1.28893, y2019 1.239606, y2020 1.223161). No real growth from the table year.

### 13.7 Supplier chain (own line)

$$VA^{\$}_{\text{up},cjy}=Y_{cjy}\,\upsilon_{cj}\,\varphi^{va}_c/1000\qquad(\texttt{dollar.py:901-902},\ \texttt{value.py:55-57})$$
$\upsilon_{cj}$ = `rc.upva.<c>.<j>`, upstream VA per unit of GO from the Leontief inverse (e.g. `rc.upva.us.334413` 0.190971, flagged
SCALED_TO_DOMESTIC; `rc.upva.nl.c26` 0.219153). Missing row: flag `NO_UPVA_ROW`, no line (`dollar.py:903-904`). Never added to
`va_direct`.

### 13.8 Capital goods (delayed investment)

Inputs of class `capital` (chiller, genset, hv_cable, storage_cell, switchgear, transformer) run 13.3 to $s_{gc}$ and stop there
(`dollar.py:681-684`): no end-use rows, no $k$. Two goods without supply rows: `turbine`, $s_{\text{turb},c}=\min(1,k_{\text{turbine\_parts}}\,s_{\text{turbine\_parts},c})$
(`dollar.py:711-712`), and `tool`, $s_{\text{tool},c}=\kappa^{\text{tool}}_w$ (13.9) in every case country (`dollar.py:761-764`). Delayed
investment by purchasing sector $\varsigma$ (`dollar.py:767-786`, `value.py:60-62`):
$$\Delta K_{cg\varsigma w}=sh_{g\varsigma w}\,\frac{I_{gc}}{52}\,\beta_{g,\text{src},\varsigma},\qquad \text{src}=\begin{cases}c&\texttt{rc.capg.}g.c\text{ exists}\\ \text{jp}&\text{else}\end{cases}$$
$I_{gc}$ = `rc.capg_level.<g>.<c>` (38 rows; e.g. `transformer.us` 7595 USD mn 2017, `transformer.jp` 238525 JPY mn 2020, `transformer.nl`
157.041 USD mn 2019); $\beta$ = `rc.capg.<g>.<src>.<sector>` (US and JP splits only; NL, KR, TW borrow JP, flagged `JP_SPLIT_BORROWED`,
`ROW_WIDER`, `US_PATTERN`, `dollar.py:912-914`). $sh_{g\varsigma}$: pro rata $=s_g$, or named-first over `named_capital_sectors`
(`cases.yaml:67-69`) under TAI-n. JP hv_cable and storage_cell have no level row: "not computed" (`dollar.py:770-772`). Valued
$K^{\$}=Y^K\varphi^{go}_c/1000$ (gross-output deflator chain, `dollar.py:907-909`), line `capital_delayed`, never added to `va_direct`.

### 13.9 Toolmakers

For firm $f\in\{\text{asml, tel, amat, lam, kla}\}$ with home country $c_f$ (`cases.yaml:86-91`), the tool-parts missing rate of the home
country $m_{\text{tp},c_f}$ (13.3, before stock) is drawn down against the firm's own stock (`dollar.py:748-759`, `value.py:65-68`):
$$s_{fw}=\mathrm{drawdown}\big(m_{\text{tp},c_f},\,S_f\big),\qquad \Lambda_{fw}=\frac{\mathrm{Rev}_f}{52\,X_f}\min\big(1,\,k_{\text{tp}}\,s_{fw}\big)$$
$\mathrm{Rev}_f$ = `rc.tool.<f>.revenue` (asml 32667.3 EUR mn 2025; tel 2.44353e+06 JPY mn FY to Mar 2026; amat 28368, lam 23232.7,
kla 13579.5 USD mn), $X_f$ = 1 (USD), `rc.price.fx2025.nl` (EUR), `rc.price.fx2025.jp` (JPY); no deflator. $S_f$ = `rc.tool.<f>.stock_weeks`
(asml 17.9|17.9|23.6, kla 18.3, lam 11.5, amat 7.2, tel 8.4). $k_{\text{tp}}$ = `rc.k.tool_parts` 0|0.5|1. Lines: GO $=\Lambda/1000$,
VA $=\Lambda\,v_f/1000$ with $v_f$ the `vago` row of `cases.yaml:87-91` (`dollar.py:915-918`). Knock-on share
$$\kappa^{\text{tool}}_w=\frac{\sum_f\Lambda_{fw}}{\sum_f \mathrm{Rev}_f/(52X_f)}\ (\texttt{dollar.py:762}),\qquad \text{reported as}\ \frac{\sum_f Y(\Lambda_f)}{\sum_f Y(\mathrm{Rev}_f/52X_f)}\ (\texttt{dollar.py:919-920}).$$
Reach to the main model's months: none in code. No module under `model/`, `configs/` or `pipeline/` (outside `pipeline/retal/`)
reads `dollar_fab_knockon.csv` or names TCB/TAI; the knock-on only enters this step's `capital_delayed` line for the good `tool`.

### 13.10 Outputs and backtests

`tables()` (`dollar.py:966-1031`) writes, per method x case: `dollar_by_industry.csv` (country, table, industry, line, year, basis),
`dollar_by_country.csv` (sum over industries and capital keys per draw, `dollar.py:155-160`, lines `va_direct, go, upstream_va,
capital_delayed`), `dollar_toolmakers.csv`, `dollar_fab_knockon.csv`, `dollar_unpriced.csv`, `dollar_draws.parquet` (per draw
country x line x year x basis), plus `MANIFEST.csv` (`dollar.py:1077-1091`). Statistics over draws of the per-draw total
(`dollar.py:936-937`): $q_{0.05},q_{0.25},q_{0.5},q_{0.75},q_{0.95}$ and the mean. `basis` = `in_year` ($Y^{\text{in}}$) or
`cumulative` ($Y^{\text{cum}}$), $y\in\{1,2,4,6\}$. Run id (`dollar.py:1067-1074`):
$\texttt{rt-}\mathrm{sha256}(\text{param\_version}\,|\,\text{code}\,|\,\text{spec hashes}\,|\,N\,|\,\text{seed}\,|\,\text{cases}\,|\,\text{route}\,|\,\text{methods})_{[:12]}$.
Default output directory `validation/results/retal` (`dollar.py:1125`). Neither `workflow/Snakefile` nor `Makefile` runs
`pipeline.retal`; it is run by hand (`python -m pipeline.retal.dollar`) and by the tests `tests/test_retal_{reproduce,invariants,kint,registry}.py`.

**Frozen bar (D288; plan `backtests.pass_bar`).** Record $x_e$, method draws $Z_e$, ceiling $C_e$:
$$\text{pass}_e=\begin{cases}\big[q_{0.05}(Z_e)\le x_e\le q_{0.95}(Z_e)\big]\wedge\big[\tfrac13\le \mathrm{med}(Z_e)/x_e\le3\big]& x_e>0\\[2pt] \widehat{\Pr}(Z_e\le C_e)\ge0.25&\text{zero or below-ceiling record}\end{cases},\qquad \text{build passes}\iff\sum_{e=1}^5\text{pass}_e\ge4.$$
Readings frozen in D288's notes: RB1 (2025 US magnets) zero/ceiling branch, record 0.09bn, ceiling 1.96bn, NAICS 3361-3 line;
RB2 (Japan 2025-26) ceiling 4.89bn; RB3 (Nexperia/Honda) assembly-only row USD 0.03/0.42/0.48bn vs the direct line; RB4 (Ga/Ge)
zero/ceiling on lost output as a share of one year's US gallium use, ceiling 0.096; RB5 (graphite 2023) Korea, ceiling 6.23bn.
Leave-one-out: each replay swaps a row for its `.loo_rb<e>` twin (mechanism `draws.swap`, `draws.py:104-122`; twins tied by quantile,
13.2), e.g. `rc.k.magnet.loo_rb1` 0|0.5|1, `rc.depth.tcb.ann18.loo_rb1` 0|0.5|1, `rc.stock.legacy_chips.us.loo_rb3` 6|7.4|26;
replay rows `rc.bt.rb2.depth` 0.95|0.997|1, `rc.bt.rb4.depth.gallium` 0.36|0.53|1, `rc.bt.rb4.depth.germanium` 0.05|0.42|1,
`rc.bt.rb3.nexperia_share_of_discretes` 0.2|0.4|0.7. kint decision rule (D297): registered fails the bar with more failing episodes
over- than under-predicting and kint passes -> kint is the headline (both printed); both fail -> both reported, no tuning.

**Status in the repo.** No backtest code exists: `spec/unread.csv` cites `backtest.py` (S5) for `rc.*.loo_rb*` and `rc.bt.*`, but no
such file is in the tree or on `remotes/mini/retal-build`. No backtest result exists. `validation/results/retal/` does not exist,
so `test_check_reproduces_committed_outputs` skips. The only stored output is the 40-draw regression fixture
`tests/snapshots/retal_dollar_by_country_40.csv` (retal_id `rt-4c045bc6e5cd`, method `registered` only, all eight cases), used by
`test_snapshot_40_draws`. It is a byte-level regression check, not a result.

### 13.11 Code against records (code wins)

1. **Toolmakers under TAI-n and TAI-n-narrow are zero.** `tool_parts` has no `rc.named` row, so it is skipped before `tp_missing`
   is set (`dollar.py:637-642` before `411-412`). Every firm line is then $0$ (`dollar.py:754-757`), with no knock-on and no `tool`
   capital line. RC4 lists TAI-n for the toolmakers; only `dollar_unpriced.csv` shows the gap.
2. **$k$ on a capital good.** D-HC-72 says "k is not applied to capital goods". The turbine line uses $\min(1,k_{\text{turbine\_parts}}s)$
   (`dollar.py:712`), as `inputs.csv` says.
3. **Pro-rata rationing is membership only.** $sh_{ij}=s_{ic}$ for every user, so a user loses $k\,s$ on its whole GO whatever its
   share (D-HC-72 item 9 states this). The plan's "rationed pro rata to use" reads like a use-weighted allocation; the code does not
   do that. Drawn end-use shares move the registered headline only through named-first $U,T$ and the pool's weights.
4. **Cover.** The plan's cover "combines rerouting, non-Chinese supply and substitution". In code non-Chinese supply enters only
   through $\chi$; cover is the two clocks (`stockout.py:35`).
5. **Industries.** Plan RC1 says ICIO industries for every country, with BEA beside for the US. The code prices the US on BEA detail
   and Japan on MIC 2020 (`params.py:32`), and has no ICIO view for US or JP. There is one reference year per table, with no 2020-beside
   run (D290).
6. **Route B docstring.** `value.py:8` says route B divides by `fx_table` except for the US. The code sets $\xi=1$ for NL, KR and TW
   as well (`value.py:30`, ICIO is in USD).
7. **Missing rows default silently.** No stock row gives $S=0$; no reroute row gives $r=0$ (`dollar.py:223-229`). A missing
   `rc.imports_supply.magnet` gives $I=1$, which removes the makers' term (`magnets.py:33`). A kint cell missing from the table
   reads $e=1$.
8. **Within-week order.** `drawdown` uses cumulative float64 sums, and $s_w$ is the exact partial week at stock-out
   (`stockout.py:52-54`). The records give no rule for this; the code's choice is stated here.
9. **Named pool.** Under TAI-n the elements' pool share takes the "others" weight (the pool is not in $\mathcal N$). The pool is
   then rationed named-first a second time (`dollar.py:739`). The records do not say this.
10. **Registration pointer.** Plan `backtests.registration` puts the episodes' hash in "D287's notes". It is in D288's notes.

**In the records, not implemented.** `rc.depth.tcb.ann55` and `ann56` are drawn but never read: instruments with `inputs: []`
(`cases.yaml:12-15`; listed in `unread.csv`). `rc.stockpile.us` is unread (0 in the headline). The backtests RB1-RB5, the
leave-one-out replays, `rc.bt.*` and the 22 twins have no code (13.10). The price-premium line (plan RC1/RC4 "beside") is
absent from `LINES` (`dollar.py:37`). The months (RC2/RC3) and the fab knock-on through the main model are not wired (13.9).
The plan's "one registered Snakemake rule" does not exist. There is no grade-D variance share (`judgement_share`) in
`pipeline/retal`. The sensitivities have no CLI: zero rerouting and TAI cascade 1 are `Opts` fields only (`dollar.py:113-114`), and
`sensitivity.py` (cited in `unread.csv`) does not exist; route B is reachable through `--route B`. The US capital-goods pattern
abroad (D292), the Chinese-origin rationing rows (D-HC-70) and the 2020 table beside are absent. Phase-in is 1 for every instrument.

## 14. Changes since the draft of 2026-11-16 (run p6-935d6759c35c -> p6-4199c1bd08bb)

| Record | Change | Where in these notes |
|---|---|---|
| D298 (D-HC-74, ADJ-07) | `litho.beta` 0\|0.5\|1.5 -> 0\|0\|1.5 (central 0 on the pre-registered bar; grade D) | 5.9 (E88 note) |
| D299 (D-HC-74, ADJ-01) | variant `cb_service_compliance` (drawn) in the robustness set; default stays `full` | 5.1.2, flags table |
| D300 (D-HC-74, FIX-085) | `unread_rows` returned sorted by row name (run id changes, no number) | 2.9 |
| D301 (D-HC-75, FIX-086) | `model.near_need: logic`: the logic chain's reallocation need, AI-side idle and parts terms and the conversion back on $\tilde s=s(1-h)$; variant `near_need_pool` | 6.5 |
| D-HC-75 | `etch.beta`, `track.beta` kept 0\|0.5\|1.5 (bar not met) | 5.9 |
| D302 (D-HC-76, RT16) | `nonfab.rented.wind_q` 0.33\|1.33\|4 -> 0.33\|1.04\|4; `cut_lag_q` and `.cut_lag_q.RASA` 0\|0\|1 -> 0\|0\|0; `rasa_lag_q` note | 6.11a |
| D303 (D-HC-80) | `runoff_gf_prob` values kept, meaning now P(unlicensed service continues past day 90) | 6.11a, 5.8 |
| D304 (D-HC-76, RT14) | `surge.parts.multiple` 1\|1.02\|1.3 -> 1\|1.02\|1.8 | 5.3.6 |
| D305 (FIX-086b) | gross idle pool scaled by $\tilde s/s$ (only under `idle_tools`, off by default) | 6.5 |
| D306 | reasons and evidence ids only (RT13, RT19) | none (no equation) |
| D288-D297 (D-HC-70/72/73) | retaliation dollar step, `pipeline/retal/`, `params_retal/` | 13 |
| cite audit (2026-11-17) | 52 file:line citations corrected (run.py step table, core.derived, west set-up, phase2.series body, four reversed ranges, config blocks); the rest remapped mechanically from f86aa1b5 to d41bc8fd | throughout |
