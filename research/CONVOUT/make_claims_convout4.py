"""Lane CONVOUT round 3 fixes (D-RS-CONVOUT-02e; Fable CV-R3-*): CTS's own 80% interval for chips made in China (CONVOUT-CTS-MIC-001,
from evkit capture C-0cb1973876a911b4), its stated conversion to a 2027Q1 reading (CONVOUT-D-003), and superseding rows that re-scope
CONVOUT-CTS-HBM-002 (2028-2030 section) and re-segment CONVOUT-CTS-HBM-004 (Table G6 row label / first cell; end-2030 ratios).
Every quote segment is asserted in the payload (sha256 checked against the store index). Writes research/CONVOUT/claims_convout4.csv
for python -m pipeline.evidence.ingest --no-fetch (no Bright Data)."""
import csv, hashlib, html, json, math, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).with_name("claims_convout4.csv")
CID = "C-0cb1973876a911b4"
URL = "https://techstatecraft.org/compute"
SHA = "a2a5c5e13ba32d05176e93ea43e1756974319abb3676b02b98de902c173bb691"
assert any(json.loads(l)["cid"] == CID and json.loads(l)["sha"] == SHA for l in open(ROOT / "evidence/evkit/store/index.jsonl"))
b = (ROOT / "evidence/evkit/store/0c" / CID / "payload.html").read_bytes()
assert hashlib.sha256(b).hexdigest() == SHA
t = re.sub(r"(?is)<script.*?</script>|<style.*?</style>", " ", b.decode("utf-8", errors="replace"))
T = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
TITLE = "Center for Technology & Statecraft, A US-China Net Assessment in AI Compute (web report, read 2026-12-04)"
GROUP = "CTS net assessment (its 2027 chip figures rest on TrendForce's forecast)"
rows = []


def cts(cid, quote, grade, quantity, item, loc, value="", low="", high="", unit="", as_of="2027", notes="", supersedes=""):
    for q in quote.split(" [...] "):
        assert re.sub(r"\s+", " ", q) in T, (cid, q[:80])
    rows.append(dict(claim_id=cid, quantity=quantity, item=item, value=value, low=low, high=high, unit=unit,
                     uncertainty_type="range" if low else ("point" if value else "qualitative"), as_of=as_of, source_title=TITLE,
                     url=URL, date="2026-12-04", page_or_figure=loc, quote=quote, quote_en="", source_type="research report",
                     provenance="independent", grade=grade, derivation="", depends_on="", verifier_status="corrected" if supersedes
                     else "unverified", verifier_notes="", supersedes=supersedes, capture_id=CID,
                     notes=(notes + " " if notes else "") + f"Capture {CID} (evkit; payload sha256 {SHA}); quote checked in the "
                     f"payload by research/CONVOUT/make_claims_convout4.py. Independence group: {GROUP}. CTS/IFP-independent: no. "
                     "Lane CONVOUT, D-RS-CONVOUT-02e."))


cts("CONVOUT-CTS-MIC-001",
    "(B300e; median, with 80% interval) No new controls End-2026 End-2027 End-2028 End-2029 End-2030 [...] "
    "A + B. Chips made in China 8-bit FP4 MemBW 300k (190–420k) 110k (60–150k) 530k (330–740k) 1.13M (780k–1.50M)",
    "C", "China's compute from chips made in China (pathways A + B), installed at year-end, 8-bit B300e, no new controls (CTS Monte "
    "Carlo, median and 80% interval)", "Chips made in China, end-2027 stock", "Scenario table by pathway (B300e; median, with 80% "
    "interval), no new controls, row 'A + B. Chips made in China', 8-bit column at end-2027", value="1130000", low="780000", high="1500000", unit="B300e",
    as_of="end-2027", notes="Installed stock at end-2027 (end-2026: 300k (190-420k)); not a flow. 2027 rests on TrendForce's "
    "forecast. Converted to a 2027Q1 reading in CONVOUT-D-003 (Fable CV-R3-U02).")
cts("CONVOUT-CTS-HBM-002-c1",
    "We do not assume that HBM limits production. Instead, designers put HBM on as many chips as they can get it for and ship the "
    "rest with other memory (such as LPDDR, which China can legally import and produce large amounts of), as Huawei already does by "
    "splitting its Ascend 950 and 960 lines into DT versions with HBM and PR versions without. [...] HBM therefore sets the memory "
    "bandwidth and the split between Pathways A and B, not FP8 compute.",
    "B", "Whether HBM supply limits Chinese AI-chip output in 8-bit compute in CTS's 2028-2030 wafer-capacity model (CTS modelling "
    "statement)", "HBM and chip output, China", "Section '2028–2030 (no controls)', Sidenotes 125-126", as_of="2028-2030",
    supersedes="CONVOUT-CTS-HBM-002",
    notes="Re-scoped (Fable CV-R3-U01): the statement is in CTS's 2028-2030 section, where output is derived from wafer capacity; "
          "for 2027 CTS takes TrendForce's forecast as given, and whether TrendForce's 2027 number assumes an HBM supply is not "
          "known (paywalled). For 2027 see CONVOUT-CTS-HBM-003 (controls section, 2027-2030) and Sidenote 119.")
cts("CONVOUT-CTS-HBM-004-c1",
    "Table G6: End-2030 medians with one assumption changed (US advantage in production / installed / use, 8-bit B300e) One "
    "assumption changed No new controls Targeted controls Comprehensive controls None (central estimates, as in Table G1 to Table "
    "G3) 17× / 6.8× / 6.2× 39× / 13× / 13× 260× / 73× / 71× HBM limits Chinese fab output in 2028–2030: chips without HBM stay at "
    "250k, 400k, and 550k B300e a year 44× / 11× / 9.0× 94× / 19× / 18× 320× / 82× / 79× Imported HBM starts at about 1.5× the "
    "rate inferred for early 2026 (2.0M stacks in 2027, rising to 3.5M in 2030), so that 81% of 2027 output ships without HBM; in "
    "memory bandwidth the installed advantage is 5.0×, 8.9× and 38× in the three scenarios, instead of 4.3×, 8.4× and 36× 17× / "
    "7.1× / 6.4×",
    "C", "Share of China's 2027 AI-chip output without HBM if HBM imports stay near the early-2026 rate (CTS sensitivity)",
    "HBM sensitivity, China, 2027", "Sidenote 127; Table G6 (header; central row; the imported-HBM row label; its first cell)",
    value="0.81", unit="share", supersedes="CONVOUT-CTS-HBM-004",
    notes="Re-segmented (Fable CV-R3-U01): one contiguous Table G6 excerpt (header to the imported-HBM row's first cell); it is table text, not a sentence: its label runs to '... instead of 4.3x, 8.4x and 36x' and '17x / 7.1x / 6.4x' is its first cell (no new controls: production / installed / use); kept joined because the quote check refuses a numbers-only fragment. Sidenote 127 says the same of 81% ('which leaves 81% of 2027 output without HBM'). The 17x is the END-2030 "
          "median US advantage in production (no new controls), unchanged from the central 17x; Table G6 gives no 2027 ratio. The "
          "81% is CTS's 2027 split under the sensitivity.")

# --- CONVOUT-D-003: the stated conversion of CTS's made-in-China interval to a 2027Q1 reading --------------------------------
H = 2.5265                      # H100e per B300e (CTS 'about 2.5', PT-P-004), as in PT-CTS-016/017's conversion
b26, a27 = 450000 * H / 4 / 1e6, 1100000 * H / 4 / 1e6      # PT-CTS-016 (2026) and PT-CTS-017 (2027), M H100e a quarter, averages
w = 0.625                       # mid-2026 to mid-2027Q1 over mid-2026 to mid-2027 (log-linear), as in PT-CTS-017
q1 = b26 * (a27 / b26) ** w
k27, k26 = 1.50 / 1.13, 420 / 300
uni = q1 * k27                                   # both years scaled by the end-2027 ratio (an interval that scales both levels)
held = b26 * (a27 * k27 / b26) ** w              # sensitivity: 2026 base at its median
per = b26 * k26 * (a27 * k27 / (b26 * k26)) ** w  # sensitivity: each year at its own end-year ratio
lo27 = q1 * 0.78 / 1.13
assert abs(q1 - 0.497) < 0.001
rows.append(dict(claim_id="CONVOUT-D-003",
    quantity="China's domestic AI chip output at 2027Q1 (all Chinese designers, dense 8-bit H100e), M H100e a quarter: TrendForce via CTS with CTS's own made-in-China 80% interval",
    item="Chinese AI chips, all designers", value=f"{q1:.3f}", low=f"{lo27:.3f}", high=f"{uni:.3f}", unit="", uncertainty_type="range",
    as_of="2027Q1", source_title="derivation (lane CONVOUT) on CTS's net assessment: PT-CTS-016/017 levels, CONVOUT-CTS-MIC-001 interval",
    url="", date="2026-12-06", page_or_figure="", quote="", quote_en="", source_type="derivation", provenance="independent", grade="C",
    derivation=(f"Central: PT-CTS-017's 2027Q1 reading, 2026 450k B300e (PT-CTS-016) and 2027 1.1M B300e (PT-CTS-017) x {H} H100e "
                f"/ 4 = {b26:.4f} and {a27:.4f} a quarter, log-linear to mid-2027Q1 (exponent {w}): {q1:.4f}. Interval: CTS's own 80% "
                f"interval for chips made in China at end-2027, 1.13M (780k-1.50M) B300e installed (CONVOUT-CTS-MIC-001). An interval "
                f"that scales the 2026 and 2027 levels by one factor scales the end-2027 stock by that factor, so the stock's ratios "
                f"carry to the 2027Q1 reading: high {q1:.4f} x 1.50/1.13 = {uni:.4f}; low {q1:.4f} x 0.78/1.13 = {lo27:.4f}. "
                f"Sensitivities (stated, not chosen): the 2026 base held at its median, only 2027 scaled: {held:.4f}; each year at "
                f"its own end-year ratio (end-2026 420k/300k = {k26:.2f}, end-2027 {k27:.4f}): {per:.4f}. Ratios of a stock's "
                f"percentiles are used as a flow's (attrition small for chips this young); made-in-China ratios applied to all "
                f"Chinese designers. One source group (TrendForce via CTS)."),
    depends_on="PT-CTS-016;PT-CTS-017;D1E-CTS-025;CONVOUT-CTS-MIC-001", verifier_status="unverified", verifier_notes="",
    supersedes="", capture_id="", notes="Ends are a converted 80% interval of one producer. Lane CONVOUT, D-RS-CONVOUT-02e."))

cols = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
with open(OUT, "w", newline="") as fh:
    wr = csv.DictWriter(fh, cols, lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
print(f"{len(rows)} claims; q1 {q1:.4f}; uniform high {uni:.4f}; low {lo27:.4f}; held-2026 {held:.4f}; per-year {per:.4f}; "
      f"high = max(0.63, {uni:.4f}) -> {max(0.63, round(uni, 2)):.2f}")
