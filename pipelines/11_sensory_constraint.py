# -*- coding: utf-8 -*-
"""Sensory constraint module (v4.2): turns the dose-response of Fig. 2 into a constraint shared by the design tasks.
Model per dimension k: within-study change in hedonic score (fraction of scale) = b_k * dose  (dried whole seaweed, % basis reported
by each study, doses <= 6 %, equal NaCl; contrasts from sensory_space.py). No intercept: no change without seaweed.
Linear chosen over a hinge at 1 % (leave-one-study-out RMSE similar; fewer assumptions).
Constraint: b_k * dose >= -TOL for every k  ->  dose cap = min_k TOL / |b_k|; TOL = 0.0625 of the scale (0.5 point on a 9-point
scale), the same tolerance used for acceptability in the sodium task. Uncertainty: 2,000 bootstrap resamples of studies (joint
across dimensions, so the binding dimension can change between resamples)."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, json, numpy as np, pandas as pd
OUT = RESULTS
TOL, DMAX, NB, DIMS = .0625, 6, 2000, ['colour', 'aroma', 'taste', 'texture', 'overall']
x = pd.read_csv(os.path.join(OUT, 'sensory_contrasts.csv'), encoding='utf-8-sig')
p = x[x.dose <= DMAX].groupby(['dim', 'study_id', 'species_latin', 'dose']).rel.mean().reset_index()
def slopes(d):
    return {k: (lambda g: float(g.dose @ g.rel / (g.dose @ g.dose)) if len(g) else np.nan)(d[d.dim == k]) for k in DIMS}
def cap(b):
    c = {k: (TOL / -v if v < 0 else np.inf) for k, v in b.items() if k != 'overall' and not np.isnan(v)}   # four dimensions; overall reported
    k = min(c, key=c.get); return c[k], k
b0 = slopes(p); c0, k0 = cap(b0)
S = p.study_id.unique(); rng = np.random.default_rng(42); B, C, K = [], [], []
for _ in range(NB):
    d = pd.concat([p[p.study_id == s] for s in rng.choice(S, len(S))]); b = slopes(d); c, k = cap(b); B.append(b); C.append(min(c, DMAX)); K.append(k)
B = pd.DataFrame(B)
tab = pd.DataFrame({'slope_per_pct': b0, 'lo': B.quantile(.025), 'hi': B.quantile(.975), 'n_points': p.groupby('dim').size(), 'studies': p.groupby('dim').study_id.nunique()})
tab['cap_pct_at_tol'] = TOL / -tab.slope_per_pct
print(tab.round(4).to_string()); print('cap', round(c0, 2), 'binding', k0, '| bootstrap 2.5/50/97.5', np.percentile(C, [2.5, 50, 97.5]).round(2), '| binding share', pd.Series(K).value_counts(normalize=True).round(2).to_dict())
tab.to_csv(os.path.join(OUT, 'sensory_constraint_slopes.csv'), encoding='utf-8-sig')
json.dump(dict(tol=TOL, cap=c0, binding=k0, cap_lo=float(np.percentile(C, 2.5)), cap_med=float(np.median(C)), cap_hi=float(np.percentile(C, 97.5)),
               binding_share=pd.Series(K).value_counts(normalize=True).to_dict(), cap_boot=[float(v) for v in C]), open(os.path.join(OUT, 'sensory_cap.json'), 'w'))
