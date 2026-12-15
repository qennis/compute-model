"""Chinese master's theses the owner fetched by hand (CNKI/Wanfang, licensed copies): copied into the gitignored raw layer, listed
in raw/manifests/theses.csv, their text extracted for the corpus index, so a claim can cite one by `corpus_sha256`
(pipeline.evidence.ingest), as pipeline.corpus.papers does for the IEEE/SPIE papers.

The PDFs arrive in raw/intake/cnki_manual_<date>/ (gitignored), saved by
the manual search (a Claude-in-Chrome session in the owner's logged-in browser; its log, LOG.md, is in
evidence/provenance/hillclimb/readings/cnki_manual_<date>/). The file name starts with the search's screening grade
(B/C), then author, school + year, title. Each is copied (never moved or edited) to raw/filings/theses/<slug>.pdf; the manifest row
records the SHA-256 of the copy (identical to the original) and the bibliographic fields read by hand from the thesis's own cover,
abstract and acknowledgements (CURATED): school, degree, year, supervisors, the fab or company the thesis is about AS THE THESIS
STATES IT (theses often anonymise: "A公司", "x 公司"; recorded as written, with any evidence of which firm it is, never a guess),
the database it came from, and the campaign query (cnki_theses_2026-10, plan query numbers from LOG.md) it answers.

Text goes to build/corpus_text/theses/<sha256>.txt.gz, extracted with pypdf, the extractor the evidence quote check uses. Some
theses carry a broken font map (pypdf returns shifted code points) or an OCR text layer with recognition errors; the manifest says
so (`text_quality`). A claim can quote only what pypdf returns, so an unreadable thesis is listed (for provenance) but not quotable;
this module never OCRs.

The corpus index (pipeline.corpus.index) lists them as doc_type "thesis", firm_id "theses".

Run:  PYTHONPATH=. nice -n 10 <py> -m pipeline.corpus.theses
"""

from __future__ import annotations

import csv
import gzip
import io
import re
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

from pipeline.corpus.lookup import ROOT, file_sha256

SRC_GLOB = "raw/intake/cnki_manual_*/*.pdf"
DEST = ROOT / "raw" / "filings" / "theses"
TEXT = ROOT / "build" / "corpus_text" / "theses"
MANIFEST = ROOT / "raw" / "manifests" / "theses.csv"
CAMPAIGN = "cnki_theses_2026-10"
FIELDS = [
    "path",
    "sha256",
    "size",
    "origin_path",
    "slug",
    "url",
    "title",
    "title_en",
    "author",
    "school",
    "degree",
    "field",
    "year",
    "supervisor",
    "subject_firm_as_stated",
    "subject_firm_evidence",
    "tools_named",
    "database",
    "database_id",
    "campaign",
    "query_ids",
    "evkit_capture_id",
    "screening_grade",
    "pages",
    "text_quality",
    "added_utc",
    "text_path",
    "text_chars",
    "note",
]

# Read by hand from each thesis (cover page, abstract, acknowledgements); LOG.md for database, id and query.
CURATED: dict[str, dict] = {
    "B_张家锦_复旦2013_深亚微米光刻工艺中套刻优化方法的应用研究.pdf": dict(
        slug="fudan2013_zhang_jiajin_overlay",
        url="https://d.wanfangdata.com.cn/thesis/Y2864647",
        title="深亚微米光刻工艺中套刻优化方法的应用研究",
        title_en="Research on Application of Overlay Optimization Method in Deep Submicron Lithography",
        author="张家锦",
        school="复旦大学 (Fudan University)",
        degree="工程硕士 (MEng, professional)",
        field="集成电路工程",
        year="2013",
        supervisor="张卫 (Prof.); 陈力钧 (senior engineer, enterprise supervisor; acknowledgements)",
        subject_firm_as_stated="not named: 'we' at a fab running 55 nm (55LP) trial production; scanners anonymised as 'A设备', 'B设备', "
        "'A公司的双台设备'; metrology 'A公司的YS测量设备' vs 'KT设备'",
        subject_firm_evidence="the scanner maker is ASML on the thesis's own figure 4.15 (labels TWINSCAN, BaseLiner Server, "
        "YieldStar; the text calls them 'A公司', Baseliner, SBC 'Scanner BaseLiner Constants', YS); the fab itself "
        "is not identified (55 nm logic trial production; a 0.13 um DRAM alignment tree as an example; figure 4.30 "
        "dates the Baseliner test to March-June 2012). No guess made.",
        tools_named="A公司 twin-stage scanner (Baseliner/SBC); A公司 YS metrology; KT overlay metrology",
        database="Wanfang (downloaded); first screened on CNKI",
        database_id="Y2864647",
        query_ids="q147",
        text_quality="OCR text layer (Wanfang scan): readable Chinese with recognition errors in numbers and Latin (e.g. 'lOnm', '3l'); "
        "figure text is fragmentary; quotes must copy the OCR text as stored",
        note="CNKI q147 (套刻 稳定性) found it; CNKI full text not in the Columbia package, downloaded from Wanfang by author search "
        "(LOG.md). A download watermark 'zkq 20160222' is in the text layer.",
    ),
    "B_缪小运_复旦2006_先进光刻系统中焦平面测量与控制的研究.pdf": dict(
        slug="fudan2006_miao_xiaoyun_focal_plane",
        url="",
        title="先进光刻系统中焦平面测量与控制的研究",
        title_en="Research on focal-plane measurement and control in advanced lithography systems",
        author="缪小运",
        school="复旦大学 (Fudan University), 微电子学院",
        degree="硕士 (专业学位, professional)",
        field="电子与通信工程",
        year="2006",
        supervisor="李炳宗 (Prof.); 周平 (ASML, '阿斯麦公司的指导老师'; acknowledgements)",
        subject_firm_as_stated="the author thanks 'ASML公司' colleagues of '阿斯麦台集电技术支持小组' (ASML's technical support group "
        "for '台集电'); experiments on an ASML PAS5500/400D step-and-scan tool",
        subject_firm_evidence="the author works in ASML's field support; '台集电' is not expanded in the thesis (plausibly a TSMC site, "
        "not stated). The customer fab is not named.",
        tools_named="ASML PAS5500/400D (TIS/IQC focal-plane metrology, FOCAL)",
        database="Wanfang",
        database_id="",
        query_ids="q148",
        text_quality="OCR text layer: readable Chinese, recognition errors in numbers, formulas garbled; data tables readable",
        note="Wanfang id not recorded in LOG.md.",
    ),
    "B_张钱_上海交大2016_国产半导体氧化膜刻蚀设备工艺研发与量产应用.pdf": dict(
        slug="sjtu2016_zhang_qian_amec_primo_drie",
        url="",
        title="国产半导体氧化膜刻蚀设备工艺研发与量产应用",
        title_en="Process Development and Massive Production Management of the Dielectric Etch Equipment: AMEC Primo D-RIE",
        author="张钱",
        school="上海交通大学 (Shanghai Jiao Tong University), 微电子学院",
        degree="工程硕士 (MEng, professional)",
        field="集成电路工程",
        year="2016",
        supervisor="王英; 江旻 (associate supervisor); 曾林华 (mentor at the author's company; acknowledgements)",
        subject_firm_as_stated="not named: '我在公司', a foundry running 55 nm logic (passivation and dual-damascene etch) on domestic "
        "AMEC Primo D-RIE tools in volume production",
        subject_firm_evidence="none beyond the above; the thesis names the tool maker (AMEC), not the fab. No guess made.",
        tools_named="AMEC Primo D-RIE (12-inch CCP dielectric etcher); mentions TEL Vigus, Lam Kiyo/Flex/Versys, AMAT Opus, NMC",
        database="Wanfang",
        database_id="",
        query_ids="q155",
        text_quality="born-digital (Word); clean text",
        note="Wanfang id not recorded in LOG.md.",
    ),
    "C_严蓓杰_上海交大2011_半导体晶圆厂备件库存控制方法研究.pdf": dict(
        slug="sjtu2011_yan_beijie_spares_inventory",
        url="",
        title="半导体晶圆厂备件库存控制方法研究",
        title_en="Study on the Spare Part Inventory Management of the Semiconductor Wafer Fabrication",
        author="严蓓杰",
        school="上海交通大学 (Shanghai Jiao Tong University), 机械与动力工程学院",
        degree="工程硕士 (MEng, professional)",
        field="物流工程",
        year="2011",
        supervisor="陈璐 (Dr.); 赵奇 (enterprise supervisor)",
        subject_firm_as_stated="'x 公司' (a wafer fab; case data 2008-2010)",
        subject_firm_evidence="none: the thesis does not name the fab; it lists Shanghai fabs (华虹, Intel, 中芯国际, 台积电, 宏力) only as "
        "industry background. No guess made.",
        tools_named="spares of Applied Materials and Lam Research tools (forecast case)",
        database="Wanfang",
        database_id="",
        query_ids="q160",
        text_quality="born-digital; clean text",
        note="Wanfang id not recorded in LOG.md.",
    ),
    "C_周善洪_上海交大2011_芯片制造业中设备零备件的库存管理研究.pdf": dict(
        slug="sjtu2011_zhou_shanhong_spares_inventory",
        url="",
        title="芯片制造业中设备零备件的库存管理研究",
        title_en="Study of equipment spare-parts inventory management in chip manufacturing",
        author="周善洪",
        school="上海交通大学 (Shanghai Jiao Tong University)",
        degree="工程硕士 (MEng, professional)",
        field="",
        year="2011",
        supervisor="not read (front matter unreadable)",
        subject_firm_as_stated="'A公司', described as a multinational chip maker covering wafer fabrication through packaging and test "
        "(read from a code-point-shifted decode of the text, not quotable)",
        subject_firm_evidence="none. No guess made.",
        tools_named="",
        database="Wanfang",
        database_id="",
        query_ids="q160",
        text_quality="UNREADABLE by pypdf and pdftotext: broken font map (code points shifted, several offsets); not scanned; not quotable; no OCR in this job",
        note="Wanfang id not recorded in LOG.md. Fields read from the file name and LOG.md; degree from the running header.",
    ),
    "C_胥恩浩_东南2024_基于稀疏自注意力机制的离子刻蚀机多任务故障预测系统设计与实现.pdf": dict(
        slug="seu2024_xu_enhao_ion_etcher_prognostics",
        url="",
        title="基于稀疏自注意力机制的离子刻蚀机多任务故障预测系统设计与实现",
        title_en="Design and Implementation of a Multi-Task Prognostics System for Ion Etching Machines Based on Sparse Self-Attention Mechanism",
        author="胥恩浩",
        school="东南大学 (Southeast University), 软件学院",
        degree="电子信息硕士 (professional)",
        field="软件工程",
        year="2024",
        supervisor="刘志昊 (assoc. prof.); 刁海洋 (senior engineer)",
        subject_firm_as_stated="no fab: an anonymised dataset of ion etchers 'M01'-'M10' (4-second state records; faults: backside "
        "cooling pressure low/high, coolant leak)",
        subject_firm_evidence="the dataset's structure matches the PHM Society 2018 Data Challenge ion-mill etch data; the thesis does "
        "not name its source. Not a Chinese fab's production record.",
        tools_named="ion (beam) etchers, anonymised",
        database="Wanfang",
        database_id="",
        query_ids="q155",
        text_quality="pypdf returns mostly garbled text (font map); pdftotext reads it, but the quote check uses pypdf, so not quotable as stored; not scanned",
        note="Wanfang id not recorded in LOG.md.",
    ),
}


# The evkit manual capture of each copy, logged as a 'captured' result of its query in the campaign ledger.
CAPTURES = {
    "fudan2013_zhang_jiajin_overlay": "C-8eb6e24eb74da8b8",
    "fudan2006_miao_xiaoyun_focal_plane": "C-03e917101d05a2a7",
    "sjtu2016_zhang_qian_amec_primo_drie": "C-5655922a8c27a9c0",
    "seu2024_xu_enhao_ion_etcher_prognostics": "C-931dca6dc1aec9a5",
    "sjtu2011_yan_beijie_spares_inventory": "C-d3fdbf516c9e3135",
    "sjtu2011_zhou_shanhong_spares_inventory": "C-d78a8fe92f7ad0b1",
}


def pdf_text(path: Path) -> tuple[str, int]:
    """pypdf's text, as pipeline.evidence.quote_check reads a PDF (pages joined by a line end; form feed here between pages)."""
    from pypdf import PdfReader

    r = PdfReader(io.BytesIO(path.read_bytes()))
    parts = []
    for pg in r.pages:
        try:
            parts.append(pg.extract_text() or "")
        except Exception as exc:  # one bad page must not lose the thesis
            parts.append(f"[page extraction error {type(exc).__name__}]")
    return "\n\f".join(parts), len(r.pages)


def cjk_share(text: str) -> float:
    """Share of common CJK characters among non-space, non-ASCII characters: low for a broken font map."""
    na = [c for c in text if ord(c) > 127 and not c.isspace()]
    return sum(1 for c in na if "一" <= c <= "鿿") / max(1, len(na))


def build() -> int:
    """Copy the fetched theses into the raw layer and write their manifest; returns 1 when a thesis has no CURATED entry."""
    DEST.mkdir(parents=True, exist_ok=True)
    TEXT.mkdir(parents=True, exist_ok=True)
    old = {}
    if MANIFEST.exists():
        with open(MANIFEST, newline="", encoding="utf-8") as fh:
            old = {r["origin_path"]: r for r in csv.DictReader(fh)}
    rows, missing = [], []
    for src in sorted(ROOT.glob(SRC_GLOB)):
        cur = CURATED.get(src.name)
        if cur is None:
            missing.append(src.name)
            continue
        origin = str(src.relative_to(ROOT))
        dst = DEST / f"{cur['slug']}.pdf"
        sha = file_sha256(src)
        if dst.exists() and file_sha256(dst) != sha:
            raise SystemExit(f"{dst} exists with different content; refusing to overwrite (raw layer is immutable)")
        if not dst.exists():
            shutil.copy2(src, dst)
        if file_sha256(dst) != sha:
            raise SystemExit(f"copy of {src} does not hash as the original")
        text, n_pages = pdf_text(dst)
        tpath = TEXT / f"{sha}.txt.gz"
        with gzip.open(tpath, "wt", encoding="utf-8", compresslevel=6) as fh:
            fh.write(text)
        grade = (re.match(r"^([A-D])_", src.name) or [None, ""])[1]
        row = {k: cur.get(k, "") for k in FIELDS}
        row.update(
            path=str(dst.relative_to(ROOT)),
            sha256=sha,
            size=dst.stat().st_size,
            origin_path=origin,
            campaign=CAMPAIGN,
            evkit_capture_id=CAPTURES.get(cur["slug"], ""),
            screening_grade=grade,
            pages=n_pages,
            added_utc=old.get(origin, {}).get("added_utc") or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            text_path=str(tpath.relative_to(ROOT)),
            text_chars=len(text),
        )
        rows.append(row)
        print(f"{src.name}: {n_pages} pp, {len(text)} chars, CJK share {cjk_share(text):.2f}, -> {dst.name}", flush=True)
    with open(MANIFEST, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} thesis/theses in {MANIFEST.relative_to(ROOT)}")
    if missing:
        print("NOT INGESTED (no CURATED entry; read the thesis and add one): " + "; ".join(missing))
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    """Command line for the theses build."""
    return build()


if __name__ == "__main__":
    sys.exit(main())
