"""Writes docs/hillclimb/rederive/RT10c/claims.csv (RT10c-001 ...): only what RT10c changes or adds after RT10b's verification
(RT10b's claims stand for everything else). Run from the repo root after rt10_concordance.py:
.venv-uv/bin/python -I docs/hillclimb/rederive/RT10c/build/scripts/make_claims.py"""
import csv
from pathlib import Path

R = Path(__file__).resolve().parents[2]  # docs/hillclimb/rederive/RT10c
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "corpus_sha256", "capture_id"]
SRC = {
    "EU20": ("European Commission, Study on the EU's list of Critical Raw Materials (2020), Factsheets (Final)", "https://ec.europa.eu/docsroom/documents/42883/attachments/2/translations/en/renditions/native", "2020-09", "C-950651ebf05bc369", "official study (EC contractor; SCRREEN data)", "official"),
    "SPG": ("S&P Global Energy, Yttrium Market Report (DRAFT), October 2026", "https://www.spglobal.com/content/dam/spglobal/global-assets/en/special-reports/critical-mineral-market-reports/Market%20Report%20-%20Y%20-%20Oct26.pdf", "2026-10", "C-a51d6441392d0231", "industry analyst report (draft)", "third-party commercial"),
    "MIC": ("総務省 (MIC) ほか, 令和２年(2020年)産業連関表 総合解説書 (2020 Input-Output Tables, Explanatory Report), August 2025", "https://www.soumu.go.jp/main_content/001026673.pdf", "2025-08", "C-82cb31d22d5b21c8", "official statistics (sector definitions)", "official"),
}
FIT = ("method.io_spread (D292): 'the split of each input across using industries comes from published end-use data for that "
       "material ... by country where published and otherwise the world split, flagged'. ")
rows = []
def add(cid, src, quantity, item, value, unit, as_of, page, quote, grade, notes, quote_en="", derivation="", low="", high=""):
    t, url, date, cap, stype, prov = SRC[src]
    rows.append({"claim_id": f"RT10c-{cid:03d}", "quantity": quantity, "item": item, "value": value, "low": low, "high": high, "unit": unit,
                 "uncertainty_type": ("range" if low != "" else "point") if value != "" else "", "as_of": as_of, "source_title": t, "url": url,
                 "date": date, "page_or_figure": page, "quote": quote, "quote_en": quote_en, "source_type": stype, "provenance": prov, "grade": grade,
                 "derivation": derivation, "depends_on": "", "verifier_status": "unverified", "verifier_notes": "", "supersedes": "",
                 "notes": FIT + notes, "corpus_sha256": "", "capture_id": cap})

add(1, "MIC", "MIC 2020 sector that the definition assigns pencils to (no value)", "Japan concordance (MIC 2020 basic sectors)", "", "", "2020", "PDF p. 223, sector definitions (3919-04)",
    "万年筆・ペン類・鉛筆（万年筆、シャー", "A",
    "A cited concordance row: gr:pencils (Japan) -> 391904 筆記具・文具 (RT10c fix; RT10b had 391909 その他の製造工業製品, RT10b VERIFY.md serious problem 4).",
    quote_en="fountain pens, pens, pencils (fountain pens, mechan[ical pencils]) [items of 3919-041 筆記具・文具]")
# yttrium, US figures on the S&P page (VERIFY.md section 2)
YUS = ("Asked by the lead after RT10b's verification: does the record give a US yttrium split different from the world split? The page gives the US share of "
       "world demand (2025) and a 2028 bar by use for the US, unlabelled except its total. At chart precision the US 2028 mix (sensors 42, others 35, MLCC 11, "
       "power turbines 8, aircraft engines 4) is within 1-3 points of the world 2028 bar (44, 34, 9, 8, 6) on the same chart, so it does not support a US split "
       "different from the world split; the US cell keeps the world 2025 split (WORLD flag).")
add(2, "SPG", "US share of world yttrium oxide demand, 2025", "yttrium, US", 0.23, "share", "2025", "p. 4, 'Yttrium demand'",
    "of global demand in 2025 and the United States ~23%.", "B", YUS + " China ~27% in the same sentence.")
add(3, "SPG", "US yttrium oxide demand, 2028 (projection; bar total)", "yttrium, US", 2268, "metric_ton", "2028", "p. 4, chart 'Yttrium end-use demand outlook 2028 - 2035' (US bar label)",
    "Yttrium end-use demand outlook 2028 - 2035", "C", YUS, derivation="the label printed above the US bar; the chart's caption is quoted")
MEAS = ("measured on the rendered page (PDF p. 4 at 576 dpi): pixel rows of each legend colour along the bar's centre line, divided by the bar's coloured rows "
        "(US 107 rows; world 2028 403 rows); precision about +/-0.02 (segment borders)")
for k, (geo, use, v) in enumerate((("US", "mobility sensors", 0.42), ("US", "others", 0.35), ("US", "MLCC", 0.11), ("US", "power gas turbines", 0.08), ("US", "aircraft engines", 0.04),
                                   ("world", "mobility sensors", 0.44), ("world", "others", 0.335), ("world", "MLCC", 0.09), ("world", "power gas turbines", 0.08), ("world", "aircraft engines", 0.06))):
    add(4 + k, "SPG", f"Share of {geo} yttrium oxide demand in '{use}', 2028 (projection; chart precision)", f"yttrium, {geo}", v, "share", "2028",
        "p. 4, chart 'Yttrium end-use demand outlook 2028 - 2035' (unlabelled segments)", "Yttrium end-use demand outlook 2028 - 2035", "C", YUS, derivation=MEAS,
        low=round(max(0, v - 0.02), 3), high=round(v + 0.02, 3))
LQ = "Lutetium: phosphors, PET detectors, glass."
add(14, "EU20", "Lutetium's listed uses (no shares)", "lutetium, EU/world", "", "", "2016-2018", "PDF p. 617, section 21.3.3.6", LQ, "B",
    "re_lu becomes a grade-D judgement row: optical glass 1.00 (range 0-1), phosphors and PET detectors at central 0 (range 0-0.5 each); RT10b VERIFY.md serious problem 5. "
   )
add(15, "EU20", "Whether the EU study could estimate the uses of Ho, Tm, Yb and Lu (no value)", "Ho, Tm, Lu, Yb", "", "", "2016-2018", "PDF p. 617, section 21.3.3.6",
    "to be estimated with accuracy", "B", "The study: 'The use of holmium, thulium, ytterbium and lutetium in individual applications is too small to be estimated with accuracy.' "
    "So re_ho, re_tm, re_yb, re_lu are grade-D judgement rows (range 0-1 on optical glass).")

# computed: magnets (main is now Roskill; DOE is sens_doe) and the chained unallocated share of the controlled magnet elements
cov = list(csv.DictReader(open(R / "build/out/coverage.csv", encoding="utf-8")))
raw = (R / "build/out/coverage.csv").read_text(encoding="utf-8").splitlines()
n = 101
for line, c in zip(raw[1:], cov):
    base = {"unit": "share", "uncertainty_type": "point", "as_of": "2026-11-16", "source_title": "RT10c end-use concordance (computed)",
            "url": "local:docs/hillclimb/rederive/RT10c/build/out/coverage.csv", "date": "2026-11-16", "quote": line, "quote_en": "", "source_type": "computed",
            "provenance": "independent", "grade": "C", "depends_on": "", "verifier_status": "unverified", "verifier_notes": "", "supersedes": "", "low": "", "high": "",
            "corpus_sha256": "", "capture_id": ""}
    if c["input_id"] == "magnets":
        rows.append(dict(base, claim_id=f"RT10c-{n:03d}", item=f"magnets, {c['country']}, {c['variant']}", value=c["allocated"],
                         quantity=f"Share of the magnets application split for {c['country']} ({c['variant']}) that the concordance assigns to named {c['table']} industries",
                         page_or_figure=f"coverage.csv: input magnets, country {c['country']}, variant {c['variant']}; column allocated",
                         derivation=f"rt10_concordance.py (RT10c): split {c['split_id']} ({c['basis_flag']}); allocated = {c['split_total']} - unallocated {c['unallocated']}",
                         notes=FIT + ("DECISIONS rule B: Roskill 2019 is the main magnet application split; 'other NdFeB' (28%) is the UNALLOCATED row. "
                                      if c["variant"] == "main" else "DOE 2020 is the sensitivity (rule B). ")
                                + "Supersedes RT10b's computed claim for magnets in this country (RT10b's main was DOE, alt_roskill Roskill)."))
        n += 1
    elif c["input_id"] in ("re_gd", "re_tb", "re_dy") and c["variant"] == "main":
        rows.append(dict(base, claim_id=f"RT10c-{n:03d}", item=f"{c['input_id']}, {c['country']}, chained", value=c["chained_unallocated"],
                         quantity=f"Share of {c['input_id']} for {c['country']} left unallocated in the chained view (Roskill 'other NdFeB' on the magnet share)",
                         page_or_figure=f"coverage.csv: input {c['input_id']}, country {c['country']}; column chained_unallocated",
                         derivation=f"rt10_concordance.py (RT10c): magnet share of the split x 0.28/1.003 (Roskill 'other NdFeB'), plus the split's own unallocated {c['unallocated']}; central magnet share",
                         notes=FIT + "DECISIONS rule B chains the magnet share over the Roskill 2019 application split; its 'other NdFeB' (28%) cannot be named, so this share of the element "
                                     "reaches no named industry (the lead's fix 1; RT10b VERIFY.md serious problem 1). A 95% keep rule cannot be met from named industries for this input."))
        n += 1
with open(R / "claims.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n"); w.writeheader(); w.writerows(rows)
print(len(rows), "claims")
