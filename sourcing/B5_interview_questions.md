# B5 / B13b. Interview questions on service fade, subsystem by subsystem

Rewritten 2026-10-13 for phase 4 (A0c.1). The model no longer asks "how fast does an unserviced tool decay". It builds tool output as uptime × yield from a table of subsystems (`sourcing/B13b_subsystems.csv`). These questions fill that table. Every number in it today is an estimate, so any answer is an improvement.

## Say this at the start

- We want general engineering experience and orders of magnitude only. Please do not share customer names, documents, machine constants, software, or anything under a confidentiality agreement or export control. We will not record them.
- Picture about 20 NXT:1980-class immersion scanners at a competent fab running 7 nm-class multipatterned layers (SAQP or SALELE, overlay budget about 2 to 3 nm) around the clock. The local engineers were trained by the OEM and have the manuals.
- From one day to the next the OEM stops everything: no visits, no remote support, no software updates, no reference wafers, no parts.
- Assume first that the software already on the tool keeps running. We ask about lockouts separately (Part C).
- **Keep two things apart.** "A part breaks and needs replacing" is handled elsewhere in the model. Here we ask about "nothing is broken, but performance drifts until someone recalibrates".
- For each number, give a low, a best guess and a high, and say how sure you are.

## Part A. The eight questions asked for each scanner subsystem

Ask these in order for each subsystem in Part B. One short answer each is enough.

| # | Question | Fills column |
|---|---|---|
| S1 | With nothing broken, what drifts in this subsystem? | `mode`, notes |
| S2 | What does the fab's own team already do to hold it, and how often? | definition of the routine baseline |
| S3 | What does the OEM do on top of that, and how often? | `recal_interval_q` |
| S4 | If that OEM work simply stops, how much worse is the tool after one quarter, one year and three years? | `drift_q_low/central/high` |
| S5 | Does the loss show up as downtime and slower throughput, as lost yield, or as rework? | `channel` |
| S6 | What does the recalibration need that only the OEM has: software, a metrology tool, reference wafers or standards, parts, or nothing? | `needs_oem` |
| S7 | What share of that drift could a good Chinese team (fab staff, former OEM engineers, a third-party firm) correct on its own, today and after two years of practice? | `china_recal_*`, `service.domestic_capacity_growth_q` |
| S8 | How much sooner would the same drift make the tool unusable for 7 nm-class multipatterning than for 28 nm work? | `node_sensitivity` |

For S4, accept an answer in engineering units (nanometres of overlay, nanometres of focus, percent dose, femtometres of bandwidth, defects per wafer, hours down per month). We convert.

## Part B. Scanner subsystems, with the extra question each one needs

| # | Subsystem | Extra question | Informs |
|---|---|---|---|
| B1 | Light source: discharge chambers and gas | Between chamber swaps, how do dose and energy stability change as the chamber ages, and how far past its pulse count can a chamber run before the scanner rejects the beam? | light-source rows; `litho.light_src.mean_yr` |
| B2 | Light source: line-narrowing module, wavelength and bandwidth metrology | How fast does bandwidth creep between module swaps, and does realigning the module need Cymer or Gigaphoton tools? | line-narrowing row; `litho.light_src.r_keep` |
| B3 | Illuminator and beam delivery | How often is pupil shape and uniformity re-set by the OEM, and can the fab do it? | illuminator row |
| B4 | Projection lens: aberration drift and ageing | How many years before a lens runs out of adjustment range, and what happens then? | lens ageing row; `litho.stage_optics.mean_yr` |
| B5 | Projection lens: lens-heating and reticle-heating models | Can the fab calibrate heating for a new reticle or illumination setting with the software it has, with no OEM help? | lens-heating row |
| B6 | Projection lens: contamination and transmission | How fast does transmission fall, who cleans the last lens element, and how often is it replaced? | contamination row |
| B7 | Wafer stage: encoders, grid plates, grid calibration | If the daily or weekly monitor-wafer correction keeps running, what residual grid error builds up that only an OEM recalibration removes? | stage grid row |
| B8 | Wafer table and clamp | How many wafers or months before table wear shows in overlay or focus, and is cleaning or a swap the fix? | wafer table row; part rows |
| B9 | Reticle stage and clamp | What drifts here without a part failing? | reticle stage row |
| B10 | Level sensor | How long does focus calibration hold, and what reference does resetting it need? | level sensor row |
| B11 | Alignment sensor and baseline | How long does the sensor hold calibration, and what did third-party teams manage when they fitted alignment sensors on NXT:1980i tools? | alignment row; `china_recal` |
| B12 | Immersion hood and water system | How fast do defects rise as the hood fouls, and is cleaning a fab task? | hood row |
| B13 | Wafer handling | Is there any drift here worth counting, or is it all part failures? | handling row |
| B14 | Calibration after a part swap | After a stage, table, sensor or lens-element swap, which setups need ASML-only tools, test reticles, software or machine constants the fab does not hold? | post-swap row; `litho.stage_optics.r_keep` |
| B15 | Matching between tools | How long does a fleet stay matched to 2.5 nm without OEM matching, and how much capacity is lost if each critical layer pair is tied to one tool and chuck instead? | matching row |
| B16 | Remote diagnostics and escalation | What share of unscheduled downs does the on-site team close alone, and for the rest, how much longer does repair take with no escalation, or is it never fixed? | diagnostics row |

## Part C. Software and lockout (scanners)

| # | Question | Informs |
|---|---|---|
| C1 | Does the tool need anything periodic from ASML to keep running: licence keys, time-limited options, calibration files, a network link? | `service_mode: brick`; licence row |
| C2 | If the tool were fully cut off, what would stop working, and after how long? | brick timing |
| C3 | Do the routine correction loops (monitor-wafer baseline, lens-heating calibration) run under a licence that could lapse? | whether drift stays slow |
| C4 | If those loops stopped, how many days or weeks until a tool is out of specification for 7 nm-class layers, and for 28 nm layers? | fast-drift rate; `node_sensitivity` |
| C5 | Does the scanner check that a module is a genuine, paired part (serial numbers, signed firmware)? | `litho.*.r_keep`, cannibalisation |
| C6 | With no software updates, what can the fab no longer do: hold the current node, or only move to the next one? | software-updates row |

## Part D. Whole-tool and fleet questions kept from the earlier version

| # | Question | Informs |
|---|---|---|
| D1 | On a serviced NXT:1980-class tool, what are typical availability and unscheduled hours a month, and what share of scheduled hours is done by ASML staff? | baseline for uptime |
| D2 | Which performance measure goes first without service: overlay, focus, dose uniformity, defects, or throughput? | ranking of rows |
| D3 | Does the loss come as slow drift across every tool, as tools going hard down one by one, or as stable years and then a cliff? | shape; caps on the rows |
| D4 | How much of an overlay or focus excursion is caught at inspection and reworked, and so costs throughput and not final yield? | split of `channel` |
| D5 | At what point is a tool no good for critical multipatterning layers but still fine for looser layers? | `node_sensitivity`; moving tools to the rest of the fleet |
| D6 | Rank the modules by how soon they stop a tool with no replacement, and give the usual replacement interval for the top five. | part rows `litho.light_src.*`, `litho.stage_optics.*`, `litho.gen_spares.*` |
| D7 | Can anyone outside Cymer or Gigaphoton rebuild a chamber or line-narrowing module to specification, and what stops them? | `litho.light_src.r_keep` |
| D8 | What share of failed modules goes back for repair, where is it repaired, and what can the Beijing centre repair alone? | `litho.*.r_keep`, `stock.cover_months` |
| D9 | How many months of scanner spares does a large Chinese fab hold, and which modules have no spare on site? | `stock.cover_months` |
| D10 | How many scanners out of 20 would a fab give up as parts donors each year? | cannibalisation (A2 parts channel) |
| D11 | Do you know of any immersion scanner that ran more than six months with no OEM support, and what happened? | everything |

## Part E. Chinese service supply and redirecting it to AI lines

| # | Question | Informs |
|---|---|---|
| E1 | Roughly how many of ASML's staff in China are field or support engineers, and how many could do second-line work alone? | `service.asml_china_field_share` |
| E2 | If ASML had to stop, what share of them would move to a Chinese fab or service firm, and how soon? | `service.domestic_capacity_growth_q.litho`, `service.domestic_capacity_ceiling.litho` |
| E3 | Which Chinese firms service immersion scanners today, how many engineers do they have, and on how many tools have they worked? | `service.domestic_capacity_share.litho` |
| E4 | What have those teams achieved (stage, lens, sensor swaps), and what could they not do? | `china_recal_*` for B7 to B15 |
| E5 | How long does it take to train an engineer to work alone on an NXT immersion tool? | `default.group.service_learn_q` |
| E6 | If the state told every scanner engineer in China to serve the advanced lines first, what would stop that working: skills, tool differences, travel, or employers? | A2 service channel (reachable share, lag) |
| E7 | How many scanners can one experienced engineer keep running? | converts headcount to coverage |
| E8 | If a ban covered only named advanced fabs, how easily could parts, reference wafers or people from a legacy fab reach those tools? | `litho.covered_share`, `scenario.cut_effectiveness` |

## Part F. Etch, deposition and metrology (former AMAT, Lam, KLA, TEL engineers)

Use S1 to S8 on these three groups, then the kept questions.

| # | Subsystem or question | Informs |
|---|---|---|
| F1 | Chamber condition and chamber-to-chamber matching between wet cleans: apply S1 to S8. | etch row 1 |
| F2 | RF delivery, endpoint and temperature calibration: apply S1 to S8, and say which calibrated meters or standards are needed. | etch row 2 |
| F3 | Software, recipes and fault diagnosis: do the tools need licence keys or vendor log-ins to run or to change recipes, and has any tool in China stopped for that reason? | etch row 3; brick mode |
| F4 | At the Chinese advanced fabs you know, what happened to uptime and chamber matching in the first year after US staff left in October 2022, and by the third year? | `etch.service_loss`, `default.group.service_learn_q` |
| F5 | Who does the work now: fab engineers, former OEM staff at local firms, Japanese or Korean vendors, or nobody? | `service.domestic_capacity_share.etch` |
| F6 | Which tasks proved hardest to replace: routine maintenance, chamber requalification, process tuning after a part change, software, or metrology calibration? | ranking of etch rows |
| F7 | Rank the parts that bind first without OEM supply, and say whether a working local source exists for each. | `etch.esc.*`, `etch.rf_gen.*`, `etch.sic_ring.*` |
| F8 | How much shorter-lived or lower-yielding are local replacement parts than OEM parts? | part life rows |
| F9 | If Japanese vendors had also withdrawn in 2022, how different would the outcome have been? | high end of etch drift |
| F10 | Is the loss a one-off hit that is learned away, or does it keep growing as chambers age? | shape; caps |
| F11 | How long can inspection and overlay metrology tools hold calibration without the vendor, and what does a fab lose first when they drift? | `other_hbm` row; `hbm_metro.*`; scanner rework (D4) |
| F12 | How many local service firms can do a full chamber rebuild, and how large are they? | `service.domestic_capacity_share.etch` |

## Part G. HBM back-end (TSV etch, bonders, thinning, inspection)

| # | Question | Informs |
|---|---|---|
| G1 | TSV etch: apply S1 to S8 to via profile and depth uniformity. | `tsv_etch` row |
| G2 | Bonders: apply S1 to S8 to bond-head planarity, alignment optics and thermal profile. | `bonder` row |
| G3 | Thinning, plating and inspection: apply S1 to S8 as one group. | `other_hbm` row |
| G4 | Who services these tools in China today, and which vendors would a US and Dutch cut actually remove? | `service.domestic_capacity_share.hbm` |
| G5 | How much faster does the same drift cost yield on a 12-high or 16-high stack than on an 8-high one? | `node_sensitivity` for HBM rows |

## How the answers map to the model

- S4 with S7 gives each row's net drift: `drift_q × (1 − china_recal)`.
- S5 and D4 split it between uptime and yield.
- S8 and C4 give `node_sensitivity`, which is what makes the AI subfleet lose more than the rest.
- S2 against S3 tests the table's main assumption: that routine drift control is a fab task and continues.
- C1 to C3 decide whether a run belongs in fade or in brick.
- D3 and F10 set caps and the shape.
- D6 to D10 and F7 to F8 feed the parts layer, not this table.
- Part E sets `service.domestic_capacity_share` and its growth, and A2's service channel.
