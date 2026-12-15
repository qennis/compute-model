# P2b: the AI server board stack, and an optics refresh

Block P2b, research date 2026-11-13. Feeds RETALIATION_MAP X1 (board stack) and X8 (cooling), and PLAN_TONIGHT_v2 item 20 (path 2).

**Not a model output.** No model, make or ingest was run. The delay numbers in sec. 3 are a separate estimate
(`../_scratch/P2b/board_estimate.py`, 20,000 draws, seed 20261113). It uses the same arithmetic as
`retaliation_gaps/optics_estimate.py`.

Files:
- `claims.csv`: 47 claims (42 sourced, 5 derived). Every quote was checked by script against the evkit text of its capture (0 misses).
- `ai_board_rows.csv`: proposed rows for a new `ai_board` hardware input.
- `optics_rows_moved.csv`: the optics rows that the new evidence moves.

The build script, capture log and text dumps are in `../_scratch/P2b/`.

Grades follow the repo:
- **A**: official text or a filing.
- **B**: good press.
- **C**: one secondary source, or arithmetic on A/B.
- **D**: judgement.

Bright Data credits used: 0. All 58 captures were on the http tier with `--no-unblock`.

**Precondition, checked.** `west_subtier` is `false` in `runs/p6-423ef162465e/config.yaml`. The canonical run (`west_mode: sites`)
carries `electronics` only as a site input. Its hardware layer holds chips (tungsten), optics (InP, Ge, Faraday) and
power electronics (gallium). Nothing in that layer stands for the board that carries the chip. So BS-1's premise holds: a cut on
AI boards cannot reach the West gate today except through the generic, outbiddable `electronics` site row.

---

## 1. Findings: the board stack (X1)

### 1a. Qualified AI boards: who makes them, and where

| # | Finding | Date | Source | Grade | Implication |
|---|---|---|---|---|---|
| B01 | Victory Giant (Huizhou) ranked **first in AI/HPC PCB revenue in H1 2025 with 13.8%**, up from 7th and 1.7% in 2024 | prospectus Apr 2026 | Reuters (KFGO mirror), citing the HK prospectus and Frost & Sullivan | B | One mainland-HQ firm holds about a seventh of the qualified AI board market. It went from 2% to 14% in a year. |
| B03 | GB200/GB300 work is expected to be **more than 60%** of Victory Giant's 2025 revenue. It is a Tier 1 Nvidia supplier. | Sep 2025 | Tiger Brokers (aggregator) | C | Nvidia depends on it; the dependence also runs the other way. |
| B02 | **74%** of Victory Giant's HK IPO money goes to capacity **in mainland China** | Apr 2026 | Reuters / The Standard | B | The leading maker is adding capacity mainly in China, not offshore. |
| B05 | Chinese-HQ firms make about **36%** of world PCB value (43 of the top 100). Taiwan-HQ firms make 29.7%. Boards with more than 18 layers grew more than 80% in 2025. | Jun 2026 | TechNews, citing Prismark | C | By headquarters. By location China is 53-56% (P4S-057, already in `west.electronics`). |
| B15 | Elite Material (Taiwan) was the first M9 laminate maker certified. It is adding **1.8m sheets a month in Kunshan and Zhongshan, China**, by 1H28. High-end CCL stays tight until 2028. | Jun 2026 | KGI note | C | The Taiwanese laminate leader also builds its new AI capacity partly in China. A Nexperia-type ban by location would reach it. |
| B16 | Shengyi (China's largest CCL maker) is building its first overseas plant, in **Thailand** (CNY 1.4bn). Its M9 laminate is reportedly certified for Rubin/GB300 (C). Guangyuan (China) ships T-glass to Panasonic and Resonac. | Jul 2026 | TrendForce News citing Nikkei | B | Chinese laminate is moving into the Thai cluster too. |

WUS (Kunshan; PRC-incorporated, controlled by Taiwan's Wus group) is Nvidia's lead partner on M10 laminate testing (B14, C). Its
2025 revenue was about CNY 19bn, mostly AI, HPC and switch boards. That figure is from search results only and was not captured.
Avary/Pengding (Shenzhen-registered, controlled by Taiwan's Zhen Ding) is the world's largest PCB maker. Ownership therefore has
three tiers:
1. Mainland-HQ: Victory Giant, Shennan, Kinwong, Dynamic.
2. PRC-incorporated with Taiwanese control: WUS, Avary.
3. Taiwanese firms with plants in China: Gold Circuit, Tripod, Unimicron, EMC.

A Chinese order to Chinese-registered parents reaches tiers 1 and 2. A ban on exports from plants in China reaches all three.

### 1b. Chinese-owned board plants in Thailand

| # | Finding | Date | Source | Grade |
|---|---|---|---|---|
| B07 | Thailand's PCB output was **US$5.06bn in 2025 (5.4% of world)** and is projected at US$6.09bn in 2026. South-East Asia is 12.3% of world output; local firms are about 1%. | Oct 2026 | TPCA via I-Connect007 | B |
| B08 | Thailand's growth comes "primarily" from **Taiwanese- and Chinese-invested** makers | Oct 2026 | same | B |
| B09 | Dynamic Electronics (mainland): its Thai AI/server plant was raised to **166,500 m2 a year** with a 24-month build. That is about 5% of the firm's capacity of just over 3m m2 (2024). | Jan 2026 | Yicai | B |
| B10, B11 | Avary/Pengding: US$609.5m for Thai HDI and high-layer lines. Its Thai AI line was **still in yield ramp 13 months after debugging** began (May 2025). Capital moves mainland → Singapore → Thailand. More than 95 PCB projects are under way in Thailand. | Dec 2025 / Jun 2026 | Yicai (B); EqualOcean (C) | B/C |
| B12 | Victory Giant's Thai plant A1 is in production. About 20% of its output is car boards; **the AI capacity was still in customer certification**. Its CCL comes **mostly from mainland China**, and Thai costs run 10-20% above the mainland. | Jul 2025 | Goldman site visit, relayed by a cnyes post | C |
| B13 | 46% of Thai PCB firms source less than 20% of their inputs locally. Local material supply is the largest gap, named by 35%. | Apr 2026 | TPCA/THPCA survey via Commercial Times | C |

Already in evidence (A):
- China supplies 60% of Thailand's copper-clad laminate imports (B10-076).
- China supplies 64% of Thailand's PCB imports and 49% of Malaysia's (TD-020).

So the move to Thailand takes boards past China's customs border, but they stay in Chinese ownership and on Chinese laminate.
This is the same pattern as optics. Victory Giant's Vietnam and Thailand projects are due by end-2028 (P4S-028, B).

### 1c. Laminate glass cloth (T-glass, low-Dk): a Japanese chokepoint, not a Chinese one

- **Nittobo:**
  - Holds about 90% of T-glass (B17, C).
  - Its new Fukushima supply arrives in mid-2027 (B17), and the plant ships from July 2027.
  - On 5 Nov 2026 it raised its target to **3.6x FY2025 capacity by FY2029**. Lines run full (B18, B).
- **Nan Ya (Taiwan)** weaves 20% of Nittobo's cloth by 2027 (B19, B).
- **The gap:** Counterpoint puts the 2026 T-glass gap above 10% and about 20% in 2027 (BS-1, C).

**Implication.** China cannot cut T-glass. But T-glass caps how fast non-Chinese board capacity can replace Chinese boards until
at least mid-2027. That lowers `supply_own` and `sub_cover` for `ai_board`. This is a real finding against BS-1's framing:
the shortage below the board binds the *substitute*, not the Chinese share.

### 1d. MLCCs, PSUs, cooling

| # | Finding | Date | Grade | Implication |
|---|---|---|---|---|
| B22 | Murata: 56% of its MLCC capacity in Japan, **36% in China**, 3% Singapore, 5% Philippines | Jan 2022 (old) | C | Murata added buildings in Thailand (2023) and Wuxi (2024) (B25, B). |
| B23 | Murata is ring-fencing its China rare-earth supply. Qualification takes about **3 years**. Murata holds about 40% of the MLCC market. | 2026 | C | A dopant route inside MLCCs (rare earths). |
| B24 | Japanese MLCC makers depend on China for **ceramic powder and rare-earth additives**. SEMCO produces in Korea, the Philippines and **Tianjin**. Utilisation is near 100%. | Jan 2026 | C | |
| B25 | Murata will invest about JPY 1 trillion (FY2026-30) to double MLCC sales, in Japan, ASEAN and China | Oct 2026 | B | |
| B20 | Delta (Taiwan; leading AI power shelves): capacity **45% China, 30% Thailand**, 10-15% Taiwan | Apr 2026 | C | Reachable only by a ban on plants in China. |
| B21 | Delta Thailand's output is held back by raw-material constraints | 2026 | C | PSU supply is already tight. |
| B26, B27 | Liquid cooling covers 53% of AI chips in 2026 and nearly 60% in 2027. Nvidia's four Vera Rubin cold-plate suppliers are **AVC, Cooler Master, Jentech, Delta**, all Taiwanese and with plants in China among others. | Aug 2026 | C | |
| B28 | Lingyi iTech (China) makes UQD quick-connects, manifolds and cold plates (via Readore) and sells to North American compute customers | 2026 | A (own words) | No share stated. |

**Judgement (D):**
- **MLCCs and generic PSUs stay in the generic `electronics` input.** AI can outbid phones and cars for them, as it did in the 2018
  MLCC squeeze. Their Chinese exposure runs by location (Murata Wuxi, SEMCO Tianjin) and by dopant. Neither is AI-specific.
- **AI power shelves and cold plates are AI-specific but Taiwanese-owned.** They enter `ai_board` only under a location ban on
  plants in China. Their size is a separate check, probably below 0.3 months (X8), so I fold them into `ai_board`'s top end
  rather than give them rows of their own.

### 1e. Requalification months

| Part | Months | Basis | Grade |
|---|---|---|---|
| New laminate generation (M10) | about 15-21 (sampling Q1 2026 → mass production 2H27; only Elite passed M9) | B14 | C |
| New board plant to qualified AI volume | 13+ (Pengding Thai line still ramping); 24-month build (Dynamic) plus certification (Victory Giant A1) | B09, B11, B12 | B/C |
| Second source on an existing board generation | 6-12 | BS-1 | D |
| MLCC raw material (rare earth) | about 36 | B23 | C |
| Cold plate / PSU second source | no number found. JPC became the second certified Rubin power-cable source in May 2026 (search only). | | |

---

## 2. Findings: optics refresh (since mid-Sep 2026)

The base is the sibling project (`OpticalTransceivers`, report of 9 Sep 2026, InP note of 14 Sep 2026) and
`retaliation_gaps/optics.md` (12 Nov).

| # | Finding | Date | Grade | Moves |
|---|---|---|---|---|
| O01 | **AXT 10-Q (12 Nov):** "we have a backlog of orders for which we have not yet received permits". US permits are only expected "eventually". InP permits are "the most significant challenge". No GaAs permits to the US. | 12 Nov 2026 | A | Confirms F16 and `west.inp.pre_cut` (no change). |
| O02 | AXT Q3 revenue **$73.4m, +54% q/q**. It "more than quadrupled" its 2026 InP revenue opportunity. | 29 Oct 2026 | A | China-made InP is growing fastest, so `west.inp.china_share` rises. |
| O03 | Tongmei (AXT's Beijing unit) is raising **US$285-545m** for InP capacity in China, because "demand ... is outpacing supply". Closing is subject to government filings (Dec 2026). | 28 Oct 2026 | A | `west.inp.china_share` up; `west.inp.supply_own` top down. |
| O04 | Coherent: internal InP capacity "doubled YoY one quarter early; on track to more than double again by CY27-end". Q1 FY27 revenue $2.37bn. | 4 Nov 2026 | A | Confirms F10. |
| O05 | Lumentum: Greensboro (NC) laser fab in **process qualification** (Q3 2026). Revenue $1.26bn, up from $534m. | 2 Nov 2026 | A | Confirms F11 (US laser volume about 2028). |
| O06 | AAOI: capacity **about 330k modules a month**; more than 500k 800G/1.6T by end-2026, more than 1m by end-2027. The **US build is slower because of power**. | 5 Nov 2026 | A | Updates F09. |
| O07 | Fabrinet: Q1 FY27 revenue $1.47bn (+51%). New 2.0m sq ft Chonburi building; Navanakorn campus bought May 2026. Fabrinet will keep investing in its PRC plants. | 3 Nov 2026 | A | Thai non-Chinese assembly is growing. Its passives are still Chinese (F21). |
| O08 | **Innolight Q3 revenue CNY 27.8bn (+172% y/y, about +25% q/q)**, about US$3.9bn, prices stable. Customers are already guiding 2028. | 29-30 Oct 2026 | B | The Chinese share (F01, about 0.6) is not falling. Innolight's quarter is larger than Coherent's and Lumentum's together. |
| O09, O10 | DSPs and other inputs are tight. Eoptolink says the tightness **cut Q3 shipments**, and **Thai floods delayed late-September shipments**. Chengdu and Thailand are both expanding. | 30 Oct 2026 | B | The market is short at baseline: `optics_module.supply_own` top down. The Thai node carries a natural-hazard concentration too. |
| O11 | IQE CEO: InP substrate access is "a key risk for the whole semiconductor industry" | 8 Sep 2026 | C | |
| O12 | China cleared about 4,000 InP wafers in late May 2026, the first 2026 batch, against about 8,000 in Aug 2025. The summit gave "a promise of smoother indium flow". | Jun 2026 | C | |
| O13 | **MOFCOM Ann. 2025 No. 72:** the suspension of the Ga/Ge/Sb/superhard **ban to the US ends 27 Nov 2026**. No renewal was found by 13 Nov. | text 9 Nov 2025 | A | A date the article can name. Licensing stays either way. |
| O14 | On 9 Nov 2026 MOFCOM extended a different suspension (Ann. 2025 No. 21, 16 US entities) **by 2 months** "to implement the eighth-round consensus". Rare earths were extended to 10 Jan 2027 (P2a). | 9 Nov 2026 | A | Beijing now renews in 2-month steps and keeps the levers loaded. |

**Against `retaliation_gaps/optics.md`:**
- Its facts stand.
- What changed:
  1. AXT's US-permit gap is now dated to 12 Nov.
  2. AAOI's capacity series is updated.
  3. The Q3 results show the Chinese makers growing at least as fast as the Western ones. So R4's share at risk (0.4/0.6/0.7) is not
     falling through 2026.
  4. The baseline shortage (F12, about 30%) is reconfirmed by two Chinese makers' own statements on input tightness.
- None of this moves the R4 optics estimate (1.8 [0.8-3.4] months at year 2) by more than its own spread. If anything, it moves
  it up slightly through the lower `supply_own`.
- Rows moved: `optics_rows_moved.csv`.
  - `west.optics_module.supply_own.v4` 0.5/0.85/1.1 → 0.5/0.8/1.0.
  - `west.optics_module.sub_cover.v4` 0/0.2/1 → 0/0.2/0.6.
  - `west.inp.china_share` 0.1/0.4/0.95 → 0.2/0.5/0.95.
  - `west.inp.supply_own` 0.4/0.85/1.2 → 0.4/0.8/1.0.
  - `west.inp.pre_cut` confirmed.
  - The `optics_parts` rows: no new evidence.

What I could not refresh:
- Chinese indium customs data after July 2026. The sibling series ends in June.
- Innolight's Thai capacity figure (still none in its filings).
- Whether the FCC transceiver draft moved. The SCMP piece "dodge US ban for now as FCC updates rules" returned 403, so its date and content are unknown.

---

## 3. Separate estimate of the board stack (not a model output)

Method and inputs:
- Same arithmetic as optics: share at risk x depth, recovering linearly over R months after s months of stock, then x (1 - outbid) x essential.
- Horizon: months of US AI additions lost by year 2.
- **R4:** share 0.3/0.5/0.75 (D01) x reach 0.4/0.75/1; R 9/15/30 months; stock 0.5/1.5/3; outbid 0/0.1/0.3; essential 0.5/0.8/1.
- **TC (licence squeeze on boards and CCL leaving China):** share 0.05/0.15/0.35 (D02); depth 0.15/0.4/0.75; R 4/9/18.

| Case (Washington holds) | Median [5-95%] months at year 2 |
|---|---|
| R4 | **1.6 [0.8-3.1]** |
| TC | 0.14 [0.04-0.37] |

Caveats:
- **This does not add to optics.** If boards and optics are cut at the same time, the gate binds on whichever is shorter. The combined
  R4 hardware loss is therefore at least the larger of the two (about 1.6-1.8), and less than their sum (about 3.4).
- A per-draw combination belongs in P2c.
- A deal case would end the loss at resumption, as for optics (about 0.3).
- No catch-up and no growth in the addition rate are assumed, as for optics.

---

## 4. Article lines

- Moving AI hardware out of China has moved its factories, not its ownership. The largest supplier of Nvidia-grade AI circuit
  boards is a Chinese firm that held about 14% of that market in early 2025 and is putting three-quarters of its new money
  into plants in China. Its Thai plants, like most of Thailand's new board capacity, are Chinese- or Taiwanese-owned and run on
  Chinese laminate.
- If Beijing ordered its board makers to stop supplying the US build-out, our rough separate estimate is a delay of about one to three months
  by year two (central about 1.6). It overlaps with the optics delay rather than adding to it, because a server lacking either
  does not ship.
- Money helps less here than for commodities. Qualified AI boards have no other buyers to outbid. Replacing a supplier
  takes roughly six to eighteen months of qualification. And the glass cloth that non-Chinese board makers would need is
  itself short, controlled by one Japanese firm, until at least mid-2027.
- In optics, the Q3 numbers show Chinese makers growing at least as fast as Western ones. AXT's latest filing (12 Nov) still
  shows no InP export permits to the US. The suspension of Beijing's gallium and germanium ban on the US runs out on 27
  November unless it is renewed.

## 5. What we could not find

- No source gives the Chinese-owned or China-located **share of Nvidia-qualified AI boards** directly. D01 is built from one firm's share
  (B) plus ownership and location arithmetic (D). The Frost & Sullivan top-5 table in Victory Giant's prospectus would settle it.
  The HKEX PDF was not opened.
- WUS's AI share and its Thai versus Kunshan/Huangshi split (search only; Bamboo Works 403).
- TTM's and Unimicron's China share of AI board output.
- Murata's China MLCC share after 2022.
- Taiyo Yuden's and Yageo's China shares.
- Lite-On's power output by country.
- Any share figure for UQDs or cold plates by country.
- Requalification months for PSUs and cold plates.
- Board or ODM inventory months (`stock_months` is D).
- Any Chinese control list naming PCBs, CCL or glass cloth: none found. A TC cut on boards would need a new listing.
- Optics: indium customs after July 2026; Innolight Thai capacity; the FCC draft's status (SCMP 403).
- Ann. 72 renewal: not found as of 13 Nov.

## 6. Proposed rows

**New input `ai_board`** in the hardware layer. It gates West compute beside chips and optics, so it should be listed under
`west.sites.hardware` in a new default-off channel. Field list as `optics_parts`; full table with claims in `ai_board_rows.csv`.

Notes on scope:
- The input covers qualified HDI and high-layer boards, M8-M10 laminate, AI power shelves and cold plates.
- MLCCs and generic PSUs stay in `west.electronics`.
- Cut in R4. Under TC only if boards or CCL are listed (no listing exists).

| row | low / central / high | unit | grade | vs current |
|---|---|---|---|---|
| west.ai_board.china_share | 0.3 / 0.5 / 0.75 | share | D (on B/C parts) | `west.electronics.china_share` 0.15/0.45/0.8: narrows (new AI-specific input) |
| west.ai_board.lever | Z (fixed) | lever | | as optics_parts |
| west.ai_board.q / .e | 1 / 0 (fixed) | | | placeholders |
| west.ai_board.stock_months | 0.5 / 1.5 / 3 | months | D | electronics 0.5/2/6: narrows |
| west.ai_board.supply_own | 0.7 / 0.85 / 1.05 | ratio | C | electronics 0.45/0.7/1.2: narrows |
| west.ai_board.supply_ratio0 | 0.6 / 1.2 / 1.8 | ratio | placeholder | read and discarded under own_gate |
| west.ai_board.supply_growth | 0.03 / 0.06 / 0.11 | per quarter | C | electronics 0.02/0.03/0.06: up |
| west.ai_board.sub_cover | 0 / 0.3 / 0.6 | share of China share | D | electronics 0/0.5/1: narrows, centre down |
| west.ai_board.sub_start_yr | 2027 (fixed) | year | C | |
| west.ai_board.sub_end_yr | 2028 / 2029 / 2032 | year | C | electronics 2028/2029/2033: narrows top |
| west.ai_board.dc_share | 0.6 / 0.8 / 0.95 | share | C | electronics 0.1/0.3/0.6: up (new definition) |
| west.ai_board.outbid | 0 / 0.1 / 0.3 | share | D | electronics 0/0.3/1: narrows down |
| west.ai_board.alpha | 0 / 0.3 / 1 | share | placeholder | |
| west.ai_board.resp_lag_q | 2 / 4 / 7 | quarters | C | electronics 2/6/12: narrows |
| west.ai_board.reroute | 0 / 0.15 / 0.4 | share | D | electronics 0/0.4/0.8: narrows down |
| west.ai_board.design_out | 0 / 0.05 / 0.2 | share | D | new |
| west.ai_board.design_lag_q | 4 / 6 / 10 | quarters | D | new |
| west.ai_board.soften_full_q | 4 / 8 / 12 | quarters | C | electronics 5/10/16: narrows |
| west.ai_board.pre_cut | 0 / 0.02 / 0.1 | share | D | new; no board squeeze on record |

**Tie and double counting.** When `ai_board` is on, the R4 cut on `west.electronics` should keep only MLCCs and generic power. One
option is a `.v4` twin of `west.electronics.dc_share` at 0.05/0.2/0.4, so the AI boards are not counted twice. TC depth for
`ai_board` should take `retal.TC.depth.parts`' quantile.

**Optics rows moved** (`optics_rows_moved.csv`):

| row | from | to | unit | grade | effect |
|---|---|---|---|---|---|
| `west.optics_module.supply_own.v4` | 0.5/0.85/1.1 | 0.5/0.8/1.0 | ratio | C | narrows top |
| `west.optics_module.sub_cover.v4` | 0/0.2/1 | 0/0.2/0.6 | share | D | narrows top |
| `west.inp.china_share` | 0.1/0.4/0.95 | 0.2/0.5/0.95 | share | D | narrows low, centre up |
| `west.inp.supply_own` | 0.4/0.85/1.2 | 0.4/0.8/1.0 | ratio | C | narrows top |
| `west.inp.pre_cut` | 0/0.2/0.9 | unchanged | share | A | confirmed by the 12 Nov 10-Q |
