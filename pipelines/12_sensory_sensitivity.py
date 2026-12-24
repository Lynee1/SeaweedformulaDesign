# -*- coding: utf-8 -*-
"""v4.4 Supplementary Table 2: sensitivity of the shared sensory limit (same model as sensory_constraint.py, four dimensions)."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, numpy as np, pandas as pd
OUT = RESULTS
x = pd.read_csv(os.path.join(OUT, 'sensory_contrasts.csv'), encoding='utf-8-sig'); DIMS = ['colour', 'aroma', 'taste', 'texture']
def run(x, TOL=.0625, NB=2000):
    p = x[x.dose <= 6].groupby(['dim', 'study_id', 'species_latin', 'dose']).rel.mean().reset_index()
    sl = lambda d: {k: (lambda g: float(g.dose @ g.rel / (g.dose @ g.dose)) if len(g) else np.nan)(d[d.dim == k]) for k in DIMS}
    def cap(b):
        c = {k: (TOL / -v if v < 0 else np.inf) for k, v in b.items() if not np.isnan(v)}; k = min(c, key=c.get); return c[k], k
    c0, k0 = cap(sl(p)); S = p.study_id.unique(); rng = np.random.default_rng(42); C, K = [], []
    for _ in range(NB):
        c, k = cap(sl(pd.concat([p[p.study_id == s] for s in rng.choice(S, len(S))]))); C.append(min(c, 6)); K.append(k)
    return dict(cap=c0, lo=np.percentile(C, 2.5), hi=np.percentile(C, 97.5), binding=k0, taste_share=np.mean(np.array(K) == 'taste'), studies=len(S))
y = x.copy(); y.loc[y.inclusion_basis.str.contains('flour'), 'dose'] *= .6
T = pd.DataFrame([dict(case='Base (tolerance 0.0625)', **run(x)), dict(case='Tolerance 0.04', **run(x, .04)), dict(case='Tolerance 0.09', **run(x, .09)),
                  dict(case='Flour-based doses x 0.6 (product basis)', **run(y))])
T.to_csv(os.path.join(OUT, 'sensory_sensitivity.csv'), index=False, encoding='utf-8-sig'); print(T.round(2).to_string())
