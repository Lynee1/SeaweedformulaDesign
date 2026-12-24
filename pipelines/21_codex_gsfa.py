# -*- coding: utf-8 -*-
"""v4.4: Codex GSFA (CXS 192, updated to CAC49, 2026; GSFA Online read 2026-12-24) status of the nine gums in the 21 census foods.
Coding: 1 = permitted (Table 3 GMP, Table 1/2 GMP provision, or numeric provision); 0 = no provision. Category choices and notes in CAT.
Commodity standards' own additive sections (e.g. CXS 296 jams, CXS 88/89/98 meat) were not read; jam and sauce coded from GSFA only."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, pandas as pd
OUT = RESULTS
G = ['alginic acid', 'Na alginate', 'K alginate', 'NH4 alginate', 'Ca alginate', 'PGA', 'agar', 'carrageenan', 'processed Eucheuma']
ALL = [1] * 9; T3 = [1, 1, 1, 1, 1, 0, 1, 1, 1]
CAT = {  # food: (category, status list, note)
 'cake': ('07.2.1', ALL, 'Table 3; PGA 3,000 mg/kg'),
 'gluten-free bread': ('07.1.1.1', ALL, 'Table 3; PGA 4,000 mg/kg'),
 'Asian noodles, fresh': ('06.4.1 (Annex)', [1, 1, 0, 0, 0, 1, 1, 1, 1], 'Note 211 noodles only; PGA 10,000 (Note 370)'),
 'Asian noodles, dried': ('06.4.2 (Annex)', ALL, 'Note 256; PGA 5,000'),
 'instant noodles': ('06.4.3 / CXS 249', [1, 1, 0, 0, 0, 1, 1, 1, 1], 'CXS 249 lists 400, 401, 406, 407, 407a; PGA 5,000 (Note 194)'),
 'fresh wheat pasta': ('06.4.1 (Annex)', [0] * 9, 'Note 211 restricts to noodles'),
 'rice noodles / rice cake': ('06.4.2 / 06.7', T3, 'PGA only for dried noodles'),
 'poultry sausage': ('08.3.2', ALL, 'Table 3; PGA 3,000; commodity standards not read'),
 'hamburger patty, raw': ('08.1.2 (Annex)', [0, 1, 0, 0, 0, 0, 1, 1, 1], 'Note 281: only if other ingredients besides meat'),
 'fish balls / surimi': ('09.2.4.1 (Annex)', [1, 1, 0, 0, 0, 0, 1, 1, 1], 'Notes 325, 16, 241'),
 'flavoured yoghurt': ('01.7', ALL, 'Table 3; PGA 6,000'),
 'ice cream (dairy)': ('01.7', ALL, 'Table 3; PGA 6,000'),
 'fruit-flavoured drink': ('14.1.4.2', ALL, 'Table 3; PGA 500'),
 'dessert jelly, large': ('04.1.2.9', ALL, 'Table 3; PGA 6,000'),
 'gummy / soft candy': ('05.2.2', ALL, 'Table 3; PGA 5,000'),
 'fruit jam': ('04.1.2.5', T3, 'Table 3 per GSFA; PGA excludes CXS 296 jams; CXS 296 not read'),
 'puffed cereal snack': ('15.1', ALL, 'Table 3; PGA 3,000'),
 'semi-solid sauce': ('12.6.2', T3, 'PGA only chili sauce (Note 576)'),
 'plant-based burger': ('06.8.8', T3, 'no PGA provision'),
 'ready-to-eat soup': ('12.5.1', ALL, 'Table 3; PGA 10,000'),
 'adult medical / dysphagia gel': ('13.3', ALL, 'Table 3; PGA 1,200'),
}
D = pd.read_csv(os.path.join(OUT, 'e1_census_cells.csv'), encoding='utf-8-sig')
P = D.assign(ok=D.max_pct.fillna(0) > 0).pivot_table(index=['food', 'gum'], columns='jurisdiction', values='ok', aggfunc='first')
rows = [dict(food=f, gum=g, codex_category=c, codex=s[i], codex_note=n) for f, (c, s, n) in CAT.items() for i, g in enumerate(G)]
C = pd.DataFrame(rows).set_index(['food', 'gum']); assert set(C.index) == set(P.index), set(P.index) ^ set(C.index)
M = P.join(C); M['n6'] = M[['China', 'EU', 'USA', 'ANZ', 'Korea', 'Japan']].sum(1)
M.reset_index().to_csv(os.path.join(OUT, 'e1_codex_gsfa.csv'), index=False, encoding='utf-8-sig')
print('Codex permits', int(M.codex.sum()), 'of', len(M))
print(pd.crosstab(M.n6, M.codex))
print('Codex no provision, permitted in >=5 jurisdictions:'); print(M[(M.codex == 0) & (M.n6 >= 5)].index.tolist())
print('permitted by Codex but in <=3 jurisdictions:', int(((M.codex == 1) & (M.n6 <= 3)).sum()))
