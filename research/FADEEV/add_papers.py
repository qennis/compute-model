"""Lane FADEEV (D-RS-FADE-01 item 3): the licensed / paywalled PDFs Quinn supplied on 6 Dec 2026 (main's notes 205, 207, 208, 209;
$MATCH_COMMS_DIR/inbox/SPIE_*.pdf and Fearing_2006_MIT_Intel_Fab23_PM.pdf) into the private papers corpus, with the helpers of
pipeline.corpus.papers. Each PDF is copied byte-exact to raw/filings/papers/ (gitignored, never committed), its pypdf text to
build/corpus_text/papers/ (gitignored), and one row per PDF is APPENDED to raw/manifests/papers.csv (rows already there are never
rewritten: pipeline.corpus.papers.build() rewrites the manifest from MATCH_papers/, which this worktree does not have).
Metadata (title, authors, venue, year, affiliations) are read by hand from each PDF's first page; no Crossref request is made.
A DOI already in the manifest (another copy of the same paper, different bytes) gets the file name <doi>__q20261206.pdf.
Run from the repository root:  <py> research/FADEEV/add_papers.py"""
import csv
import gzip
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline.corpus.lookup import file_sha256  # noqa: E402
from pipeline.corpus.papers import DEST, FIELDS, MANIFEST, TEXT, pdf_text  # noqa: E402

SRC = Path.home() / "match_comms" / "to_mini"
NOTE = "Lane FADEEV (D-RS-FADE-01): supplied by Quinn on 6 Dec 2026 (to_mini/{f}); metadata read by hand from the first page."
# file -> (doi, title, authors, affiliations, companies, firm_id, venue, year)
P = {
    "SPIE_vanoppen2010.pdf": ("10.1117/12.848200", "Lithographic scanner stability improvements through advanced metrology and control",
                              "Peter Vanoppen; Thomas Theeuwes; Henry Megens; Hugo Cramer; Timon Fliervoet; Martin Ebert; Danu Satriasaputra",
                              "ASML Netherlands B.V., Veldhoven", "ASML", "asml", "Proc. SPIE 7640", "2010"),
    "SPIE_huang2011.pdf": ("10.1117/12.879055", "Overlay and focus stability control for 28-nm nodes on immersion scanners",
                           "Guo-Tsai Huang; Kai-Hsiung Chen; Li-Jui Chen; Tsai-Sheng Gau; Reiner Jungblut; Albert Chen; Ethan Lee; Lester Wang; et al.",
                           "Taiwan Semiconductor Manufacturing Company Ltd; ASML Taiwan Ltd.", "TSMC; ASML", "tsmc", "Proc. SPIE 7971", "2011"),
    "SPIE_busch2010.pdf": ("10.1117/12.848613", "Improving lithographic performance for 32nm",
                           "Jens Busch; Anne Parge; Rolf Seltmann; Heike Scholtz; Bernd Schulz; Uwe Knappe; Matthias Ruhm; Marc Noot; Dieter Woischke; Paul Luehrmann",
                           "GLOBALFOUNDRIES Dresden; ASML", "GlobalFoundries; ASML", "globalfoundries", "Proc. SPIE 7638", "2010"),
    "SPIE_han2013.pdf": ("10.1117/12.2011379", "Advanced overlay stability control with correction per exposure on immersion scanners",
                         "Jinkyu Han; Jinseok Heo; Chan Hwang; Jeongho Yeo", "Samsung Electronics Co., Ltd", "Samsung", "samsung",
                         "Proc. SPIE 8681", "2013"),
    "SPIE_chen2017.pdf": ("10.1117/12.2258125", "Enhanced methodology of focus control and monitoring on scanner tool",
                          "Yen-Jen Chen; Young Ki Kim; Xueli Hao; Juan-Manuel Gomez; Ye Tian; Ferhad Kamalizadeh; Justin K. Hanson",
                          "GLOBALFOUNDRIES; ASML", "GlobalFoundries; ASML", "globalfoundries", "Proc. SPIE 10145", "2017"),
    "SPIE_samudrala2016.pdf": ("10.1117/12.2218162", "Scanner baseliner monitoring and control in high volume manufacturing",
                               "Pavan Samudrala; Woong Jae Chung; Nyan Aung; Lokesh Subramany; Haiyong Gao; Juan-Manuel Gomez",
                               "GLOBALFOUNDRIES, Malta NY", "GlobalFoundries", "globalfoundries", "Proc. SPIE 9778", "2016"),
    "SPIE_wiltshire2011.pdf": ("10.1109/ASMC.2011.5898173", "Advanced overlay control in volume manufacturing",
                               "Timothy Wiltshire; Christopher Ausschnitt; Nelson Felix; Emily Hwang; Michael Pike; Allen Gabor; et al.",
                               "IBM Corporation, Hopewell Junction NY; ASML", "IBM; ASML", "ibm", "ASMC 2011", "2011"),
    "SPIE_1249632.pdf": ("10.1117/12.2658283", "Wafer in process impact simulation caused by lens calibration",
                         "Jae-Doug Yoo; Young-Hoon Song; Jun-Hyung Lee; Ha-Neul Yang", "ASML Korea Co., Ltd (Applications)", "ASML",
                         "asml", "Proc. SPIE 12496", "2023"),
    "SPIE_yasuda2011.pdf": ("10.1117/12.879291", "Stability and calibration of overlay and focus control for a double patterning immersion scanner",
                            "Masahiko Yasuda; Shinji Wakamoto; Hiroto Imagawa; Shinya Takubo; Yuuji Shiba; Takahisa Kikuchi; et al.",
                            "Nikon Corporation", "Nikon", "nikon", "Proc. SPIE 7973", "2011"),
    "SPIE_peng2008.pdf": ("10.1117/12.804616", "CD control enhancement by laser bandwidth stabilization for advanced lithography application",
                          "R. C. Peng; Tony Wu; K. W. Chang; C. P. Yeh; H. H. Liu; H. J. Lee; John Lin; Allen Chang; et al.",
                          "TSMC; Cymer", "TSMC; Cymer (ASML)", "tsmc", "Proc. SPIE 7140", "2008"),
    "SPIE_ho2001.pdf": ("10.1117/12.436722", "Lens-heating-induced focus drift of i-line step and scan: correction and control in a manufacturing environment",
                        "Grace H. Ho; Anthony T. Cheng; Chung-J. Chen; Chin-K. Fang; Meng-C. Li; I-Chung Chang; et al.", "TSMC; ASML",
                        "TSMC; ASML", "tsmc", "Proc. SPIE 4344", "2001"),
    "SPIE_rausa2016.pdf": ("10.1117/12.2219940", "Means to improve light source productivity: from proof of concept to field implementation",
                           "E. Rausa; T. Cacouris; W. Conley; M. Jackson; S. Luo; S. Murthy; G. Rechtsteiner; K. Steiner", "Cymer LLC",
                           "Cymer (ASML)", "asml", "Proc. SPIE 9780", "2016"),
    "SPIE_109610X.pdf": ("10.1117/12.2515667", "Extremely long life excimer laser chamber technology for multi-patterning lithography",
                         "Yasuaki Kiyota; Yosuke Fujimaki; Takashi Itou; Makoto Tanaka; Takeshi Asayama; Akihiko Kurosu; Hiroaki Tsushima; et al.",
                         "Gigaphoton Inc.", "Gigaphoton", "gigaphoton", "Proc. SPIE 10961", "2019"),
    "SPIE_1132713.pdf": ("10.1117/12.2551838", "Approach for light source utilization improvement by extending Preventive Maintenance (PM) cycle along with performance monitoring feature",
                         "Futoshi Sato; Sophia Hu; Toshihiro Oga; Taku Yamazaki", "Gigaphoton Inc.", "Gigaphoton", "gigaphoton",
                         "Proc. SPIE 11327", "2020"),
    "SPIE_116130S.pdf": ("10.1117/12.2583755", "Lithocell availability improvement through light source maintenance cycle improvement and optimization and its availability impact analysis for cutting-edge ArFi light source",
                         "Takehiko Tomonaga; et al.", "Gigaphoton Inc.", "Gigaphoton", "gigaphoton", "Proc. SPIE 11613", "2021"),
    "SPIE_matsumoto2024_poster.pdf": ("10.1117/12.3009846", "Maximizing availability by enhancing operational efficiency and implementing sophisticated maintenance strategies in complex ArFi light source (poster)",
                                      "Shinichi Matsumoto; Satoshi Tanaka; Toshihiro Oga; et al.", "Gigaphoton Inc.", "Gigaphoton",
                                      "gigaphoton", "Proc. SPIE PC12953", "2024"),
    "Fearing_2006_MIT_Intel_Fab23_PM.pdf": ("", "Managing preventative maintenance activities at Intel Corporation",
                                            "Rebecca Cassler Fearing", "MIT (S.M. / MBA thesis, Leaders for Manufacturing); work at Intel Fab 23",
                                            "Intel", "intel", "MIT thesis (DSpace hdl 1721.1/37138)", "2006"),
}


def main() -> None:
    with open(MANIFEST, newline="", encoding="utf-8") as fh:
        old = list(csv.DictReader(fh))
    have_sha = {r["sha256"] for r in old}
    have_doi = {r["doi"].lower() for r in old}
    DEST.mkdir(parents=True, exist_ok=True)
    TEXT.mkdir(parents=True, exist_ok=True)
    new = []
    for f, (doi, title, authors, affs, comps, firm, venue, year) in P.items():
        src = SRC / f
        sha = file_sha256(src)
        if sha in have_sha:
            print(f"{f}: already in the manifest ({sha[:12]})")
            continue
        name = f if not doi else doi.replace("/", "_") + ("__q20261206" if doi.lower() in have_doi else "") + ".pdf"
        dst = DEST / name
        if dst.exists() and file_sha256(dst) != sha:
            raise SystemExit(f"{dst} exists with different content; refusing to overwrite (the raw layer is immutable)")
        if not dst.exists():
            shutil.copy2(src, dst)
        if file_sha256(dst) != sha:
            raise SystemExit(f"copy of {src} does not hash as the original")
        text, n = pdf_text(dst)
        tpath = TEXT / f"{sha}.txt.gz"
        with gzip.open(tpath, "wt", encoding="utf-8", compresslevel=6) as fh:
            fh.write(text)
        url = f"https://doi.org/{doi}" if doi else "https://hdl.handle.net/1721.1/37138"
        new.append(dict(path=str(dst.relative_to(ROOT)), sha256=sha, size=dst.stat().st_size, origin_path=f"$MATCH_COMMS_DIR/inbox/{f}",
                        doi=doi, url=url, title=title, authors=authors, affiliations=affs, companies=comps, firm_id=firm, venue=venue,
                        year=year, publisher="SPIE" if doi.startswith("10.1117") else ("IEEE" if doi else "MIT"), pages=n,
                        metadata_source="pdf (hand-read, lane FADEEV)", added_utc=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        text_path=str(tpath.relative_to(ROOT)), text_chars=len(text),
                        note=NOTE.format(f=f) + (" Another copy of this DOI (different bytes) is already listed." if name.endswith("__q20261206.pdf") else "")))
        print(f"{f} -> {name}: {n} pp, {len(text)} chars, sha {sha[:12]}")
    with open(MANIFEST, "a", newline="", encoding="utf-8") as fh:
        csv.DictWriter(fh, fieldnames=FIELDS).writerows(new)
    print(f"{len(new)} row(s) appended to {MANIFEST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
