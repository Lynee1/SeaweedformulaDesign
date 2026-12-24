# -*- coding: utf-8 -*-
"""Case 2 (v4.2): seaweed bound = shared sensory cap (sensory_constraint.py) instead of a fixed 1 %; bootstrap pairs each meat resample with a sensory resample.
Case 2 (v4): reduced-sodium comminuted meat. Held-out test of the v3 surrogate, refit with new data, study-level bootstrap.
Changes vs v3: +E051 (new), +E072 consumer liking (same study as APP067; not double counted), 25 % slurry study APP042 dropped (leverage, out of range).
Response = within-study change vs reference; OA normalised to 0-1 scale range."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, json, numpy as np, pandas as pd
from scipy.optimize import linprog
OUT = RESULTS
T = pd.read_csv(os.path.join(INPUTS, 'salt_surrogate_data.csv'))
T = T.rename(columns={'d_hardness_N': 'hard', 'd_cooking_loss_pct': 'cook', 'd_overall_acceptability_norm': 'oa'})[['study_id', 'form_id', 'cat', 'dNaCl', 'carr', 'sw', 'hard', 'cook', 'oa']]
old = pd.read_csv(os.path.join(INPUTS, 'salt_surrogate_coefs.csv')).set_index(['response', 'term']).coef
N = {'hard': 'd_hardness_N', 'cook': 'd_cooking_loss_pct', 'oa': 'd_overall_acceptability_norm'}; X = ['dNaCl', 'carr', 'sw']
# E051 Table 2/3: hardness N, overall acceptability on 10 cm line (control, then 1 % seaweed at NaCl 2.0 -> 1.0 %)
sp = ['Himanthalia', 'Undaria', 'Porphyra', 'Palmaria']
E051 = pd.DataFrame([dict(study_id='E051', form_id=f'E051-F0{i+2}', cat='C3', dNaCl=1., carr=0., sw=1., hard=h/55.67-1, oa=(o-6.27)/10, species=s)
                     for i, (s, h, o) in enumerate(zip(sp, [44.29, 39.33, 41.85, 44.39], [5.78, 5.17, 5.11, 3.90]))])
# E072 Table 6 liking 1-10, reference S1 (0.5 % NaCl, no seaweed)
E072 = pd.DataFrame([dict(study_id='APP067', form_id='APP067-L' + k, cat='C3', dNaCl=d, carr=0., sw=s, oa=(o-7.5)/9) for k, d, s, o in
                     [('F03', 0, .5, 7.7), ('F04', 0, 1, 7.5), ('F05', 0, 2.5, 6.4), ('F07', .5, 1, 6.7), ('F08', .5, 2.5, 6.1)]])
E051['pred_hard_v3'] = sum(old[(N['hard'], x)] * E051[x] for x in X); E051['pred_oa_v3'] = sum(old[(N['oa'], x)] * E051[x] for x in X)
print('HELD-OUT E051\n', E051[['species', 'hard', 'pred_hard_v3', 'oa', 'pred_oa_v3']].round(3).to_string())
E051.to_csv(os.path.join(OUT, 'case2_v42_heldout_E051.csv'), index=False, encoding='utf-8-sig')
D = pd.concat([T[T.study_id != 'APP042'], E051[T.columns.drop('cook')], E072], ignore_index=True)

def fit(d):
    c = {}
    for y in N:
        g = d[d[y].notna()]; A = g[X].values
        b, *_ = np.linalg.lstsq(A, g[y].values, rcond=None)
        for x, v, col in zip(X, b, A.T): c[y, x] = v if np.any(col) else np.nan
    return c
NA0, REF = 19.67, 1.5
def solve(c, carr, sw, na_sw=0., tol=(-.10, .10, -.0625)):
    """vars: n (NaCl %), g (kappa-carr %), s (seaweed %); minimise Na mg/100 g"""
    A, b = [], []
    for y, sgn, t in [('hard', -1, -tol[0]), ('cook', 1, tol[1]), ('oa', -1, -tol[2])]:
        A.append([sgn * -c[y, 'dNaCl'], sgn * c[y, 'carr'], sgn * c[y, 'sw']]); b.append(t - sgn * c[y, 'dNaCl'] * REF)
    r = linprog([393.4, 0, na_sw / 100 * 1], A_ub=A, b_ub=b, bounds=[(0, REF), (0, carr), (0, sw)], method='highs')
    if r.status: return None
    ref = NA0 + 393.4 * REF; na = NA0 + r.fun
    return dict(NaCl=r.x[0], carr=r.x[1], sw=r.x[2], Na=na, red=100 * (1 - na / ref), bind=','.join(k for k, q in zip(N, r.slack) if q < 1e-7))
c3 = {(y, x): old[(N[y], x)] for y in N for x in X}; c4 = fit(D)
print('COEFS v3 vs v4\n', pd.DataFrame({'v3': c3, 'v4': c4, 'n': {(y, x): (D[D[y].notna()][x] != 0).sum() for y in N for x in X}, 'studies': {(y, x): D[D[y].notna() & (D[x] != 0)].study_id.nunique() for y in N for x in X}}).round(3).to_string())
# routes. Na of Himanthalia powder 5960 mg/100 g (salt 15.16 %, E051 Table 2, chloride-based); nori acid-washed as in v3
NORI = float(pd.read_csv(os.path.join(INPUTS, 'demo_b_results.csv'), encoding='utf-8-sig').query("option=='nori_acidwash'").na_mg100_dw.iloc[0])
SC = json.load(open(os.path.join(OUT, 'sensory_cap.json'))); CAP = SC['cap']; CB = SC['cap_boot']
ROUTES = {'salt only': (0, 0, 0), 'kappa-carrageenan': (2, 0, 0), 'nori (sensory cap)': (0, CAP, NORI), 'Himanthalia (sensory cap)': (0, CAP, 5960), 'carr + Himanthalia': (2, CAP, 5960)}
bcap = lambda a, i: (a[0], CB[i] if a[1] else 0, a[2])
rng = np.random.default_rng(1); S = D.study_id.unique(); rows = []
boots = []
while len(boots) < 2000:
    d = pd.concat([D[D.study_id == s] for s in rng.choice(S, len(S))]); c = fit(d)
    if not any(np.isnan(v) for v in c.values()): boots.append(c)
for k, a in ROUTES.items():
    v3, v4 = solve(c3, *a), solve(c4, *a); q = [solve(c, *bcap(a, i)) for i, c in enumerate(boots)]; ok = [z['red'] for z in q if z]
    rows.append(dict(route=k, v3=v3['red'], **{m: v4[m] for m in ('red', 'NaCl', 'carr', 'sw', 'bind')}, lo=np.percentile(ok, 2.5), med=np.median(ok), hi=np.percentile(ok, 97.5), feasible=len(ok) / len(q)))
W = pd.DataFrame(rows); print(W.round(2).to_string()); W.to_csv(os.path.join(OUT, 'case2_v42_routes.csv'), index=False, encoding='utf-8-sig')
# paired gain over salt only
base = [solve(c, 0, 0) for c in boots]; G = []
for k in list(ROUTES)[1:]:
    g = [z['red'] - b['red'] for z, b in zip([solve(c, *bcap(ROUTES[k], i)) for i, c in enumerate(boots)], base) if z and b]; G.append(dict(route=k, lo=np.percentile(g, 2.5), med=np.median(g), hi=np.percentile(g, 97.5))); print('gain vs salt-only', k, np.percentile(g, [2.5, 50, 97.5]).round(1), 'P(>1pp)=', round(np.mean(np.array(g) > 1), 2))
D.to_csv(os.path.join(OUT, 'case2_v42_training.csv'), index=False, encoding='utf-8-sig')
pd.DataFrame(G).to_csv(os.path.join(OUT, 'case2_v42_gains.csv'), index=False, encoding='utf-8-sig')
