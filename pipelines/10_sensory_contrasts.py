# -*- coding: utf-8 -*-
"""Colour / aroma / taste / texture / overall: within-study hedonic change vs the seaweed-free control, whole seaweed only.
Score normalised by scale range; contrast kept only if control is in the same study, same attribute and same scale."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, re, sqlite3, numpy as np, pandas as pd
OUT = RESULTS
c = connect()
f = pd.read_sql('select * from formulation', c); s = pd.read_sql('select * from sensory', c)
GUM = r'carrageenan|alginate|agar\b|fucoidan|laminar|extract|polysacch|ulvan|porphyran|phycocyanin|oligosacch|peptide|protein|hydrolys|phlorotannin|oil|salt'
f['txt'] = f.seaweed_ingredient.fillna('') + ' ' + f.ingredient_form.fillna('').str.slice(0, 60)
f['whole'] = f.seaweed_ingredient.notna() & ~f.txt.str.contains(GUM, case=False)
f['dose'] = pd.to_numeric(f.inclusion_value, errors='coerce'); f['pct'] = f.inclusion_unit.fillna('').str.startswith('%')
def dim(a):
    a = a.lower()
    if re.search(r'intensity|rank|presence|\bday\b|year|\b24 h|c\)', a): return None
    for k, p in [('overall', r'overall|accept|liking'), ('colour', r'colou?r|appearance'), ('aroma', r'aroma|odou?r|smell'), ('taste', r'taste|flavou?r'), ('texture', r'texture|tender|mouthfeel|chewi')]:
        if re.search(p, a): return k
def rng(x):
    x = str(x).lower()
    if re.search('intensity|ranking|qda|criteria|not stated', x): return None
    m = re.search(r'(\d+)[- ]?(?:point|pt)', x)
    if m: return (0 if '0 =' in x or '(0' in x else 1), int(m[1])
    m = re.search(r'\(?(\d+)\s*[-–]\s*(\d+)\)?', x)
    if m: return int(m[1]), int(m[2])
s['dim'] = s.attribute.astype(str).map(dim); s['rg'] = s.scale.map(rng); s = s[s.dim.notna() & s.rg.notna()]
s['score'] = pd.to_numeric(s.score, errors='coerce'); d = s.merge(f[['form_id', 'study_id', 'food_category', 'is_control', 'whole', 'dose', 'pct', 'species_latin', 'inclusion_basis', 'nacl_pct', 'doi', 'treatment_label']], on='form_id')
d['nacl'] = pd.to_numeric(d.nacl_pct, errors='coerce').fillna(-1).round(2)   # contrasts only at equal NaCl
ctl = d[(d.is_control == 'Y') & ((d.dose.fillna(0) == 0))].groupby(['study_id', 'attribute', 'scale', 'nacl']).score.mean().rename('ctl')
WET = ['IS-010', 'APP024', 'APP097',   # rehydrated seaweed / slurry: dose not comparable with dry powder
       'APP076', 'APP083']   # confounded: mixed with fish-bone flour (ratio unknown); sugar and butter replaced at the same time
x = d[~d.study_id.isin(WET) & d.whole & d.pct & (d.dose > 0)].join(ctl, on=['study_id', 'attribute', 'scale', 'nacl']); x = x[x.ctl.notna() & x.score.notna()]
x['rel'] = (x.score - x.ctl) / x.rg.map(lambda r: r[1] - r[0]); x.to_csv(os.path.join(OUT, 'sensory_contrasts.csv'), index=False, encoding='utf-8-sig')
x['bin'] = pd.cut(x.dose, [0, 1, 3, 5, 10, 100], labels=['≤1', '1–3', '3–5', '5–10', '>10'])
pt = x.groupby(['dim', 'bin', 'study_id'], observed=True).rel.mean().reset_index()
rng_ = np.random.default_rng(0); out = []
for (k, b), g in pt.groupby(['dim', 'bin'], observed=True):
    bs = [g.rel.sample(len(g), replace=True, random_state=int(i)).mean() for i in rng_.integers(1e9, size=1000)]
    out.append((k, b, len(g), g.rel.mean(), *np.percentile(bs, [2.5, 97.5])))
O = pd.DataFrame(out, columns=['dim', 'dose_bin', 'studies', 'mean', 'lo', 'hi']); O.to_csv(os.path.join(OUT, 'sensory_by_dose.csv'), index=False, encoding='utf-8-sig')
print('contrasts', len(x), 'studies', x.study_id.nunique()); print(O.round(3).to_string())
# which dimension falls first, within study x formulation
w = x.pivot_table(index=['study_id', 'form_id', 'dose', 'food_category'], columns='dim', values='rel').reset_index(); z = w.dropna(subset=['colour', 'aroma', 'taste', 'texture'])
print('formulations with all four', len(z), 'studies', z.study_id.nunique(), '\nmean', z[['colour', 'aroma', 'taste', 'texture']].groupby(z.study_id).mean().mean().round(3).to_dict())
print('worst dimension by study', z.groupby('study_id')[['colour', 'aroma', 'taste', 'texture']].mean().idxmin(axis=1).value_counts().to_dict())
# highest tested dose per study with overall >= control -0.0625
o = x[x.dim == 'overall'].groupby(['study_id', 'food_category', 'dose']).rel.mean().reset_index(); r = []
for (i, k), g in o.groupby(['study_id', 'food_category']): r.append((i, k, g.dose.min(), g.dose.max(), g[g.rel >= -.0625].dose.max()))
Z = pd.DataFrame(r, columns=['study', 'class', 'min_tested', 'max_tested', 'max_ok']); Z.to_csv(os.path.join(OUT, 'sensory_ceiling.csv'), index=False, encoding='utf-8-sig'); print(Z.sort_values('class').to_string())
print(x.groupby(['study_id','food_category','doi','inclusion_basis'],dropna=False).agg(n=('dose','size'),lo=('dose','min'),hi=('dose','max'),dims=('dim',lambda v:','.join(sorted(set(v))))).to_string()); print(x[['study_id','inclusion_basis']].drop_duplicates().inclusion_basis.value_counts(dropna=False).head(12)); print(x.seaweed if 'seaweed' in x else '')
