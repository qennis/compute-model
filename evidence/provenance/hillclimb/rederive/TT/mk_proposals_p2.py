"""Block TT, Part 2 proposals: nonfab.smuggled.growth_q_near / growth_q_late."""
from mk_proposals import J

FIT = ("model/china.py:1437-1440 (and bchina.py:1723): under model.nonfab_growth two_phase (default) the smuggled stream is "
       "nonfab.smuggled.share x (1 + growth_q_near) ** min(q, 4) x (1 + growth_q_late) ** max(q - 4, 0), q = quarters from 2027Q1, in units "
       "of x (fab output per quarter at 2027Q1, about 0.30M H100e). So growth_q_near is the quarterly growth of smuggled additions in H100e "
       "through 2027 (unit count times per-chip H100e), growth_q_late the same from 2028. IFP's annual totals give the average quarterly growth "
       "between the 2026 and 2027 flows: (568/341)^(1/4) - 1 = 0.136, the same quantity on a half-year-earlier base.")

NEAR = (
    "High widened 0.06 -> 0.14; low and central kept (before -0.1|-0.02|0.06; hill-climb block TT, 2026-10-29, docs/hillclimb/readings/TT.md "
    "part 2). The only published projection of smuggling into 2027, IFP (Oct 2026, B), has 341k H100e in 2026 and 568k in 2027 (RWEBRE-017/018): "
    "(568/341)^(1/4) - 1 = +0.136 a quarter, above the old high. Widened by the range rule (a stated value outside the range), and placed at "
    "the high end rather than the centre because IFP's central is the geometric mean of a flat low (87k both years: growth 0) and a high that "
    "ties smuggling to 2.97% of US AI-chip production (+0.30 a quarter), a construct IFP says the 2026 evidence contradicts. The 2026 record "
    "points the other way for unit counts: the China price of a smuggled B300 server rose from about 1.5-1.9x the US factory price in April "
    "2026 to over 4.6x on 10 Oct 2026 (Caijing, RTT-010; FT: DGX B300 doubled to over CNY 8M in the six months to June, RTT-011), while demand "
    "rose (legal H200s under 1% of NVIDIA data-centre revenue when they first shipped, RTT-013; licence-free RTX PRO 5500 orders filled at "
    "5-10%, RTT-014), so supplied quantity did not grow; the Malaysian and Singaporean server route fell 82% between 2025H1 and 2026H1 "
    "(RWEBRE-019); Grunewald (Feb 2026, B) expected 2026 below 2025 (about 20k B300e, RTT-012); Epoch's 2025 series (2025Q2 165k -> Q4 115k "
    "H100e, an allocation, Q6-3-011) and IFP's 2025->2026 step (480k -> 341k: -0.08 a quarter) are declines. Per-chip gains (the mix moving "
    "to B200/B300 and later Rubin, about +0.04 to +0.085 a quarter at a constant unit count, Q6-P19) offset a falling unit count, which is "
    "the case for a central near zero; the central -0.02 is kept (no grade-A row or two independent grade-B rows state a 2027 growth other "
    "than IFP's construct). Low -0.10 kept: inside the record's declines except single routes (-0.35 a quarter on the MY/SG route), which "
    "do not measure the total. Would settle: a 2026 or 2027 volume estimate from Epoch or IFP built on observed flows; customs-based "
    "diversion series; the Chip Security Act's enactment (location verification) would argue for the low.")

LATE = (
    "Kept -0.12|-0.02|0.08 and re-based (hill-climb block TT, 2026-10-29). No source projects smuggling beyond 2027 (search grid: wires, "
    "think tanks EN, Chinese, Taiwanese, Japanese and Korean press, DOJ/BIS, Singapore and Malaysia enforcement; readings/TT.md part 2). "
    "IFP's constant-share-of-US-production construct (RWEBRE-018) would imply growth at the rate of US AI-chip output (well above 0.08 a "
    "quarter), but IFP itself treats that as an upper bound the 2026 evidence argues against (prices rising several-fold with demand, "
    "RTT-010/011; routes closing, RWEBRE-019). The high 0.08 already compounds to 8.6x over 2028-34 and covers constant unit counts with "
    "per-chip gains of +0.04 to +0.085 a quarter; the low -0.12 covers enforcement removing the flow (location verification under the Chip "
    "Security Act, priced in separately by nonfab.smuggled.reach.NDAA). Judgement, grade D.")

P2 = [
    {"param_id": "nonfab.smuggled.growth_q_near", "name": "nonfab.smuggled.growth_q_near", "current": "-0.1|-0.02|0.06",
     "current_method": "judgement/judgement", "action": "widen", "proposed_method": "judgement", "function": "pipeline.derivations.methods:judgement",
     "evidence_ids": "Q6-P19;RWEBRE-017;RWEBRE-018;RWEBRE-019;Q6-3-010;Q6-3-011;RTT-010;RTT-011;RTT-012;RTT-013;RTT-014",
     "args": J(-0.1, -0.02, 0.14), "proposed": "-0.1|-0.02|0.14",
     "range_rule_basis": "widen only (IFP's stated 2027 central, RWEBRE-018 B, implies +0.136 a quarter, outside the old high)",
     "definition_fit": FIT, "reason": NEAR, "confidence": "medium"},
    {"param_id": "nonfab.smuggled.growth_q_late", "name": "nonfab.smuggled.growth_q_late", "current": "-0.12|-0.02|0.08",
     "current_method": "judgement/judgement", "action": "re-base", "proposed_method": "judgement", "function": "pipeline.derivations.methods:judgement",
     "evidence_ids": "Q6-P20;RWEBRE-018;RWEBRE-019;RTT-010;RTT-011", "args": J(-0.12, -0.02, 0.08), "proposed": "-0.12|-0.02|0.08",
     "range_rule_basis": "keep values (re-based reason)", "definition_fit": FIT, "reason": LATE, "confidence": "low"},
]
