"""Lane FADEREACH (D-RS-FADE-06d, 06e; main's note 216 and the lead's stockpile direction of 6 Dec): evidence rows FADE-216-* for
(a) the Dutch-reported Comtrade series (reporter 528 -> partner 156, HS 848690 parts / 848620 tools, annual 2021-25 and monthly
2024-01 .. 2026-09; main's capture, manifest_main.csv), (b) GACC 84869099 (China-reported, by origin; manifest_gacc.csv), (c) the
reference-wafer evidence behind the coupling ruling (baseliner_reference_wafers.md; manifest_refwafer.csv), and (d) the stockpile
arithmetic (validation/restructure/fadereach/STOCKPILE_ARITHMETIC.csv), a derivation row at D.
Every figure is read from its capture BY CODE (the JSON's primaryValue; the GACC page's partner row) and the capture's sha256 is
recomputed against the manifest; the quote of each row is checked mechanically in the file (whitespace-normalised). Writes
research/FADEEV2/claims_fadeev2_216.csv and the arithmetic CSV; copies the committed captures (JSON, HTML; not PDFs or private files).
Run from the repository root:  <py> research/FADEEV2/make_claims_216.py"""
import csv
import hashlib
import json
import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(os.path.expanduser("$MATCH_COMMS_DIR/inbox/captures_2026-12-06"))
DST = ROOT / "sourcing/captures_2026-12-06"
OUT = ROOT / "validation/restructure/fadereach"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id", "corpus_sha256"]
MAN = {}
for f in sorted(SRC.glob("manifest*.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        if r["file"] and r["sha256"]:
            MAN[r["file"]] = dict(r, manifest=f.name)
private = {f for f in os.listdir(SRC) if not f.startswith(("manifest", "UNVERIFIED")) and (os.stat(SRC / f).st_mode & 0o044) == 0}
rows, copied = [], set()


def text_of(fname):
    raw = (SRC / fname).read_bytes()
    t = raw.decode("utf-8", errors="ignore")
    if fname.endswith(".html"):
        t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)
        t = re.sub(r"<[^>]+>", " ", t)
        t = t.replace("&nbsp;", " ").replace("&quot;", '"').replace("&#39;", "'").replace("&amp;", "&")
    return re.sub(r"\s+", " ", t)


def capture(fname):
    m = MAN[fname]
    sha = hashlib.sha256((SRC / fname).read_bytes()).hexdigest()
    assert sha == m["sha256"], fname
    git = not fname.endswith(".pdf") and fname not in private
    if git:
        copied.add(fname)
    return m, sha, git


def add(fname, **k):
    m, sha, git = capture(fname)
    q = re.sub(r"\s+", " ", k["quote"])
    assert q in text_of(fname), (k["claim_id"], q)
    r = {c: "" for c in COLS}
    r.update(verifier_status="unverified", provenance="official", grade="A")
    r.update({a: str(b) for a, b in k.items()})
    r["notes"] = (r["notes"] + f" Capture (note 216): sourcing/captures_2026-12-06/{fname}{'' if git else ' (private, not in git)'}, sha256 "
                  f"{sha} (recomputed; {m['manifest']}, retrieved {m.get('retrieved', '')}); quote found mechanically.").strip()
    rows.append(r)


# ------------------------------------------------------------------ (a) Comtrade, Dutch-reported exports to China (main series)
def comtrade(fname):
    d = json.load(open(SRC / fname))
    return {(r["period"], r["cmdCode"]): r["primaryValue"] for r in d["data"] if r["partnerCode"] == 156 and r["flowCode"] == "X"}


A = comtrade("comtrade_nl_x_A.json")
M = {**comtrade("comtrade_nl_x_M2024_both.json"), **comtrade("comtrade_nl_x_M2025_both.json"), **comtrade("comtrade_nl_x_M2026_both.json")}
# the lead's figures (USD m), checked against the capture by code
LEAD_PARTS = {"2021": 182.2, "2022": 149.8, "2023": 245.0, "2024": 344.6, "2025": 415.1}
LEAD_TOOLS = {"2021": 2350, "2022": 2232, "2023": 6534, "2024": 9692, "2025": 8266}
checks = []
for y, v in LEAD_PARTS.items():
    checks.append(("Comtrade NL->CN 848690 " + y, v, round(A[(y, "848690")] / 1e6, 1)))
for y, v in LEAD_TOOLS.items():
    checks.append(("Comtrade NL->CN 848620 " + y, v, round(A[(y, "848620")] / 1e6)))
LEAD_M = {"202509": 44.5, "202510": 40.2, "202511": 47.1, "202512": 81.1}
for p_, v in LEAD_M.items():
    checks.append(("Comtrade NL->CN 848690 month " + p_, v, round(M[(p_, "848690")] / 1e6, 1)))
checks.append(("Comtrade NL->CN 848690 2026 Jan-Sep", 318.4, round(sum(M[(f"2026{m:02d}", "848690")] for m in range(1, 10)) / 1e6, 1)))
checks.append(("Comtrade NL->CN 848690 Q4 2025", 168.4, round(sum(M[(f"2025{m}", "848690")] for m in (10, 11, 12)) / 1e6, 1)))
checks.append(("Comtrade NL->CN 848690 Q4 2024", 66.4, round(sum(M[(f"2024{m}", "848690")] for m in (10, 11, 12)) / 1e6, 1)))
CT = "https://comtradeapi.un.org/data/v1/get/C/{f}/HS?reporterCode=528&partnerCode=156&flowCode=X&cmdCode=848690,848620"
NOTE = "Lane FADEREACH, D-RS-FADE-06d/06e (note 216 section 2; the lead's stockpile direction): "
for y in LEAD_PARTS:
    for cmd, what in (("848690", "parts (all 8486 machines)"), ("848620", "tools (8486.20: machines for devices / ICs)")):
        v = A[(y, cmd)]
        add("comtrade_nl_x_A.json", claim_id=f"FADE-216-{'P' if cmd == '848690' else 'T'}{y}",
            quantity=f"Netherlands-reported exports to China, HS {cmd} {what}, {y}", item=f"NL->CN HS {cmd} exports {y}",
            value=round(v / 1e6, 3), unit="USD million", uncertainty_type="annual (official statistics)", as_of=y,
            source_title="UN Comtrade, reporter Netherlands (528), partner China (156), flow X, annual (captured JSON)",
            url=CT.format(f="A"), date="2026-12-06", page_or_figure=f"period {y}, cmdCode {cmd}, primaryValue", quote=f'"primaryValue":{v}',
            source_type="official statistics",
            notes=NOTE + "the main series for the stockpile arithmetic (NL-reported runs 1.34-1.58x China's reported imports from NL, 2021-25, "
            "because China records by origin). HS 848690 is all chip-equipment parts, not litho only." +
            " Context for stock.cover_months / parts.stocked.cover_months: cannot move a value on its own.")
for p_ in sorted(k[0] for k in M if k[1] == "848690"):
    v = M[(p_, "848690")]
    add(f"comtrade_nl_x_M{p_[:4]}_both.json", claim_id=f"FADE-216-PM{p_}", quantity=f"Netherlands-reported exports to China, HS 848690 parts, {p_[:4]}-{p_[4:]}",
        item="NL->CN HS 848690 monthly", value=round(v / 1e6, 3), unit="USD million", uncertainty_type="monthly (official statistics)", as_of=p_,
        source_title="UN Comtrade, reporter Netherlands (528), partner China (156), flow X, monthly (captured JSON)", url=CT.format(f="M"),
        date="2026-12-06", page_or_figure=f"period {p_}, cmdCode 848690, primaryValue", quote=f'"primaryValue":{v}', source_type="official statistics",
        notes=NOTE + "monthly parts series (the run-rate and the Sep 2025 - Sep 2026 window).")

# ------------------------------------------------------------------ (b) GACC 84869099, China-reported imports by origin (cross-check)
GACC = {"7d068c7ff67d47e0.html": ("2026 Jan-Oct", "2026-10"), "023cb3e8b2ec2d91.html": ("2025 Jan-Oct", "2025-10"),
        "ac1c7c1b8553cd13.html": ("2025 full year", "2025-12")}
gacc = {}
for f, (lab, asof) in GACC.items():
    t = text_of(f)
    for code, name, en in (("309", "荷兰", "Netherlands"), ("116", "日本", "Japan"), ("502", "美国", "United States")):
        mm = re.search(rf"{code} {name} \d+ 千克 0 — ([\d,]+) 84869099", t)
        if not mm:
            continue
        val = int(mm.group(1).replace(",", ""))
        gacc[(lab, en)] = val
        add(f, claim_id=f"FADE-216-G{asof.replace('-', '')}-{en[:2].upper()}", quantity=f"China customs imports of HS 84869099 from {en}, {lab}",
            item=f"GACC 84869099 imports from {en}", value=round(val / 1e6, 3), unit="USD million", uncertainty_type="period total (official statistics)",
            as_of=asof, source_title="China customs statistics query platform (stats.customs.gov.cn), imports, USD, by partner (captured by Quinn)",
            url=MAN[f]["url"], date="2026-12-06", page_or_figure=f"partner {code} {name}", quote=f"{code} {name}", source_type="official statistics",
            notes=NOTE + f"China-reported, by ORIGIN: a cross-check, not the main series; a CEILING for litho (84869099 is all 8486 parts; "
            f"the 10-digit litho line 8486909910 returns 0 rows). Partner row value {mm.group(1)}.")
t21 = text_of("58c8701b1032faec.html")
assert "共查询到 0 条数据" in t21
add("58c8701b1032faec.html", claim_id="FADE-216-G2021-NONE", quantity="China customs: HS 84869099 returns no rows for 2021 (the line exists from 2025)",
    item="GACC 84869099 code history", unit="", uncertainty_type="qualitative", as_of="2021", source_title="China customs statistics query platform, 2021",
    url=MAN["58c8701b1032faec.html"]["url"], date="2026-12-06", page_or_figure="result count", quote="共查询到 0 条数据", quote_en="0 rows found",
    source_type="official statistics", notes=NOTE + "so the 2021-24 run-rate comes from Comtrade, not GACC.")

# ------------------------------------------------------------------ (c) reference wafers (the coupling ruling, note 216 section 1)
RW = NOTE.replace("06d/06e (note 216 section 2; the lead's stockpile direction)", "06d (note 216 section 1, the coupling ruling)")
for cid, f, quote, what, ctx in (
        ("FADE-216-R01", "05ccbd50a6c41698.html", "This additional time may be up to 160 hours for an average wafer table swap",
         "US 11,774,861 B2 (ASML): recalibrating the clamping grid after an average wafer-table swap adds up to 160 hours",
         "svc.scanner_q1.setup.hours (central 160: consistent; note 213 check 3 in part)"),
        ("FADE-216-R02", "4fc981bf304d7153.html", "The wafer is re-used a set number of times (e.g., 10-20 times), or until it is found to be damaged",
         "US 9,177,219 B2 (ASML): monitor wafers are reused 10-20 times, then remade on the fab's 'holy' tool", "svc.scanner_q1 coupling loop (tier F)"),
        ("FADE-216-R03", "7885f0eba43f3fa4.html", "customer FAB automation system",
         "US 2011/0205520 A1 (ASML): monitor-wafer production is limited by the customer FAB's own tools and automation",
         "svc.scanner_q1 coupling loop (tier F)"),
        ("FADE-216-R04", "4fc981bf304d7153.html", "onerous set-up process",
         "US 9,177,219 B2 (ASML): remaking monitor wafers repeats an onerous set-up of the reference ('holy') tool",
         "label only: the holy tool's set-up decays through the tier-O path (not modelled separately)")):
    add(f, claim_id=cid, quantity=what, item=what.split(":")[0], unit="", uncertainty_type="qualitative", as_of="", url=MAN[f]["url"],
        date="2026-12-06", source_title=what.split(":")[0] + " (Google Patents, captured by Quinn)", page_or_figure="description", quote=quote,
        source_type="patent", notes=RW + f"Bears on: {ctx}.")

# ------------------------------------------------------------------ (d) the stockpile arithmetic
p = {k: v / 1e6 for (k, c), v in M.items() if c == "848690"}
t = {k: v / 1e6 for (k, c), v in M.items() if c == "848620"}
run_months = [f"2024{m:02d}" for m in range(1, 13)] + [f"2025{m:02d}" for m in range(1, 9)]
win = [f"2025{m:02d}" for m in range(9, 13)] + [f"2026{m:02d}" for m in range(1, 10)]
rate = sum(p[k] for k in run_months) / len(run_months)
got = sum(p[k] for k in win)
cum = {}
acc = 0.0
for y in ("2021", "2022", "2023", "2024", "2025"):
    acc += A[(y, "848620")] / 1e6
    cum[y] = acc
base_run = (cum["2023"] + cum["2024"] + cum["2025"] * 0 + cum["2024"]) / 3     # mid of Jan 2024 - Aug 2025: about end-2024
base_run = cum["2024"]
base_win = cum["2025"]     # D-RS-FADE-06k: end-2025 over end-2024, as the derivation of parts.stocked.scale.* (was end-Mar 2026: 1.217)
G = {"flat (no installed-base growth)": 1.0, "half the cumulative NL tool-export growth": 1 + 0.5 * (base_win / base_run - 1),
     "cumulative NL tool exports since 2021 (no lag)": base_win / base_run}
S = {"uniform (excess litho share = run-rate litho share, 0.9)": (0.9, 0.9), "excess all litho, run-rate share 0.8": (1.0, 0.8)}
arith = [dict(item="check", name=n, lead=v, capture=c, ok=abs(v - c) <= 0.051 * max(1, abs(v)) if isinstance(v, float) else v == c)
         for n, v, c in checks]
out = []
for gn, g in G.items():
    for sn, (sx, sr) in S.items():
        base = rate * g * len(win)
        ex = got - base
        months = sx * ex / (sr * rate * g)
        out.append(dict(item="extra_cover", growth=gn, growth_factor=round(g, 3), share=sn, run_rate_musd_month=round(rate, 2),
                        window_musd=round(got, 1), baseline_musd=round(base, 1), excess_musd=round(ex, 1), extra_cover_months=round(months, 1)))
mos = [r["extra_cover_months"] for r in out]
# FADE-216-D01 as ingested (445f8339) used end-Mar 2026 for the cumulative tool base; kept as written (append-only) and superseded
# by FADE-216-D01-c1 on end-2025 (D-RS-FADE-06k), written to claims_fadeev2_216_c1.csv
bw_old = cum["2025"] + sum(t[f"2026{m:02d}"] for m in range(1, 4))
mos_old = [round(sx * (got - rate * g * len(win)) / (sr * rate * g), 1) for g in (1.0, 1 + 0.5 * (bw_old / base_run - 1), bw_old / base_run)
           for sx, sr in S.values()]
jp = gacc[("2026 Jan-Oct", "Japan")] / gacc[("2025 Jan-Oct", "Japan")] - 1
us = gacc[("2026 Jan-Oct", "United States")] / gacc[("2025 Jan-Oct", "United States")] - 1
nl = gacc[("2026 Jan-Oct", "Netherlands")] / gacc[("2025 Jan-Oct", "Netherlands")] - 1
summary = [
    dict(item="assumption", name="installed-base growth scaling", value="1.0 to %.2f" % G["cumulative NL tool exports since 2021 (no lag)"],
         source="Comtrade NL->CN 848620 (FADE-216-T2021..T2025): cumulative tool exports since 2021, end-2025 over end-2024 (as the "
         "derivation of parts.stocked.scale.*; D-RS-FADE-06k); "
         "1.0 if new tools (warranty, newer) draw no extra parts in their first year"),
    dict(item="assumption", name="litho share of NL-reported 848690", value="0.8 | 0.9 | 0.97 (run-rate, the cases below); the excess's share up to 1.0",
         source="the cases as registered in D-RS-FADE-06h. The row parts.stocked.litho_share is 0.93 | 0.971 | 0.971 (B17-003 as given; "
         "D-RS-FADE-06k addendum): lithography MACHINES' share of Dutch-origin 8486 value, a proxy for the parts share, grade C; no "
         "published split (EU CN8 84869090 is the residual line, GACC's 8486909910 is not public). Read by no model code. Equal shares "
         "cancel in months; the high case puts the whole excess on litho with the run-rate at 0.8."),
    dict(item="reconcile", name="lead's Fable check of parts215 (PF-01, PF-05)",
         value="PF-05: main's comtrade_cn_tariffline_full_2021..2025_848690.json reproduce parts215's Comtrade rows. Parts215's 2025 base "
         "contains the Q4 excess, so its ex-excess central is 5.8 months, not 4.6. PF-01: the 0.9 service class row is read by no litho part "
         "in the headline (US repair = service:US 1.0 x reach x (1-r_keep)); neither parts state of this lane reads it (stocked: the parts' "
         "pool x parts.stocked.scale.*; dry: cover at stock.cover_months's low and bite 1 on the items part:light_src_us / part:light_src_jp "
         "by name, so JP's missing eff key does not matter)",
         source="the lead's message of 6 Dec"),
    dict(item="reconcile", name="lane parts215 (PARTS215_COVER.csv, restructure/parts215 141f8531)",
         value="cover_scale stage_optics 1.31 (15.7 months; upper 2.06), gen_spares 1.19 (14.3; upper 1.66), light_src 1.0 (1.19)",
         source="parts215 used Comtrade / Eurostat rows it could not match to a manifest; this lane's NL-reported Comtrade figures are "
         "checked against main's capture (rows 'check'). On a 12-month central pool, parts215's 1.19-1.31 = +2.3 to +3.7 months, inside "
         "this lane's range; its uppers (+7.9 to +12.7) at or above this lane's high."),
    dict(item="result", name="parts.stocked.scale.stage_optics / gen_spares (the derivation, methods:computed)",
         value="growth %.4f (half case), extra %.2f months, scale 1 + extra / 12 = %.2f" % (
             G["half the cumulative NL tool-export growth"],
             got / (rate * G["half the cumulative NL tool-export growth"]) - len(win),
             round(1 + (got / (rate * G["half the cumulative NL tool-export growth"]) - len(win)) / 12, 2)),
         source="evidence/tables/derivations.csv (equal shares; the same Comtrade inputs). The state parts_stocked is the leakage pin; "
                "this scale alone moves the paired median by 0.000 (D-RS-FADE-06k)"),
    dict(item="result", name="implied extra cover, months of the litho parts flow", value=f"{min(mos)} to {max(mos)}",
         source="excess (Sep 2025 - Sep 2026 minus the Jan 2024 - Aug 2025 run-rate x growth) / monthly run-rate x growth; see rows"),
    dict(item="result", name="US / JP light-source parts (GACC by origin, Jan-Oct 2026 vs 2025)", value=f"JP {jp:+.1%}, US {us:+.1%}, NL {nl:+.1%}",
         source="GACC 84869099 (FADE-216-G*): JP and US grow no faster than the installed base; at flat growth JP's +%.0f%% would add "
                "about %.1f months of the JP flow (the high end); Cymer (US) parts are squeezed" % (100 * jp, 12 * jp)),
    dict(item="compare", name="stock.cover_months x cover_scale", value="3|12|24 months x cover_scale (litho.light_src 0.1|1|3)",
         source="the central 12 months plus the implied extra %s to %s months = %.1f to %.1f months; the old placeholder 24 sat at "
                "or above the high end (no longer read, D-RS-FADE-06e); parts_stocked's stockpile sub-leg uses this lane's computed scale 1.26 "
                "(15.1 months at the central), inside this range; parts215's 1.19 / 1.31 are no longer used" % (min(mos), max(mos), 12 + min(mos), 12 + max(mos))),
]
OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "STOCKPILE_ARITHMETIC.csv", "w", newline="", encoding="utf-8") as f:
    keys = []
    for r in arith + out + summary:
        keys += [k for k in r if k not in keys]
    w = csv.DictWriter(f, keys)
    w.writeheader()
    w.writerows(arith + out + summary)
add("comtrade_nl_x_M2026_both.json", claim_id="FADE-216-D01", quantity="Implied extra months of scanner spare-part cover from the 2025-26 rise "
    "in Dutch-reported parts exports to China (range)", item="implied stockpile cover (derivation)", low=min(mos_old), high=max(mos_old), unit="month",
    uncertainty_type="range (assumptions stated)", as_of="2026-09", source_title="Lane FADEREACH derivation on FADE-216-P*/T*/PM*/G*",
    url="", date="2026-12-06", quote='"cmdCode":"848690"', source_type="derivation", grade="D", provenance="independent",
    depends_on=";".join(r["claim_id"] for r in rows if r["claim_id"].startswith(("FADE-216-P", "FADE-216-T"))),
    derivation="excess = sum(Sep 2025..Sep 2026) - run-rate(Jan 2024..Aug 2025) x growth x 13; months = share_ex x excess / (share_run x "
    "run-rate x growth); growth 1.0 to cumulative NL tool exports since 2021 (end-Mar 2026 / end-2024); shares as in "
    "STOCKPILE_ARITHMETIC.csv", notes=NOTE + "D: two stated assumptions (installed-base growth, litho share). Report only; "
    "parts.stocked.cover_months stays lane parts215's value.")
rows[-1]["url"] = ""
c1 = dict(rows[-1], claim_id="FADE-216-D01-c1", low=min(mos), high=max(mos), supersedes="FADE-216-D01",
          derivation=rows[-1]["derivation"].replace("(end-Mar 2026 / end-2024)", "(end-2025 / end-2024, as parts.stocked.scale.*'s derivation)"),
          notes=rows[-1]["notes"].replace("parts.stocked.cover_months stays lane parts215's value.", "parts.stocked.cover_months is no longer read.")
          + " Supersedes FADE-216-D01 (D-RS-FADE-06k): the cumulative tool base at end-2025, not end-Mar 2026, as the derivation of "
          "parts.stocked.scale.*; the range's low moves %s -> %s months." % (min(mos_old), min(mos)))
DST.mkdir(parents=True, exist_ok=True)
for f in sorted(copied):
    shutil.copy2(SRC / f, DST / f)
for f in sorted(SRC.glob("manifest*.csv")):
    shutil.copy2(f, DST / f.name)
with open(ROOT / "research/FADEEV2/claims_fadeev2_216.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, COLS)
    w.writeheader()
    w.writerows(rows)
with open(ROOT / "research/FADEEV2/claims_fadeev2_216_c1.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, COLS)
    w.writeheader()
    w.writerow(c1)
print(len(rows), "rows;", sum(1 for r in arith if not r["ok"]), "lead-figure mismatches;", "extra cover months", min(mos), "to", max(mos))
for r in arith:
    if not r["ok"]:
        print("  MISMATCH", r)
