# -*- coding: utf-8 -*-
"""v4.4 nori price sweep: same model as cost_curve.py, nori price varied over US$4.05 (China 2023 HS 121221 export unit value), 12.6 (Korea 2023) and 17.98 (Korea 2025 gim). 
Cost of sodium reduction in comminuted meat (v4.2). Same constraints and refitted surrogates as case2_v42.py; objective changed
from 'minimise sodium' to 'minimise added-ingredient cost at a sodium-reduction target'. Seaweed bound = sensory cap.
Prices (database market_cost; USD per kg): kappa-carrageenan 9.0 (refined, gel press, average selling price);
nori 17.98 (Republic of Korea seaweed export unit value, used as a proxy [assumption]); NaCl 0.10 [assumption].
Cost reported as added cost per kg product relative to the 1.5 % NaCl reference (USD per tonne). Uncertainty: 1,000 study-level
bootstrap resamples of the surrogate data, each paired with a sensory-cap resample; reported: share of resamples in which the target
is attainable, and median cost among those."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, json, numpy as np, pandas as pd
from scipy.optimize import linprog
OUT = RESULTS
D = pd.read_csv(os.path.join(OUT, 'case2_v42_training.csv'), encoding='utf-8-sig'); X = ['dNaCl', 'carr', 'sw']; Y = ['hard', 'cook', 'oa']
SC = json.load(open(os.path.join(OUT, 'sensory_cap.json'))); NORI = 1360.0
dm = pd.read_csv(os.path.join(INPUTS, 'demo_b_results.csv'), encoding='utf-8-sig'); NORI = float(dm.query("option=='nori_acidwash'").na_mg100_dw.iloc[0])
P = dict(NaCl=0.10, carr=9.0, nori=17.98); NA0, REF, TOL = 19.67, 1.5, (-.10, .10, -.0625)
def fit(d):
    c = {}
    for y in Y:
        g = d[d[y].notna()]; b = np.linalg.lstsq(g[X].values, g[y].values, rcond=None)[0]
        for x, v, col in zip(X, b, g[X].values.T): c[y, x] = v if np.any(col) else np.nan
    return c
def solve(c, cap, red, carr_ok=True, sw_ok=True):
    A, b = [], []
    for y, sgn, t in [('hard', -1, -TOL[0]), ('cook', 1, TOL[1]), ('oa', -1, -TOL[2])]:
        A.append([sgn * -c[y, 'dNaCl'], sgn * c[y, 'carr'], sgn * c[y, 'sw']]); b.append(t - sgn * c[y, 'dNaCl'] * REF)
    ref = NA0 + 393.4 * REF; A.append([393.4, 0, NORI / 100]); b.append(ref * (1 - red / 100) - NA0)   # sodium target
    r = linprog([P['NaCl'] * 10, P['carr'] * 10, P['nori'] * 10], A_ub=A, b_ub=b, bounds=[(0, REF), (0, 2 if carr_ok else 0), (0, cap if sw_ok else 0)], method='highs')
    return None if r.status else r.fun - P['NaCl'] * 10 * REF     # USD per tonne, relative to reference
c0 = fit(D); rng = np.random.default_rng(3); S = D.study_id.unique(); boots = []
while len(boots) < 1000:
    c = fit(pd.concat([D[D.study_id == s] for s in rng.choice(S, len(S))]))
    if not any(np.isnan(v) for v in c.values()): boots.append(c)
rows = []
for pn in (4.05, 8.0, 12.6, 17.98):
    P['nori'] = pn
    for red in (10, 15, 20, 25):
        for opt, kw in {'carrageenan': dict(sw_ok=False), 'nori': dict(carr_ok=False), 'both': {}}.items():
            pt = solve(c0, SC['cap'], red, **kw); q = [solve(c, SC['cap_boot'][i], red, **kw) for i, c in enumerate(boots)]; ok = [v for v in q if v is not None]
            rows.append(dict(nori_price=pn, target_red_pct=red, option=opt, cost_usd_per_t=pt, p_attainable=len(ok) / len(q), cost_med=np.median(ok) if ok else np.nan))
C = pd.DataFrame(rows); C.to_csv(os.path.join(OUT, 'cost_nori_sweep.csv'), index=False, encoding='utf-8-sig')
print(C.pivot_table(index=['nori_price','target_red_pct'], columns='option', values='cost_usd_per_t').round(1).to_string())
print(C.pivot_table(index=['nori_price','target_red_pct'], columns='option', values='cost_med').round(1).to_string())
print(C.pivot_table(index=['target_red_pct'], columns='option', values='p_attainable').round(2).to_string())
