# -*- coding: utf-8 -*-
"""E1: 9 seaweed hydrocolloids x 21 specific foods x 6 jurisdictions.
Cell = max permitted level in % of food: inf = permitted without number (GMP/QS); number = cap; 0 = no permission; nan = unresolved.
'No permission' means no authorising entry was found in a positive-list system, for a food sold under that category."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, sqlite3, numpy as np, pandas as pd
OUT = RESULTS
G = ['alginic acid', 'Na alginate', 'K alginate', 'NH4 alginate', 'Ca alginate', 'PGA', 'agar', 'carrageenan', 'processed Eucheuma']
Q, U = np.inf, np.nan
def v(**k): # a=400 na k nh ca p=PGA ag c e
    return [k.get(x, k.get('d', 0)) for x in ('a', 'na', 'k', 'nh', 'ca', 'p', 'ag', 'c', 'e')]
# ---------- China GB 2760-2024: 400, 403, 407a never listed. cn(x) = general GMP entry applies (category not in Table A.2)
def cn(p=0, ca=0): return v(na=Q, k=Q, ag=Q, c=Q, p=p, ca=ca)
# ---------- EU 1333/2008 Annex II Part E: Group I = 400-404, 406, 407, 407a qs; 405 separate
def eu(p=0): return v(d=Q, p=p)
# ---------- US 21 CFR 184.1011/.1187/.1724/.1610/.1133/.1115, 172.858, 172.620. Residual levels; 407a not found; alginic acid soups only
def us(na=1., k=.01, nh=.1, ca=.3, p=.3, ag=.25, a=0): return v(a=a, na=na, k=k, nh=nh, ca=ca, p=p, ag=ag, c=Q, e=0)
NONE, ANZ = v(), v(d=Q)          # ANZ: Schedule 16 GMP list contains all nine; applies where Schedule 15 item says 'Additives permitted at GMP'
KR, JP = v(d=Q, p=1.), v(d=Q, p=1.)   # agar is a food (not an additive) in Korea
# food: class, (China, code), (EU, code), (US, basis), (ANZ, item), KR, JP
F = {
 'cake': ('C1', (cn(.5), '07.02'), (eu(.2), '07.2'), (us(ca=.002, p=.5, ag=.8), 'baked goods'), (ANZ, '7'), KR, JP),
 'gluten-free bread': ('C1', (cn(.5, .5), '07.01'), (eu(), '07.1/18.3'), (us(ca=.002, p=.5, ag=.8), 'baked goods; non-standardized'), (ANZ, '7'), KR, JP),
 'Asian noodles, fresh': ('C2', (v(na=Q, c=Q, p=.5), '06.03.02.01 (A.2 no.31)'), (eu(), '06.5'), (us(), 'residual'), (ANZ, '6.4'), KR, JP),
 'Asian noodles, dried': ('C2', (v(na=Q, c=.8, p=.5), '06.03.02.02 (A.2 no.32)'), (eu(), '06.5'), (us(), 'residual'), (ANZ, '6.4'), KR, JP),
 'instant noodles': ('C2', (cn(.5), '06.07'), (eu(), '06.5'), (us(), 'residual'), (ANZ, '6.4'), KR, JP),
 'fresh wheat pasta': ('C2', (v(na=Q, c=Q, p=.5), '06.03.02.01'), (NONE, '06.4.1'), (NONE, '21 CFR 139.110 standard, no gum'), (ANZ, '6.4'), KR, JP),
 'rice noodles / rice cake': ('C2', (NONE, '06.02.02/06.02.04 (A.2 nos.26,28)'), (eu(), '06.7 / 06.5'), (us(), 'residual'), (ANZ, '6.3'), KR, JP),
 'poultry sausage': ('C3', (cn(), '08.03'), (eu(), '08.3.2'), (v(na=.8, c=.5), 'FSIS Directive 7120.1 Rev. 63 (2026-11-10) Table 2: Na alginate <=0.8% (poultry products where binders permitted), carrageenan <=0.5% (poultry frank batter); others not listed'), (ANZ, '8.3'), KR, JP),
 'hamburger patty, raw': ('C3', (cn(), '08.02.01'), (v(d=Q, a=0, ag=0, p=0), '08.2 (minced, combined)'), (NONE, '9 CFR 319.15(b)'), (ANZ, '8.3'), KR, JP),
 'fish balls / surimi': ('C4', (cn(), '09.02.03'), (eu(), '09.2'), (us(), 'residual'), (ANZ, '9.2'), KR, JP),
 'flavoured yoghurt': ('C5', (cn(.4), '01.02.02'), (eu(), '01.4'), (us(), '131.200 stabilizers + residual'), (ANZ, '1.2.2'), KR, JP),
 'ice cream (dairy)': ('C5', (cn(.1), '03.01'), (eu(), '03 (E405 water ices only)'), (us(p=.5), '135.110 + residual'), (ANZ, '3'), KR, JP),
 'fruit-flavoured drink': ('C6', (cn(.3), '14.02.03'), (eu(.03), '14.1.4'), (us(), 'residual'), (ANZ, '14.1.3'), KR, JP),
 'dessert jelly, large': ('C7', (cn(), '16.01'), (eu(), '16'), (us(na=4, k=.7, nh=.5, ca=.25, p=.6), 'gelatins and puddings'), (ANZ, '20.2.0.2'), KR, JP),
 'gummy / soft candy': ('C7', (cn(), '05.02.02'), (eu(.15), '05.2'), (us(na=.3, k=.1, nh=.4, ca=.4, p=.5, ag=1.2), 'confections; soft candy'), (ANZ, '5.2'), KR, JP),
 'fruit jam': ('C7', (cn(.5), '04.01.02.05'), (v(a=1, na=1, k=1, nh=1, ca=1, ag=1, c=1), '04.2.5.2 (combined 10 g/kg)'), (NONE, '21 CFR 150.160 standard'), (ANZ, '4.3.4'), KR, JP),
 'puffed cereal snack': ('C7', (cn(), '16.06'), (eu(.3), '15.1'), (us(), 'residual'), (ANZ, '20.2'), KR, JP),
 'semi-solid sauce': ('C8', (cn(.8), '12.10.02'), (eu(.8), '12.6'), (us(nh=.4, ca=.4, p=.5), 'gravies and sauces; non-standardized'), (ANZ, '20.2.0.4'), KR, JP),
 'plant-based burger': ('C9', (cn(), '04.04 (soy-based)'), (eu(), '12.9'), (us(), 'residual'), (ANZ, '12.6'), KR, JP),
 'ready-to-eat soup': ('C10', (cn(), '12.10.03'), (eu(), '12.5'), (us(a=Q), 'soups; residual'), (ANZ, '20.2.0.5'), KR, JP),
 'adult medical / dysphagia gel': ('C11', (cn(), '13.03 (not in A.2); GB 29922 applies'), (eu(.12), '13.2'), (us(), 'residual'), (ANZ, '13.5'), KR, JP),
}
J = ['China', 'EU', 'USA', 'ANZ', 'Korea', 'Japan']; rows = []
for f, (cl, c, e, u, a, k, j) in F.items():
    for i, g in enumerate(G):
        for n, (x, src) in zip(J, [c, e, u, a, (k, 'Food Additives Code, general'), (j, 'Standards of use, general')]):
            rows.append((cl, f, g, n, x[i], src))
D = pd.DataFrame(rows, columns=['food_class', 'food', 'gum', 'jurisdiction', 'max_pct', 'basis'])
D['status'] = np.where(D.max_pct.isna(), 'unresolved', np.where(D.max_pct == 0, 'no permission', np.where(np.isinf(D.max_pct), 'permitted, no number', 'permitted, capped')))
D.to_csv(os.path.join(OUT, 'e1_census_cells.csv'), index=False, encoding='utf-8-sig')
P = D.pivot_table(index=['food', 'gum'], columns='jurisdiction', values='max_pct', aggfunc='first', dropna=False)[J].reindex(pd.MultiIndex.from_product([F, G]))
def census(M, name):
    ok, un = (M.fillna(0) > 0), M.isna(); lo, hi = ok.sum(1), (ok | un).sum(1); und = (lo != hi)
    h = lo[~und].value_counts().sort_index()
    print(f'\n[{name}] combos {len(M)} | unresolved {und.sum()} | by n jurisdictions: {h.to_dict()}')
    print('  exactly one:', int(h.get(1, 0)), '| all six:', int(h.get(6, 0)), '| permitted per jurisdiction:', ok.sum().to_dict())
    o = ok[(lo == 1) & ~und]
    if len(o): print('  single:', [(i, o.columns[r.values][0]) for i, r in o.iterrows()][:20])
    return ok
print(D.status.value_counts().to_dict(), 'cells', len(D))
A = census(P, 'permission only')
# dose layer: lowest and median doses reported in foods in the database (verified rows, % of product, regulatory rows excluded)
c = connect()   # inclusion_hydrocolloids is identical in v0.4 and v0.5
H = pd.read_sql("select * from inclusion_hydrocolloids", c)
print('\nlevel types', H.level_type.value_counts().to_dict(), '\nunits', H.unit.value_counts().head(12).to_dict(), '\ningredients', H.ingredient.value_counts().head(40).to_dict())
w = A.copy(); one = {j: int((w[j] & (w.sum(1) == 1)).sum()) for j in J}; print('single by jurisdiction', one)
for j in J: print(j, 'blocks combos all the others permit:', int(((~w[j]) & P[j].notna() & w.drop(columns=j).all(axis=1)).sum()))
# ---------- dose layer
h = H[(H.level_type != 'regulatory_max') & H.unit.isin(['% w/w', '% w/v'])].copy()
h['mid'] = h[['value_min', 'value_max']].apply(pd.to_numeric, errors='coerce').replace(0, np.nan).mean(axis=1); h = h[h.mid.notna()]
key = {'Na alginate': 'sodium alginate', 'PGA': 'propylene glycol', 'agar': '^agar', 'carrageenan': 'carrageenan'}
print('\nDOSES reported in foods (% of product), non-regulatory rows')
dose = {}
for g, k in key.items():
    s = h[h.ingredient.str.contains(k, case=False)].mid; dose[g] = s; print(' ', g, 'n', len(s), 'min/q25/median/q75', s.quantile([0, .25, .5, .75]).round(3).tolist())
res = []
for q in (.25, .5, .75):
    M = P[P.index.get_level_values(1).isin([g for g in key if len(dose[g]) >= 3])].copy()
    for (f, g) in M.index:
        d = dose[g].quantile(q); M.loc[(f, g)] = [x if np.isnan(x) else (x if x >= d else 0) for x in M.loc[(f, g)]]
    ok = census(M, f'permitted at the q{int(q*100)} reported dose'); res.append(ok.sum(1).value_counts())
