"""
Q2 yield-versus-drift model (MATCH Act analysis, ChinaTalk).

What it computes
----------------
Die yield of a lithography-critical die as a function of *added* scanner error
(after the fab's own correction loops), per node, with Monte Carlo bands.

    Y_die = Y_base * Y_overlay * Y_window

Y_overlay  (edge-placement / overlay term; CTS Appendix C form, generalised)
    Y_overlay = (1 - P_ref) ** m,     m = sqrt(A/A0) * L/L0          (CTS p.77)
    P_ref     = P( |o| + |c|/2 > W )  per reference die (A0=100 mm2, L0=14 passes)
      o : die-level 2-D overlay error, Rayleigh with sigma = O_eff/3 per axis
      c : die-level added CD error (Gaussian, 3 sigma = dCD); an edge moves by c/2
      W : effective overlay window of the reference die = S * sqrt(kappa/4.5)
    With c = 0 this is exactly CTS's  P = exp(-kappa (S/O)^2):  kappa(S/O)^2 = W^2/(2 (O/3)^2)
    when W = S*sqrt(kappa/4.5).  kappa = 4.6 (CTS fit to ASML 2014) means the window is
    the node's on-product-overlay spec S, with O read as a 3-sigma value (claim Q2-D-001).
    Added overlay dOV (3-sigma-equivalent nm) enters as
        RSS     : O_eff = sqrt(O^2 + dOV^2)   (drift that looks random die-to-die; default)
        linear  : O_eff = O + dOV             (uncorrected systematic error; bound)

Y_window  (focus-dose process window: CD, focus, dose; replaces CTS's constant Y_residual)
    Per reference die the patterning passes if (f/F)^2 + (d/E)^2 <= 1   (elliptical window)
      F = DOF/2 (usable DOF at ~5% EL), E = half the max exposure latitude (%),
      f ~ N(0, sigma_f) die-level focus error, d ~ N(0, sigma_d) dose-equivalent CD error (%).
    sigma_d = sqrt( (d0/3)^2 + (dCD/(3 s_dose))^2 ),  sigma_f = sqrt( sigma_f0^2 + (dF/3)^2 )
    sigma_f0 = f0_3s/3 is today's total die-level focus error (leveling + lens image-plane
    deviation + stability; XT:1900i measured values, claim Q2-1-026).  The implied loss at zero
    added error (P50 0-2%; up to ~4% at the low-DOF P10 for 7nm/N+2 and ~30% for N+3, which
    flags the low DOF tail as pessimistic) is reported against CTS's Y_residual (1-3%) as a check
    (calibrate_focus() gives the alternative reading in which all of CTS's residual loss is
    the focus-dose window; run_curves.py reports it as the "tight-window" variant).
    Y_window = (1 - P_pw) ** m  (same critical-exposure count and area scaling as overlay).

Y_base = Y_line * Y_nonpatterning * Y_random (CTS Tables 10, 12 and p.73); it does not depend
on drift and cancels in the relative curves.

Relative yield Y(d)/Y(0) is what the main MATCH model needs; absolute yields are for the
CTS reproduction and the SMIC/CXMT operating point.

Every input is (P10, P50, P90) with claim_ids (research/Q2/claims.csv).  Sampling follows CTS:
two-piece log-normal for positive quantities, two-piece logit for fractions, piecewise-linear
when the low end is 0.
"""
import numpy as np
from scipy.special import ndtr, ndtri

# =====================================================================================
# ASSUMPTIONS  (low=P10, central=P50, high=P90; unit; claim_ids; grade)
# =====================================================================================
REF = dict(A0=100.0, L0=14.0)  # CTS p.77, ASML 2014 investor day (Q2-C-006, Q2-1-025)

COMMON = {
    # CTS fit kappa=4.6 (Q2-C-006). With m=1 (the slide's own 100 mm2 / 14 passes) both ASML points
    # give ~4.6; with m free, reading "<1%" as 0.5-1% gives 4.5-6.9 (Q2-D-001). Sampled 4.5/4.6/5.5.
    "kappa":   (4.5, 4.6, 5.5,  "-",    "Q2-C-006;Q2-1-025;Q2-D-001", "C", "pos"),
    # Max exposure latitude 10-12% (ArFi DP, 22nm node) -> half-EL E (Q2-1-030)
    "E_half":  (4.0, 5.0, 6.0,  "%",    "Q2-1-030", "C", "pos"),
    # Dose sensitivity 0.70-0.94 nm CD per % dose (Q2-1-030)
    "s_dose":  (0.70, 0.82, 0.94, "nm/%", "Q2-1-030", "A", "pos"),
    # Today's die-level dose-equivalent CD error, 3 sigma: global CDU 1.1-2 nm / s_dose
    # (XT:1900i 1.1 nm intrafield, Q2-1-027; NXT:1950i CDU <1 nm, Q2-3-020; DP contacts 3-6 nm, Q2-1-032)
    "d0_3s":   (1.2, 2.0, 3.0,  "%",    "Q2-1-027;Q2-3-020;Q2-1-032;Q2-D-010", "C", "pos"),
    # Today's total die-level focus error, 3 sigma: XT:1900i full-wafer focus 23 nm, lens IPD 11 nm,
    # 3-day stability <13 nm -> RSS ~29 nm (Q2-1-026); NXT-era tools better (low end, unsourced);
    # product topography adds (high end, unsourced)
    "f0_3s":   (20.0, 29.0, 40.0, "nm", "Q2-1-026;Q2-D-009", "C", "pos"),
    # Non-overlay patterning yield today (CTS Y_residual): consistency check / tight-window variant
    "Y_res":   (0.97, 0.98, 0.99, "-",  "Q2-C-008", "C", "frac"),
}

NODES = {
    "28nm": {
        "label": "28nm (mature comparison)",
        "A":   (500, 500, 500, "mm2", "Q2-C-006", "C", "fixed"),
        "S":   (5.75, 6.5, 8.0, "nm", "Q2-1-041;Q2-1-021;Q2-1-012", "C", "pos"),
        "O":   (3.0, 3.25, 3.5, "nm", "Q2-1-041;W1-144;Q2-D-007", "C", "pos"),
        "L":   (8, 10, 15, "exposures", "Q2-2-030", "C", "pos"),
        "DOF": (110, 140, 180, "nm", "Q2-D-008", "D", "pos"),
        "Y_line": (0.95, 0.98, 0.99, "-", "Q2-C-001", "C", "frac"),
        "Y_nonpat": (0.88, 0.94, 0.99, "-", "Q2-C-002", "C", "frac"),
        "Y_random": (0.80, 0.86, 0.89, "-", "Q2-C-003", "C", "frac"),
        # bottom-up EPE cross-check (W_bu = M - z_N*sigma_loc - CDg/2)
        "M_bu": (20.0, 22.5, 25.0, "nm", "Q2-2-042;Q2-1-006", "C", "pos"),
    },
    "16/14nm": {
        "label": "16/14nm",
        "A":   (500, 500, 500, "mm2", "Q2-C-006", "C", "fixed"),
        "S":   (3.75, 4.25, 5.0, "nm", "Q2-1-041;Q2-1-021;Q2-1-012", "C", "pos"),
        "O":   (3.0, 3.25, 3.5, "nm", "Q2-1-041;W1-144;Q2-D-007", "C", "pos"),
        "L":   (16, 18, 22, "exposures", "Q2-2-030", "C", "pos"),
        "DOF": (90, 110, 130, "nm", "Q2-1-031;Q2-D-008", "C", "pos"),
        "Y_line": (0.93, 0.97, 0.99, "-", "Q2-C-001", "C", "frac"),
        "Y_nonpat": (0.88, 0.94, 0.99, "-", "Q2-C-002", "C", "frac"),
        "Y_random": (0.74, 0.82, 0.85, "-", "Q2-C-003", "C", "frac"),
        "M_bu": (14.0, 16.0, 18.0, "nm", "Q2-2-042;Q2-1-006", "C", "pos"),
    },
    "7nm generic": {
        "label": "7nm-class, generic (TSMC N7 on DUV; NXT:1980i)",
        "A":   (500, 500, 500, "mm2", "Q2-C-006", "C", "fixed"),
        # ASML 2.5 (Q2-1-021), CTS 3.0 (Q2-1-041), IRDS 3.6 (Q2-1-033); KLA 2-3.5 (Q2-1-010)
        "S":   (2.5, 3.0, 3.6, "nm", "Q2-1-021;Q2-1-041;Q2-1-033;Q2-1-010", "B", "pos"),
        "O":   (3.0, 3.25, 3.5, "nm", "Q2-1-041;W1-144", "C", "pos"),
        "L":   (32, 38, 45, "exposures", "Q2-2-030;Q2-1-022", "C", "pos"),
        "DOF": (65, 78, 90, "nm", "Q2-3-006;Q2-D-008", "C", "pos"),
        "Y_line": (0.93, 0.97, 0.99, "-", "Q2-C-001", "C", "frac"),
        "Y_nonpat": (0.88, 0.94, 0.99, "-", "Q2-C-002", "C", "frac"),
        "Y_random": (0.69, 0.77, 0.82, "-", "Q2-C-003", "C", "frac"),
        "M_bu": (9.0, 10.0, 11.0, "nm", "Q2-2-042;Q2-2-034", "C", "pos"),
    },
    "SMIC N+2": {
        "label": "SMIC N+2 (7nm-class; Ascend 910B/C)",
        "A":   (500, 500, 500, "mm2", "Q2-C-006", "C", "fixed"),
        # generic-7nm spec scaled by tightest pitch (M1/M2 ~42 nm vs 40; CGP ~63 vs 57)
        "S":   (2.5, 3.1, 3.8, "nm", "Q2-D-003;Q2-2-003;Q2-2-004;Q2-2-005;Q2-2-006", "C", "pos"),
        # SMIC Shanghai: ~24 NXT:1980i + 7 NXT:2050i (B14); 1980Di MMO 2.5 (W1-144), 2100i 1.3 (W1-147)
        "O":   (2.0, 2.75, 3.5, "nm", "Q2-D-007;W1-144;W1-147;Q2-1-041", "C", "pos"),
        "L":   (32, 38, 45, "exposures", "Q2-2-030;Q2-2-036", "C", "pos"),
        "DOF": (65, 78, 90, "nm", "Q2-3-006;Q2-D-008", "C", "pos"),
        "Y_line": (0.93, 0.97, 0.99, "-", "Q2-C-001", "C", "frac"),
        "Y_nonpat": (0.88, 0.94, 0.99, "-", "Q2-C-002", "C", "frac"),
        "Y_random": (0.69, 0.77, 0.82, "-", "Q2-C-003", "C", "frac"),
        "M_bu": (9.5, 10.5, 11.0, "nm", "Q2-2-042;Q2-D-002", "C", "pos"),
    },
    "SMIC N+3": {
        "label": "SMIC N+3 (5nm-class; Kirin 9030)",
        "A":   (500, 500, 500, "mm2", "Q2-C-006", "C", "fixed"),
        # generic-7nm spec x 32.5/40 (SAQP M0 at 32.5 nm; Q2-2-003)
        "S":   (2.0, 2.5, 3.0, "nm", "Q2-D-004;Q2-2-003;Q2-1-033", "C", "pos"),
        "O":   (2.0, 2.75, 3.5, "nm", "Q2-D-007;W1-144;W1-147", "C", "pos"),
        "L":   (38, 46, 55, "exposures", "Q2-D-006;Q2-2-008;Q2-2-036", "D", "pos"),
        "DOF": (45, 60, 80, "nm", "Q2-D-008;Q2-1-028", "D", "pos"),
        "Y_line": (0.93, 0.97, 0.99, "-", "Q2-C-001", "C", "frac"),
        "Y_nonpat": (0.88, 0.94, 0.99, "-", "Q2-C-002", "C", "frac"),
        "Y_random": (0.65, 0.74, 0.80, "-", "Q2-C-003;Q2-D-006", "D", "frac"),
        "M_bu": (7.5, 8.1, 9.0, "nm", "Q2-2-042;Q2-2-003", "C", "pos"),
    },
    "CXMT G4": {
        "label": "CXMT G4 DRAM (16nm-class, D1z; HBM die)",
        "A":   (100, 100, 100, "mm2", "Q2-C-010", "C", "fixed"),
        # ASML D1xH 4 nm (Q2-1-024); IRDS DRAM 3.4-3.6 (Q2-1-034); ITRS 0.2 x hp -> 3.2 (Q2-1-038); KLA 2-3 (Q2-3-022)
        "S":   (2.5, 3.3, 4.0, "nm", "Q2-D-005;Q2-1-024;Q2-1-034;Q2-1-038;Q2-3-022", "C", "pos"),
        # CXMT: mostly NXT:1980i, one or two 2050i (B14)
        "O":   (2.5, 3.25, 3.75, "nm", "Q2-D-007;W1-144", "C", "pos"),
        "L":   (9, 11, 16, "exposures", "Q2-D-006;Q2-1-024;Q2-C-010", "D", "pos"),
        "DOF": (50, 70, 90, "nm", "Q2-D-008", "D", "pos"),
        # DRAM: CTS leading-fab frontend die yield (incl. repair), not the logic product
        "Y_line": (1.0, 1.0, 1.0, "-", "Q2-C-010", "C", "fixed"),
        "Y_nonpat": (1.0, 1.0, 1.0, "-", "Q2-C-010", "C", "fixed"),
        "Y_random": (0.90, 0.95, 0.99, "-", "Q2-C-010", "C", "frac"),
        "M_bu": (7.0, 7.5, 8.0, "nm", "Q2-2-042;Q2-2-011", "C", "pos"),
    },
}

# Bottom-up EPE cross-check inputs (all nodes)
BOTTOM_UP = {
    # local (per-feature) edge sigma, 1 sigma: Mack Table 1 0.4-0.9 (EUV 5nm example, Q2-1-004);
    # IRDS metal LWR 2.7 nm 3 sigma -> ~0.9 nm 1 sigma per width (Q2-1-035)
    "sigma_loc": (0.6, 0.9, 1.3, "nm", "Q2-1-004;Q2-1-035", "C", "pos"),
    # features at risk per critical layer per die: 1e8 worst-case vias (Q2-1-008) to
    # >40e9 vias per die over ~8 via layers (Q2-1-019)
    "N_feat": (1e8, 1e9, 5e9, "features", "Q2-1-008;Q2-1-019", "C", "pos"),
    # global (die-level) CD error, 3 sigma: 1.1 nm (Q2-1-027) to 2.7 nm IRDS metal CD control (Q2-1-035)
    "CDg_3s": (1.1, 2.0, 2.7, "nm", "Q2-1-027;Q2-1-035", "C", "pos"),
}

# Grids of added error (3-sigma-equivalent, after the fab's own correction loops)
GRID = {
    "overlay": np.linspace(0, 20, 201),    # nm
    "focus":   np.linspace(0, 400, 201),   # nm
    "cd":      np.linspace(0, 20, 201),    # nm (die-level CD shift, 3 sigma)
}

# =====================================================================================
# Sampling
# =====================================================================================
def sample(spec, n, rng, u=None):
    lo, mid, hi, unit, claims, grade, kind = spec
    if u is None:
        u = rng.random(n)
    z = ndtri(np.clip(u, 1e-9, 1 - 1e-9))
    k = 1.2815515655446004  # z of P90
    if kind == "fixed" or lo == hi == mid:
        return np.full(n, float(mid))
    if kind == "pos" and lo > 0:
        s_lo, s_hi = np.log(mid / lo) / k, np.log(hi / mid) / k
        return mid * np.exp(np.where(z < 0, z * s_lo, z * s_hi))
    if kind == "frac":
        lg = lambda p: np.log(p / (1 - p))
        a, b, c = lg(lo), lg(mid), lg(hi)
        x = b + np.where(z < 0, z * (b - a) / k, z * (c - b) / k)
        return 1 / (1 + np.exp(-x))
    # piecewise linear through (0,lo) (0.1,lo) (0.5,mid) (0.9,hi) (1,1.5*hi)
    xp = [0, 0.1, 0.5, 0.9, 1.0]
    fp = [lo, lo, mid, hi, 1.5 * hi]
    return np.interp(u, xp, fp)


def draw_node(node, n, rng):
    p = {k: sample(v, n, rng) for k, v in COMMON.items()}
    p["sig_f0"] = p["f0_3s"] / 3
    for k, v in NODES[node].items():
        if k != "label":
            p[k] = sample(v, n, rng)
    for k, v in BOTTOM_UP.items():
        p[k] = sample(v, n, rng)
    return p

# =====================================================================================
# Physics
# =====================================================================================
GH_X, GH_W = np.polynomial.hermite_e.hermegauss(40)   # probabilists' Gauss-Hermite
GH_W = GH_W / GH_W.sum()


def window_W(p):
    """Effective overlay window of the reference die (nm)."""
    return p["S"] * np.sqrt(p["kappa"] / 4.5)


def P_overlay_ref(W, O_eff, dCD):
    """P(|o| + |c|/2 > W): o Rayleigh(sigma=O_eff/3), c ~ N(0, dCD/3)."""
    sig_o = O_eff / 3.0
    if np.all(dCD == 0):
        return np.exp(-W**2 / (2 * sig_o**2))
    c = np.abs(GH_X[:, None] * (dCD / 3.0)[None, :])          # (nodes, draws)
    Weff = np.clip(W[None, :] - c / 2.0, 0, None)
    return (GH_W[:, None] * np.exp(-Weff**2 / (2 * sig_o[None, :]**2))).sum(0)


def P_window_ref(F, E, sig_f, sig_d):
    """P((f/F)^2 + (d/E)^2 > 1) for independent Gaussian f, d."""
    d = GH_X[:, None] * sig_d[None, :]
    inside = np.clip(1 - (d / E[None, :])**2, 0, None)
    half = F[None, :] * np.sqrt(inside)
    pass_f = 1 - 2 * ndtr(-half / sig_f[None, :])
    return 1 - (GH_W[:, None] * pass_f).sum(0)


def m_exponent(p):
    return np.sqrt(p["A"] / REF["A0"]) * p["L"] / REF["L0"]


def calibrate_focus(p):
    """Solve sigma_f0 per draw so that Y_window(0) = Y_res (bisection, vectorised)."""
    m = m_exponent(p)
    target = 1 - p["Y_res"] ** (1 / m)          # P_pw per reference die
    F, E = p["DOF"] / 2, p["E_half"]
    sig_d = p["d0_3s"] / 3
    lo, hi = np.full_like(F, 1e-3), F.copy()
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        too_high = P_window_ref(F, E, mid, sig_d) > target
        hi = np.where(too_high, mid, hi)
        lo = np.where(too_high, lo, mid)
    p["sig_f0"] = 0.5 * (lo + hi)
    # flag draws where dose alone already exceeds the target (focus budget ~0)
    p["calib_floor"] = P_window_ref(F, E, np.full_like(F, 1e-3), sig_d) > target
    return p


def yield_components(p, dOV=0.0, dF=0.0, dCD=0.0, overlay_mode="rss"):
    n = len(p["S"])
    dOV, dF, dCD = (np.broadcast_to(np.asarray(x, float), (n,)) for x in (dOV, dF, dCD))
    m = m_exponent(p)
    O_eff = np.sqrt(p["O"]**2 + dOV**2) if overlay_mode == "rss" else p["O"] + dOV
    Y_ov = (1 - P_overlay_ref(window_W(p), O_eff, dCD)) ** m
    sig_f = np.sqrt(p["sig_f0"]**2 + (dF / 3)**2)
    sig_d = np.sqrt((p["d0_3s"] / 3)**2 + (dCD / (3 * p["s_dose"]))**2)
    Y_pw = (1 - P_window_ref(p["DOF"] / 2, p["E_half"], sig_f, sig_d)) ** m
    Y_base = p["Y_line"] * p["Y_nonpat"] * p["Y_random"]
    return Y_base, Y_ov, Y_pw


def die_yield(p, **kw):
    b, o, w = yield_components(p, **kw)
    return b * o * w


def bottom_up_window(p):
    """W_bu = M - z_N*sigma_loc - CDg/2 (edge-placement budget left for overlay)."""
    zN = ndtri(1 - 1 / p["N_feat"])
    return p["M_bu"] - zN * p["sigma_loc"] - p["CDg_3s"] / 2


def crossing(x, y, level=0.5):
    """First x where y falls below level (per draw); NaN if never on the grid."""
    below = y < level
    idx = np.argmax(below, axis=0)
    ok = below.any(axis=0)
    i0 = np.clip(idx - 1, 0, len(x) - 1)
    y0, y1 = y[i0, np.arange(y.shape[1])], y[idx, np.arange(y.shape[1])]
    x0, x1 = x[i0], x[idx]
    t = np.where(y0 != y1, (y0 - level) / (y0 - y1), 0)
    out = x0 + t * (x1 - x0)
    out = np.where(idx == 0, x[0], out)
    return np.where(ok, out, np.inf)


def pct(x, q=(10, 50, 90)):
    """Percentiles that tolerate +inf ('beyond the grid')."""
    return np.percentile(x, q, method="nearest")
