"""D-RS-P215-01: implied extra months of parts cover from the trade series, report only.
Writes validation/restructure/parts215/PARTS215_COVER.csv. Inputs are read by code (D-RS-P215-01f; nothing typed): the ingested
FADE-215 rows (evidence.csv); Eurostat 2022-25 (B17-012's years) from the evkit capture C-68ebe940a8f7cb50 (payload sha256
checked against the evkit index); GACC 84869099 (no evidence row yet) from the three captured query pages listed in
manifest_gacc.csv (partner rows parsed from the HTML table; all partners = the sum of the partner rows; sha256 recomputed and recorded
in the CSV). No model run; no value change. Run from the repository root."""

import csv
import hashlib
import html
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pipeline.paths import comms_dir  # noqa: E402

OUT = ROOT / "validation/restructure/parts215/PARTS215_COVER.csv"
E = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, keep_default_na=False)
F = E[E.evidence_id.str.startswith("FADE-215-")].set_index("evidence_id")
B17_012 = E[E.evidence_id == "B17-012"].iloc[0]


def val(q):
    """The in-force row for a quantity: a row superseded by another FADE-215 row (id + '-f1', D-RS-P215-01c/01d) is skipped."""
    m = F[F.quantity == q]
    m = m[[not any(j != i and j.startswith(i + "-") for j in m.index) for i in m.index]]
    assert len(m) == 1, q
    return float(m.value.iloc[0]), m.index[0]


rows = []


def add(step, quantity, value, unit, formula, inputs, note=""):
    """Append one computation step to the output rows and return its value."""
    rows.append(
        dict(step=step, quantity=quantity, value=round(value, 4) if isinstance(value, float) else value, unit=unit, formula=formula, inputs=inputs, note=note)
    )
    return value


# Eurostat NL->CN 848690, EUR m. 2019-21 from FADE-215 rows; 2022-25 from B17-012's notes (pointer) and the same capture C-68ebe940a8f7cb50.
es = {y: val(f"Netherlands exports of HS 848690 to China, {y} (annual)") for y in (2019, 2020, 2021)}
ESCAP = "C-68ebe940a8f7cb50"  # Eurostat annual NL->CN 848690, 2019-2025 (the evkit capture; B17-012 carries 2022-25)
_ix = {json.loads(l)["cid"]: json.loads(l) for l in open(ROOT / "evidence/evkit/store/index.jsonl", encoding="utf-8")}
_cap = json.loads((ROOT / "evidence/evkit/store" / ESCAP[2:4] / ESCAP / "capture.json").read_text())
_pl = (ROOT / "evidence/evkit/store" / _cap["payload_path"]).read_bytes()
ES_SHA = hashlib.sha256(_pl).hexdigest()
assert ES_SHA == _ix[ESCAP]["sha"], "evkit payload does not match its index"
_js = json.loads(_pl)
_ti = _js["dimension"]["time"]["category"]["index"]
ES_2225 = {y: _js["value"][str(_ti[str(y)])] / 1e6 for y in (2022, 2023, 2024, 2025)}
mon = {}
for y in (2025, 2026):
    for m in range(1, 13):
        if y == 2026 and m > 9:
            break
        for prod in ("848690", "848620"):
            mon[(prod, f"{y}-{m:02d}")] = val(f"Netherlands exports of HS {prod} ({'tools' if prod == '848620' else 'parts'}) to China, {y}-{m:02d}")
P = lambda a, b: sum(v[0] for (pr, k), v in mon.items() if pr == "848690" and a <= k <= b)
_ids = sorted({v[1] for v in mon.values()}, key=lambda i: int(i.split("-")[2]))
ids_m = f"Eurostat monthly rows {_ids[0]}..{_ids[-1]} (in-force rows; superseding -f1 rows among them: " + ", ".join(i for i in _ids if i.endswith("-f1")) + ")"
# Comtrade CN<-NL 848690 and 848620, USD m
ct = {y: val(f"China imports of HS 848690 (parts for 8486 machines) from the Netherlands, {y}") for y in range(2017, 2026)}
tl = {y: val(f"China imports of HS 848620 (litho-class tools) from the Netherlands, {y} (memo)") for y in range(2017, 2026)}
# GACC 84869099, USD m: China customs query pages (manifest_gacc.csv), read by code. A CEILING for litho (all 8486 parts; the 10-digit
# litho line returns 0 rows); the line exists only from 2025.
MDIR = Path(os.environ.get("P215_MANIFESTS", str(comms_dir() / "to_mini/captures_2026-12-06")))
GMAN = {r["file"]: r for r in csv.DictReader(open(MDIR / "manifest_gacc.csv", encoding="utf-8"))}
GFILES = ("ac1c7c1b8553cd13.html", "023cb3e8b2ec2d91.html", "7d068c7ff67d47e0.html")  # 2025 FY, 2025 Jan-Oct, 2026 Jan-Oct
for _f, _y, _m in zip(GFILES, ("2025", "2025", "2026"), ("12", "10", "10")):
    assert f"year={_y}" in GMAN[_f]["url"] and f"endMonth={_m}" in GMAN[_f]["url"], _f


def gacc(fname):
    """Partner rows of one captured GACC query page (sha256 checked against the manifest)."""
    data = (MDIR / fname).read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    assert sha == GMAN[fname]["sha256"], fname
    t = data.decode("utf-8", "replace")
    by = {}
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(c) == 9 and c[0] == "84869099":
            by[c[3]] = by.get(c[3], 0) + int(c[8].replace(",", ""))
    return {"all": sum(by.values()) / 1e6, "NL": by["荷兰"] / 1e6, "JP": by["日本"] / 1e6, "US": by["美国"] / 1e6}, sha


_g = [gacc(f) for f in GFILES]
G = {k: tuple(g[0][k] for g in _g) for k in ("all", "NL", "JP", "US")}
GIN = "GACC 84869099 capture files (manifest_gacc.csv; no evidence row yet): " + "; ".join(f"{f} sha256 {g[1]}" for f, g in zip(GFILES, _g))

# ---- inputs
base_es = add(
    "in",
    "Eurostat NL->CN 848690, 2021-24 average (run-rate)",
    sum([es[2021][0]] + [ES_2225[y] for y in (2022, 2023, 2024)]) / 4,
    "EUR m/yr",
    "(2021 + 2022 + 2023 + 2024) / 4",
    f"{es[2021][1]}; B17-012 (2022-24, pointer); evkit capture {ESCAP} payload sha256 {ES_SHA}",
)
base_ct = add(
    "in",
    "Comtrade CN<-NL 848690, 2021-24 average (run-rate)",
    sum(ct[y][0] for y in (2021, 2022, 2023, 2024)) / 4,
    "USD m/yr",
    "(2021 + 2022 + 2023 + 2024) / 4",
    ";".join(ct[y][1] for y in (2021, 2022, 2023, 2024)),
)
p25_9, p26_9, q4_25, y25 = P("2025-01", "2025-09"), P("2026-01", "2026-09"), P("2025-10", "2025-12"), P("2025-01", "2025-12")
add(
    "in",
    "Eurostat parts Jan-Sep 2025 / Jan-Sep 2026 / Q4 2025 / 2025",
    f"{p25_9:.1f} / {p26_9:.1f} / {q4_25:.1f} / {y25:.1f}",
    "EUR m",
    "sums of the monthly rows",
    ids_m,
)

# ---- A. the briefing's method: excess over the 2021-24 run-rate / the run-rate (litho share cancels: same flow above and below)
ex_a = add(
    "A",
    "Eurostat excess over 2021-24 run-rate: 2025 + Jan-Sep 2026",
    (ES_2225[2025] - base_es) + (p26_9 - 0.75 * base_es),
    "EUR m",
    "(2025 - base) + (JanSep2026 - 0.75 x base)",
    "rows above",
    "Seasonality ignored (0.75 of a year for Jan-Sep).",
)
mA = add(
    "A",
    "Implied extra cover, import months (Eurostat, naive 2021-24 base)",
    ex_a / base_es * 12,
    "months of 2021-24 import run-rate",
    "excess / base x 12",
    "A rows",
    "Upper case: treats all growth since 2021-24 as stock, none as a larger fleet's consumption. "
    "Caution (Fable PF-08): it divides by the 2021-24 run-rate, so its months overstate cover against today's larger consumption.",
)
ex_ac = add("A", "Comtrade excess over 2021-24 run-rate, 2025 only", ct[2025][0] - base_ct, "USD m", "2025 - base", ct[2025][1])
add("A", "Implied extra cover, import months (Comtrade, 2025 only)", ex_ac / base_ct * 12, "months", "excess / base x 12", "A rows")

# ---- B. the 2025-26 signal only, against the 2025 run-rate (fleet growth to 2025 counted as consumption)
ex_b = add(
    "B",
    "Eurostat signal: Q4 2025 above the Q1-Q3 2025 quarterly average + Jan-Sep 2026 y/y increase",
    (q4_25 - p25_9 / 3) + (p26_9 - p25_9),
    "EUR m",
    "(Q4 - JanSep2025/3) + (JanSep2026 - JanSep2025)",
    ids_m,
)
mB = add(
    "B",
    "Implied extra cover, import months (Eurostat signal over the 2025 run-rate)",
    ex_b / y25 * 12,
    "months of 2025 import run-rate",
    "excess / 2025 x 12",
    "B rows",
    "Central reading. Caution (Fable PF-08): the 2025 base contains the Q4 excess itself; "
    f"on the ex-excess base ({y25 - (q4_25 - p25_9 / 3):.1f}) it gives {ex_b / (y25 - (q4_25 - p25_9 / 3)) * 12:.1f} months. The note asked "
    "for the model-implied yearly consumption as denominator; the trade flow is used because the model has no money row for parts.",
)
gnl = add("B", "GACC NL Jan-Oct 2026 minus Jan-Oct 2025", G["NL"][2] - G["NL"][1], "USD m", "2026 Jan-Oct - 2025 Jan-Oct", GIN)
mG = add(
    "B",
    "Implied extra cover, import months (GACC NL, over 2025 NL run-rate)",
    gnl / G["NL"][0] * 12,
    "months",
    "excess / 2025 FY x 12",
    GIN,
    "NL origin only: Cymer (US), Gigaphoton (JP), Zeiss / ASML Berlin (DE) and hub-routed parts are outside it.",
)
gall = add("B", "GACC all partners Jan-Oct 2026 minus Jan-Oct 2025", G["all"][2] - G["all"][1], "USD m", "2026 Jan-Oct - 2025 Jan-Oct", GIN)
mGa = add(
    "B",
    "Implied extra cover, import months (GACC all partners, litho share s constant)",
    gall / G["all"][0] * 12,
    "months",
    "(s x excess) / (s x 2025 FY) x 12; s cancels",
    GIN,
    "All chipmaking-machine parts (etch, deposition ...): a ceiling for litho in level, not in months.",
)
for k in ("JP", "US"):
    add(
        "B",
        f"GACC {k} Jan-Oct growth 2026 vs 2025",
        G[k][2] / G[k][1] - 1,
        "share",
        "2026/2025 - 1",
        GIN,
        "Light-source routes (Gigaphoton JP, Cymer US) sit inside these all-equipment flows; no litho split.",
    )

# ---- litho-share assumption: only matters if the excess is litho-concentrated while the base is not
S_NL = (0.8, 0.9, 0.97)
add(
    "S",
    "ASSUMPTION: litho share of NL-origin HS 848690 (low|central|high)",
    "0.8|0.9|0.97",
    "share",
    "stated, not measured",
    "B17-003 (litho 97% of NL-origin SME tool imports, A); FADE-215-75/76 (code 8486909910 exists, series not public)",
    "Basis: NL-origin chip-equipment trade is almost all ASML (B17-003, tools); the rest is ASM International (deposition), VDL / Besi "
    "and other suppliers' parts. Months of cover do not depend on it while the share is the same in the excess and the base.",
)
add(
    "S",
    "ASSUMPTION: litho share of all-partner 84869099 (low|high)",
    f"{G['NL'][0] / G['all'][0]:.3f}|0.20",
    "share",
    "low = NL-origin share "
    "of 2025 FY (NL only); high = 0.20 (NL + light-source and optics parts from US / JP / DE; about litho's share of China's equipment "
    "spend, judgement)",
    GIN,
    "Not measured: China's 10-digit litho line 8486909910 returns 0 rows on the public platform.",
)
for s in S_NL:
    add(
        "S",
        f"Upper bound if ALL Eurostat excess (method A) is litho and the base is litho at s = {s}",
        ex_a / (s * base_es) * 12,
        "months",
        "excess / (s x base) x 12",
        "A rows",
        "Excess concentrated in ASML parts while the base keeps non-litho parts.",
    )

# ---- C. fleet-scaled baseline
r21 = ct[2021][0] / sum(tl[y][0] for y in range(2017, 2022))
pred25 = add(
    "C",
    "Fleet-scaled expected 2025 parts: 2021 ratio of parts to cumulative 2017-21 NL tools x cumulative 2017-25",
    r21 * sum(tl[y][0] for y in range(2017, 2026)),
    "USD m",
    "ct2021 / sum(tl2017..21) x sum(tl2017..25)",
    "FADE-215 Comtrade rows",
)
add(
    "C",
    "Implied extra cover, import months (fleet-scaled)",
    max(0.0, (ct[2025][0] - pred25) / pred25 * 12),
    "months",
    "max(0, (2025 - expected) / expected x 12)",
    "C rows",
    f"2025 actual {ct[2025][0]:.0f} < expected {pred25:.0f}: no excess on a "
    "fleet basis; parts did not keep pace with the installed base (or the tools came with spares).",
)

# ---- model comparison and the conversion to the model's unit (months of gross failures)
R = {"light_src": 0.3, "stage_optics": 0.2, "gen_spares": 0.5}  # litho.<part>.r central (params/china_litho.csv)
add(
    "M",
    "Model: stock.cover_months x cover_scale (central; low; high)",
    "12 x 1 = 12; 3 x 0.1 = 0.3; 24 x 3 = 72",
    "months of gross failures",
    "core.cover_months (model.consumable_cover own; no litho.<part>.cover_months row, so stock.cover_months x cover_scale)",
    "params/china_conversion.csv:2; params/china_litho.csv:22/34/46; model/china.py:1250-1252",
    "Plus stock.dedicated_months 0|0|6 x (1 - pi) and the pre-cut parts surge surge.parts.multiple 1|1.02|1.8 (params/china_phase6.csv:127), "
    "which may already carry part of a 2025-26 build-up.",
)
for part, r in R.items():
    for lab, m in (("B (central)", mB), ("A (upper)", mA)):
        g = m * (1 - r)
        add(
            "M",
            f"{part}: extra cover in gross-failure months, reading {lab}",
            g,
            "months of gross failures",
            "import months x (1 - r): pre-cut imports = gross failures x (1 - r)",
            f"litho.{part}.r central {r}",
            "light_src: NL data do not cover US/JP-origin chambers; shown for completeness only." if part == "light_src" else "",
        )
# parts_stocked
for part, r in R.items():
    if part == "light_src":
        add(
            "P",
            "parts_stocked cover_scale: light_src",
            1.0,
            "x stock.cover_months",
            "no light-source signal in NL data; GACC JP/US grew below the all-partner rate",
            "GACC rows",
            f"Optional upper: 1 + {mGa:.2f} x 0.7 / 12 = {1 + mGa * (1 - r) / 12:.2f} if the all-partner growth is read as including light-source parts.",
        )
        continue
    add(
        "P",
        f"parts_stocked cover_scale: {part} (central, reading B)",
        (12 + mB * (1 - r)) / 12,
        "x stock.cover_months (12)",
        "(12 + B x (1 - r)) / 12",
        "B rows",
        f"= {12 + mB * (1 - r):.1f} months of gross failures",
    )
    add(
        "P",
        f"parts_stocked cover_scale: {part} (upper, reading A)",
        (12 + mA * (1 - r)) / 12,
        "x stock.cover_months (12)",
        "(12 + A x (1 - r)) / 12",
        "A rows",
        f"= {12 + mA * (1 - r):.1f} months of gross failures",
    )

OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["step", "quantity", "value", "unit", "formula", "inputs", "note"], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r["step"], r["quantity"][:80], "=", r["value"])
