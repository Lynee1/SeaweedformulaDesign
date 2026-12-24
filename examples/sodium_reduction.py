# -*- coding: utf-8 -*-
"""Example: minimise sodium in a comminuted meat product with salt, kappa-carrageenan and acid-washed nori.
Uses the training data written by pipelines/31_case_sodium.py and the shared sensory limit (11_sensory_constraint.py).
Responses are within-study changes vs the 1.5 % NaCl reference: hardness (fraction), cooking loss (fraction),
overall acceptability (fraction of scale). Run the pipeline first: python pipelines/run_all.py"""
import os, sys, argparse
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import pandas as pd
from seaweedopt import FormulationProblem, fit_through_origin, load_sensory_cap, apply_legal_caps
from seaweedopt.paths import RESULTS, INPUTS

NA_PER_PCT_NACL = 393.4      # mg Na per 100 g product per 1 % NaCl
NA_MEAT = 19.67              # mg Na per 100 g from the meat block
REF = 1.5                    # reference NaCl, %
X, Y = ['dNaCl', 'carr', 'sw'], ['hard', 'cook', 'oa']


def build(c, use_carr=True, use_nori=True, food=None, jurisdiction=None, tol=(-.10, .10, -.0625)):
    nori_na = float(pd.read_csv(os.path.join(INPUTS, 'demo_b_results.csv'), encoding='utf-8-sig').query("option=='nori_acidwash'").na_mg100_dw.iloc[0])
    p = FormulationProblem('reduced-sodium comminuted meat')
    p.add_variable('NaCl', 0, REF, 'reference salt level')
    p.add_variable('carrageenan', 0, 2.0 if use_carr else 0, 'data range')
    p.add_variable('nori', 0, load_sensory_cap()['cap'] if use_nori else 0, 'shared sensory limit')
    if food and jurisdiction:
        apply_legal_caps(p, food, {'carrageenan': 'carrageenan'}, jurisdiction)
    for y, lo, up in [('hard', tol[0], None), ('cook', None, tol[1]), ('oa', tol[2], None)]:
        # change = c_dNaCl * (REF - NaCl) + c_carr * carr + c_sw * nori
        p.add_response(y, {'NaCl': -c[y, 'dNaCl'], 'carrageenan': c[y, 'carr'], 'nori': c[y, 'sw']}, const=c[y, 'dNaCl'] * REF, lower=lo, upper=up)
    p.minimise({'NaCl': NA_PER_PCT_NACL, 'nori': nori_na / 100}, const=NA_MEAT)
    return p


def reduction(sol):
    return 100 * (1 - sol.objective / (NA_MEAT + NA_PER_PCT_NACL * REF))


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--food'); a.add_argument('--jurisdiction'); o = a.parse_args()
    D = pd.read_csv(os.path.join(RESULTS, 'case2_v42_training.csv'), encoding='utf-8-sig'); c = fit_through_origin(D, X, Y)
    for name, kw in {'salt only': dict(use_carr=False, use_nori=False), '+ carrageenan': dict(use_nori=False), '+ nori': dict(use_carr=False)}.items():
        s = build(c, food=o.food, jurisdiction=o.jurisdiction, **kw).solve()
        print(f'{name:15s}', f'sodium cut {reduction(s):5.1f} %' if s.status == 'optimal' else s.status, s)
