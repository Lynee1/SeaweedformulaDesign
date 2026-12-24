# -*- coding: utf-8 -*-
"""Macro M1: global seaweed (FAO 'PLANTAE AQUATICAE') production 1950-2024 from FAO FishStat GlobalProduction 2026.1.0
and Aquaculture 2026.1.0 (value). Outputs to results/macro_*.csv"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, pandas as pd, numpy as np
RAW = os.path.join(RAW, 'fao_fishstat'); OUT = RESULTS
rd = lambda p, **k: pd.read_csv(os.path.join(RAW, p), dtype=str, keep_default_na=False, encoding='utf-8', **k)
S = rd('gp/CL_FI_SPECIES_GROUPS.csv'); C = rd('gp/CL_FI_COUNTRY_GROUPS.csv')
pl = S[S.Major_Group == 'PLANTAE AQUATICAE'][['3A_Code', 'Name_En', 'Scientific_Name', 'ISSCAAP_Group_En', 'Name_Cn']]
print('plant species codes', len(pl), pl.ISSCAAP_Group_En.value_counts().to_dict())
Q = rd('gp/Global_production_quantity.csv'); Q = Q[Q['SPECIES.ALPHA_3_CODE'].isin(pl['3A_Code'])].copy()
Q['t'] = pd.to_numeric(Q.VALUE, errors='coerce'); Q['year'] = Q.PERIOD.astype(int)
Q = Q.merge(pl, left_on='SPECIES.ALPHA_3_CODE', right_on='3A_Code').merge(C[['UN_Code', 'Name_En', 'Continent_Group_En', 'EcoClass_Group_En']].rename(columns={'Name_En': 'country'}), left_on='COUNTRY.UN_CODE', right_on='UN_Code', how='left')
print('measures', Q.MEASURE.unique(), 'sources', Q['PRODUCTION_SOURCE_DET.CODE'].unique(), 'years', Q.year.min(), Q.year.max())
Q['source'] = np.where(Q['PRODUCTION_SOURCE_DET.CODE'] == 'CAPTURE', 'capture', 'aquaculture')
# exclude freshwater/miscellaneous aquatic plants from 'seaweed' but keep them reported separately
Q['seaweed'] = Q.ISSCAAP_Group_En.isin(['Brown seaweeds', 'Red seaweeds', 'Green seaweeds'])
Q.to_csv(os.path.join(OUT, 'macro_seaweed_production_long.csv'), index=False, encoding='utf-8-sig')
y = Q.groupby(['year', 'source', 'seaweed']).t.sum().unstack([1, 2]).fillna(0); print('\nTOTAL (t wet) by year, last rows'); print((y.tail(6) / 1e6).round(2))
last = Q.year.max(); L = Q[Q.year == last]
tot = L.t.sum(); print(f'\n{last}: all aquatic plants {tot/1e6:.2f} Mt; seaweed {L[L.seaweed].t.sum()/1e6:.2f} Mt; aquaculture share {L[L.source=="aquaculture"].t.sum()/tot:.3f}')
g = L.groupby('ISSCAAP_Group_En').t.sum().sort_values(ascending=False); print((g / 1e6).round(2).to_dict())
cty = L.groupby('country').t.sum().sort_values(ascending=False); print('top countries share', (cty / tot).head(10).round(3).to_dict())
sp = L.groupby(['Name_En', 'Scientific_Name']).t.sum().sort_values(ascending=False); print('top species', (sp / 1e6).head(12).round(2).to_dict())
cont = L.groupby('Continent_Group_En').t.sum(); print('by continent share', (cont / tot).round(4).to_dict())
# value (aquaculture only)
V = rd('aq/Aquaculture_Value.csv'); V = V[V[V.columns[1]].isin(pl['3A_Code'])].copy(); V['usd'] = pd.to_numeric(V.VALUE, errors='coerce'); V['year'] = V.PERIOD.astype(int)
print('\nvalue columns', V.columns.tolist(), V.MEASURE.unique() if 'MEASURE' in V else '')
vy = V.groupby('year').usd.sum(); print('aquaculture value (USD 1000?) last years', vy.tail(5).to_dict())
# decade growth
for a, b in ((1990, 2000), (2000, 2010), (2010, 2020), (2014, last)): print(a, b, 'x', round(Q[Q.year == b].t.sum() / Q[Q.year == a].t.sum(), 2))
out = pd.DataFrame({'year': y.index}).set_index('year')
out['aquaculture_t'] = Q[Q.source == 'aquaculture'].groupby('year').t.sum(); out['capture_t'] = Q[Q.source == 'capture'].groupby('year').t.sum(); out['seaweed_only_t'] = Q[Q.seaweed].groupby('year').t.sum()
out['aquaculture_value_usd1000'] = vy; out.to_csv(os.path.join(OUT, 'macro_seaweed_by_year.csv'), encoding='utf-8-sig')
cty.rename('t').to_frame().assign(share=lambda d: d.t / tot).to_csv(os.path.join(OUT, f'macro_seaweed_by_country_{last}.csv'), encoding='utf-8-sig')
sp.rename('t').to_frame().to_csv(os.path.join(OUT, f'macro_seaweed_by_species_{last}.csv'), encoding='utf-8-sig')
