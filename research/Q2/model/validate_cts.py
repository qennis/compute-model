"""
Validation: reproduce CTS Appendix C (Brown & Khan 2026, pp.69-79) Tables 12, 14 and 9
with CTS's own inputs and formulas (this model's overlay term equals CTS's when dCD=0 and
kappa is shared), and fit the ASML 2014 and 2018 overlay-yield data.

CTS inputs (all claim Q2-C-00x, opened by the verifier in sourcing/CTS_DUV_2026.pdf):
  Y_line Table 10; Y_nonpat p.73; Y_random negative binomial alpha=2, A_crit [400,450,475] mm2,
  D0(7nm) [0.05,0.06,0.09] scaled linearly with process length PL (Table 11);
  Y_overlay = (1-exp(-kappa (S/O)^2))^(sqrt(A/100) * L/14), kappa=4.6, A=500;
  OPO 2100i [1.5,1.75,2.0], 1980i [3.0,3.25,3.5]; node S [5.75,6,6.25] / [3.75,4,4.25] / [2.75,3,3.25];
  L Table 13; Y_residual [0.97,0.98,0.99].
"""
import numpy as np
from yield_model import sample, COMMON

rng = np.random.default_rng(7)
N = 100_000
q = lambda lo, mid, hi, kind="pos": sample((lo, mid, hi, "", "", "", kind), N, rng)

shared = dict(A_crit=q(400, 450, 475), D0=q(0.05, 0.06, 0.09), Ynp=q(0.88, 0.94, 0.99, "frac"),
              Yres=q(0.97, 0.98, 0.99, "frac"))
nodes = {
    "28nm":    dict(Yline=q(.95, .98, .99, "frac"), PL=q(45, 50, 60), S=q(5.75, 6.0, 6.25), L=q(8, 10, 15)),
    "16/14nm": dict(Yline=q(.93, .97, .99, "frac"), PL=q(63, 69, 77), S=q(3.75, 4.0, 4.25), L=q(16, 18, 22)),
    "7nm":     dict(Yline=q(.93, .97, .99, "frac"), PL=q(82, 88, 98), S=q(2.75, 3.0, 3.25), L=q(32, 38, 45)),
}
tools = {"NXT:2100i": q(1.5, 1.75, 2.0), "NXT:1980i": q(3.0, 3.25, 3.5)}
CTS_T14 = {("NXT:2100i", "7nm"): (100, 100, 100), ("NXT:1980i", "16/14nm"): (99, 100, 100),
           ("NXT:1980i", "7nm"): (77, 89, 96), ("NXT:1980i", "28nm"): (100, 100, 100)}
CTS_T9 = {("NXT:2100i", "28nm"): (69, 77, 82), ("NXT:2100i", "16/14nm"): (64, 72, 78),
          ("NXT:2100i", "7nm"): (59, 68, 75), ("NXT:1980i", "28nm"): (69, 77, 82),
          ("NXT:1980i", "16/14nm"): (64, 72, 78), ("NXT:1980i", "7nm"): (49, 60, 68)}
CTS_T12 = {"28nm": (80, 86, 89), "16/14nm": (74, 82, 85), "7nm": (69, 77, 82)}

pct = lambda x: tuple(np.round(100 * np.percentile(x, [10, 50, 90])).astype(int))
rows = []
D0_7_PL = 88.0
for nd, v in nodes.items():
    D0 = shared["D0"] * v["PL"] / D0_7_PL
    Yr = (1 + shared["A_crit"] / 100 * D0 / 2) ** -2
    rows.append(("Y_random", "NXT:1980i/2100i", nd, pct(Yr), CTS_T12[nd]))
    for t, O in tools.items():
        m = np.sqrt(500 / 100) * v["L"] / 14
        Yov = (1 - np.exp(-4.6 * (v["S"] / O) ** 2)) ** m
        Y = v["Yline"] * shared["Ynp"] * Yr * Yov * shared["Yres"]
        rows.append(("Y_overlay", t, nd, pct(Yov), CTS_T14.get((t, nd), "")))
        rows.append(("Y_total", t, nd, pct(Y), CTS_T9[(t, nd)]))

# Table output, then the ASML 2018 and 2014 fits
lines = ["quantity,tool,node,this_P10,this_P50,this_P90,CTS_P10,CTS_P50,CTS_P90"]
for r in rows:
    c = r[4] if r[4] else ("", "", "")
    lines.append(",".join(map(str, [r[0], r[1], r[2], *r[3], *c])))

# ASML 2018 investor day (Q2-1-013): after-etch OPO 5.35/3.26/2.1 nm -> 61/90/98% good die.
from scipy.optimize import least_squares
Oa, Ya = np.array([5.35, 3.26, 2.1]), np.array([0.61, 0.90, 0.98])
f = lambda p: p[1] * np.log(1 - np.exp(-p[0] / Oa**2)) - np.log(Ya)
fit = least_squares(f, [30, 1], bounds=([0.1, 0.01], [1e3, 1e3]))
a, mm = fit.x
pred = np.exp(mm * np.log(1 - np.exp(-a / Oa**2)))
# ASML 2014 (Q2-1-025): 20nm, 100 mm2, 14 passes: <1% loss at 5 nm, ~4% at 6 nm.
# m solved freely here; with m fixed at 1 (the slide's own geometry) kappa = -ln(loss5) and
# kappa=4.6 reproduces both points (1.0% and 4.1%).
from scipy.optimize import brentq
kap14 = {}
for loss5 in (0.01, 0.0075, 0.005):
    a14 = brentq(lambda a: np.log(1 - np.exp(-a / 36)) / np.log(1 - np.exp(-a / 25))
                 - np.log(0.96) / np.log(1 - loss5), 1, 400)
    m14 = np.log(1 - loss5) / np.log(1 - np.exp(-a14 / 25))
    kap14[loss5] = (a14 / 25, m14)

if __name__ == "__main__":
    out = "\n".join(lines)
    print(out)
    print("\nASML 2018 3-point fit of Y=(1-exp(-a/O^2))^m: a=%.1f nm^2, m=%.2f, W(=sqrt(a/4.5))=%.2f nm; pred=%s"
          % (a, mm, np.sqrt(a / 4.5), np.round(pred, 3)))
    for k, (kp, m14) in kap14.items():
        print("ASML 2014, loss at 5 nm = %.2f%%: kappa (S=5) = %.2f, m = %.2f" % (100 * k, kp, m14))
    import os
    os.makedirs("../curves", exist_ok=True)
    with open("../curves/validation_cts.csv", "w") as fh:
        fh.write(out + "\n")
        fh.write("\n# ASML 2018 fit: a=%.2f, m=%.3f, W=%.2f nm, predicted good-die %s vs 0.61/0.90/0.98\n"
                 % (a, mm, np.sqrt(a / 4.5), np.round(pred, 3).tolist()))
        for k, (kp, m14) in kap14.items():
            fh.write("# ASML 2014 fit with loss(5nm)=%.4f: kappa=%.3f, m=%.3f\n" % (k, kp, m14))
