# Questionnaire

Thank you for taking part. For each question, give three numbers: a value you think is 5% likely to be above the true value
(your 5th percentile), your best estimate (50th percentile, the median) and a value you think is 5% likely to be below it
(95th percentile). Use the units given. If you have no idea, say so with a wide range rather than leaving a question out.

Some questions have answers that are already recorded somewhere; others are about a future that has not happened. Please
answer every question from your own knowledge, without looking anything up: the recorded answers are used to weigh
everyone's judgements, so looking up an answer would only reduce the value of yours.

## The scenario (for the questions about the future)

From mid-2027, the United States, the Netherlands and Japan deny Chinese chipmakers new tools, spare parts and servicing for lithography, etch, deposition, metrology and advanced-packaging (HBM) equipment, as the MATCH Act (S. 4281) and allied follow-on controls would. Imports of the covered items to China fall to near zero; foreign-owned fabs in China are exempt. Assume no change in China's own export controls beyond what is announced today, and that Chinese firms respond as fast as they commercially can.

## Questions

Write your answers in `answer_sheet.csv` (one row per question code), or in the table under each question.

### Q01

China's fabs that make AI chips (SMIC's advanced-node fabs and the Huawei-linked fabs) also run lines that make other chips, such as phone processors and other logic. Think only of those other lines at these fabs (not memory fabs), at mid-2027 before any new controls take effect. Of the lithography scanners installed on those other lines, what share stand idle or nearly idle (installed but not exposing wafers, or exposing well below their capacity, counted as the share of their exposure capacity that is unused)? 0 means every scanner on those lines is fully used, 0.2 means a fifth of their capacity is unused. For context, from public records (none of them measures these lines): SMIC said in early 2026 that its 12-inch lines as a whole were running close to full, and reported 93.7% utilisation for the second quarter of 2026, keeping about 5% of capacity as a reserve for research and development; SMIC's machinery formally recorded as idle was about 0.1-0.2% of all its machinery by book value from 2023 to mid-2026; Hua Hong reported no idle fixed assets in 2025-26; no utilisation by line or by fab is published for SMIC's advanced fabs or the Huawei-linked fabs.

Unit: unused share of the scanners' exposure capacity on the AI logic fabs' other lines (0 to 1).

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q02

Suppose that after the controls in the scenario take effect, China decides to move whole tools (scanners, etch, deposition, packaging and other tools) from its other fabs and packaging lines into the lines that make AI chips and HBM memory, and to requalify them there. Counting from the quarter in which the first moved tools start producing on the AI lines, how many quarters would it take until all the tools China would be willing and able to move in this way are producing there? (How long before the first moves, and how many tools are moved, are separate questions.) For example, 4 means a year.

Unit: quarters.

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q03

How many employees did ASML have in mainland China in early 2025, as stated by ASML?

Unit: people.

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q04

What share of ASML's total net sales in 2025 came from customers in China (ASML's FY2025 annual report, sales by geographic region)?

Unit: percent of total net sales.

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q05

Chinese HBM makers thin and dice their memory wafers on grinders and dicing saws made mostly by DISCO (Japan), which consume grinding wheels and dicing blades, also mostly from DISCO; Chinese makers have begun to offer their own. Without any new controls, once Chinese-made wheels and blades have been qualified and their share has stopped growing, what share of the wheels and blades Chinese HBM makers use would be Chinese-made? (When that happens is a separate question.) 0 means none, 1 means all. For context, from public records about a different part (the RF generators of etch and deposition tools): after the 2022 US controls, a Chinese RF-generator maker's products were qualified on new Chinese-made tools in 71 to 236 days from first sample, while its replacement of generators on installed imported tools stayed small (about 0.02% of China's market for such generators in 2024).

Unit: share of the wheels and blades used (0 to 1).

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q06

China's fabs that make AI chips (SMIC's advanced-node fabs and the Huawei-linked fabs) also run lines that make other chips, such as phone processors and other logic. Think only of those other lines at these fabs (not memory fabs), at mid-2027 before any new controls take effect. Of the plasma etch and deposition tools installed on those lines, what share of their processing capacity is unused (tools idle, or running well below capacity)? 0 means fully used, 0.1 means a tenth of their capacity is unused. For context, from public records (none of them measures these lines): SMIC said in early 2026 that its 12-inch lines as a whole were running close to full, and reported 93.7% utilisation for the second quarter of 2026, keeping about 5% of capacity as a reserve for research and development; SMIC's machinery formally recorded as idle was about 0.1-0.2% of all its machinery by book value from 2023 to mid-2026; Hua Hong reported no idle fixed assets in 2025-26; no utilisation by line or by fab is published for SMIC's advanced fabs or the Huawei-linked fabs.

Unit: unused share of the etch and deposition tools' capacity on the AI logic fabs' other lines (0 to 1).

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q07

The plasma etch tools at the Chinese fab lines that make AI chips (SMIC's advanced-node logic lines) and HBM memory (CXMT) consume silicon-carbide (SiC) focus rings and edge rings, which wear out in weeks and come mostly from plants in Japan and Korea; Chinese makers have begun to sell their own. Without any new controls, once Chinese-made rings have been qualified and their share has stopped growing, what share of the SiC rings these etch tools use would be Chinese-made? (When that happens is a separate question.) 0 means none, 1 means all. For context, from public records about a different part (the RF generators of etch and deposition tools): after the 2022 US controls, a Chinese RF-generator maker's products were qualified on new Chinese-made tools in 71 to 236 days from first sample, while its replacement of generators on installed imported tools stayed small (about 0.02% of China's market for such generators in 2024).

Unit: share of the rings used (0 to 1).

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q08

Chinese toolmakers are starting to supply wafer grinders and dicing saws for thinning and dicing HBM memory wafers, alongside the imported tools made mostly by DISCO (Japan). In volume production at a Chinese HBM fab in 2027 to 2029, how much good output (wafers thinned or diced per day) does one Chinese-made grinder or dicing saw deliver, as a share of what one imported tool of the same kind delivers?

Unit: output of a Chinese-made tool over that of an imported one (ratio; 1 = the same).

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q09

What share of Camtek's total 2025 revenue came from sales to China (Camtek's 2025 annual report)?

Unit: percent of revenue.

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q10

How many CVD tools (China tariff line 8486.20.21) did China import in 2025, in customs units?

Unit: tools (customs units).

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q11

Chinese HBM makers thin and dice their memory wafers on grinders and dicing saws made mostly by DISCO (Japan), which consume grinding wheels and dicing blades, also mostly from DISCO. Just before the controls in the scenario take effect (mid-2027), how many months of their own use of these wheels and blades would Chinese HBM makers hold in stock in China, counting their use with the tools running at full load? For example, 12 means a year's use. For context, from public records about other parts and another fab: after US toolmakers stopped servicing its tools in late 2022, YMTC (a Chinese memory maker) reported utilisation of 94.4% in 2023, 95.4% in 2024, 97.9% in 2025 and 98.0% in the first quarter of 2026, and bought most of its spare parts through trading companies; ASML said in April 2024 that it would keep servicing most Chinese customers, withholding only US-made spare parts for a limited number of systems.

Unit: months of use at full load.

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q12

What share of Nova's total 2025 sales went to customers located in China (Nova's 2025 annual report)?

Unit: percent of sales.

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q13

At the Chinese fab lines that make AI chips (SMIC's advanced-node logic lines) and HBM memory (CXMT), compare the installed etch capacity with the installed lithography (scanner) capacity at mid-2027. If the scanners ran flat out, how much of the wafer throughput they could expose could the same fabs' etch tools process? Give it as a ratio: 1 means exactly enough etch capacity, 0.75 means etch could keep up with only three quarters of the scanners' throughput, 1.5 means half again as much as needed.

Unit: etch capacity over lithography capacity (ratio).

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q14

China's fabs that make AI chips (SMIC's advanced-node fabs and the Huawei-linked fabs) also run lines that make other chips, such as phone processors and other logic. Suppose that after the controls in the scenario take effect, China wants to put any idle or under-used scanners and etch tools on those other lines to work on AI chips. They are already installed in the same fabs; moving them to an AI line may need requalification for the AI process, a change of the line's process flow, masks and recipes, or a physical move within the fab. Counting from the quarter the controls take effect, how many quarters would pass before most of those idle tools are producing AI chips? 0 means within the first quarter; 4 means a year. For context, from public records of line conversions at Chinese fabs: work to bring 7 nm to Hua Hong's Fab 6 (Huali), a 22/28 nm line, began in 2025 with domestic tools and new tools brought in, with first capacity of a few thousand wafers a month planned for the end of 2026 (about 4 to 8 quarters); a Chinese memory maker stopped making one generation of memory chips at the end of 2024 and upgraded the same tools for the next (about 2 quarters); Chinese fabs have upgraded older installed immersion scanners for advanced nodes, with no duration reported.

Unit: quarters.

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q15

What was the capacity utilisation of CanSemi (粤芯半导体, Guangzhou, 12-inch) over 2025, as reported in its prospectus (annual output over annual capacity)?

Unit: percent.

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q16

China's AI accelerators (Huawei Ascend and others) need high-bandwidth memory (HBM) stacks, which Chinese makers (CXMT, XMC and their packaging partners such as Tongfu) are building up: DRAM wafers are made, then through-silicon vias are etched, wafers are thinned, dies are stacked and bonded, and stacks are tested. Consider the rate in the first quarter of 2027, just before the controls in the scenario take effect. Take (1) the number of AI accelerators a quarter that SMIC's AI-chip lines could make if their lithography scanners ran flat out, and (2) the number of those accelerators that Chinese-made HBM could supply a quarter, if China's domestic HBM lines ran flat out at whichever stage limits them, counting each accelerator's full complement of stacks (for example, eight stacks for a 910C). Leave out imported and stockpiled foreign HBM. What is (2) divided by (1)? 1 means domestic HBM could supply exactly every accelerator the scanners allow, 0.5 half of them, 1.2 a fifth more than needed.

Unit: domestic HBM capacity over AI-logic scanner capacity, both in accelerators a quarter (ratio).

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q17

How many plasma dry-etch tools (China tariff line 8486.20.41) did China import in 2025, in customs units?

Unit: tools (customs units).

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q18

How many AI chips and accelerator cards (all product lines, including edge) did Cambricon sell in its fiscal year 2025 (annual report, units sold)?

Unit: units (chips and cards).

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q19

What intelligent computing capacity (FP16) was in use in China at the end of June 2025, according to the Ministry of Industry and Information Technology?

Unit: EFLOPS (FP16).

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q20

How much unwrought gallium did China export in 2024, according to China's customs (GACC)?

Unit: kg.

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q21

What was Hygon Information Technology's total operating revenue in the first half of 2026 (interim report)?

Unit: million RMB.

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |

### Q22

What was the value of China's 2025 imports from Malaysia under HS 847150 (processing units: servers and similar), as reported by China's customs?

Unit: million USD.

| 5th percentile | median | 95th percentile |
|---|---|---|
| | | |
