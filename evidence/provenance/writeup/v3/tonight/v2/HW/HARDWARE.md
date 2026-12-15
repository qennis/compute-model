# HW: the West hardware layer's inputs, brought to China-side evidence depth

Block HW, 2026-11-13. Research only: nothing ingested, no model run, no edits outside this folder (and one line appended to
`research/credits.log`: 0 Bright Data credits).

Files:
- `claims.csv`: 47 claims, HW-001 to HW-051, in template form plus `capture_id`.
  - 15 are UN Comtrade customs rows (A). Each Comtrade quote is a verbatim, contiguous fragment of the captured JSON
    record.
  - 28 come from filings, USGS and the press (17 A, 8 B, 3 C).
  - 4 are derivations (3 C, 1 D).
  - Every quote was checked by the build script as a substring of its evkit capture. Checks failed: 0.
- `comtrade_shares.csv`: the 15 customs shares (value and weight basis, top partners, capture ids).
- Build script: `../_scratch/HW/build_claims.py`. It re-reads the captures and recomputes every share.
  - Run it from the repo root: `.venv/bin/python -I docs/writeup/v3/tonight/v2/_scratch/HW/build_claims.py`.
  - Capture logs: `../_scratch/HW/capture_log*.txt`.

Grades: A = official text, filing or customs data. B = good press. C = one secondary source, or arithmetic on A/B.
D = judgement. The current values below are read from `docs/ASSUMPTION_REGISTER.md`.

## 0. The short version

1. **The tungsten lever has largely been pulled already, and it showed up in prices, not in chip output.**
   - Korea's imports of Chinese tungsten powder:
     - 2024: 752 t, 88% of its powder imports (HW-009, A).
     - 2025: none at all. Total powder imports fell 88%, to 105 t (HW-010, A).
   - Korea and Japan together: China's powder to them fell 85% by weight in 2025 (HW-048, C).
   - Japan's Chinese tungsten held up in 2025 (HW-012, HW-015, A). The Japan-specific cut came in January 2026 (F05).
   - Japanese WF6 output:
     - The trade press said both Japanese makers would stop WF6 "permanently" from 1 July 2026 (HW-024, C).
     - Kanto Denka's own interim filing says otherwise: over April to September 2026, WF6 volume fell but revenue rose
       on price (HW-020, A). It also says it ran on stock bought before the price surge (HW-021, A).
     - Central Glass expects a *temporary* dip in some specialty-gas sales in October to December 2026. It cut its
       electronic-materials sales forecast by 9.1% (HW-022, A).
   - Prices:
     - Rotterdam APT was 3.74 times China's ex-works price in October 2026. The multiple had averaged 1.24 from 2021 to
       mid-2025 (HW-026, B).
     - Over March to September 2026, China's price fell 58% while Rotterdam's rose 39% (HW-027, B).
     - Korean WF6 contract prices rose 70-90% (HW-025, C).
   - No AI-chip output loss has been reported (F12).
2. **The fluorine chain is the deeper and untouched exposure.** China has never restricted hydrogen fluoride (HF), but it
   supplies most of the HF that the fabs making US AI chips import:
   - Taiwan (TSMC): 85% of its HF imports by weight, 76% by value (2024; HW-001, A).
   - Korea (SK hynix, Samsung): 77% by weight, 75% by value (2025; HW-003, A).
   - Japan: 97% (2025; HW-004, A).

   The first non-Chinese answer is slow. Central Glass's new anhydrous-HF plant won METI certification and up to
   JPY 17.6bn of subsidy on 16 September 2026, with no capacity or start date (HW-023, A). The model's HF row was
   grade D. It can now be grade C on customs data.
3. **Targeting by destination is already live for AI optics.**
   - AXT's China-made indium phosphide (InP) substrates go out under permits to Europe and Japan.
   - In its 10-Q of 12 November 2026, AXT still had no permits to ship InP to the US, and none for gallium arsenide
     either (HW-032 to HW-034, A).
   - That is 21 months after Announcement 10 listed InP. AXT and Sumitomo make nearly 80% of the world's InP
     substrates (HW-036, B).
4. **Gallium and germanium face a dated cliff that comes whatever Congress does.**
   - USGS says China lifted its US gallium ban "for 1 year" in November 2025 (HW-037, A).
   - The suspension (Ann. 72) runs to 27 November 2026 and was not in the 9 November extension (N1-021 and N1-025, A,
     from block N1).
   - Neither metal is a large AI-fab input (fab.md F35).
5. **The tightest packaging inputs of 2026-27 are not Chinese.**
   - Nittobo holds about 90% of T-glass cloth, and its new capacity arrives in mid-2027 (HW-046, B).
   - ABF substrates face a gap of about 20% until greenfield capacity arrives in 2027 (HW-047, B).
   - Helium is Qatari: 33% of world output against China's 1.6% (HW-040, A). Korea took 55% of its rare-gas imports by
     value from Qatar in 2025 (HW-018, A).

   These inputs bind the build-out, but they are not retaliation levers.

## 1. Rows, input by input

### 1.1 Hydrogen fluoride (`west.hf.*`, read under R4 only)

| Fact | Value | Grade | Claim |
|---|---|---|---|
| China's share of Taiwan's HF imports, 2024 (49.8 kt) | 0.85 by weight, 0.76 by value. Rest: Mexico, Japan, US | A | HW-001 |
| China's share of Korea's HF imports, 2024 / 2025 (113-114 kt) | 0.77 / 0.77 by weight, 0.75 / 0.76 by value | A | HW-002, HW-003 |
| China's share of Japan's HF imports, 2025 (69.7 kt) | 0.97 | A | HW-004 |
| Formosa Daikin's share of Taiwan's electronic-grade HF market | about 0.55. It purifies imported, mostly Chinese, HF | C | HW-031 |
| Korean electronic-grade HF makers buy Chinese anhydrous HF; price +40% by May 2026 | The cause is Hormuz and sulphur, not a Chinese control | B | HW-030 |
| US fluorspar | Mexico 64%, China 10%. Arizona's chain is Mexican | A | HW-045 |
| First non-Chinese answer in Japan | Central Glass's anhydrous-HF plant at Ube: METI-certified, subsidy up to JPY 17.6bn, no start date | A | HW-023 |

**What it implies.**
- `west.hf.china_share`, now 0.48 / 0.8 / 0.95 (D). Propose **0.65 / 0.80 / 0.92, grade C (narrows)** (HW-049).
  - The central share is confirmed on three customs records.
  - The low end rises because no record is under 0.75.
- `west.hf.soften_full_q`, now 2 / 6 / 12 (C). Propose **2 / 8 / 16, grade C (widens the high end)**.
  - The 2019 Korean switch (B10-126) moved to an existing source: China.
  - Replacing China needs new non-Chinese anhydrous-HF capacity. The one dated plan in Japan has no start date
    (HW-023), and Korea's Ulsan plant was due in Q4 2026 (F15, C).
- `west.hf.stock_months`, now 1 / 2 / 6 (D). **No change.** Nothing new was found.

### 1.2 Tungsten (`west.tungsten.*`: the chips layer under TC and R4)

| Fact | Value | Grade | Claim |
|---|---|---|---|
| Korea's tungsten powder imports (HS 810110), 2024 | 852 t, 88% Chinese by weight | A | HW-009 |
| Same, 2025 | 105 t, **0% Chinese**. Germany 40%, US 24%, Japan 15% by value | A | HW-010 |
| Japan's powder, 2024 / 2025 | 213 t, 72% Chinese / 258 t, 54% Chinese. Chinese tonnage about flat | A | HW-011, HW-012 |
| Japan's unwrought tungsten, 2025 | 922 t, 98% Chinese (up from 689 t) | A | HW-015 |
| Taiwan's powder, 2024 | 38 t (Taiwan buys WF6, not powder) | A | HW-013 |
| US powder, 2025 | China 10% by value | A | HW-014 |
| Chinese powder to Korea and Japan withheld in 2025 against 2024 | **0.85** by weight | C | HW-048 |
| Kanto Denka WF6, Apr-Sep 2026 | Volume down, revenue up on price | A | HW-020 |
| Kanto Denka's profit from pre-surge inventory | Fades from Q3 | A | HW-021 |
| Central Glass | "Temporary" Q3 dip in some specialty gases. Electronic-materials sales forecast -9.1% | A | HW-022 |
| Trade-press "permanent stop" from 1 July 2026 | Not borne out by the filings so far | C | HW-024 |
| Rotterdam APT over China ex-works APT, Oct 2026 | 3.74 (1.24 on average for 2021-25) | B | HW-026 |
| China APT vs Rotterdam, Mar-Sep 2026 | -58% vs +39% | B | HW-027 |
| Korean WF6 contract prices, 2026 | +70-90% | C | HW-025 |
| Sangdong | First salable concentrate (1 t), September 2026 | B | HW-029 |

**What it implies.**
- `west.tungsten.china_share`, now 0.1 / 0.4 / 0.95 (C). Propose **0.3 / 0.6 / 0.95, grade C (narrows the low end,
  raises the central)**.
  - Before the controls, the WF6 makers that supply the AI fabs, in Korea and Japan, took 73-88% of their powder and
    95-100% of their unwrought tungsten from China.
  - A central of 0.4 fits the US mix (10-23%), not the Asian fabs that make US AI chips.
- `west.tungsten.pre_cut`, now 0.1 / 0.45 / 0.9 (C). Propose **0.3 / 0.65 / 0.95, grade C (narrows, raises the
  central)**.
  - Withheld in 2025: 0.85 to Korea and Japan together.
  - Japan's own cut came in 2026.
  - China's WF6 exports continue (RWFI-004/005), and SK hynix buys some CSSC WF6. That keeps the central below 0.85.
- **Both changes together leave the marginal exposure about where it was.** What a further cut can still remove is
  china_share x (1 - pre_cut): 0.4 x 0.55 = 0.22 before, 0.6 x 0.35 = 0.21 after. The change moves the cut into the
  baseline. It does not create new retaliation room. Worth one sentence in the article: the lever has largely been
  pulled.
- `west.tungsten.stock_months`, now 1 / 4 / 12 (C). **No change.** Kanto Denka ran on pre-surge stock until about
  September 2026, roughly 6-8 months after the January cut (HW-021, A). That sits inside the range, not at its centre.
- `west.tungsten.dc_share`, now 0.01 / 0.05 / 0.2 (no grade). Propose **0.03 / 0.08 / 0.2, grade D (narrows the low
  end)** (HW-050). HBM is about 0.2 of DRAM wafers (F33). AI logic is a small slice of foundry wafers.
- `west.tungsten.outbid`, now 0 / 0.3 / 1 (no grade). **Keep the values and grade it C.**
  - Volume fell and prices rose at Kanto Denka (HW-020).
  - Korean WF6 makers re-priced by 70-90% (HW-025).
  - The Western APT premium is 3.7 times (HW-026).
  - No AI-chip output was lost (F12).

  This is consistent with outbidding, but not a measure of it.
- `west.tungsten.sub_end_yr`, now 2028 / 2029 / 2033 (C). **No change.** Sangdong reached commercial output only in late
  September 2026, and most Phase 1 output goes to GTP/Plansee (HW-029).

### 1.3 Indium phosphide (`west.inp.*`)

| Fact | Value | Grade | Claim |
|---|---|---|---|
| AXT, US InP permits | None as of 12 Nov 2026 ("can reasonably expect ... will eventually be granted") | A | HW-032 |
| AXT, Europe and Japan | Permits since 11 Jun 2025, with a backlog of orders still awaiting permits | A | HW-033 |
| AXT, GaAs to the US | No permits approved (US customers classed "dual use") | A | HW-034 |
| AXT Q3 2026 revenue | USD 73.4m (+162% y/y), driven by InP; InP capacity more than doubled in 2026 | A | HW-035 |
| World InP substrate production | AXT + Sumitomo nearly 80%, JX about 10% | B | HW-036 |
| China's share of world refined indium | 70%; unwrought indium exports -72% y/y (Sep 2025) | A | HW-039 |

**What it implies.**
- `west.inp.china_share`, now 0.1 / 0.4 / 0.95 (C). Propose **0.2 / 0.35 / 0.5, grade C (narrows)** (HW-051).
- `west.inp.pre_cut`, now 0 / 0.2 / 0.9 (A). Propose **0.05 / 0.2 / 0.6 (narrows the high end)**.
  - Shipments flow to non-US destinations at record volumes (HW-035). The 0.9 high end dates from the mid-2025 stop.
  - The US-bound slice is fully withheld today. The model has no US/ally split for this row, so record it in the note.
- `west.inp.dc_share`, now 0.2 / 0.4 / 0.9 (no grade). Propose **0.3 / 0.55 / 0.85, grade D (narrows)**. AXT ties its
  InP surge to AI data-centre optics (HW-035). USGS names AI lasers among InP's uses.

### 1.4 Gallium and germanium (`west.gallium.*`, `west.germanium.*`)

- Gallium:
  - USGS confirms "In November 2025, China lifted its ban on gallium exports to the United States for 1 year" (HW-037,
    A).
  - China makes 99% of primary low-purity gallium (HW-038, A).
  - The return date is 27 November 2026 unless MOFCOM extends it (N1-021, N1-025).
  - AXT's GaAs wafers have had no US permits throughout (HW-034).
  - **No row change.** `west.gallium.pre_cut`, now 0.15 / 0.5 / 0.97 (A), already spans both states. The cliff belongs
    to `p0` (the baseline retaliation that comes whatever Congress does), not to the bill's charge.
- Germanium:
  - Japan, the home of the fibre makers, took 64% of its germanium-oxide imports by value and 92% by weight from China
    in 2025 (HW-016, A).
  - The US took 18% by value from China and 37% from Canada (HW-017, A).
  - `west.germanium.china_share`, now 0.23 / 0.4 / 0.9 (C). **No change**: the range already covers both.
  - `west.germanium.dc_share`, now 0.1 / 0.25 / 0.5 (no grade). **No change.** Fibre is the leading US end use (USGS),
    but no data-centre share of fibre was found.

### 1.5 Faraday rotators, optics modules, yttrium

Nothing new beyond the RWIN, B10 and PW-YTT rows and `optics.md` and `yttrium.md`. **No change** proposed.

## 2. HBM and packaging inputs not in the model: which matter

| Input | China's position | Control status | Verdict for the retaliation model | Grade | Claim |
|---|---|---|---|---|---|
| HF / fluorochemicals (NF3, etch gases) | 75-97% of Asian fabs' imported HF | None | **Matters (R4).** Already a row | A | HW-001 to HW-004 |
| WF6 / tungsten | Feed already cut (Korea 2025, Japan 2026) | Ann. 10 licensing | **Matters, largely in the baseline** | A/B | HW-009 to HW-027 |
| Yttria coatings, magnets in tools | Nearly all Chinese | Ann. 18; Ann. 61 paused | Matters at the margin (fab.md: 0.2 months under TC) | B | fab.md |
| Neon | 84% of Korea's neon in 2022 | None | Small: recycling since 2022 | C | fab.md F20 |
| Helium | 1.6% of world output | None | **Not a Chinese lever.** Qatar's 2026 outage passed with "no significant impact" at TSMC | A/B | HW-040, HW-041, HW-018, HW-019 |
| T-glass / ABF substrates | Japanese (Nittobo about 90%, Ajinomoto) | None | **Binding for the build-out in 2026-27, but not Chinese** | B | HW-046, HW-047 |
| Indium (solder and thermal interface, beyond InP) | 70% of refined | Ann. 10 | Small to moderate; Korea Zinc is the non-Chinese anchor | A | HW-039 |
| Tin solder | 24% of mine output | None | Small | A | HW-042 |
| Bismuth (low-temperature solder) | 56% of US imports | Ann. 10 | Small | A | HW-044 |
| Quartz | Cultured crystal 89% Chinese (timing parts); fab-grade high-purity quartz from the US and Norway | None | Small | A | HW-043 |
| Photoresist and precursors | Japanese-dominated (RRST rows) | None | Not a Chinese lever | B | RRST-003 |
| Underfill / EMC fillers, isostatic graphite, CMP ceria, SiC substrates | Not established | Graphite: Ann. 39 | Unknown, see below | none | n/a |

## Article lines

1. "Much of China's chip-materials lever has already been pulled. Customs data show that Korea's imports of Chinese
   tungsten powder went from about 750 tonnes in 2024 to none in 2025, and Japan's supply was cut in early 2026. Yet
   Japan's WF6 makers kept selling at lower volumes and far higher prices, and no loss of AI-chip output has been
   reported."
2. "The deeper exposure is one Beijing has not touched: roughly three-quarters or more of the hydrogen fluoride imported by
   Taiwan and Korea, and 97% of Japan's, comes from China. Japan's first new non-Chinese plant won a subsidy in September
   2026, with no start date."
3. "Targeting by destination is already visible in AI optics. Twenty-one months after China listed indium phosphide, its
   largest maker still ships under permit to Europe and Japan but had no permit for the United States as of November
   2026."
4. "The tightest packaging inputs for AI chips in 2026-27, specialty glass cloth and ABF substrates, are Japanese
   chokepoints that China does not control."

## What we could not find

- **Fab-level stocks.** No months of HF or WF6 at TSMC, SK hynix or Samsung, so `west.hf.stock_months` stays D.
- **Taiwan's HF imports for 2025.** They are not yet in Comtrade. Taiwan's WF6 import origin is also missing, because
  HS 282619 mixes many fluorides.
- **A Chinese-side mirror of the Korean tungsten-powder collapse.** The local GACC files carry no tungsten lines, and the
  Comtrade preview returned no China rows.
  - The verifier should check KITA/KCS monthly data for HS 8101.10.
  - Until then, HW-010 is A as data but should be read with caution, since a reclassification cannot be ruled out.
- **Which Central Glass gas dips in Q3.** The notice does not name WF6.
- **The Nov 2026 tanshin text.** The Central Glass interim tanshin PDF's text layer is garbled (captured as
  C-6c3aa7385f29ee19, not cited).
- **Paywalled or blocked pages.** The gasworld WF6 analysis is paywalled. The Morningstar/Dow Jones helium piece returned
  403 and was not retried with unblock: it did not matter enough to spend credits.
- **Data-centre share of fibre (germanium).** No figure found.
- **Data-centre GaN tonnage (gallium).** No figure found. Press says data-centre GaN orders ramp from H2 2026 to 2027,
  which was not captured.
- **SiC substrates, underfill and EMC fillers, isostatic graphite, CMP ceria.** China's shares for Western AI packaging
  were not established tonight.
- **An extension of Ann. 72 after 9 November.** None found (block N1 owns this; re-check between 20 and 27 November).

## Proposed rows

| Row | Current | Proposed (low / central / high) | Unit | Grade | Effect | Claims |
|---|---|---|---|---|---|---|
| `west.hf.china_share` | 0.48 / 0.8 / 0.95 (D) | **0.65 / 0.80 / 0.92** | share | C | narrows | HW-001 to HW-004, HW-030, HW-031, HW-049 |
| `west.hf.soften_full_q` | 2 / 6 / 12 (C) | **2 / 8 / 16** | quarters | C | widens (high end) | HW-023, F15, B10-126 |
| `west.hf.stock_months` | 1 / 2 / 6 (D) | no change | months | D | none | (nothing found) |
| `west.tungsten.china_share` | 0.1 / 0.4 / 0.95 (C) | **0.3 / 0.6 / 0.95** | share | C | narrows, central up | HW-009, HW-011, HW-013 to HW-015, RWM-016 |
| `west.tungsten.pre_cut` | 0.1 / 0.45 / 0.9 (C) | **0.3 / 0.65 / 0.95** | share | C | narrows, central up | HW-010, HW-012, HW-020, HW-022, HW-026, HW-027, HW-048, RWFI-004 |
| `west.tungsten.dc_share` | 0.01 / 0.05 / 0.2 (none) | **0.03 / 0.08 / 0.2** | share | D | narrows | HW-050, F33 |
| `west.tungsten.outbid` | 0 / 0.3 / 1 (none) | values kept | share | C | grade only | HW-020, HW-025, HW-026 |
| `west.tungsten.stock_months` | 1 / 4 / 12 (C) | no change (adds A support) | months | C | none | HW-021 |
| `west.tungsten.sub_end_yr` | 2028 / 2029 / 2033 (C) | no change | year | C | none | HW-029 |
| `west.inp.china_share` | 0.1 / 0.4 / 0.95 (C) | **0.2 / 0.35 / 0.5** | share | C | narrows | HW-036, HW-039, HW-051 |
| `west.inp.pre_cut` | 0 / 0.2 / 0.9 (A) | **0.05 / 0.2 / 0.6** | share | A data, C range | narrows (high end) | HW-032 to HW-035 |
| `west.inp.dc_share` | 0.2 / 0.4 / 0.9 (none) | **0.3 / 0.55 / 0.85** | share | D | narrows, central up | HW-035, HW-036 |
| `west.gallium.*`, `west.germanium.*` | as registered | no change; timing note: Ann. 72 to 27 Nov 2026, belongs in `p0` | | A | none | HW-016, HW-017, HW-034, HW-037, HW-038, N1-025 |

None of these were ingested, and nothing in `params/` was changed. The tungsten pair (china_share up, pre_cut up) leaves
the share a further cut can remove about unchanged (0.22 to 0.21). The HF change matters only under R4.
