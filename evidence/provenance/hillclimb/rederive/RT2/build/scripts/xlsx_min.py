"""Minimal .xlsx reader (stdlib only): yields rows of the first sheet as lists of strings."""
import zipfile, re
import xml.etree.ElementTree as ET
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}

def col_index(ref: str) -> int:
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1

def rows(path: str, sheet: str = "xl/worksheets/sheet1.xml"):
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.parse(z.open("xl/sharedStrings.xml")).getroot().findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    for _, el in ET.iterparse(z.open(sheet)):
        if el.tag == "{%s}row" % NS["m"]:
            out = []
            for c in el.findall("m:c", NS):
                i = col_index(c.get("r"))
                v = c.find("m:v", NS)
                if v is None:
                    is_ = c.find("m:is", NS)
                    val = "".join(t.text or "" for t in is_.iter("{%s}t" % NS["m"])) if is_ is not None else ""
                else:
                    val = shared[int(v.text)] if c.get("t") == "s" else v.text
                while len(out) < i:
                    out.append("")
                out.append(val)
            yield out
            el.clear()
