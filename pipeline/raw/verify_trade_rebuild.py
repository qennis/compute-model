"""Which processed trade files reproduce from the raw layer? The rest are marked "processed-only".

Rebuilds trade_data/clean and trade_data/out in a sandbox from a copy-on-write clone of raw/trade, with the trade scripts
patched to a cache-only mode (a cache miss raises instead of calling an API, so no request is made and no key is sent),
then compares every rebuilt file with the committed one. Writes raw/manifests/trade_rebuild.csv.

Usage: python -m pipeline.raw.verify_trade_rebuild [--sandbox DIR]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

CACHE_ONLY = '''
class CacheMiss(RuntimeError):
    pass


def cached_get(source, url, params, **kw):          # sandbox: cache-only (pipeline.raw.verify_trade_rebuild)
    cp = cache_path(source, kw.get("cache_params") if kw.get("cache_params") is not None else {"url": url, **params}, kw.get("ext", "json"))
    if cp.exists():
        t = cp.read_text()
        return None if t == "__NODATA__" else t
    raise CacheMiss(f"{source}: {cp.name}")
'''

STEPS = ["pull", "comext", "hts_desc", "census", "estat", "gacc", "analysis", "mirror"]   # mirror is not in run_all.py


def sha(p: Path) -> str:
    """SHA-256 of a file."""
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    """Rebuild the processed trade files from raw/trade in a sandbox and write which ones reproduce."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--sandbox", default="")
    args = ap.parse_args()
    box = Path(args.sandbox or tempfile.mkdtemp(prefix="trade_rebuild_"))
    (box / "raw").mkdir(parents=True, exist_ok=True)
    if not (box / "raw" / "trade").exists():
        subprocess.run(["cp", "-cR", str(ROOT / "raw" / "trade"), str(box / "raw" / "trade")], check=True)   # APFS clone: no copy
    shutil.copytree(ROOT / "trade_data" / "scripts", box / "trade_data" / "scripts", dirs_exist_ok=True)
    common = box / "trade_data" / "scripts" / "common.py"
    common.write_text(common.read_text() + CACHE_ONLY)
    env = dict(os.environ, COMTRADE_API_KEY="sandbox-no-network", CENSUS_API_KEY="sandbox-no-network", ESTAT_API_KEY="sandbox-no-network",
               HTTPS_PROXY="http://127.0.0.1:9", HTTP_PROXY="http://127.0.0.1:9", MPLBACKEND="Agg")
    log = []
    for step in STEPS:
        cmd = [sys.executable, f"{step}.py"] if step == "mirror" else [sys.executable, "-c", f"import {step}; {step}.main()"]   # mirror.py runs as a script
        r = subprocess.run(cmd, cwd=box / "trade_data" / "scripts", env=env,
                           capture_output=True, text=True, timeout=3600)
        log.append((step, r.returncode, (r.stderr or r.stdout)[-600:]))
        print(step, "exit", r.returncode, (r.stderr.strip().splitlines() or [""])[-1][:200])
    rows = []
    for sub in ("clean", "out"):
        for f in sorted((ROOT / "trade_data" / sub).iterdir()):
            g = box / "trade_data" / sub / f.name
            if not g.exists():
                status = "not rebuilt (processed-only, or its step failed)"
            elif sha(f) == sha(g):
                status = "reproduced byte for byte"
            elif f.suffix == ".csv":
                import pandas as pd
                try:
                    a, b = pd.read_csv(f), pd.read_csv(g)
                    status = "reproduced (same values; formatting differs)" if a.shape == b.shape and a.equals(b) else "rebuilt but different"
                except Exception as e:      # unreadable rebuilt file
                    status = f"rebuilt but unreadable ({type(e).__name__})"
            elif f.suffix == ".parquet":
                import pandas as pd
                status = "reproduced (same values; parquet metadata differs)" if pd.read_parquet(f).equals(pd.read_parquet(g)) else "rebuilt but different"
            else:
                status = "rebuilt; binary differs (charts embed metadata)"
            rows.append(dict(file=f"trade_data/{sub}/{f.name}", status=status))
    out = ROOT / "raw" / "manifests" / "trade_rebuild.csv"
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "status"])
        w.writeheader()
        w.writerows(rows)
    with open(out.with_suffix(".log"), "w") as fh:
        for step, code, tail in log:
            fh.write(f"== {step} exit {code}\n{tail}\n")
    from collections import Counter
    print(Counter(r["status"] for r in rows), "->", out.relative_to(ROOT), "sandbox:", box)


if __name__ == "__main__":
    main()
