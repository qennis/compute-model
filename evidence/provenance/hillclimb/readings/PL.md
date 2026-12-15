# PL: did allied SME parts keep flowing into China after the 2023 controls? (2026-10-27)

Question from the lead: the model's default (`ally_leak_scope: service`) gives a mirror lever's **parts** the lever's leak row and
the tool-delivery grandfather window (`ally.leakage.window_q` 1.0 | 1.3 | 4 quarters), so allied parts stop leaking after about
1.3 quarters. The variant `ally_leak_class` lets them leak for good at the US class row (`scenario.cut_effectiveness.part`
0.1 | 0.5 | 1, the share that binds). The choice moves the headline by about four months. This reading measures the customs record
on parts and says which rule it supports.

Claims: `docs/hillclimb/rederive/PL/claims.csv`, RPL-001 to RPL-008 (dry-run: 8 valid, 0 errors; the 8 warnings are text units).
Scripts (scratch, not in the repo): `/private/tmp/claude-501/-Users-q-Projects-MATCH/79e13fb0-cd1d-435b-9e04-00f3f7e69680/scratchpad/pl/pl.py` and `mk.py` beside it. All figures are USD, current prices.

## Data and filters

- China's side: `trade_data/clean_v2/china_monthly_spliced.parquet` (Comtrade tariff line to 2024-12, GACC portal from 2025-01,
  to 2026-09), `flow == "M"`, `freq == "M"`, `hs_code` starting `848690` (all four 8-digit lines), `partner != "CHN"`
  (re-imports out). China records imports by **country of origin**.
- Mirrors (destination basis, to 2026-08): Japan e-Stat `estat_japan_v2.parquet`, `flow X`, `hs_code 848690000`, partner CHN/HKG.
  Eurostat Comext `comext_v2.parquet`, `flow X`, `hs_code 84869000`, reporters NLD and EU27, partner CHN/HKG.
- Lines. China's schedule has four 8486.90 lines: 84869010 (parts of the Note 11(C) machines: mask making, assembly, wafer
  handling), 84869020 (wire-bonder parts), 84869091 (sputter-target assemblies), 84869099 (everything else). Japan has one line
  and the EU's CN8 has one. **No line in any of the three schedules isolates lithography or scanner parts.** Of Dutch-origin
  8486.90, 84869099 is 0.998; of Japanese-origin, 0.897 (RPL-008).
- Control dates: Japan 23 Jul 2023 (23 equipment items; no rule on spares for installed tools, B12-082); Netherlands 1 Sep 2023
  (NXT:2000i and later, EUV); Netherlands 7 Sep 2024 (licence for NXT:1970i/1980i **including their spare parts and servicing**,
  P2S-014, B); end of 2024 (reported lapse of servicing licences for 2000i+, P2S-014, B). Windows: "pre" = 2022-07..2023-06.

## The numbers

12-month windows, USD m (ratio to pre):

| series | pre 22-07..23-06 | 23-07..24-06 | 24-07..25-06 | 25-07..26-06 | claim |
|---|---|---|---|---|---|
| China imports, Dutch-origin parts | 127 | 202 (1.59) | 227 (1.78) | 312 (**2.45**) | RPL-001 |
| NL exports of parts to China (Comext) | 173 | 292 (1.69) | 342 (1.98) | 477 (**2.77**) | RPL-005 |
| EU27 exports of parts to China | 279 | 436 (1.56) | 496 (1.78) | 713 (2.55) | RPL-005 |
| China imports, Japanese-origin parts | 1,157 | 1,153 (1.00) | 1,380 (1.19) | 1,571 (**1.36**) | RPL-002 |
| Japan exports of parts to China (e-Stat) | 1,266 | 1,476 (1.17) | 1,374 (1.09) | 1,540 (**1.22**) | RPL-006 |
| China imports, US-origin parts (US rules since Oct 2022) | 1,398 | 1,669 (1.19) | 926 (0.66) | 677 (**0.48**) | RPL-003, RSC-016 |
| China imports, parts, all origins | 4,629 | 4,969 (1.07) | 5,019 (1.08) | 5,522 (1.19) | RPL-003 |
| China imports, parts, origins other than NL/JP/US | 1,946 | 1,944 (1.00) | 2,486 (1.28) | 2,962 (1.52) | RPL-003 |
| China imports, tools 8486.20, all origins (scale) | 18,011 | 33,447 (1.86) | 33,423 (1.86) | 33,151 (1.84) | RPL-003 |

Quarterly index, 2022Q3-2023Q2 average = 100 (base: NL-origin 31.9, NL mirror 43.1, JP-origin 289.4, JP mirror 316.4,
US-origin 349.5, all origins 1,157.2 USD m a quarter; 2026Q3 mirrors are Jul-Aug scaled by 1.5). Bar = NL-origin, # per 20.

| quarter | NL origin | NL mirror | JP origin | JP mirror | US origin | all | NL origin |
|---|---|---|---|---|---|---|---|
| 2022Q1 | 97 | 91 | 126 | 116 | 178 | 145 | `#####` |
| 2022Q3 | 79 | 82 | 112 | 108 | 195 | 136 | `####` |
| 2022Q4 (US rule) | 93 | 94 | 87 | 97 | 85 | 93 | `#####` |
| 2023Q1 | 99 | 90 | 104 | 95 | 55 | 81 | `#####` |
| 2023Q2 | 129 | 134 | 97 | 100 | 66 | 90 | `######` |
| 2023Q3 (JP 23 Jul, NL 1 Sep) | 156 | 171 | 85 | 132 | 127 | 102 | `########` |
| 2023Q4 | 164 | 176 | 96 | 101 | 166 | 119 | `########` |
| 2024Q1 | 152 | 154 | 102 | 110 | 80 | 92 | `########` |
| 2024Q2 | 162 | 175 | 116 | 123 | 104 | 117 | `########` |
| 2024Q3 (NL spares licence 7 Sep) | 186 | 317 | 103 | 111 | 69 | 100 | `#########` |
| 2024Q4 | 185 | 154 | 121 | 107 | 72 | 110 | `#########` |
| 2025Q1 (2000i+ service lapse) | 189 | 181 | 116 | 96 | 73 | 109 | `#########` |
| 2025Q2 | 154 | 141 | 137 | 120 | 51 | 115 | `########` |
| 2025Q3 | 236 | 241 | 160 | 110 | 60 | 152 | `############` |
| 2025Q4 | 282 | 406 | 142 | 124 | 46 | 112 | `##############` |
| 2026Q1 | 253 | 236 | 121 | 133 | 43 | 105 | `#############` |
| 2026Q2 | 209 | 224 | 120 | 119 | 45 | 108 | `##########` |
| 2026Q3 | 219 | 271 | 144 | 150 | 47 | 139 | `###########` |

Around each control date:
- **Japan, 23 Jul 2023.** Japan's own exports of parts to China: Jan-Jun 2023 mean 103.0 a month, **July 2023 222.1 (2.16x)**,
  August 91.1, Sep 2023-Jun 2024 mean 116.2 (1.13x). A one-month pull-forward, then the prior level or above (RPL-006).
- **Netherlands, 1 Sep 2023.** Dutch-origin parts, 12 months after against 12 before: 1.41 (all origins 1.16). No break (RPL-004).
- **Netherlands, 7 Sep 2024 (the one allied control that names spare parts).** NL exports of parts to China: Jan-Jul 2024 mean
  24.6 a month, **Aug 2024 91.4 (3.72x, the largest month 2019-2026)**, Sep 2024 15.8, Oct 2024-Jun 2025 mean 22.8 (0.93x).
  China's Dutch-origin record shows no dip: 12 months after against 12 before 1.13 (all origins 1.10) (RPL-004, RPL-005).
- **End of 2024 / 2025.** Dutch-origin parts rose further: 2025 274 against 2024 218, and Q3-Q4 2025 the highest quarters on record.

Rerouting (RPL-007). Hub origins, W3/pre: Singapore 0.98 (1.23 in the first year, then back), Taiwan 1.22, Malaysia 1.77,
Korea 1.66; Hong Kong origin 3-4 a year throughout; Japan's and the Netherlands' exports to Hong Kong fell (16.3 -> 10.6;
5.0 -> 2.5). Because China records origin, Dutch or Japanese parts consigned through a hub stay under NL/JP, so the NL/JP series
above already include any hub-routed flow; a hub series rises only for parts made there. There is no sign of a diversion: the
direct series did not fall, so nothing needed rerouting. The Korean rise starts in 2024 and fits US firms' Korean plants and
Korea's own suppliers after the US rules, not the allied ones.

## What the data can and cannot show

- **Can:** that the Dutch- and Japanese-origin parts flows to China did not fall after either country's tool controls, nor after
  the 2024 Dutch licence on spares for the 1970i/1980i; that both countries' own export records say the same; that the only
  visible response was a one-month pull-forward (Japan July 2023, Netherlands August 2024) and a return to trend; that the one
  origin under a parts denial with no grandfather window (the US, since Oct 2022) fell to about 0.3-0.5 and stayed there, not to 0.
- **Cannot:** separate controlled from uncontrolled parts. The lines carry every part of every 84.86 machine; the controlled share
  is unknown. If controlled Dutch parts were, say, a fifth of the Dutch-origin line, their complete stop would be a fall of
  about USD 15m a quarter, inside the series' quarter-to-quarter noise (about +/-25%). The record cannot tell whether licences
  for the 1970i/1980i spares were granted (case-by-case) or refused.
- **Cannot:** see most of ASML's China spares. Dutch-origin 8486.90 is USD 274m in 2025; ASML's optics are German-made (Zeiss) and
  often under 9001/9002, its light sources US-made (Cymer), and many modules are made by suppliers elsewhere. The unit values
  (USD 2,700/kg in 2025, 4,800/kg in 2026) say the Dutch line is high-value modules, consistent with lithography spares, but it is
  a slice of them.
- **Cannot:** see parts carried in by OEM field engineers as service stock, or parts imported for bonded repair: these are in the
  customs lines only as far as they are declared as imports.
- **Cannot:** isolate scanner parts: no schedule has such a line (RPL-008).
- **Origin vs consignment:** China's side is origin, the mirrors destination. The Dutch mirror exceeds China's Dutch-origin record
  every year (418 against 274 in 2025): the Netherlands also ships non-Dutch-origin parts to China.

## How the model uses it

- `model/china.py:1007` `bite(kind, lever)`: for a mirror lever (`leak:<L>` in the scenario), `ally_leak_class` (`:206`) decides.
  Under `ally_leak_scope: service` (the default, `configs/toy.yaml:69`) it returns `None` for parts, so parts take the lever's leak
  row `ally.leakage.<L>` (NL 0.6 | 1 | 1; JP 0.2 | 0.6 | 1) and, under `leak_runoff: step` (`:1031`), the grandfather window
  `ally.leakage.window_q` (1.0 | 1.3 | 4): parts get through in full until the window ends, then the cut bites in full (bite 1).
  Servicing returns `"none"` (bites in full from the start).
- Under `ally_leak_class` (variant) it returns `"class"` for parts **and servicing**, so both bite at `bite0(kind)` =
  `scenario.cut_effectiveness.part` / `.service` (leak_scope class), for good, no window.
- The window's evidence (RS1-001..006) is a tool-delivery episode: the NXT:2000i+ deliveries of Sep-Dec 2023. No parts series is
  cited for it.

## Which rule the record supports, and how strongly

1. **The 1.3-quarter stop for parts has no parts evidence and the parts record runs against it.** No allied parts series stopped,
   or fell, after any allied control, including the one control that names spares. A stop after the window would make Dutch and
   Japanese parts the only parts flow on the record to end; every series measured kept flowing.
2. **The closest analogue to a parts denial is the US case, and it shows permanent partial flow.** US-origin parts under the US
   rules (a denial policy, no grandfather window) fell to 0.31 of the pre-rule level in 2023Q1, came back to 0.93 in 2023Q4, then
   settled at 0.24-0.41 (RSC-016) and 0.48 on 12-month windows (RPL-003). That is a class-row pattern (a share binds, the rest
   keeps coming), not a window-then-stop. Part of the US fall is re-origination (US firms' parts made in Korea, Malaysia,
   Singapore), so the true leak of US-firm parts is larger than the US-origin series suggests, which pushes the same way.
3. **Strength: moderate, not strong.** The allied flows were mostly of uncontrolled parts, so they show that the window rule has
   no support for parts and that nothing stopped, but they cannot measure the leak of controlled parts under a future denial.
   The record favours **`ally_leak_class` for parts** over the default; it does not pin the leak rate (the class row's
   0.1 | 0.5 | 1 stays a judgement). RSC-016 and RPL-003 are its nearest measured analogue: the US-origin line lost 0.5-0.7 of
   its pre-rule level, but that is a fall in a line of mostly uncontrolled parts, with re-origination and demand mixed in, so it
   is not the binding share of controlled parts; cite it in `evidence_ids` of the judgement, not in `covers`.

**Recommendation.** For parts, adopt the class rule (permanent leakage at `scenario.cut_effectiveness.part`) as the default, or at
least weight it equally with the window rule in the reported band; state that the window rule rests on a tool episode only. Keep
servicing as the default has it.

**Mechanism finding (flag, no code change).** `ally_leak_class` switches parts **and** servicing to the class rows together. The
evidence splits: parts favour the class rule (this reading), while servicing under the current default bites in full at once on
the one servicing denial on record (US persons, Oct 2022; `china.py:208-212`). There is no setting for "parts at the class row,
servicing in full", which is the combination the record supports. Running `ally_leak_class` as the alternative therefore moves
servicing too, and part of the four-month swing may come from servicing, not parts. A fourth value (e.g. `ally_leak_scope: part`:
part -> "class", service -> "none") would let the lead separate the two before choosing.

## Evidence that would settle it

- Dutch licence statistics (the Dutch government's annual export-control report: licences granted/refused for 3B001 spares to China,
  2024-2025), or ASML's statement of China installed-base revenue under the 2024 licence.
- A GACC pull of 9001/9002 (optics) and 9013.20 (lasers) by origin DEU/USA, to see the rest of the lithography spares.
- Bonded-zone (保税区) import detail for 8486.90, which would show OEM service stock.


> **Lead note (2026-10-27, after the adjudicator ADJ1):** point 1 overstates. None of the 2023-24 allied controls denied spares (Japan had no spares rule; the Dutch Sept 2024 rule licensed spares case by case with no refusal known), so these flows show the controls did not stop parts, not what a denial would leak. The default (D251) rests on consistency with the US spares denial under the same bill, not on this reading. See ADJ1.md.
