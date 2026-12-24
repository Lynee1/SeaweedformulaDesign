# -*- coding: utf-8 -*-
"""Macro M2/M3: where seaweed goes (FAOSTAT FBS item 2775 'Aquatic Plants', 2010-2024) and trade/value (UN Comtrade, HS 121221
edible seaweed, 121229 other seaweed, 130231 agar, 130239 other thickeners incl. carrageenan [mixed code], 391310 alginates)."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, json, glob, pandas as pd, numpy as np
OUT = RESULTS
F = pd.read_csv(os.path.join(RAW, 'faostat', 'fbs_aquatic_plants.csv'))
F = F[(F['Item Code'] == 2775)]
reg = F['Area Code'] >= 5000; W = F[F.Area == 'World']; C = F[~reg & (F.Area != 'World')]
print('units', F.groupby('Element').Unit.first().to_dict())
el = ['Production', 'Import quantity', 'Export quantity', 'Domestic supply quantity', 'Food', 'Other uses (non-food)', 'Feed', 'Residuals']
w = W[W.Element.isin(el)].pivot_table(index='Year', columns='Element', values='Value'); print('\nWORLD (1000 t)'); print(w.round(0).tail(6))
last = int(C.Year.max()); print('last year', last)
wl = w.loc[last]; print(f"{last}: food share of domestic supply {wl['Food']/wl['Domestic supply quantity']:.3f}; non-food {wl['Other uses (non-food)']/wl['Domestic supply quantity']:.3f}; feed {wl.get('Feed', np.nan)/wl['Domestic supply quantity']:.3f}")
ky = C[(C.Element == 'Food supply quantity (kg/capita/yr)') & (C.Year == last)].set_index('Area').Value.sort_values(ascending=False)
fd = C[(C.Element == 'Food') & (C.Year == last)].set_index('Area').Value.sort_values(ascending=False)
print('\ncountries with data', len(ky), '| >=1 kg/cap', int((ky >= 1).sum()), '| >=0.1', int((ky >= .1).sum()), '| zero', int((ky == 0).sum()))
print('top per-capita', ky.head(12).round(2).to_dict())
print('food tonnage share top5', (fd / fd.sum()).head(6).round(3).to_dict())
wk = W[(W.Element == 'Food supply quantity (kg/capita/yr)')].set_index('Year').Value; print('world kg/cap', wk.tail(6).to_dict())
# population-weighted share of world population living where supply < 0.1 kg/cap
pop = F[(F.Element == 'Food') ].copy()
P = C[C.Year == last].pivot_table(index='Area', columns='Element', values='Value')
P['pop_m'] = P['Food'] * 1e6 / P['Food supply quantity (kg/capita/yr)'].replace(0, np.nan) / 1e6  # 1000 t -> kg / (kg/cap) -> persons; in millions
P.to_csv(os.path.join(OUT, f'macro_fbs_aquatic_plants_{last}.csv'), encoding='utf-8-sig'); w.to_csv(os.path.join(OUT, 'macro_fbs_world.csv'), encoding='utf-8-sig')
# ---------- trade
rep = {r['reporterCode']: r['reporterDesc'] for r in json.load(open(os.path.join(RAW, 'comtrade', 'Reporters.json'), encoding='utf-8'))['results']}
rows = []
for p in glob.glob(os.path.join(RAW, 'comtrade', 'ct_*.json')):
    d = json.load(open(p, encoding='utf-8'))
    for r in d.get('data', []): rows.append(dict(flow=r['flowCode'], year=r['refYear'], reporter=rep.get(r['reporterCode'], r['reporterCode']), hs=r['cmdCode'], kg=r.get('netWgt') or (r['qty'] if r.get('qtyUnitCode') == 8 else np.nan), usd=r['primaryValue']))
T = pd.DataFrame(rows).drop_duplicates(); T.to_csv(os.path.join(OUT, 'macro_comtrade_long.csv'), index=False, encoding='utf-8-sig')
X = T[T.flow == 'X']; g = X.groupby(['year', 'hs'])[['kg', 'usd']].sum(); g['usd_per_kg'] = g.usd / g.kg
print('\nWORLD EXPORTS (sum of reporters)'); print((g.unstack('hs')['usd'] / 1e6).round(0)); print(g.unstack('hs')['usd_per_kg'].round(2))
print('kt', (g.unstack('hs')['kg'] / 1e6).round(1).loc[[2014, 2019, 2023]])
for hs in ('121221', '121229', '130231', '130239', '391310'):
    s = X[(X.year == 2023) & (X.hs == hs)].groupby('reporter').usd.sum().sort_values(ascending=False); print(hs, 'top exporters 2023 share', (s / s.sum()).head(5).round(3).to_dict())
M = T[(T.flow == 'M') & (T.year == 2023)]
for hs in ('121221', '130231', '130239', '391310'):
    s = M[M.hs == hs].groupby('reporter').usd.sum().sort_values(ascending=False); print(hs, 'top importers 2023 share', (s / s.sum()).head(6).round(3).to_dict())
