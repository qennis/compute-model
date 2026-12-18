"""CTS points the G-figures overlay, read from ct_style/cts_netassessment_text.txt (Pilz & Khan, CTS, 3 Dec 2026).
page = the page number printed in the report's footer. Each point names the text line(s) it comes from; the script checks that the
median and interval tokens appear verbatim on those lines and writes the quote (the line's own text, <=25 words).
Units: B300e (8-bit); H100e columns at west_core.h100e_per_b300e = 2.52653 (params/west_core.csv:21, read by grid/build.py:1569).
Run: python src/cts_points.py  ->  <MATCH_FIGSG_WORK>/CTS_POINTS.csv (default validation/pilz/merge_cts/figsg_inputs; pages.py there
reads the report text from $MATCH_CTS_TEXT or <comms_dir>/to_mini/ct_style/cts_netassessment_text.txt)"""

import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_cfg import WORK as HERE  # noqa: E402  (the figsg inputs folder; was the figsg folder itself)

sys.path.insert(0, str(HERE))
from pages import L, page  # noqa: E402

HB = 2.52653
YE = [2026, 2027, 2028, 2029, 2030]
NNC, TGT, CMP, EST = "No new controls", "Targeted controls", "Comprehensive controls", "Estimate"


def num(tok, unit_hint):
    """'1.5M' -> 1.5e6, '780k' -> 7.8e5, '12.5×' -> 12.5, '16,000,000' -> 1.6e7; bare numbers inherit unit_hint (k/M) from the
    interval's other end (CTS writes '(10–22M)')."""
    t = tok.replace(",", "").replace("×", "").strip()
    m = re.fullmatch(r"([0-9.]+)\s*([kM]?)", t)
    if not m:
        raise ValueError(tok)
    v, s = float(m.group(1)), m.group(2) or unit_hint
    return v * {"k": 1e3, "M": 1e6, "": 1.0}[s]


def parse_cell(cell):
    """'7.0M (5.2–9.3M)' -> (7.0e6, 5.2e6, 9.3e6); '730k' -> (7.3e5, None, None)."""
    m = re.fullmatch(r"\s*([0-9.,]+\s*[kM×]?)\s*(?:\(\s*([0-9.,]+\s*[kM×]?)\s*[–-]\s*([0-9.,]+\s*[kM×]?)\s*\))?\s*", cell)
    if not m:
        raise ValueError(cell)
    med, lo, hi = m.groups()
    suf = lambda x: (re.search(r"[kM]", x) or [""])[0] if x else ""
    hs = suf(hi)
    medv = num(med, "")
    if lo is None:
        return medv, None, None
    return medv, num(lo, suf(lo) or hs), num(hi, hs)


ROWS = []


def add(pid, fig, scen, qty, region, year, unit, cell, lines, table, basis=""):
    """Parse one table cell, check its tokens on the named report lines and append the point."""
    med, lo, hi = parse_cell(cell)
    txt = " ".join(L[i - 1] for i in lines)
    flat = re.sub(r"\s+", " ", txt).strip()
    toks = re.split(r"\s*\(\s*|\s*[–-]\s*|\s*\)\s*", cell.strip())
    for tk in [t for t in toks if t]:
        tk_ = tk.replace("×", "")
        assert tk_ in flat.replace("×", ""), (pid, tk, flat)
    words = flat.split(" ")
    quote = " ".join(words[:25])
    conv = unit == "B300e"
    ROWS.append(
        dict(
            point_id=pid,
            g_figures=fig,
            scenario=scen,
            quantity=qty,
            region=region,
            year_end=year,
            cts_cell=cell.strip(),
            unit=unit,
            median=med,
            p10=lo if lo is not None else "",
            p90=hi if hi is not None else "",
            interval="80% (p10-p90)" if lo is not None else "none published",
            median_m_h100e=round(med * HB / 1e6, 6) if conv else "",
            p10_m_h100e=round(lo * HB / 1e6, 6) if conv and lo else "",
            p90_m_h100e=round(hi * HB / 1e6, 6) if conv and hi else "",
            median_m_b300e=round(med / 1e6, 6) if conv else "",
            table=table,
            page=page[lines[0] - 1],
            text_lines="-".join(map(str, (lines[0], lines[-1]))) if len(lines) > 1 else str(lines[0]),
            quote=quote,
            row_label_context=re.sub(r"\s+", " ", " / ".join(L[j - 1].strip() for j in (lines[0] - 1, lines[-1] + 1) if L[j - 1].strip()))[:120],
            basis=basis,
        )
    )


def row5(prefix, fig, scen, qty, region, unit, line, cells, table, basis=""):
    """Add one point per year from a five-year table row."""
    for y, c in zip(YE, cells):
        add(f"{prefix}-{y}", fig, scen, qty, region, y, unit, c, [line], table, basis)


INST = "installed in China, pathways A-E (excludes remote access F)"
ALLF = "China all six pathways A-F (installed plus remote access)"
USI = "US installed compute"
AB = "chips made in China (A+B), installed at year-end"
MI = "US advantage, installed capacity (US installed / China installed A-E, per-draw ratio)"
MP = "US advantage, production (made outside China / made in China, cumulative installed)"
# Table G1, No new controls
row5(
    "G1-NNC-CN",
    "G1;G3;G4;G5",
    NNC,
    INST,
    "China",
    "B300e",
    7388,
    ["1.5M (1.0–2.1M)", "3.4M (2.6–4.3M)", "7.0M (5.2–9.3M)", "15M (10–22M)", "37M (24–56M)"],
    "Table G1",
)
row5(
    "G1-NNC-CNAF",
    "G1;G5",
    NNC,
    ALLF,
    "China",
    "B300e",
    7393,
    ["2.1M (1.4–2.9M)", "4.7M (3.8–5.9M)", "9.7M (7.6–12.5M)", "20M (15–27M)", "45M (31–64M)"],
    "Table G1",
)
row5(
    "G1-NNC-US",
    "G1;G4;G5;G7",
    NNC,
    USI,
    "US",
    "B300e",
    7401,
    ["16M (11–21M)", "42M (35–50M)", "88M (73–102M)", "155M (126–189M)", "250M (190–330M)"],
    "Table G1",
)
row5(
    "G1-NNC-AB",
    "G5",
    NNC,
    AB,
    "China",
    "B300e",
    7349,
    ["300k (190–420k)", "1.13M (780k–1.50M)", "2.7M (1.6–3.9M)", "7.2M (4.0–11.0M)", "22M (11–37M)"],
    "Table G1",
)
row5(
    "G1-NNC-XI", "G3", NNC, MI, "US/China", "x", 7414, ["11× (7–17×)", "12.5× (9.1–16.7×)", "13× (9–18×)", "10.4× (6.9–15.3×)", "6.8× (4.2–10.9×)"], "Table G1"
)
row5("G1-NNC-XP", "G3", NNC, MP, "US/China", "x", 7409, ["73× (44–115×)", "50× (35–73×)", "46× (30–73×)", "32× (19–55×)", "17× (9–31×)"], "Table G1")
# Table G2, Targeted controls
row5(
    "G2-TGT-CN",
    "G1;G3;G4;G5",
    TGT,
    INST,
    "China",
    "B300e",
    7462,
    ["1.5M (1.0–2.1M)", "3.1M (2.4–3.9M)", "5.6M (4.1–7.5M)", "10.4M (7.2–14.9M)", "20M (13–31M)"],
    "Table G2",
)
row5(
    "G2-TGT-CNAF",
    "G1;G5",
    TGT,
    ALLF,
    "China",
    "B300e",
    7467,
    ["2.1M (1.4–2.9M)", "3.8M (3.1–4.8M)", "6.8M (5.2–8.8M)", "12.1M (8.9–17.0M)", "23M (15–34M)"],
    "Table G2",
)
row5("G2-TGT-US", "G1;G4", TGT, USI, "US", "B300e", 7475, ["16M (11–21M)", "44M (36–51M)", "92M (77–105M)", "162M (134–196M)", "260M (200–340M)"], "Table G2")
row5(
    "G2-TGT-AB",
    "G5",
    TGT,
    AB,
    "China",
    "B300e",
    7434,
    ["300k (190–420k)", "1.09M (750k–1.44M)", "2.3M (1.4–3.4M)", "4.7M (2.5–7.5M)", "10M (4–18M)"],
    "Table G2",
)
row5("G2-TGT-XI", "G3", TGT, MI, "US/China", "x", 7488, ["11× (7–17×)", "14× (10–19×)", "16× (12–23×)", "16× (10–23×)", "13× (8–21×)"], "Table G2")
row5("G2-TGT-XP", "G3", TGT, MP, "US/China", "x", 7483, ["73× (44–115×)", "53× (38–77×)", "55× (36–86×)", "50× (29–87×)", "39× (20–76×)"], "Table G2")
# Table G3, Comprehensive controls
row5(
    "G3-CMP-CN",
    "G1;G3;G4;G5",
    CMP,
    INST,
    "China",
    "B300e",
    7536,
    ["1.5M (1.0–2.1M)", "2.4M (1.8–3.1M)", "2.8M (2.1–3.6M)", "3.1M (2.3–4.2M)", "3.7M (2.5–6.9M)"],
    "Table G3",
)
row5(
    "G3-CMP-CNAF",
    "G1;G5",
    CMP,
    ALLF,
    "China",
    "B300e",
    7541,
    ["2.1M (1.4–2.9M)", "2.8M (2.2–3.5M)", "3.2M (2.5–4.1M)", "3.5M (2.7–4.7M)", "4.2M (2.9–7.4M)"],
    "Table G3",
)
row5("G3-CMP-US", "G1;G4", CMP, USI, "US", "B300e", 7549, ["16M (11–21M)", "44M (37–52M)", "93M (79–107M)", "167M (138–200M)", "270M (210–350M)"], "Table G3")
row5(
    "G3-CMP-AB",
    "G5",
    CMP,
    AB,
    "China",
    "B300e",
    7511,
    ["300k (190–420k)", "760k (510k–1.05M)", "980k (630k–1.41M)", "1.1M (600k–1.9M)", "1.6M (600k–4.7M)"],
    "Table G3",
)
row5("G3-CMP-XI", "G3", CMP, MI, "US/China", "x", 7568, ["11× (7–17×)", "19× (14–25×)", "33× (25–45×)", "54× (38–76×)", "73× (38–115×)"], "Table G3")
row5("G3-CMP-XP", "G3", CMP, MP, "US/China", "x", 7563, ["73× (44–115×)", "76× (53–113×)", "130× (90–200×)", "210× (110–350×)", "260× (80–550×)"], "Table G3")
# Figure 13 data, estimates 2023-2026 (p134; production 2024-2026 p133, no interval)
for y, ln, c in ((2023, 5932, "3.9× (2.0–6.4×)"), (2024, 5933, "5.9× (3.2–9.3×)"), (2025, 5934, "7.5× (4.3–11.5×)"), (2026, 5935, "11× (7–17×)")):
    add(f"F13-EST-XI-{y}", "G3", EST, MI, "US/China", y, "x", c, [ln], "Data for Figure 13")
for y, ln, c in ((2024, 5919, "240×"), (2025, 5920, "150×"), (2026, 5921, "73×")):
    add(f"F13-EST-XP-{y}", "G3", EST, MP, "US/China", y, "x", c, [ln], "Data for Figure 13")
# History, installed by region (Tables A14, A11, A8, A5): p10 / median / p90 columns
for y, (lu, lc), tab in (
    (2023, (6401, 6402), "Table A14"),
    (2024, (6317, 6318), "Table A11"),
    (2025, (6230, 6231), "Table A8"),
    (2026, (6132, 6133), "Table A5"),
):
    for reg, ln, qty in (("US", lu, USI), ("China", lc, "China installed compute (A-E)")):
        f = re.sub(r"\s+", " ", L[ln - 1]).strip().split(" ")
        nums = [t for t in f if re.fullmatch(r"[0-9,]+", t)][:3]
        lo, med, hi = nums
        cell = f"{med} ({lo}–{hi})"
        # tokens checked verbatim (with commas) on the line
        add(
            f"HIST-{reg}-{y}",
            "G1;G5" + (";G7" if reg == "US" and y == 2026 else ""),
            EST,
            qty,
            reg,
            y,
            "B300e",
            cell,
            [ln],
            tab,
            "CTS's own estimate (history); medians and p10-p90",
        )
# US stock 16M B300e (Figure 7 data, p129)
add("US16M-F7", "G7;G5", EST, "US installed compute, end-2026 (Figure 7 data)", "US", 2026, "B300e", "16M (11M–21M)", [5680], "Data for Figure 7")
# China domestic AI-chip output, annual sales (Figure 5 data; TrendForce-based points, no interval)
for y, ln, c in ((2023, 5599, "1.2k"), (2024, 5600, "10k"), (2025, 5601, "47k"), (2026, 5602, "310k")):
    add(
        f"F5-MIC-{y}",
        "G5",
        EST,
        "China domestic AI-chip output in the year (made in China, A+B; annual sales)",
        "China",
        y,
        "B300e",
        c,
        [ln],
        "Data for Figure 5",
        "annual flow, not a stock; TrendForce-based point (2026F a forecast)",
    )
for y, ln, c in ((2026, 5602, "450k"), (2027, 5603, "1.1M")):
    add(
        f"F5-DIC-{y}",
        "G5",
        EST,
        "Chinese-designed AI chips sold in the year (A-C, incl. foreign foundry)",
        "China",
        y,
        "B300e",
        c,
        [ln],
        "Data for Figure 5",
        "annual flow; TrendForce forecast (F); includes pathway C (made abroad)",
    )
# Table G4, A and B chips from Chinese fabs, no new controls (B300e sold), 2027-2030 (cells split across lines 7596-7598)
for y, c in ((2027, "1.1M (600k–1.6M)"), (2028, "1.6M (800k–3.0M)"), (2029, "5.4M (2.8–9.9M)"), (2030, "19M (9–37M)")):
    add(
        f"G4-NNC-MIC-{y}",
        "G5",
        NNC,
        "China domestic AI-chip output in the year (A and B, chips from Chinese fabs, B300e sold)",
        "China",
        y,
        "B300e",
        c,
        [7596, 7597, 7598],
        "Table G4",
        "annual flow; CTS's model input",
    )

cols = list(ROWS[0].keys())
with open(HERE / "CTS_POINTS.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(ROWS)
print(len(ROWS), "points; pages", sorted({r["page"] for r in ROWS}))
