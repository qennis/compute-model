"""Lane CONVOUT (D-RS-CONVOUT-02b item 5; CHECK_CONVOUT_FABLE.csv CV-U02): ROUT-005 (IFP's relay of CTS's DUV-i figure) checked
against the CTS DUV report itself, raw/legacy/documents/CTS_DUV_2026.pdf (Brown and Khan; sha256 checked against
raw/manifests/legacy.csv). Text by pdftotext -layout (poppler), whitespace collapsed; each quote is asserted to be in it.
Writes research/CONVOUT/claims_convout2.csv for pipeline.evidence.ingest --no-fetch."""
import csv, hashlib, re, subprocess
from pathlib import Path
PDF = Path("raw/legacy/documents/CTS_DUV_2026.pdf")
sha = hashlib.sha256(PDF.read_bytes()).hexdigest()
man = {r[0]: r[4] for r in csv.reader(open("raw/manifests/legacy.csv")) if r}
assert man[str(PDF)] == sha
t = re.sub(r"\s+", " ", subprocess.run(["pdftotext", "-layout", str(PDF), "-"], capture_output=True, text=True, check=True).stdout)
q_def = "An H100-equivalent (H100-eq) is a unit of aggregate AI compute: a quantity of chips whose combined dense 16-bit FLOP/s equals that of one NVIDIA H100 (989 TFLOP/s)."
q_t45 = "2027 Baseline 1/1/2 0/0/0 0/0/0 0/1/1 0/1/1 0/1/1 0/1/1 1/2/3"
q_t26 = "2026 Baseline 0/1/2 0/0/0 0/0/0 0/0/0 0/0/0 0/0/0 0/0/0 0/1/2"
q_cap = "We model China’s lithography-bounded AI chip production capacity under five import environments and three allocation scenarios"
q_base = "“Baseline” broadly continues the present allocation, as shaped by commercial incentives, Dutch licensing policy, and export control effectiveness."
for q in (q_def, q_t45, q_t26, q_cap, q_base):
    assert q in t, q[:60]
row = dict(claim_id="ROUT-005-c1",
    quantity="China's lithography-bounded AI chip production capacity, 2027, Baseline allocation, 'Robust' imports total, P10/P50/P90, million H100-eq (dense 16-bit; CTS DUV report Table 45)",
    item="Chinese AI chips (DUV-i lithography-bounded capacity)", value="2000000", low="1000000", high="3000000", unit="H100e", uncertainty_type="range",
    as_of="2027", source_title="Nicholas Brown and Saif M. Khan, DUV Immersion Lithography: The Foundation of the US AI Advantage (Center for Technology & Statecraft, 2026)",
    url="", date="2026", page_or_figure="Table 45 (China's AI chip production, million H100-eq), 2027 Baseline row; footnote 9 (H100-eq definition); 'China ecosystem production capacity model'",
    quote=" [...] ".join((q_t45, q_t26, q_def, q_cap, q_base)), quote_en="", source_type="think-tank report", provenance="independent", grade="B",
    derivation="Table 45 2027 Baseline, total column (assumes 'Robust' imports): P10 / P50 / P90 = 1 / 2 / 3 million H100-eq; 2026 Baseline 0 / 1 / 2. A quarter on average: 0.25 / 0.50 / 0.75 (2027).",
    depends_on="", verifier_status="corrected", verifier_notes="", supersedes="ROUT-005",
    notes=(f"Read from the report itself: raw/legacy/documents/CTS_DUV_2026.pdf, sha256 {sha} (raw/manifests/legacy.csv). Corrects ROUT-005 (IFP's "
           "relay): (1) the 2M is the P50 of a P10-P90 of 1-3M, not a point; (2) it is a lithography-bounded production capacity under the "
           "present allocation ('Baseline'), next to 'Mobilization' (6 / 11 / 19M in 2027) and 'Physical ceiling' (21 / 37 / 63M): a scenario "
           "capacity, not an upper limit on output; (3) CTS's H100-eq is dense 16-bit (989 TFLOP/s), not the model's dense 8-bit (1,979): for "
           "FP8-capable chips at twice their FP16 rate (Ascend 950) the two agree; the 910C (INT8 1,504, FP16 800 TFLOP/s) is 0.81 on 16-bit vs 0.76 "
           "on 8-bit, so the bases differ by under 10% for the Chinese mix. Graded B as CTS's own published model, read directly. Authors per the "
           "PDF: Brown and Khan. Lane CONVOUT, D-RS-CONVOUT-02b item 5 (CHECK_CONVOUT_FABLE.csv CV-U02)."))
w = csv.DictWriter(open(Path(__file__).with_name("claims_convout2.csv"), "w", newline=""), list(row), lineterminator="\n")
w.writeheader(); w.writerow(row)
print("ok", sha[:16])
