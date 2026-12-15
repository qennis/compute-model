#!/usr/bin/env python3
"""R1 Kaplan-Meier time-to-fold (pure python + numpy + matplotlib; no lifelines).

Input : ../r1_episodes.csv   (episodes tagged '[KM in' / '[KM out' at the start of `notes`)
Output: ../r1_survival.csv, ../r1_survival.png ; summary printed to stdout.

Event  = outcome 'fold' (and, in the primary run, 'partial fold').
Censor = 'censored' / 'no fold' at days_observed.
'Strict' variants treat 'partial fold' as censored at its fold date.
Greenwood 95% CI is the plain (linear) Greenwood interval clipped to [0,1].
"""
import csv, math, os, random
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(HERE, '..')
ALLY = {'E26', 'E27', 'E28', 'E29'}

def load():
    rows = []
    for r in csv.DictReader(open(os.path.join(W, 'r1_episodes.csv'))):
        r['km_in'] = r['notes'].startswith('[KM in')
        r['km_tag'] = r['notes'].split(']')[0] + ']'
        r['ally'] = r['episode_id'] in ALLY
        rows.append(r)
    return rows

def tev(r, strict=False):
    """(time, event) or None if not usable."""
    o = r['outcome']
    if o == 'fold' or (o == 'partial fold' and not strict):
        return int(float(r['days_to_fold'])), 1
    if o == 'partial fold' and strict:
        return int(float(r['days_to_fold'])), 0
    if o in ('censored', 'no fold'):
        return int(float(r['days_observed'])), 0
    return None

def km(data):
    """data: list of (t, e). Returns table rows and (t, S, lo, hi) lists."""
    data = sorted(data)
    n = len(data)
    times = sorted({t for t, _ in data})
    S = 1.0; gsum = 0.0; at = n; out = []
    for t in times:
        d = sum(1 for tt, e in data if tt == t and e == 1)
        c = sum(1 for tt, e in data if tt == t and e == 0)
        if d:
            S *= (1 - d / at)
            if at > d:
                gsum += d / (at * (at - d))
            else:
                gsum = float('inf')
        se = S * math.sqrt(gsum) if math.isfinite(gsum) else float('nan')
        lo = max(0.0, S - 1.96 * se) if math.isfinite(se) else float('nan')
        hi = min(1.0, S + 1.96 * se) if math.isfinite(se) else float('nan')
        out.append((t, at, d, c, S, lo, hi))
        at -= d + c
    return out

def quantile_time(tab, q):
    """smallest t with S(t) <= 1-q (q = share having folded); None if not reached."""
    for t, at, d, c, S, lo, hi in tab:
        if S <= 1 - q + 1e-12:
            return t
    return None

def S_at(tab, T):
    s = 1.0
    for t, at, d, c, S, lo, hi in tab:
        if t <= T: s = S
        else: break
    return s

def boot(data, fn, B=4000, seed=7):
    rnd = random.Random(seed); vals = []
    for _ in range(B):
        samp = [data[rnd.randrange(len(data))] for _ in data]
        vals.append(fn(km(samp)))
    return vals

def pct(vals, p):
    v = sorted(x for x in vals if x is not None)
    return v[int(p * (len(v) - 1))] if v else None

def build_groups(rows):
    U = [r for r in rows if r['km_in'] and not r['ally']]
    A = [r for r in rows if r['km_in']]
    G = {}
    G['a_US_all'] = [tev(r) for r in U]
    G['b_all_incl_allies'] = [tev(r) for r in A]
    G['c_statute_like'] = [tev(r) for r in A if r['statute_like'] == 'y']
    heavy = lambda r: r['pressure'] == 'heavy' and r['trigger_type'] in ('retaliation', 'negotiation')
    G['d_heavy_retal_all'] = [tev(r) for r in A if heavy(r)]
    G['d_heavy_retal_US'] = [tev(r) for r in U if heavy(r)]
    # sensitivities
    G['s1_US_strict(partial=censored)'] = [tev(r, True) for r in U]
    G['s2_US_plus_E30'] = [tev(r) for r in U] + [tev(r) for r in rows if r['episode_id'] == 'E30']
    G['s3_US_busan_dedup(-E13,-E23)'] = [tev(r) for r in U if r['episode_id'] not in ('E13', 'E23')]
    G['s4_US_dedup(-E13,-E23,-E31)'] = [tev(r) for r in U if r['episode_id'] not in ('E13', 'E23', 'E31')]
    G['s5_US_no_countermeasure(-E10,-E31)'] = [tev(r) for r in U if r['episode_id'] not in ('E10', 'E31')]
    G['s6_US_moderate_or_heavy'] = [tev(r) for r in U if r['pressure'] != 'light']
    G['s7_all_excl_E27'] = [tev(r) for r in A if r['episode_id'] != 'E27']
    G['s8_US_strict_dedup'] = [tev(r, True) for r in U if r['episode_id'] not in ('E13', 'E23', 'E31')]
    G['s9_US_drop_unobserved_E18,E22,E25'] = [tev(r) for r in U if r['episode_id'] not in ('E18', 'E22', 'E25')]
    return G

def main():
    rows = load()
    G = build_groups(rows)
    tables = {g: km(d) for g, d in G.items()}
    # CSV
    with open(os.path.join(W, 'r1_survival.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['group', 't_days', 'n_at_risk', 'n_folds', 'n_censored', 'S(t)', 'CI_lo', 'CI_hi'])
        for g, tab in tables.items():
            w.writerow([g, 0, len(G[g]), 0, 0, 1.0, 1.0, 1.0])
            for t, at, d, c, S, lo, hi in tab:
                w.writerow([g, t, at, d, c, round(S, 4), '' if math.isnan(lo) else round(lo, 4), '' if math.isnan(hi) else round(hi, 4)])
    # summary
    print('KM time-to-fold, days from trigger. Quantile = days until that share has folded (None = not reached).')
    print('%-38s %3s %3s | %6s %6s %6s | S(90) S(180) S(365) | ever(crude) ever(KM) | max-follow-of-censored' % ('group', 'n', 'ev', 'q25', 'med', 'q75'))
    summ = {}
    for g, d in G.items():
        tab = tables[g]; n = len(d); ev = sum(e for _, e in d)
        q25, q50, q75 = quantile_time(tab, .25), quantile_time(tab, .5), quantile_time(tab, .75)
        Sf = tab[-1][4]
        maxc = max([t for t, e in d if e == 0], default=0)
        print('%-38s %3d %3d | %6s %6s %6s | %.2f  %.2f  %.2f  | %.2f        %.2f      | %d' % (
            g, n, ev, q25, q50, q75, S_at(tab, 90), S_at(tab, 180), S_at(tab, 365), ev / n, 1 - Sf, maxc))
        summ[g] = (n, ev, q25, q50, q75)
    # bootstrap for primary groups
    print('\nBootstrap (4000 resamples, percentile 2.5/97.5):')
    for g in ('a_US_all', 'b_all_incl_allies', 'd_heavy_retal_all'):
        d = G[g]
        med = boot(d, lambda tab: quantile_time(tab, .5))
        ever = boot(d, lambda tab: 1 - tab[-1][4])
        s90 = boot(d, lambda tab: 1 - S_at(tab, 90))
        notreach = sum(1 for x in med if x is None) / len(med)
        print('%-24s median CI [%s, %s] (median not reached in %.0f%% of resamples) | ever-fold(KM) CI [%.2f, %.2f] | P(fold<=90d) CI [%.2f, %.2f]' % (
            g, pct(med, .025), pct(med, .975), 100 * notreach, pct(ever, .025), pct(ever, .975), pct(s90, .025), pct(s90, .975)))
    # dispersion of fold times (events only)
    ev_t = sorted(t for t, e in G['a_US_all'] if e)
    print('\nUS fold times (days, events only):', ev_t, 'median', float(np.median(ev_t)))
    print('US censored times:', sorted(t for t, e in G['a_US_all'] if not e))
    # plot
    fig, ax = plt.subplots(1, 2, figsize=(14, 5.6))
    main_g = [('a_US_all', 'C0'), ('b_all_incl_allies', 'C1'), ('c_statute_like', 'C2'), ('d_heavy_retal_all', 'C3')]
    def draw(a, glist, title):
        for g, col in glist:
            tab = tables[g]; xs = [0]; ys = [1.0]; lo = [1.0]; hi = [1.0]
            for t, at, d, c, S, l, h in tab:
                xs += [t, t]; ys += [ys[-1], S]
                lo += [lo[-1], l if not math.isnan(l) else lo[-1]]; hi += [hi[-1], h if not math.isnan(h) else hi[-1]]
            xs.append(500); ys.append(ys[-1]); lo.append(lo[-1]); hi.append(hi[-1])
            a.plot(xs, ys, color=col, lw=2, label='%s (n=%d, folds=%d)' % (g, len(G[g]), sum(e for _, e in G[g])))
            if g in ('a_US_all', 'd_heavy_retal_all'):
                a.fill_between(xs, lo, hi, color=col, alpha=0.12, step=None)
            ct = [t for t, e in G[g] if e == 0]
            a.plot(ct, [S_at(tab, t) for t in ct], '|', color=col, ms=11, mew=1.5)
        a.set_xlim(0, 450); a.set_ylim(0, 1.02); a.axhline(.5, color='grey', ls=':', lw=1)
        a.set_xlabel('days since trigger'); a.set_ylabel('S(t) = share not yet folded'); a.set_title(title); a.legend(fontsize=7, loc='lower left')
        a.grid(alpha=.25)
    draw(ax[0], main_g, 'Kaplan-Meier time to fold (ticks = censored; band = Greenwood 95%)')
    sens = [('a_US_all', 'k'), ('s1_US_strict(partial=censored)', 'C4'), ('s4_US_dedup(-E13,-E23,-E31)', 'C5'), ('s5_US_no_countermeasure(-E10,-E31)', 'C6'), ('s6_US_moderate_or_heavy', 'C7'), ('s2_US_plus_E30', 'C8')]
    draw(ax[1], sens, 'US sensitivity runs')
    fig.tight_layout(); fig.savefig(os.path.join(W, 'r1_survival.png'), dpi=140)
    print('\nwrote r1_survival.csv, r1_survival.png')

if __name__ == '__main__':
    main()
