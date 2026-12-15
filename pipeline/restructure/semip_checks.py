"""Checks (a)-(e) (D-RS-SEMIP-01 3-7) on the paid SemiAnalysis batch, report only (no value moves).

Writes validation/restructure/semip/
  SEMIP_CHECKS.csv        (a) China's 2026 shares vs the model's draws of conv.output_mh100e_q; (b) summary; (c) HS 847150 mirror
                          ratios from the project's own UN Comtrade pull vs SemiAnalysis's and the smuggling rows; (d) HBM; (e) what the
                          batch does not give (2026/27 Ascend output by chip or quarter)
  SEMIP_PROPAGATE.csv     (b) every evidence row, parameter row and derivation citing $500M / 2.9M (dies) / the $1B fine, re-checked
                          as a POSSIBLE shared basis (D-RS-P215-01b 1 inherit rule; D-RS-STG-01b 4 range-rule procedure)
  SEMIP_COMTRADE.csv      the Comtrade records used (from captures_2026-12-07/, manifest sha256 re-checked)
  SEMIP_INDEX_APPEND.csv  evkit index lines appended here (capture ids, in order), for re-chaining at merge
The draws: core.sample under configs/toy.yaml's lead slice (as pt_headline), seed 1 x 1,000 (run inside an effect slot).
Usage: python -m pipeline.restructure.semip_checks
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from pipeline.paths import comms_dir

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "semip"
CAP = OUT / "captures_2026-12-07"
BASE = "8904cb49"
EPOCH = comms_dir() / "to_mini" / "captures_2026-12-06" / "4c48ae69a393301d.csv"  # CONVOUT-EHUB-001's capture
EPOCH_SHA = "4c48ae69a393301d5c37ce27e2acf27481190d776aa12fbd82d6588dc8512e34"
SHARE = {"flops": 0.040, "power": 0.116, "units": 0.199}  # QS-SEMIP-004 / -006 / -005 (printed chart labels, D)
FLOP_BASIS_HI = 0.08  # D-RS-SEMIP-01 3: FP4-or-best -> dense 8-bit, every non-China FLOP halved at most (about 2x)


def pct(x) -> tuple[float, float, float]:
    """The 5th, 50th and 95th percentiles of x."""
    return tuple(float(np.percentile(x, q)) for q in (5, 50, 95))


def draws(n=1000, seed=1):
    """Draw the lead slice's parameters (n draws, seed) and return them by name."""
    from model import core
    from model.p6out import LEAD, slice_cfg

    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    c = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"])), *LEAD)
    t = core.apply_overrides(core.load_params(c["params_dir"]), c.get("overrides"))
    names, X = core.sample(t, n, seed, *core.sampling_args(c))
    names = list(names)
    return {p: X[:, names.index(p)] for p in ("conv.output_mh100e_q", "conv.chip_growth_q", "nonfab.smuggled.share")}


def epoch_2026():
    """Epoch's 2026 cluster data (sha256-checked): H100e and power totals by quarter and the H100e per kW they imply."""
    b = EPOCH.read_bytes()
    assert hashlib.sha256(b).hexdigest() == EPOCH_SHA
    d = pd.read_csv(EPOCH)
    d["q"] = d["Start date"].str[:7]
    for c in ("Compute estimate in H100e (median)", "Total TDP (W)", "Number of Units"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    y = d[d["Start date"].str.startswith("2026")].groupby("q")[["Compute estimate in H100e (median)", "Total TDP (W)"]].sum()
    h = y["Compute estimate in H100e (median)"] / 1e6
    w = y["Total TDP (W)"] / 1e9
    q123, q123w = h.iloc[:3].sum(), w.iloc[:3].sum()
    G = (q123 + h.iloc[2], q123 + 1.2 * h.iloc[1])  # 2026Q4 incomplete: between Q3 and 1.2 x Q2
    GW = (q123w + w.iloc[2], q123w + 1.2 * w.iloc[1])
    c = d[d.Name.str.contains("2026 Ascend 910C")]
    h_per_kw = c["Compute estimate in H100e (median)"].sum() / (c["Total TDP (W)"].sum() / 1e3)
    hw = d[d["Chip manufacturer"].eq("Huawei") & d["Start date"].str.startswith("2026")]
    return h, G, GW, h_per_kw, hw["Compute estimate in H100e (median)"].sum() / 1e6, sorted(set(hw.q))


def check_a(rows):
    """Check (a): the 2026 compute bases implied by SemiAnalysis's shares against the model's 2027Q1 output draws."""
    h, G, GW, h_per_kw, hw26, hwq = epoch_2026()
    D = draws()
    out = D["conv.output_mh100e_q"]
    g = D["conv.chip_growth_q"]
    back = out * sum((1 + g) ** -k for k in range(1, 5))  # 2026 annual if the 2027Q1 rate grew at chip_growth_q through 2026
    lo_all, hi_all = SHARE["flops"] * G[0], FLOP_BASIS_HI * G[1]
    at4 = (SHARE["flops"] * G[0], SHARE["flops"] * G[1])
    pw = (SHARE["power"] * GW[0] * 1e6 * h_per_kw / 1e6, SHARE["power"] * GW[1] * 1e6 * h_per_kw / 1e6)
    p_out, p_back, p4 = pct(out), pct(back), pct(4 * out)
    f = lambda v: round(v, 3)
    rows += [
        dict(
            check="a",
            item="world 2026 accelerator shipments G (Epoch, dense 8-bit H100e, M)",
            value=f"{f(G[0])}-{f(G[1])}",
            basis="Epoch chip-sales capture 4c48ae69a393301d.csv (CONVOUT-EHUB-001): 2026Q1-Q3 "
            + "/".join(f"{v:.3f}" for v in h.iloc[:3])
            + "; Q4 incomplete in the file, set between Q3 and 1.2 x Q2",
            result="",
            rows="QS-SEMIP-004;CONVOUT-EHUB-001",
        ),
        dict(
            check="a",
            item="China all-source 2026 H100e at the stated 4.0% (FP4-or-best basis taken as 8-bit), M / year",
            value=f"{f(at4[0])}-{f(at4[1])}",
            basis="0.040 x G",
            result=f"per quarter {f(at4[0] / 4)}-{f(at4[1] / 4)}",
            rows="QS-SEMIP-004",
        ),
        dict(
            check="a",
            item="China all-source 2026 H100e, 8-bit basis range 4.0%-8%, M / year",
            value=f"{f(lo_all)}-{f(hi_all)}",
            basis="share 0.04-0.08 (FP4 counts Western parts ~2x, Ascend 910C none) x G",
            result=f"per quarter {f(lo_all / 4)}-{f(hi_all / 4)}",
            rows="QS-SEMIP-004",
        ),
        dict(
            check="a",
            item="cross-check by power: China 11.6% of 2026 TDP x 910C H100e per kW (Epoch), M H100e / year",
            value=f"{f(pw[0])}-{f(pw[1])}",
            basis=f"Epoch 2026 total TDP {GW[0]:.2f}-{GW[1]:.2f} GW; 910C {h_per_kw:.3f} H100e/kW (2026 rows); all China power at 910C efficiency",
            result=f"per quarter {f(pw[0] / 4)}-{f(pw[1] / 4)}",
            rows="QS-SEMIP-006",
        ),
        dict(
            check="a",
            item="model conv.output_mh100e_q draws (2027Q1 domestic output, M H100e / quarter), seed 1 x 1,000: p05/p50/p95",
            value="/".join(f"{v:.3f}" for v in p_out),
            basis="core.sample, configs/toy.yaml lead slice (pt_headline's), effect slot 1",
            result=f"x4 (2026 annual upper, no growth): {'/'.join(f'{v:.2f}' for v in p4)}; 2026 annual backed out at the draw's "
            f"conv.chip_growth_q: {'/'.join(f'{v:.2f}' for v in p_back)}",
            rows="conv.output_mh100e_q",
        ),
        dict(
            check="a",
            item="model share of draws whose 2026 domestic (backed-out) exceeds China ALL-SOURCE at the stated 4.0% (upper G)",
            value=f"{float((back > at4[1]).mean()):.3f}",
            basis="per draw",
            rows="conv.output_mh100e_q;QS-SEMIP-004",
            result="domestic only must be at most all-source; above it the model's draw conflicts with 4.0% read on the 8-bit basis",
        ),
        dict(
            check="a",
            item="model share of draws whose 2026 domestic (backed-out) exceeds China all-source at 8% (upper G)",
            value=f"{float((back > hi_all).mean()):.3f}",
            basis="per draw",
            rows="conv.output_mh100e_q;QS-SEMIP-004",
            result="",
        ),
        dict(
            check="a",
            item="Epoch's own Huawei 2026 rows (dense 8-bit H100e, M)",
            value=f"{hw26:.3f}",
            basis="quarters " + ",".join(hwq),
            result="Epoch's file holds 2026Q1-Q2 Huawei only (no Q3/Q4 rows)",
            rows="CONVOUT-EHUB-001",
        ),
        dict(
            check="a",
            item="verdict (report only)",
            value="",
            basis="",
            rows="QS-SEMIP-004;QS-SEMIP-005;QS-SEMIP-006;conv.output_mh100e_q",
            result=f"Taken at face value on the 8-bit basis, 4.0% gives China ALL sources {f(at4[0])}-{f(at4[1])}M H100e in 2026 "
            f"({f(at4[0] / 4)}-{f(at4[1] / 4)}/quarter), below the model's p50 domestic-only rate {p_out[1]:.2f}/quarter at "
            f"2027Q1; with the FP4-basis correction (up to 8%) it reaches {f(hi_all / 4)}/quarter, which covers the model's p50 but "
            f"not its p95 {p_out[2]:.2f}. A soft tension at the stated figure, no contradiction after the basis correction; the "
            "share is a grade-D chart label with an undisclosed world total, so it bounds nothing alone. No value moves.",
        ),
    ]
    return dict(
        p_out=p_out,
        p_back=p_back,
        at4=at4,
        all=(lo_all, hi_all),
        smug=pct(D["nonfab.smuggled.share"]),
        out=out,
        back=back,
        G=G,
        smug_draws=D["nonfab.smuggled.share"],
    )


def check_a2(rows, a):
    """D-RS-SEMIP-02 1: check (a) as a stated tension (FB-SP): the share of draws above China all-source by 8-bit share and
    by the 2026 output-growth assumption (conv.chip_growth_q is per-chip growth, not output growth)."""
    out, G = a["out"], a["G"]

    def above(share, ann):
        return f"{float((ann > share * G[1]).mean()):.3f}-{float((ann > share * G[0]).mean()):.3f}"

    for share in (0.04, 0.06, 0.07, 0.08):
        rows.append(
            dict(
                check="a2",
                item=f"share of draws whose 2026 domestic (backed out at conv.chip_growth_q) exceeds China all-source at {share:.0%} of G",
                value=above(share, a["back"]),
                basis="per draw; range = upper G to lower G",
                result="Fable: about 7% (20% non-FP4 ASICs) gives 4.5-10%, 6% gives 19-29%" if share in (0.06, 0.07) else "",
                rows="QS-SEMIP-004;conv.output_mh100e_q",
            )
        )
    for g in (0.0, 0.05, 0.10, 0.20, 0.30):
        ann = out * sum((1 + g) ** -k for k in range(1, 5))
        rows.append(
            dict(
                check="a2",
                item=f"share of draws above all-source at the stated 4.0%, 2026 output growing {g:.2f} a quarter into 2027Q1",
                value=above(0.04, ann),
                basis="2026 annual = 2027Q1 rate x sum over k=1..4 of (1+g)^-k (flat: 4 x rate)",
                result="Fable: the 74% swings from 22% to 95% with this assumption" if g in (0.0, 0.30) else "",
                rows="QS-SEMIP-004;conv.output_mh100e_q",
            )
        )
    rows.append(
        dict(
            check="a2",
            item="stated tension (D-RS-SEMIP-02 1; Fable FB-SP)",
            value="",
            basis="",
            rows="QS-SEMIP-004;conv.output_mh100e_q",
            result="Two readings, both kept. (1) Face value: 4.0% read on the 8-bit basis puts most draws above China's ALL-source "
            "2026 total. (2) Basis-corrected: FP4-or-best counts only FP4-capable parts double, so 2x is an UPPER bound; with "
            "about 20% non-FP4 ASICs the 8-bit share is about 7% and only a few to ten per cent of draws exceed it (19-29% at "
            "6%). The result also turns on the 2026 output-growth assumption, which the model does not carry (its "
            "conv.chip_growth_q is per-chip growth). The weak link is the input: a grade-D chart label (QS-SEMIP-004) with an "
            "undisclosed world total and dtype basis. No domestic row moves.",
        )
    )


def comtrade():
    """The UN Comtrade records from the captured pulls (manifest sha256 re-checked), one row per record."""
    man = pd.read_csv(CAP / "manifest.csv", dtype=str)
    recs = []
    for r in man.itertuples():
        b = (CAP / r.file).read_bytes()
        assert hashlib.sha256(b).hexdigest() == r.sha256, r.file
        for d in json.loads(b).get("data") or []:
            recs.append(
                dict(
                    query=r.name,
                    file=r.file,
                    sha256=r.sha256,
                    period=d["period"],
                    reporter=d["reporterCode"],
                    reporter_desc=d.get("reporterDesc"),
                    partner=d["partnerCode"],
                    partner_desc=d.get("partnerDesc"),
                    flow=d["flowCode"],
                    hs=d["cmdCode"],
                    value_usd=d["primaryValue"],
                    net_kg=d.get("netWgt"),
                    qty=d.get("qty"),
                )
            )
    C = pd.DataFrame(recs)
    C.to_csv(OUT / "SEMIP_COMTRADE.csv", index=False)
    return C, man


def check_c(rows, C, man, a):
    """Check (c): Taiwan-to-China and US-to-China mirror ratios by year against SemiAnalysis's multiples."""
    v = lambda q, y: C[(C["query"] == q) & (C.period.astype(str) == str(y))].value_usd.astype(float).sum()
    semi = {2022: "2x", 2023: "5x", 2024: "52x", 2025: "139x"}
    for y in range(2021, 2026):
        cn, tw = v("cn_imp_from_490_A", y), v("r490_exp_to_cn_A", y)
        us_cn, us = v("cn_imp_from_842_A", y), v("us_exp_to_cn_A", y)
        rows.append(
            dict(
                check="c",
                item=f"HS 847150 {y}: China imports from 490 / reporter 490 exports to China (Comtrade)",
                value=f"{cn / tw:.1f}" if tw else "n/a",
                basis=f"China-reported {cn / 1e9:.3f} $bn; 490-reported {tw / 1e9:.3f} $bn"
                if tw
                else f"China-reported {cn / 1e9:.3f} $bn; reporter 490 has no {y} record in Comtrade",
                result=f"SemiAnalysis {semi.get(y, 'n/a')}; US control (China imports from US / US exports to China) {us_cn / us:.2f}" if us else "",
                rows="QS-SEMIP-007",
            )
        )
    m26 = man[man.name.str.contains("M20")]
    rows.append(
        dict(
            check="c",
            item="monthly 2025 / 2026 (for SemiAnalysis's 139x and 75x YTD)",
            value="0 records",
            basis="; ".join(f"{r.name}: {r.records} records" for r in m26.itertuples()),
            result="Comtrade holds no monthly HS 847150 data for these reporter / partner pairs, and no annual 2025 record for "
            "reporter 490: the 139x (2025) and 75x (2026 YTD) cannot be recomputed from Comtrade (Taiwan Customs FSCE010R "
            "would be needed: open item)",
            rows="QS-SEMIP-007",
        )
    )
    cn25, cn24, tw24 = v("cn_imp_from_490_A", 2025), v("cn_imp_from_490_A", 2024), v("r490_exp_to_cn_A", 2024)
    gap24, gap25 = cn24 - tw24, cn25 - tw24
    smug = a["smug"]
    rows += [
        dict(
            check="c",
            item="Taiwan in Comtrade",
            value="490 'Other Asia, nes'",
            basis="partner and reporter code 490; Comtrade lists Taiwan's own statistics as reporter 490",
            result="used as Taiwan on both sides; reporter 490 annual data present 2021-2024 only",
            rows="",
        ),
        dict(
            check="c",
            item="mirror gap in value (China-reported minus 490-reported), $bn",
            value=f"2024 {gap24 / 1e9:.2f}; 2025 {gap25 / 1e9:.2f}",
            basis="2025 uses the 2024 490-side value (2025 absent; the 490 side fell every year 2022-24)",
            result="in H100e at $350-450k per 8-GPU server (QS-SEMIP-008's basis) and 1-2.3 H100e per GPU (Hopper to Blackwell, "
            f"dense 8-bit): 2025 {gap25 / 450e3 * 8 * 1 / 1e6:.2f}-{gap25 / 350e3 * 8 * 2.3 / 1e6:.2f}M H100e a year "
            f"({gap25 / 450e3 * 8 / 4e6:.3f}-{gap25 / 350e3 * 8 * 2.3 / 4e6:.3f}/quarter), if every excess dollar were AI servers",
            rows="QS-SEMIP-007;QS-SEMIP-008",
        ),
        dict(
            check="c",
            item="vs the model's smuggling row nonfab.smuggled.share (x 0.30M H100e a quarter, nonfab.x_unit_mh100e)",
            value=f"draws p05/p50/p95 {smug[0]:.2f}/{smug[1]:.2f}/{smug[2]:.2f} x 0.30 = {smug[0] * 0.3:.3f}/{smug[1] * 0.3:.3f}/{smug[2] * 0.3:.3f} M H100e/quarter",
            basis="seed 1 x 1,000 (same draws as (a)); the row is at 2027Q1, the mirror gap is 2024-25 flow",
            result="the 2025 mirror gap's H100e range overlaps the row's p05-p95; consistent, no move. Caveats: HS 8471.50 includes "
            "general-purpose servers; China records origin, Taiwan records direct destination, so legal Taiwan-made servers "
            "routed via third countries (H20 servers were licence-free in 2024-25) also widen the gap: the gap is an upper bound "
            "on smuggled AI servers, not a count",
            rows="nonfab.smuggled.share;QS-SEMIP-007;QS-SEMIP-008;QS-SEMIP-017",
        ),
        dict(
            check="c",
            item="other in-force rows on HS 8471.50",
            value="PX3-NF-005",
            basis="China imports 8471.50+8471.80, all origins",
            result="all-origin totals; not a mirror comparison; no conflict",
            rows="PX3-NF-005",
        ),
    ]


def check_mir(rows, a):
    """D-RS-SEMIP-02 3-4: the trade-mirror batch (QS-MIR rows) as primary support for QS-SEMIP-007 (2024-25), and the 2024-25 gap as an
    UPPER-bound input for nonfab.smuggled under the judgement rows QS-MIR-J01..J04 (report only)."""
    v = json.loads((CAP / "mir_values.json").read_text())
    r = {int(k): x for k, x in v["ratio"].items()}
    rh = {int(k): x for k, x in v["ratio_hk"].items()}
    rows.append(
        dict(
            check="c2",
            item="HS 8471.50 mirror ratio, batch basis (China Comtrade CIF / Taiwan via Trade Map FOB), 2022-25",
            value=" / ".join(f"{r[y]:.3f}" for y in sorted(r)),
            basis="QS-MIR-005..008; with HK added to Taiwan's exports: " + " / ".join(f"{rh[y]:.2f}" for y in sorted(rh)),
            result="primary support for QS-SEMIP-007 for 2024 (52x) and 2025 (139x vs 137.0, 1.4% apart); 2026 YTD 75x UNTESTED "
            "(no China 2026 data); the US control is 1.00x in 2024 only and 1.65x in 2025 (QS-MIR-012). Caveat: China "
            "records origin, Taiwan destination: smuggling and legal routing alike",
            rows="QS-MIR-005;QS-MIR-006;QS-MIR-007;QS-MIR-008;QS-MIR-011;QS-MIR-012;QS-SEMIP-007",
        )
    )
    rows.append(
        dict(
            check="c2",
            item="2025 gap, two bases",
            value="10.579bn (batch, Trade Map 2025 Taiwan side); 10.566bn (D-RS-SEMIP-01a, 2024 Taiwan value as stand-in)",
            basis="QS-MIR-010",
            result="a basis difference of $13M, not an error",
            rows="QS-MIR-010",
        )
    )
    smug = a["smug_draws"] * 0.30
    p = pct(smug)
    for y in (2024, 2025):
        gap = float(v["gap"][str(y)])
        lo = gap / 450e3 * 8 * 0.15 / 4 / 1e6
        mid = gap / 350e3 * 8 * 1.0 / 4 / 1e6
        hi = gap / 250e3 * 8 * 2.3 / 4 / 1e6
        rows.append(
            dict(
                check="c2",
                item=f"{y} mirror gap as an UPPER bound on smuggled AI-server flow, M H100e a quarter",
                value=f"{lo:.3f} / {mid:.3f} / {hi:.3f}",
                basis=f"gap ${gap / 1e9:.3f}bn x J04 1.0 (all AI servers) / J01 server value ($450k / $350k / $250k) x J02 8 GPUs x J03 "
                "H100e per GPU (0.15 / 1.0 / 2.3) / 4 quarters; low end pairs the dearest server with H20-class GPUs",
                result=f"nonfab.smuggled.share x 0.30 (2027Q1 flow; seed-1 draws) p05/p50/p95 {p[0]:.3f}/{p[1]:.3f}/{p[2]:.3f}: the "
                f"central upper bound {mid:.3f} {'is above' if mid > p[1] else 'is below'} the row's p50"
                f"{' and inside its p95' if mid <= p[2] else ' and above its p95'}. It bounds the TAIWAN-ORIGIN route only (every excess "
                "dollar an AI server; legal routing and general servers lower it); US re-exports and SE-Asian-assembled "
                "servers fall outside it, so it does not bound the row's total and does not contradict its range. A "
                "central below the row's p50 on this one route is noted, not acted on. No move",
                rows="QS-MIR-009;QS-MIR-010;QS-MIR-J01;QS-MIR-J02;QS-MIR-J03;QS-MIR-J04;nonfab.smuggled.share",
            )
        )
    rows.append(
        dict(
            check="c2",
            item="untested by the batch",
            value="2026 YTD (75x); the SE-Asia route (QS-SEMIP-008's ~$11B)",
            basis="no China 2026 data in Comtrade; GACC needs a captcha; Taiwan FSCE010R unreachable",
            result="recorded as untested; QS-MIR-016 (SE-Asian-origin imports 2025, $9.43bn) is context only",
            rows="QS-SEMIP-007;QS-SEMIP-008;QS-MIR-016",
        )
    )


def check_d(rows):
    """Check (d): the HBM rows of the batch against the params rows they bear on."""
    from model import core

    t = core.load_params(str(ROOT / "params"))
    rng = lambda p: "|".join(t.loc[p, ["value_low", "value_central", "value_high"]])
    rows += [
        dict(
            check="d",
            item="950PR HBM stacks per package (QS-SEMIP-023, C)",
            value="8",
            basis="8 x 256 bit x 6.4 Gbps = 1.6384 TB/s; RHBL-003 (A) gives 1.6 TB/s for the 950PR",
            result="consistent with RHBL-003 and RT20a-010 (six to eight stacks a package, C); "
            "hbm.headroom's reason uses 4-8 stacks a package for the 950DT (count not public): the 950PR's 8 is the upper end of that "
            "arithmetic (fewer packages per stack supply); not a 950DT count, so headroom's arithmetic is unchanged",
            rows="QS-SEMIP-023;RHBL-003;RT20a-010;hbm.headroom",
        ),
        dict(
            check="d",
            item="HBM constraint horizon (QS-SEMIP-021, C)",
            value="worsens for ~18 months from 2026-06-23 (to about Dec 2027)",
            basis=f"hbm.headroom {rng('hbm.headroom')} (below 1 HBM binds at baseline); hbm.growth_q {rng('hbm.growth_q')}; "
            f"mem.import_stock_q {rng('mem.import_stock_q')}",
            result="consistent with the model's HBM-bound baseline (headroom "
            "central 0.6 < 1 at t=0) and an import stock spent by 2026 (mem.import_stock_q 0.1); a worsening through 2027 sits against "
            "hbm.growth_q's central 0.16 a quarter from t=0 only as qualitative tension (a horizon, not an end date; two stated exceptions). "
            "No value moves",
            rows="QS-SEMIP-021;hbm.headroom;hbm.growth_q;mem.import_stock_q",
        ),
        dict(
            check="d",
            item="binning (QS-SEMIP-024, C)",
            value="qualitative",
            basis="dies and HBM stacks binned into SKUs",
            result="raises usable packages per wafer / stack at lower performance; no number; context for yield rows",
            rows="QS-SEMIP-024",
        ),
    ]


def check_e(rows):
    """Check (e): what the batch does not give (2026/27 Ascend output by chip or quarter)."""
    rows.append(
        dict(
            check="e",
            item="2026/27 Ascend output by chip or quarter",
            value="absent",
            basis="all 30 staged rows and the 20 posts (notes of the staged file and the spot-check agree)",
            result="nothing in the batch gives 2026/27 Ascend output by chip (910C/950/960) or by quarter, nor a TSMC/SMIC split: "
            "the 2027Q1 domestic centre (conv.output_mh100e_q 0.19|0.36|0.66) and Huawei's ~0.30 are neither confirmed "
            "nor refuted",
            rows="conv.output_mh100e_q",
        )
    )


PAT = re.compile(
    r"(\$\s?500\s?(M|m|mn|million)\b|500 ?million|US\$ ?500|\$0\.5 ?(B|bn|billion)|half a billion|2\.9 ?(M|m|mn|million)\b|2,900,000|"
    r"2900000|1 ?billion fine|\$1 ?(B|bn|billion)[^.]{0,40}fine|fine[^.]{0,40}\$1 ?(B|bn|billion))",
    re.I,
)
# per id: relation to the $500M / 2.9M / fine basis, and the consequence (this module's reading; report only)
CHAIN = {
    "QS-SEMI-042": (
        "chain: Heim's ~3M (Reuters 8 Apr 2025), same article as the fine; the 2x-transactions rule implies ~$500M",
        "C already (D-RS-STG-01b 3); if the 2.9M is fine arithmetic the row is not a count: flag stays, nothing cites it",
    ),
    "QS-SEMI-023": ("chain: the ~$500M itself (SemiAnalysis Apr 2025)", "possible shared basis with the fine; C; cited by no derivation"),
    "QS-SEMI-024": ("chain: 2.9M split 0.8M 910B + 1.05M 910C", "inherits the possible flag; C; cited by no derivation"),
    "QS-SEMI-004": ("chain: 'more than 2.9M' (Sep 2025)", "inherits; C; cited by no derivation"),
    "QS-SEMI-047": ("chain relay: $0.5B = ~2.9M dies", "inherits; D"),
    "QS-SEMI-012": ("context: TSMC chart bars sum to 2.9M", "inherits for the TSMC part only"),
    "QS-SEMI-029": ("context: die-bank figure a 2025 revision", "none (qualitative)"),
    "QS-SEMI-045": ("relay: Patel talk 'billion-dollar fine for $500 million of revenue' and ~3M chips", "inherits; supports the shared-basis reading"),
    "QS-SEMIP-019": ("chain: same source as QS-SEMI-024 (this lane)", "inherits; D"),
    "QS-SEMIP-020": ("the fine, adjacent to the $500M (this lane)", "no inference of a basis recorded"),
    "RASC-023": ("chain: SemiAnalysis 'more than 2.9M' (B)", "possible shared basis; cited by nonfab.stockpile.share and .end_yr"),
    "RASC-021": ("chain: same quote as QS-SEMI-023 ($500M), teardown TSMC origin", "the TSMC-origin part (teardowns) stands; the $500M part inherits"),
    "RASC-029": ("relay (The Substrate): 2.9M", "inherits; not independent"),
    "Q4-1-039": ("relay (The Substrate): 2.9M worth ~$500M", "inherits; not independent"),
    "RT11-053": ("relay (The Substrate): 2.9M worth ~$500M", "inherits; not independent"),
    "RT11-051": ("relay (Reuters): nearly 3M chips (Heim)", "inherits; RT11-051's notes already say not independent of RASC-023"),
    "RT11-052": ("relay (CFR McGuire): nearly 3M", "inherits; not independent"),
    "RT11-054": ("derived from RASC-023/025/026, RT11-051/052", "inherits; adds no independent source (its notes say so)"),
    "RT11-048": (
        "the fine: 'could face $1B or more' (Reuters, sources); no penalty announced",
        "the fine itself is unconfirmed (RT11-046/049): a basis resting on it is a reported possible penalty, not a settlement",
    ),
    "RASC-036": ("derived: run-out if the bank is exactly 2.9M", "inherits the possible flag; cited by nonfab.stockpile.end_yr's covers"),
    "RT20b-018": ("derived: forced SMIC dies = max(0, dies - 2.9M)", "inherits; context row"),
    "RMISS-003": ("context: 2.9M named beside teardown foundry evidence", "the teardown finding (TSMC dies) stands; the count is context"),
    "Q4-1-024": ("context: die counts vs the 2.9M bank, not reconciled", "inherits for the bank comparison only"),
    "RASC-025": (
        "CSIS (7 Mar 2025): more than 2M 910B logic dies, US officials",
        "INDEPENDENT of the fine (published a month before the fine report): a floor on the bank that stands whatever the $500M's basis",
    ),
    "B9b-005": ("superseded by B9b-005-c1", "not in force"),
    "B9b-005-c1": ("memo: bank of 2.9M as context for the stockpile share", "context"),
    "B9b-006": ("superseded by B9b-006-g1", "not in force"),
    "B9b-006-g1": ("memo: run-out year, SemiAnalysis's 9 months", "context"),
}
OTHER = "different quantity (the matched figure is not the die bank, the Sophgo wafers or the fine)"


def check_b(rows):
    """Check (b): the in-force rows whose basis cites a SemiAnalysis-derived evidence row."""
    from pipeline.evidence.inforce import resolve, steps

    E = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, keep_default_na=False)
    D = pd.read_csv(ROOT / "evidence/tables/derivations.csv", dtype=str, keep_default_na=False)
    Dlast = D.groupby("param_id").tail(1)
    cites = {}
    for d in Dlast.itertuples():
        for e in set(re.findall(r"[A-Za-z0-9][A-Za-z0-9_.-]*-[A-Za-z0-9_.-]+", d.evidence_ids + " " + d.args)):
            cites.setdefault(e, []).append(d.param_id)
    step = steps(E)
    out = []
    for r in E.itertuples():
        t = " | ".join([r.quote, r.value_text, r.quantity, r.notes, r.derivation])
        m = PAT.search(t)
        if not m and r.evidence_id not in CHAIN:
            continue
        rel, cons = CHAIN.get(r.evidence_id, (OTHER, "none"))
        inforce = resolve(r.evidence_id, step) == [r.evidence_id]
        out.append(
            dict(
                kind="evidence",
                id=r.evidence_id,
                matched=m.group(0) if m else "(chain id)",
                in_force=inforce,
                grade=r.grade,
                cited_by=";".join(sorted(set(cites.get(r.evidence_id, [])))),
                relation=rel,
                consequence=cons,
            )
        )
    P = pd.read_csv(ROOT / "evidence/tables/parameter_rows.csv", dtype=str, keep_default_na=False)
    chain_ids = {k for k, (rel, _) in CHAIN.items() if not rel.startswith("superseded")}
    PARAM = {
        "nonfab.stockpile.share": (
            "judgement 0|0.1|0.5; the size of the flow is 150k 910C x 0.76 H100e (RASC-030, Q4-4-047), not the "
            "bank count; the bank ('2.0-2.9M and more') is context",
            "(a) stands: the value does not rest on 2.9M; CSIS's >2M floor (RASC-025) is independent of the fine; no move",
        ),
        "nonfab.stockpile.end_yr": (
            "covers_evidence 2025.9|2026.5|2027.5; covers RASC-024 [2026.45] (SemiAnalysis's own projection) and RASC-036 [2026.0-2026.8, from exactly 2.9M]",
            "(a) stands: if 2.9M is fine arithmetic the bank size is "
            "unknown above CSIS's >2M floor; a smaller bank ends earlier (low end 2025.9 covers it), a larger later "
            "(high 2027.5); the range already spans both and is not narrowed on RASC-036; RASC-024 shares the "
            "SemiAnalysis group; no move",
        ),
        "conv.N_Z0_quarters": ("its parameter-row note has 'cumulative 2024-26 of ~2.5-2.9M' Ascend shipments", OTHER + "; no move"),
        "hbm_thin.wheel_blade.alpha": ("'2.9m' is USD 162.9m of grinding-wheel imports", OTHER + "; no move"),
        "mem.import_stock_q": (
            "cites B9b-005-c1 (memo), whose context names the 2.9M bank; the row is the foreign HBM stock (stacks), not the die bank",
            "(a) stands: the value rests on the HBM-stack record (B6-007, RHBM2-*), not on 2.9M; no move",
        ),
        "scenario.eff.imposed": ("cites RASC-025 (CSIS >2M, US officials)", "(a) stands: RASC-025 predates the fine report and is independent of it; no move"),
    }
    for p, (rel, cons) in PARAM.items():
        d = Dlast[Dlast.param_id == p]
        ev = set(re.split(r"[;\s]+", d.evidence_ids.iloc[0])) if len(d) else set()
        mt = {"hbm_thin.wheel_blade.alpha": "2.9m", "mem.import_stock_q": "cites B9b-005-c1", "scenario.eff.imposed": "cites RASC-025"}
        out.append(
            dict(
                kind="parameter / derivation",
                id=p,
                matched=mt.get(p, "2.9M"),
                in_force=True,
                grade="",
                cited_by=";".join(sorted(ev & chain_ids)),
                relation=rel,
                consequence=cons,
            )
        )
    for e, ps in cites.items():  # any derivation citing a chain row not listed above
        if e in chain_ids:
            for p in ps:
                if p not in PARAM:
                    out.append(
                        dict(
                            kind="parameter / derivation",
                            id=p,
                            matched=f"cites {e}",
                            in_force=True,
                            grade="",
                            cited_by=e,
                            relation="cites a chain row",
                            consequence="to review",
                        )
                    )
    Pd = pd.DataFrame(out)
    Pd.to_csv(OUT / "SEMIP_PROPAGATE.csv", index=False)
    ch = Pd[(Pd.kind == "evidence") & ~Pd.relation.eq(OTHER)]
    rows.append(
        dict(
            check="b",
            item="$500M / 2.9M / $1B fine: possible shared basis (the source does not state it)",
            value=f"{len(Pd)} listed: {len(ch)} chain / relay / derived / context evidence rows, "
            f"{int((Pd.relation == OTHER).sum())} other quantities; parameters {int((Pd.kind != 'evidence').sum())}",
            basis="SEMIP_PROPAGATE.csv; inherit rule D-RS-P215-01b 1; range-rule procedure D-RS-STG-01b 4",
            result="Four derivations cite chain rows (mem.import_stock_q and scenario.eff.imposed only via a memo's context and CSIS); two rest on the bank: nonfab.stockpile.share (its value rests on the flow size, not the bank) and "
            "nonfab.stockpile.end_yr (range covers a smaller or larger bank): both stand under (a); CSIS's >2M floor "
            "(RASC-025) predates the fine report and stands as independent; the fine itself is a reported possible penalty "
            "(RT11-048). No value moves; the chain rows keep one-source status and grade C/D",
            rows=";".join(ch.id),
        )
    )


def index_append():
    """Write the evkit index lines appended since the base commit, each with its capture id and decision."""
    old = subprocess.run(["git", "show", f"{BASE}:evidence/evkit/store/index.jsonl"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    now = (ROOT / "evidence/evkit/store/index.jsonl").read_text().splitlines()
    assert now[: len(old)] == old, "the base chain was changed"
    new = [json.loads(x) for x in now[len(old) :]]
    priv = set(pd.read_csv(ROOT / "evidence/evkit/PRIVATE_CAPTURES.csv", dtype=str).capture_id)
    refetch = set(pd.read_csv(CAP / "manifest_refetch.csv", dtype=str).file) if (CAP / "manifest_refetch.csv").exists() else set()
    dec = lambda c: "D-RS-SEMIP-01" if c in priv else ("D-RS-SEMIP-03" if c in refetch else "D-RS-SEMIP-02")
    pd.DataFrame(
        [
            dict(n=i + 1, capture_id=x.get("cid"), url=x.get("url"), payload_sha256=x.get("sha"), private=x.get("cid") in priv, decision=dec(x.get("cid")))
            for i, x in enumerate(new)
        ]
    ).to_csv(OUT / "SEMIP_INDEX_APPEND.csv", index=False)
    return len(new)


def main() -> None:
    """Run checks (a)-(e) and write the report CSVs."""
    rows: list[dict] = []
    a = check_a(rows)
    check_a2(rows, a)
    check_b(rows)
    rows.append(
        dict(
            check="b",
            item="note (Fable FB-SP, D-RS-SEMIP-02 2): nonfab.stockpile.end_yr's centre",
            value="2026.5",
            basis="RASC-024 (SemiAnalysis's 9-month projection) and RASC-036 (counts from exactly 2.9M), one source group",
            result="the centre rests on same-source rows; only the range (2025.9-2027.5) is robust to the bank's basis",
            rows="nonfab.stockpile.end_yr;RASC-024;RASC-036",
        )
    )
    check_mir(rows, a)
    C, man = comtrade()
    check_c(rows, C, man, a)
    check_d(rows)
    check_e(rows)
    pd.DataFrame(rows, columns=["check", "item", "value", "basis", "result", "rows"]).to_csv(OUT / "SEMIP_CHECKS.csv", index=False)
    print(f"checks {len(rows)}; index lines appended {index_append()}")


if __name__ == "__main__":
    main()
