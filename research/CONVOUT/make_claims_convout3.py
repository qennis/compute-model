"""Lane CONVOUT round 3 (D-RS-CONVOUT-02c): (1) the census-correction reading of round 2 withdrawn: Q4-D-006-c2 supersedes
Q4-D-006-c1 (Q4-D-006 as written; Epoch's 2026H2 0.506 H100e a unit as context inside Q4's registered mix range 0.46|0.6|0.79,
research/Q4/vintage_stock.csv line 19, grade D; no error); CONVOUT-D-002-c1 supersedes CONVOUT-D-002 (the bridge without the
Q4-D-006-c1 path). (2) CTS net-assessment HBM statements from evkit capture C-0cb1973876a911b4 (https://techstatecraft.org/compute),
each quote asserted in the payload (HTML stripped, whitespace collapsed) and the payload's sha256 checked against the store index.
Writes research/CONVOUT/claims_convout3.csv for python -m pipeline.evidence.ingest --no-fetch (no Bright Data)."""
import csv, hashlib, html, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).with_name("claims_convout3.csv")
CID = "C-0cb1973876a911b4"
URL = "https://techstatecraft.org/compute"
SHA = "a2a5c5e13ba32d05176e93ea43e1756974319abb3676b02b98de902c173bb691"
idx = [json.loads(l) for l in open(ROOT / "evidence/evkit/store/index.jsonl")]
assert any(r["cid"] == CID and r["sha"] == SHA for r in idx)
b = (ROOT / "evidence/evkit/store/0c" / CID / "payload.html").read_bytes()
assert hashlib.sha256(b).hexdigest() == SHA
t = b.decode("utf-8", errors="replace")
t = re.sub(r"(?is)<script.*?</script>|<style.*?</style>", " ", t)
T = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))

TITLE = "Center for Technology & Statecraft, A US-China Net Assessment in AI Compute (web report, read 2026-12-04)"
GROUP = "CTS net assessment (its 2027 chip figures rest on TrendForce's forecast)"
rows = []


def cts(cid, quote, grade, quantity, item, loc, value="", low="", high="", unit="", as_of="2027", notes=""):
    for q in quote.split(" [...] "):
        assert re.sub(r"\s+", " ", q) in T, (cid, q[:80])
    rows.append(dict(claim_id=cid, quantity=quantity, item=item, value=value, low=low, high=high, unit=unit,
                     uncertainty_type="range" if low else ("point" if value else "qualitative"), as_of=as_of, source_title=TITLE,
                     url=URL, date="2026-12-04", page_or_figure=loc, quote=quote, quote_en="", source_type="research report",
                     provenance="independent", grade=grade, derivation="", depends_on="", verifier_status="unverified",
                     verifier_notes="", supersedes="", capture_id=CID,
                     notes=(notes + " " if notes else "") + f"Capture {CID} (evkit; payload sha256 {SHA}); quote checked in the "
                     f"payload by research/CONVOUT/make_claims_convout3.py. Independence group: {GROUP}. CTS/IFP-independent: no. "
                     "Lane CONVOUT, D-RS-CONVOUT-02c."))


cts("CONVOUT-CTS-HBM-001",
    "so these chips use 15M (7–26M) 12-high-equivalent stacks of 36 GB, or about 540M GB. [...] This volume is about 11 times "
    "the rate that Epoch AI infers for March–May 2026 (about 12M GB in three months)",
    "C", "Imported HBM used by Chinese AI chips in 2027 (CTS, no new controls), 12-high-equivalent stacks of 36 GB",
    "HBM imports, China, 2027", "Sidenote 121", value="15000000", low="7000000", high="26000000", unit="stacks",
    notes="CTS's inferred import volume: what TrendForce's 2027 chip forecast needs beyond Chinese-made HBM; Sidenote 127 says "
          "'No source forecasts imported HBM'. About 11x Epoch's observed early-2026 rate. Not on the row's basis (HBM stacks, not "
          "H100e of output), and the same source says HBM does not limit 8-bit compute output (CONVOUT-CTS-HBM-002/003): it "
          "does not bound conv.output_mh100e_q (Fable CV-R2-F02).")
cts("CONVOUT-CTS-HBM-002",
    "We do not assume that HBM limits production. Instead, designers put HBM on as many chips as they can get it for and ship the "
    "rest with other memory (such as LPDDR, which China can legally import and produce large amounts of), as Huawei already does by "
    "splitting its Ascend 950 and 960 lines into DT versions with HBM and PR versions without. [...] HBM therefore sets the memory "
    "bandwidth and the split between Pathways A and B, not FP8 compute.",
    "B", "Whether HBM supply limits Chinese AI-chip output in 8-bit compute (CTS modelling statement)", "HBM and chip output, China",
    "Section on 2028-2030 (no controls), Sidenotes 125-126", as_of="2027-2030",
    notes="Modelling statement with a stated basis (the Ascend 950/960 PR versions carry LPDDR-class memory; Sidenote 126).")
cts("CONVOUT-CTS-HBM-003",
    "a shortage of HBM, whether Chinese-made or imported, does not reduce the number of chips made: chips that cannot get HBM are "
    "built with lower-bandwidth memory instead and count under Pathway A. The HBM control therefore lowers the memory bandwidth of "
    "China’s chips, not their FP8 compute.",
    "B", "Effect of an HBM shortage on the number of Chinese AI chips made (CTS modelling statement)", "HBM and chip output, China",
    "Section on 2027-2030 controls (Option 4)", as_of="2027-2030")
cts("CONVOUT-CTS-HBM-004",
    "Table G6 shows the results with imports starting at about 1.5 times the rate inferred for early 2026 instead (2.0M stacks in "
    "2027, rising to 3.5M in 2030), which leaves 81% of 2027 output without HBM. [...] so that 81% of 2027 output ships without HBM; "
    "in memory bandwidth the installed advantage is 5.0×, 8.9× and 38× in the three scenarios, instead of 4.3×, 8.4× and 36× 17× / "
    "7.1× / 6.4×",
    "C", "Share of China's 2027 AI-chip output without HBM if HBM imports stay near the early-2026 rate (CTS sensitivity)",
    "HBM sensitivity, China, 2027", "Sidenote 127; Table G6", value="0.81", unit="share",
    notes="Sensitivity: with imports at ~1.5x the early-2026 rate, 81% of 2027 output ships without HBM and the US production "
          "advantage with no new controls stays 17x (central row of Table G6: 17x / 6.8x / 6.2x): output in 8-bit compute is "
          "unchanged, only memory bandwidth moves.")
cts("CONVOUT-CTS-HBM-005",
    "We also use the TrendForce forecast’s split between chips with and without HBM: 25% (18–38%) of output ships without HBM.",
    "C", "Share of China's 2027 AI-chip output without HBM (CTS central, from TrendForce)", "HBM split, China, 2027",
    "Section on 2027 (no controls), Sidenote 119", value="0.25", low="0.18", high="0.38", unit="share")

# --- derived rows (no capture: arithmetic on captured / registered rows) -----------------------------------------------------
E26, H1, U26, UH1 = 880000, 407092, 1500000, 565971
per_unit = (E26 - H1) / (U26 - UH1)
hq = (E26 - H1) / 2 / 1e6
assert abs(per_unit - 0.5063) < 1e-3
add, mult = hq + 0.06 + 0.02, (hq + 0.06) * 0.36 / 0.34
oth_lo, oth_hi = 0.073, 0.087
rows.append(dict(claim_id="Q4-D-006-c2", quantity="Domestic AI chip output per quarter at 2027Q1 (all vendors), H100e",
    item="ascend_output", value="0.36", low="0.30", high="0.50", unit="", uncertainty_type="derived", as_of="2027-03-31",
    source_title="Verifier derivation (Q4-D-006), restated without the round-2 correction (lane CONVOUT)", url="", date="2026-12-06",
    page_or_figure="", quote="", quote_en="", source_type="derivation", provenance="independent", grade="C",
    derivation=("Q4-D-006 as written: low = B9b's 0.30M; central: Epoch 2026H2 Ascend 934k units x ~0.6 = 0.28M/q Huawei + "
                "Cambricon/others ~0.06M/q, rising into 2027 (0.36); high: Goldman's 4.8M domestic units in 2027 x ~0.45 / 4 = "
                "~0.54M/q, trimmed to 0.50. The ~0.6 H100e a unit is the central of Q4's registered 2026H2 mix row "
                "(research/Q4/vintage_stock.csv line 19, built by research/Q4/work/scripts/V_build_stock.py line 34: 'Ascend "
                "910C/950PR/950DT (mix)', units 500k|934k|1.2M, H100e a unit 0.46|0.6|0.79, grade D, 'Per-unit is a mix "
                "assumption'), a judgement; 934k x 0.6 / 2 = 0.28 is arithmetically right. Q4-D-006 cites Epoch (Q4-1-038) for "
                f"units only. Context: Epoch's own 2026 figures imply {per_unit:.3f} H100e a unit for 2026H2 (880,000 - 407,092 = "
                f"472,908 H100e on 934,029 units; CONVOUT-EPR-001, CONVOUT-EHUB-001; Epoch's Huawei volumes are C, SemiAnalysis "
                "group), inside Q4's registered range. Holding Q4's other judgements, that per-unit gives "
                f"{add:.3f} (the 'rising into 2027' read as its literal +0.02) or {mult:.3f} (read as x 0.36/0.34), and "
                f"{hq + oth_lo + 0.02:.3f}-{hq + oth_hi + 0.02:.3f} with 'others' at Q4's own rows (0.073-0.087): judgement choices, "
                "none registered (Fable CV-R2-F03)."),
    depends_on="Q4-D-006;Q4-1-005;Q4-1-038;CONVOUT-EPR-001;CONVOUT-EHUB-001", verifier_status="corrected",
    verifier_notes=("Withdraws Q4-D-006-c1's 'arithmetic error' reading (census-correction rule item 3 does not apply to a "
                    "registered judgement; Fable CV-R2-F01)."),
    supersedes="Q4-D-006-c1", capture_id="",
    notes="Lane CONVOUT, D-RS-CONVOUT-02c. No census correction: the 0.36 central stands as Q4's judgement."))
g = (1300000 / 986000) ** 0.375
p1, p2, p3 = 0.293, 0.271, (hq + 0.073) * g
paths = sorted([p1, p2, p3])
rows.append(dict(claim_id="CONVOUT-D-002-c1",
    quantity="China's domestic AI chip output at 2027Q1 (all designers, Epoch's dense 8-bit H100e), M H100e a quarter: the stated bridge from 2026 actuals",
    item="Chinese AI chips, all designers", value=f"{paths[1]:.3f}", low=f"{paths[0]:.3f}", high=f"{paths[2]:.3f}", unit="",
    uncertainty_type="range", as_of="2027Q1", source_title="derivation (lane CONVOUT) on IFP 2026/2027 totals and Epoch's 2026 actuals",
    url="", date="2026-12-06", page_or_figure="", quote="", quote_en="", source_type="derivation", provenance="independent", grade="C",
    derivation=(f"Three paths to the middle of 2027Q1 (round 2's path 4, Q4-D-006-c1's chain, dropped with that row). (1) IFP's 2026 "
                f"and 2027 quarterly averages, log-linear: 0.293 (ROUT-010). (2) The measured 2026H1 (0.276, RVOL-031) with IFP's 2026 "
                f"remainder, linear to 2027's average: 0.271 (ROUT-010). (3) Epoch's 2026H2 Huawei rate ({hq:.4f}: 472,908 H100e / 2, "
                f"CONVOUT-EPR-001, CONVOUT-EHUB-001) + the measured non-Huawei 2026H1 rate 0.073 (RVOL-031) grown at IFP's 2026->2027 "
                f"rate (1.3/0.986 a year) over 0.375 year (x {g:.4f}): {p3:.3f}. Spread {paths[0]:.3f}-{paths[2]:.3f}, median "
                f"{paths[1]:.3f}. Paths 1-2 rest on IFP (one group); path 3 on Epoch (C, SemiAnalysis group) and IFP's growth. "
                "Not on-basis A/B: it cannot move the central (range rule)."),
    depends_on="ROUT-010;RVOL-031;CONVOUT-EPR-001;CONVOUT-EHUB-001;ROUT-001;ROUT-002", verifier_status="unverified",
    verifier_notes="", supersedes="CONVOUT-D-002", capture_id="",
    notes="Ends are the paths' spread, not percentiles. Lane CONVOUT, D-RS-CONVOUT-02c."))

cols = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(f"{len(rows)} claims -> {OUT}; per unit {per_unit:.4f}; additive {add:.4f}; mult {mult:.4f}; "
      f"others-at-Q4 {hq + oth_lo + 0.02:.4f}-{hq + oth_hi + 0.02:.4f}; bridge {[round(p, 4) for p in paths]}")
