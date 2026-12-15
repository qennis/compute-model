# ADJ1: adjudication of `ally_leak_scope: part` (D251) — is the new default the more defensible reading? (2026-10-27, 01:45-02:25 EDT)

Independent adjudicator; read-only. Read: analysis_plan/deviations.yaml D247-D251; docs/hillclimb/readings/PL.md (whole), FE7.md
F3, SC2.md (section 5 and 6), MT2.md (FE7-3 section and results table); evidence/tables/derivations.csv rows
`scenario.cut_effectiveness.part`, `ally.leakage.NL/JP/KR/window_q`, `ally.leakage_ca.*`; evidence rows P2S-014, B12-082(-g1),
B17-026/027/031(-g1)/033-g1, RS1-003, RSC-015/016/021, B18-016; model/china.py `ally_leak_class`, `bite`, `bite0`, `relief_of`,
`reach_of`; configs/toy.yaml model block and variants; raw/bills/S4281-is.htm sections 3(b)-(c), 3(g)(3), (7), (9), (10), (13);
pipeline/reports/model_card.py (the D251 paragraph). One customs query (no model run): China's imports of 8486.20 and 8486.90 by
origin on PL's 12-month windows, to compare US-origin tools with US-origin parts.

## Verdict

**Keep `ally_leak_scope: part` as the default, but on a different ground from the one D251, MT2.md and the model card give, and
with the old rule's figure printed beside the headline as a named condition.** The customs record does not support the new rule in
the way the night's text says; it is almost silent on the question. What supports the new rule is that it is the only one of the
four settings that is internally consistent with how the model already treats the same instrument on the US lever, and the only one
whose alternative has a stated basis that turns out to be about something else (tool deliveries). The old rule (D248,
`ally_leak_service`) implies that a Dutch or Japanese spares denial under the Act would bite harder, for the whole horizon, than the
US's own spares denial under the same Act; no expert will accept that, and no evidence says it.

The honest statement for publication is: the leak of allied spares under a denial is **unmeasured**, the model reads it from the
same judgement row as US spares (`scenario.cut_effectiveness.part`, 0.1 | 0.5 | 1, grade judgement), and that row is now the largest
single judgement in the 16-quarter headline. The 9.9-month figure under the window rule must be reported next to the 7.1, labelled
for what it is (allied parts denied in full after the 1.3-quarter delivery window).

## (1) What a denial of allied parts under the bill would be, against what the customs record saw

**The bill.** 3(c)(2)(A)(ii): an ally is certified aligned only with "licensing requirements, with a policy of denying the license,
for the export of all applicable items to any covered facility". Failing that, 3(c)(3)(A) extends US jurisdiction to "covered
semiconductor manufacturing equipment exported from the allied supplier country", by direct control of the equipment or by
"indirectly restricting the end-use of essential components", and 3(c)(3)(C) applies end-use controls "prohibiting the export of
[applicable] items to any covered facility". "Covered SME" is "semiconductor manufacturing equipment or a component therefor"
(3(g)(10)(A)); "applicable item" is anything with an EAR nexus (US origin, FDP, any de minimis content, 3(g)(3)). Either route is a
**denial of spares to covered facilities**, administered by the ally's own licensing office (certified) or by BIS against non-US
firms (imposed). Countrywide controls under 3(g)(7) exempt the foreign-owned fabs that existed at enactment, so at non-covered
Chinese-owned fabs the allied parts flow is also denied under 3(c)(3)(A) if the countrywide limb is imposed; the headline reads at
covered facilities (SC2 section 5), where every route denies.

**The 2023-24 allied controls the customs lines reflect.** Japan, 23 July 2023: 23 equipment items; no rule on spares or servicing
for installed tools (B12-082, now grade C as an absence finding). Netherlands, 1 September 2023: the NXT:2000i and later systems;
spares not named. Netherlands, 7 September 2024: licences for spare parts, software and technology for the NXT:1970i/1980i
(P2S-014, B) under **case-by-case licensing with no refusal known** (B17-031-g1, C); the Dutch government said no further servicing
restriction was intended. The one allied spares denial on the record is the reported lapse of 2000i+ servicing licences at the end
of 2024 (P2S-014, B, secondhand), for a class of a few dozen tools whose spares are a sliver of a USD 274m line.

So: **of the Dutch- and Japanese-origin 8486.90 flow in PL's table, the controlled share is unknown and small, and the controlled
share that existed was licensed, not denied.** A flow that was never denied cannot show whether a denial leaks, and it cannot show
whether a denial would stop after 1.3 quarters either. PL's point 1 ("the parts record runs against [the stop]") overstates: no
stop was ever ordered, so none could be observed. PL's own "What the data can and cannot show" section says this correctly
("cannot separate controlled from uncontrolled parts ... cannot tell whether licences for the 1970i/1980i spares were granted or
refused"); the summary sentences carried into D251, MT2.md and the model card ("rose after the 2023 and 2024 rules ... the record
supports parts at the class row") drop the caveat and read as if a parts control had been tested. That wording would be the first
thing an export-control expert attacked, and it would be a fair attack.

What the allied record does show, and all it shows: (a) the allied controls of 2023-24 left spares flowing because they did not
deny spares; (b) the only visible response to each allied measure was a one-month pull-forward and a return to trend; (c) there is
no allied parts episode of any kind to calibrate on. (b) is mildly informative on stockpiling (RSC-021, B18-016), not on leakage.

## (2) The US parts denial as the analogue, and whether `cut_effectiveness.part` fits allied parts

**What the US series is.** US-origin 8486.90 into China: 1.19, 0.66, 0.48 of the pre-control year on PL's three windows. My own
check adds US-origin **tools** (8486.20) on the same windows: 1.44, 1.13, **0.70**, while all-origin tools ran 1.84-1.86 and Dutch
tools 3.0x. So the US-origin line fell for tools too, under rules that are end-use (advanced fabs, Entity List) and item-based, not a
countrywide denial of parts, and Korea-origin parts rose 1.66x over the same windows (US firms' Korean plants; PL RPL-007). The
0.48 is therefore a mixture of (i) denial at the covered fabs, (ii) re-origination of US-firm parts to Korea, Malaysia, Singapore
(which under the bill's FDP and de minimis limbs remain applicable items on paper), (iii) a general shift of China's buying away
from US vendors, and (iv) the installed US base in China having grown 1.4x in 2023-24, which should have raised spares demand. Nothing
in it is a leak rate. The `cut_effectiveness.part` derivation says so ("the record does not state this quantity ... RSC-016 is
consistent either with leakage or with uncontrolled parts resuming"), and PL agrees ("cite it in evidence_ids, not in covers").
The parts series falling faster than the tools series (0.48 against 0.70) while the installed base grew is the one feature that
points to a real denial effect at the covered fabs; it does not say how much got through to them.

**Is it the right analogue anyway?** Yes, structurally, and this is the ground the decision should stand on. Under the bill an
allied spares denial is the same instrument as the US spares denial (a licence requirement with a policy of denial, at the same
covered facilities, for the same kinds of goods: serialised OEM modules plus commodity sub-parts), reaching China through the same
channels (brokers, refurbishers, third-country stock, bonded repair, OEM field stock). There is no reason on the record for Dutch-
or Japanese-origin spares to leak **less** than US-origin spares; Q7-P25's point (no precedent for enforcing the EAR against non-US
firms) and the imposed-route reliance on BIS rather than Dutch customs push toward **more** leak under 3(c)(3), and under
certification the Dutch licensing office's record is case-by-case approval, not denial. The model already reads US spares at
`scenario.cut_effectiveness.part` for the whole horizon with no window (`leak_scope: class`, default since block MT). Reading
allied spares at the same row is the minimal consistent choice; reading them at bite 1 after 1.3 quarters (the old default) makes
the allied spares denial strictly tighter than the US one for 14 of the 16 headline quarters, which is backwards.

**Does the range 0.1 | 0.5 | 1 fit allied parts?** It fits as well as it fits US parts, which is to say it is an honest wide
judgement. The low (0.1 binds, 0.9 leaks) rests on the Russia machine-tool spares analogue (KSE: spares to Russia fell only 14%),
which is a commodity-parts case: it fits pumps, valves, sensors, RF parts, chucks and general scanner spares, not serialised lens,
stage or source modules that only the OEM makes and tracks. The high (1 binds) is the OEM-module case. The central 0.5 is unsupported
in either direction; the scanner spares the NL lever carries sit closer to the module end than Applied's or Lam's commodity parts do,
so if anything an expert would place allied scanner spares **above** US etch parts on the binding share, not below. Two consequences:
(a) the row's range must stay as wide as it is (no narrowing on this record; the range rule forbids it anyway); (b) the brief must say
that one judgement row now carries the leak of every levered spare part, US and allied, and name it as such in "what drives the
band". A split row (`cut_effectiveness.part` for the US lever's parts, a separate `ally.part_bind` for the allied levers' scanner
spares, same range, drawn separately or tied) would be the cleaner structure, but it changes no central and should not be done
tonight; record it as the next structural item.

## (3) Does a 1.3-quarter stop for parts have any basis?

No. `ally.leakage.window_q` (1.0 | 1.3 | 4) is the period from the Dutch measure's effect (1 September 2023) to the last delivery of
the denied scanner class (1 January 2024; RS1-001/002, A). It measures how long licences already granted for **ordered systems** were
honoured. Spares have no order backlog of that kind: they ship continuously against supply agreements and field stock, and a
denial policy stops new licences on the day it applies. The one parts denial on the record, the US rules of October 2022, had no
window: US-origin parts were at 0.31 of the pre-rule pace in the first full quarter (RSC-016, A). Under the old default, Dutch spares
would pass in full (NL leak row = 1) for 1.3 quarters and then not at all: more lenient than the US denial in quarter one and
stricter than it ever after. Neither half has a parts basis. D248 already took servicing out of the window on exactly this
reasoning (the window is a tool-delivery episode); the same reasoning takes parts out. The only defensible residue of a window for
parts is in-transit stock and licence validity, a few weeks, inside the model's quarter step.

The window also has a confound D-HC-13 recorded: its end coincides with the US China-wide rule of January 2024 (RS1-006), so even
for tools the "zero after" is not purely Dutch. For parts there is no observation at all.

## (4) New default, old default, or neither?

**New default.** Reasons, in order of weight:
1. Consistency with the US lever: the same instrument on the same spares at the same facilities reads the same row. The old rule
   contradicts the model's own treatment of US spares for 14 of 16 quarters. This argument does not depend on the headline moving.
2. The old rule's basis (the Dutch delivery window) is about tool deliveries and says nothing about parts (section 3); D248 already
   accepted this for servicing.
3. The record's only parts denial (US) shows a continuing flow with no window; the allied record contains no parts denial at all.
   The class-row shape (a share binds, for good) is the only shape the record has ever shown for spares.

Why not "report both with neither as default": the headline is one number and the alternative is reported anyway; a no-default
would read as evasion and would leave the model's US and allied spares on different rules inside one run. Why not the old
default: see 1-3; it cannot be defended to an export-control expert. Why not `ally_leak_class` (servicing at the class row too): the
one servicing denial on record stopped at once (US persons, October 2022), and servicing is reached by the Q8 reach factor already;
D248's reasoning holds, and the difference is +0.1 months.

**On "decided after results were seen".** The direction and size were known before PL was commissioned (MT2 had measured
`ally_leak_class` at -3.8 months), and D251 records this. The defence is that reason 1 above is a consistency argument that would
hold if the sign were reversed; but the brief must disclose the sequence plainly, print the old rule's figure next to the headline,
and must not dress the customs reading up as the ground. An expert reader who sees "the largest change of the night rests on a
customs reading of mostly uncontrolled parts" will discount the whole brief; one who sees "the model stopped treating an allied
spares denial as tighter than the US one; the leak of spares is one unmeasured row, here is the headline under each" will not.

**Strength of the evidence, restated.** PL grades its reading "moderate". For the question "does the allied parts flow stop after
1.3 quarters under a denial" it is not evidence at all (no denial occurred). For "is a stop-after-window shape ever seen for parts"
it is weak negative evidence (the US denial shows none). For the leak rate it is nil. The decision is a structural correction with
no measured support for its rate: grade it as such (judgement, with the US row's evidence ids attached as analogue, not cover).

## What the text should carry

**Model card, replace the D251 paragraph** (pipeline/reports/model_card.py:316-321) with words to this effect:

> **Allied spare parts leak as US spare parts do.** Under the Act a Dutch, Japanese or Korean denial of spares to covered facilities
> is the same instrument as the US denial (3(c)(2)(A)(ii); 3(c)(3)(A), (C); "a component therefor", 3(g)(10)(A)), so the model reads
> both at one judgement row, the share of a spares denial that binds (`scenario.cut_effectiveness.part`, 0.1 | 0.5 | 1), for the
> whole horizon (block MT2, D251). The rule before gave allied spares the 1.3-quarter grandfather window measured on the 2023 Dutch
> scanner deliveries and then denied them in full, which made an allied spares denial tighter than the US one for 14 of 16 quarters;
> the window is a tool-delivery episode and no parts denial on the record (the US rules since October 2022: US-origin 8486.90 parts
> into China 0.48 of the pre-rule year, with no window) shows a stop. The leak of allied spares under a denial is **unmeasured**:
> the allied controls of 2023-24 licensed spares case by case or did not reach them, and Dutch- and Japanese-origin parts into
> China rose (2.45x, 1.36x), which says nothing about a denial. This one row now carries the leak of every levered spare part and is
> the largest single judgement in the 16-quarter figure. Under the rule before (`ally_leak_service`: allied parts denied in full
> after the window) the relative delay is {chg('ally_leak_service')} (9.9 against 7.1 months at 16 quarters on the MT2 scratch draws).
> The change was adopted after its effect was measured.

**Decision brief:** in the headline paragraph or its first footnote, one sentence: "The 16-quarter figure treats allied spare parts
as leaking at the same unmeasured share as US spare parts (central: half the denied flow still arrives); with allied spares denied
in full after a 1.3-quarter window, the rule before, it is 9.9 months [band]. The leak of spares under a denial is the largest
single judgement in this figure." Add `scenario.cut_effectiveness.part` to "what drives the band" with "would settle it: Dutch
licence statistics for 3B001 spares to China 2024-25; ASML's China installed-base revenue under the 2024 licence; BIS/DOJ case
records on SME parts; Applied/Lam/KLA China parts revenue after a rule" (the derivation's own words).

**Variant label** (decision_brief.py:1134): "allied parts denied in full after the 1.3-quarter delivery window (the rule before
D251; the window is measured on 2023 Dutch scanner deliveries, not on parts)".

**D251's reason** should be amended to lead with the consistency ground and to say the customs record contains no allied parts
denial; keep PL cited for the US analogue and for the stockpiling non-event. `results_seen_first` stays "yes".

**Rows to touch (text only, no values):** `scenario.cut_effectiveness.part` in parameter_rows.csv still says "Used only with
model.leak_scope: class (a variant ...)"; it is now read by the US lever and, under D251, by every allied lever's parts. Its
derivation reason should state that it carries allied spares too and that allied scanner spares (OEM modules) sit toward the
binding end of its range while commodity spares sit toward the Russia-analogue end.

## What would change this verdict

- Evidence that the Dutch government has **refused** spares licences for installed Chinese scanners (2000i+ after end-2024, or
  1970i/1980i) and that ASML's China installed-base revenue fell with it: that would support a class-row central above 0.5 for
  allied scanner spares, not a return to the window rule.
- A measured US-firm leak rate at covered fabs (BIS/DOJ cases; Applied/Lam/KLA China parts revenue by fab class) below 0.1 of the
  denied flow: that would narrow the row toward binding and recover part of the 2.8 months, again inside the new rule.
- Nothing I can see would restore the window rule for parts: its basis is a tool-delivery lag.

## Items for the lead (none needs a run)

1. Rewrite the three texts above before the brief goes out; the present wording ("the record supports parts at the class row")
   is the weakest sentence in the night's record and the one most likely to be quoted back.
2. Record the split-row structure (allied scanner spares' own binding share, same range, tied or separate) as the next structural
   item; do not change a central tonight.
3. PL's point 1 should be softened in PL.md's conclusion if PL.md is cited in the brief ("no allied parts denial has occurred; the
   record cannot show a stop" rather than "the record runs against the stop").
