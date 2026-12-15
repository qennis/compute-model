"""RT12b: transcribe one row of the IMF WEO 'entire dataset' xlsx (sheet Countries) to UTF-8 text, so the quote checker can read it.

evkit extracts no text from xlsx, so the claims cite a manual-tier capture of this script's output, registered under the xlsx's URL;
the bytes as served are capture C-1cd0191877e4d0dd. Stdlib only (zipfile + ElementTree): no cell is computed or rounded except
that each numeric cell is written twice, as stored (the 17-digit form Excel keeps) and as Python's shortest repr of the same double.

usage: python -I extract_weo_row.py <WEOOct2026all.xlsx> <SERIES_CODE> > out.txt
"""
import hashlib
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def col_idx(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def sheet_path(z, name):
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rid = next(s.attrib[R + "id"] for s in wb.iter(M + "sheet") if s.attrib["name"] == name)
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = next(r.attrib["Target"] for r in rels if r.attrib["Id"] == rid)
    return "xl/" + target.lstrip("/").removeprefix("xl/")


def main():
    path, code = sys.argv[1], sys.argv[2]
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    z = zipfile.ZipFile(path)
    ss = ["".join(t.text or "" for t in si.iter(M + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(M + "si")]
    sp = sheet_path(z, "Countries")
    header, hit = None, None
    with z.open(sp) as f:
        for _ev, el in ET.iterparse(f):
            if el.tag != M + "row":
                continue
            cells = {}
            for c in el.iter(M + "c"):
                v = c.find(M + "v")
                cells[col_idx(c.attrib["r"])] = (ss[int(v.text)] if c.attrib.get("t") == "s" else v.text) if v is not None else ""
            row = [cells.get(i, "") for i in range(max(cells) + 1)] if cells else []
            if header is None:
                header = row
            elif code in row:
                hit = (el.attrib["r"], row)
                break
            el.clear()
    rn, row = hit
    out = [f"Transcription of one row of the IMF World Economic Outlook database, October 2026, entire dataset in Excel",
           f"File: WEOOct2026all.xlsx, sha256 {sha} (evkit capture C-1cd0191877e4d0dd, the bytes as served)",
           f"URL: https://data.imf.org/-/media/iData/External-Storage/Documents/0FA3DC49A04D446E9D69DBEB29979E1C/en/WEOOct2026all.xlsx",
           f"Sheet: Countries ({sp}), spreadsheet row {rn}. Written by extract_weo_row.py (RT12b). This is not the file as served.",
           "", "Metadata cells (column header = cell text):"]
    years = [i for i, h in enumerate(header) if re.fullmatch(r"\d{4}", h)]
    for i, h in enumerate(header):
        if i not in years:
            out.append(f"{h} = {row[i] if i < len(row) else ''}")
    out += ["", "Values (series code, country, indicator, year, value as shortest repr, cell value as stored):"]
    for i in years:
        raw = row[i] if i < len(row) else ""
        short = repr(float(raw)) if raw else ""
        out.append(f"{row[header.index('SERIES_CODE')]}, {row[header.index('COUNTRY')]}, {row[header.index('INDICATOR')]}, "
                   f"year {header[i]}, value {short} (cell value {raw})")
    sys.stdout.write("\n".join(out) + "\n")


main()
