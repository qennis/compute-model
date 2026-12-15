"""Load every cached Comtrade tariff-line response into the tidy schema (no network)."""
from __future__ import annotations

import json

import pandas as pd

from common import RAW
from pull import tidy


def load_cached() -> pd.DataFrame:
    frames = []
    for f in sorted((RAW / "comtrade_tl").glob("*.json")):
        try:
            rows = json.loads(f.read_text()).get("data") or []
        except json.JSONDecodeError:
            continue
        if rows:
            frames.append(pd.DataFrame(rows))
    raw = pd.concat(frames, ignore_index=True).drop_duplicates()
    return tidy(raw)
