# -*- coding: utf-8 -*-
"""Case 1 (v4): 100 g rice-porridge gel for older people with dysphagia.
v3 -> v4: agar removed from the decision set (E181: adhesiveness/cohesiveness fail at the hardness-derived doses; E074: agar softens a starch gel);
gel doses only where measured in porridge by the Japanese method (Saito & Asakura 2016): kappa 0.2 % grade I, 0.1 % II; iota 0.6-0.8 % II;
nori free glutamate treated as an interval from measured harvests instead of 13.78 mg per 1 %. Korea added (UL 2400 ug/d, society copy of KDRI 2025)."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import json, itertools, os, pandas as pd
OUT = RESULTS
UL = {'China/EU': 600, 'US/ANZ': 1100, 'Korea': 2400, 'Japan': 3000}          # ug/day; meal budget = UL/3 [assumption]
GLU = {'low (E016 min)': 2.8, 'E013 dried sheets, mean of wild type and mutant': 6.75, 'v3 value': 13.78, 'high (E016 max)': 25.5}   # mg per 1 g nori
SC = json.load(open(os.path.join(RESULTS, 'sensory_cap.json')))
rows = []
for (j, ul), (g, v), cap in itertools.product(UL.items(), GLU.items(), (SC['cap_lo'], SC['cap'], SC['cap_hi'], 1, 2, 4)):
    b = ul / 3; n = min(cap, b / 14); d = max(0, (b - 14 * n) / 110)
    rows.append(dict(jurisdiction=j, nori_glu=g, nori_pct=n, glu_mg=v * n + .25 * d, iodine_ug=14 * n + 110 * d, dashi_g=d, Na_mg=393.4 * .3 + 17 + 6.1 * n + .73 * d,
                     binding='nori cap' if cap < b / 14 else 'iodine', share_of_236mg_trial_dose=(v * n + .25 * d) / 236))
R = pd.DataFrame(rows); R.to_csv(os.path.join(OUT, 'case1_older_adults.csv'), index=False, encoding='utf-8-sig')
print(R[R.nori_pct.isin([1, 2])].round(2).to_string())
print('kombu dashi only, mg Glu:', {j: round(u / 3 / 110 * .25, 2) for j, u in UL.items()})
print('Glu per ug I: nori', [round(v / 14, 2) for v in GLU.values()], 'kombu dashi', round(.25 / 110, 4))
