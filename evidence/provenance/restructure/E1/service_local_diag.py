"""E1 diagnostic (ad hoc, not cited): does service_local reach the fade, and why is its effect small?
Runs M x TC (phase6) on a few sampled draws, default vs service_local vs diagnostic settings; prints relative months at q=16
and the scanner fade loss on the AI subfleet."""
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(sys.argv[1])
sys.path.insert(0, str(ROOT))
from model import batch, phase2  # noqa: E402
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args  # noqa: E402
from model.scenarios import variant_cfg  # noqa: E402

N = int(sys.argv[2]) if len(sys.argv) > 2 else 20
cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
cfg["params_dir"] = str(ROOT / cfg["params_dir"])
table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
grid = make_grid(cfg["horizon"])
base = variant_cfg(cfg, "default")
sl = variant_cfg(cfg, "service_local")
names, X = sample(table, N, 4242, *sampling_args(base))
P = batch.values_batch(table, names, X)
REC = [k for k in names if k.startswith("svc.scanner.") and k.endswith(".recal")]


def run(c, p):
    out, _ = phase2.series(p, dict(c, phase2=c["phase6"]), grid, [("M", "TC")])
    r = out["M", "TC"]
    return r["relative_installed"][16], r.get("fade_loss_ai", np.full(17, np.nan))[16]


cases = {
    "default (service_local off)": (base, {}),
    "service_local on, rows as drawn": (sl, {}),
    "service_local off, local rows at his view (0.7, lag 1)": (base, {"service.local_cover": 0.7, "service.local_lag_q": 1}),
    "service_local on, local rows at his view (0.7, lag 1)": (sl, {"service.local_cover": 0.7, "service.local_lag_q": 1}),
    "service_local on, his view, and recal=1 (local staff correct every row)": (sl, {"service.local_cover": 0.7, "service.local_lag_q": 1, **{k: 1.0 for k in REC}}),
    "ceiling: cover 1 from the cut, recal=1 (no fade except fade-floor/setup events)": (base, {"service.scanner.cover": 1.0, "service.scanner.cover_max": 1.0, **{k: 1.0 for k in REC}}),
}
res = {k: [] for k in cases}
for i in range(N):
    p0 = batch.draw(P, i)
    for k, (c, ov) in cases.items():
        res[k].append(run(c, dict(p0, **ov)))
d0 = np.array(res["default (service_local off)"])
print(f"N={N} draws, seed 4242, M x TC, q_since_cut=16; relative_installed months; fade_loss_ai = 1 - scanner output multiplier on AI subfleet")
print(f"service_fade={base['model'].get('service_fade')} scanner_table={base['model'].get('scanner_table')} setup_mode={base['model'].get('setup_mode')}")
for k, v in res.items():
    v = np.array(v)
    d = v[:, 0] - d0[:, 0]
    print(f"{k:85s} months p50 {np.median(v[:,0]):6.2f}  diff vs default p50 {np.median(d):6.2f} mean {d.mean():6.2f}  fade_loss_ai p50 {np.nanmedian(v[:,1]):.3f}")
