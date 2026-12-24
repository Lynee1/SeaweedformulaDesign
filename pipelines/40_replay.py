# -*- coding: utf-8 -*-
"""Retrospective replay: how many experiments the optimisation workflow needs to reach the answer of a published study,
using only that study's own measured runs (pool-based; nothing is simulated).
A. Alginate beads, Jeong et al. 2020 (27-run CCD, 4 factors). Task: cheapest caviar-like bead = lowest alginate % with
   diameter 2.6-3.1 mm and rupture strength >= 2,500 kPa (unique answer in the pool: run 11).
   Workflow: 5 starting runs (random), then Bayesian linear surrogates (same model form as Methods) for RS and D; next run =
   lowest-alginate untested run with P(feasible) >= 0.5, else the most probably feasible run. Baselines: random order; the full CCD.
B. Seaweed dose finding, 13 species series in 8 studies (sensory_contrasts.csv, overall acceptability, equal NaCl).
   Task: highest tested dose with loss <= 0.0625 of the scale. Workflow: start at the tested dose nearest the cap predicted by the
   sensory module fitted WITHOUT that study (leave-one-study-out), step up after a pass, down after a fail, stop when bracketed.
   Baselines: test every dose (as published); ascending one-at-a-time until the first fail."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, numpy as np, pandas as pd
OUT = RESULTS; rng = np.random.default_rng(7)
# ---------- A ----------
w = pd.read_csv(os.path.join(OUT, 'jeong2020_ccd27.csv'), encoding='utf-8-sig')
F = lambda d: np.c_[np.ones(len(d)), d[['A', 'C', 'T', 't']].values]
ok = ((w.D >= 2.6) & (w.D <= 3.1) & (w.RS >= 2500)).values; best = w[ok].sort_values(['A', 'RS'], ascending=[True, False]).index[0]
Z = (F(w) - F(w).mean(0)) / np.r_[1, F(w)[:, 1:].std(0)]
def post(idx, y, lam=1.0):
    X = Z[idx]; s2 = max(np.var(y - X @ np.linalg.lstsq(X, y, rcond=None)[0]) * len(y) / max(len(y) - 5, 1), 1e-6) if len(y) > 5 else np.var(y) + 1e-6
    P = np.linalg.inv(X.T @ X / s2 + lam * np.eye(5) / np.var(y)); m = P @ X.T @ y / s2
    mu = Z @ m; sd = np.sqrt(np.einsum('ij,jk,ik->i', Z, P, Z) + s2); return mu, sd
from scipy.stats import norm
def run_platform(start, rule='threshold'):
    tested = list(start)
    while best not in tested:
        mr, sr = post(tested, w.RS.values[tested]); md, sd = post(tested, w.D.values[tested])
        p = norm.sf((2500 - mr) / sr) * (norm.cdf((3.1 - md) / sd) - norm.cdf((2.6 - md) / sd))
        cand = [i for i in range(27) if i not in tested]
        if rule == 'cei':   # constrained expected improvement on cost (alginate %): P(feasible) x saving vs best feasible so far
            fb = [w.A[i] for i in tested if ok[i]]; ref = min(fb) if fb else w.A.max() + .6
            tested.append(max(cand, key=lambda i: (p[i] * max(ref - w.A[i], 0), p[i]))); continue
        good = [i for i in cand if p[i] >= .5]
        tested.append(min(good, key=lambda i: (w.A[i], -p[i])) if good else max(cand, key=lambda i: p[i]))
    return len(tested)
NA = 2000
S0 = [rng.choice(27, 5, replace=False) for _ in range(NA)]
plat = [run_platform(z) for z in S0]; cei = [run_platform(z, 'cei') for z in S0]
rand = [int(np.where(rng.permutation(27) == best)[0][0]) + 1 for _ in range(NA)]
A = dict(task='alginate beads (27-run CCD)', answer=f'run {best + 1}', full_design=27, random_mean=np.mean(rand), random_q=np.percentile(rand, [10, 50, 90]).tolist(),
         platform_mean=np.mean(plat), platform_q=np.percentile(plat, [10, 50, 90]).tolist(), platform_le10=np.mean(np.array(plat) <= 10), cei_mean=np.mean(cei), cei_q=np.percentile(cei, [10, 50, 90]).tolist(), cei_le10=np.mean(np.array(cei) <= 10), random_le10=np.mean(np.array(rand) <= 10))
print(A)
# ---------- B ----------
TOL = .0625
x = pd.read_csv(os.path.join(OUT, 'sensory_contrasts.csv'), encoding='utf-8-sig')
p = x[x.dim != 'overall'].groupby(['dim', 'study_id', 'species_latin', 'dose']).rel.mean().reset_index()
o = x[x.dim == 'overall'].groupby(['study_id', 'species_latin', 'dose']).rel.mean().reset_index()
def cap_wo(s):
    q = p[(p.study_id != s) & (p.dose <= 6)]; c = []
    for k, g in q.groupby('dim'):
        b = g.dose @ g.rel / (g.dose @ g.dose); c.append(TOL / -b if b < 0 else np.inf)
    return min(c)
rows = []
for (s, sp), g in o.groupby(['study_id', 'species_latin']):
    d = g.sort_values('dose').dose.values; passed = dict(zip(d, g.sort_values('dose').rel.values >= -TOL))
    if len(d) < 2: continue
    truth = max([v for v in d if passed[v]], default=0.)
    c = cap_wo(s); i = int(np.argmin(abs(d - c))); seen = {}
    while True:
        seen[d[i]] = passed[d[i]]
        if passed[d[i]]:
            if i + 1 == len(d) or (d[i + 1] in seen): break
            i += 1
        else:
            if i == 0 or (d[i - 1] in seen): break
            i -= 1
    found = max([v for v, ok_ in seen.items() if ok_], default=0.)
    asc = next((j + 1 for j, v in enumerate(d) if not passed[v]), len(d))
    rows.append(dict(study=s, species=sp, doses=' '.join(f'{v:g}' for v in d), truth=truth, predicted_cap=round(c, 2), platform_tests=len(seen), platform_found=found,
                     correct=found == truth, ascending_tests=asc, all_tests=len(d), monotone=bool(np.all(np.diff([int(passed[v]) for v in d]) <= 0))))
B = pd.DataFrame(rows); print(B.to_string())
print('B totals: platform', B.platform_tests.sum(), 'ascending', B.ascending_tests.sum(), 'all', B.all_tests.sum(), '| correct', B.correct.sum(), '/', len(B))
B.to_csv(os.path.join(OUT, 'replay_doses.csv'), index=False, encoding='utf-8-sig')
pd.DataFrame([A]).to_csv(os.path.join(OUT, 'replay_beads.csv'), index=False, encoding='utf-8-sig')
pd.DataFrame({'platform': plat, 'cei': cei, 'random': rand}).to_csv(os.path.join(OUT, 'replay_beads_draws.csv'), index=False)
