"""Print the extracted text (or save the payload) of an evkit capture. Usage: captext.py C-id [--save path] [--links regex]"""
import sys, re
from pathlib import Path
from pipeline.evkit.capture import Store
from pipeline.evkit.extract import extract
store = Store(Path("evidence/evkit/store"))
cap = store.load(sys.argv[1])
data = store.payload(cap)
if "--save" in sys.argv:
    Path(sys.argv[sys.argv.index("--save")+1]).write_bytes(data); print("saved", len(data)); sys.exit()
if "--links" in sys.argv:
    rx = sys.argv[sys.argv.index("--links")+1]
    for m in sorted(set(re.findall(rb'href="([^"]+)"', data))):
        s = m.decode("utf-8","replace")
        if re.search(rx, s, re.I): print(s)
    sys.exit()
d = extract(data, cap.content_type, cap.final_url)
print("\n".join(s.text for s in d.segments))
