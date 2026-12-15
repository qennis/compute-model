"""Fade-default states table, seed 1 x 2,000: the fade default (D-RS-FADE-07) and fade_none against the 534c7328 headline,
paired per draw (A_s1.npz, FD_s1.npz), plus the fadedefault and fadereach effect rows (FDS.csv, FRE.csv, not re-derived).
Run in the directory holding the inputs; writes ../FADE_STATES.csv."""

import numpy as np
import pandas as pd

A = np.load("A_s1.npz")
F = np.load("FD_s1.npz")
H = "match_s4281+retal_tc"
N = "match_s4281+retal_tc+fade_none+realloc_none"
LBL = "fade default pending (Quinn's call)"
rows = []


def q(v, p):
    """The p quantile of v."""
    return float(np.quantile(v, p))


for side, k in (("relative", "relative_installed"), ("china", "delay_china_installed"), ("west", "delay_west_installed")):
    for h in (16, 28):
        old = A[f"{H}|{k}"][:, h]
        new = F[f"{H}|{k}"][:, h]
        nf = F[f"{N}|{k}"][:, h]
        nfA = A[f"{N}|{k}"][:, h]
        for state, ref, s, r, what in (
            (
                "fade default (D-RS-FADE-07: reach, F = dose, handling + coupling loop; O the other 15; repair_down on the litho parts clock)",
                "continuous (534c7328 headline)",
                new,
                old,
                "the fade default vs the build headline, same draws",
            ),
            ("no service fade (fade_none) under the fade-default tree", "fade default", nf, new, "the whole fade under the new default (fade total)"),
            ("no service fade (fade_none) on 534c7328", "continuous (534c7328 headline)", nfA, old, "the whole fade under the build default (fade total)"),
        ):
            d = s - r
            rows.append(
                dict(
                    label=LBL,
                    source="this lane: 534c7328 + fadedefault diff (model/ params/ params_resp/ configs/, applied cleanly) ; seed 1 x 2,000",
                    base="534c7328 (+ fadedefault " + "2b8c8827" + " overlay)",
                    pair="M x TC",
                    q=h,
                    side=side,
                    state=state,
                    reference=ref,
                    ref_p50=float(np.median(r)),
                    state_p05=q(s, 0.05),
                    state_p50=float(np.median(s)),
                    state_p95=q(s, 0.95),
                    paired_delta_p50=float(np.median(d)),
                    paired_delta_p05=q(d, 0.05),
                    paired_delta_p95=q(d, 0.95),
                    shift_in_medians=float(np.median(s) - np.median(r)),
                    share_draws_up=float((d > 1e-9).mean()),
                    share_draws_down=float((d < -1e-9).mean()),
                    seed=1,
                    draws=2000,
                    note=what + "; check: fade_none is bit-identical across the two trees (max |diff| %.1e)" % float(np.abs(nf - nfA).max()),
                )
            )
out = pd.DataFrame(rows)
fds = pd.read_csv("FDS.csv")
a = pd.DataFrame(
    dict(
        label=LBL,
        source="branch restructure/fadedefault validation/restructure/fadedefault/FADEDEFAULT_STATES.csv (lane figures, not re-derived)",
        base="different base: " + fds.git.astype(str),
        pair=fds.pair,
        q=fds.q,
        side=fds.side,
        state=fds.state,
        reference=fds.reference,
        ref_p50=fds["reference level p50"],
        state_p05=fds["state level p05"],
        state_p50=fds["state level p50"],
        state_p95=fds["state level p95"],
        paired_delta_p50=fds["paired Δ p50 (median of per-draw differences)"],
        paired_delta_p05=fds["paired Δ p05"],
        paired_delta_p95=fds["paired Δ p95"],
        shift_in_medians=fds["state level p50"] - fds["reference level p50"],
        seed=fds.seed,
        draws=fds.draws,
        note=fds.changed.astype(str) + " | over_threshold: " + fds.over_threshold.astype(str),
    )
)
fre = pd.read_csv("FRE.csv")
b = pd.DataFrame(
    dict(
        label=LBL,
        source="branch restructure/fadedefault validation/restructure/fadereach/FADEREACH_EFFECT.csv (lane FADEREACH, pre-D-RS-FADE-07 tiers; lane figures, not re-derived)",
        base="different base: " + fre.git.astype(str),
        pair=fre.pair,
        q=fre.q,
        side=fre.side,
        state=fre.state,
        reference=fre.reference,
        ref_p50=fre.old_p50,
        state_p05=fre.new_p05,
        state_p50=fre.new_p50,
        state_p95=fre.new_p95,
        paired_delta_p50=fre.paired_diff_p50,
        paired_delta_p05=fre.paired_diff_p05,
        paired_delta_p95=fre.paired_diff_p95,
        shift_in_medians=fre.new_p50 - fre.old_p50,
        seed=fre.seed,
        draws=fre.draws,
        note=fre.changed.astype(str) + " | unit: " + fre.unit.astype(str),
    )
)
pd.concat([out, a, b]).to_csv("../FADE_STATES.csv", index=False, float_format="%.4f")
print(out[["q", "side", "state", "ref_p50", "state_p50", "paired_delta_p50", "paired_delta_p05", "paired_delta_p95", "shift_in_medians"]].round(3).to_string())
