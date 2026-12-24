# -*- coding: utf-8 -*-
"""Reusable constraint layers: shared sensory limit, legal maxima from the regulatory census, iodine budget per serving."""
import os, json
import numpy as np
import pandas as pd
from .paths import RESULTS

JURISDICTIONS = ['China', 'EU', 'USA', 'ANZ', 'Korea', 'Japan']
GUMS = ['alginic acid', 'Na alginate', 'K alginate', 'NH4 alginate', 'Ca alginate', 'PGA', 'agar', 'carrageenan', 'processed Eucheuma']
# Tolerable upper intake level for iodine, µg per day (adults); the per-serving budget is UL/3 by default [assumption].
IODINE_UL = {'China': 600, 'EU': 600, 'USA': 1100, 'ANZ': 1100, 'Korea': 2400, 'Japan': 3000}


# ---------------------------------------------------------------------------------------------------- sensory limit
def sensory_slopes(contrasts, dims=('colour', 'aroma', 'taste', 'texture'), dmax=6):
    """Through-origin slope per dimension (change in hedonic score, fraction of scale, per 1 % dried seaweed)."""
    p = contrasts[contrasts.dose <= dmax].groupby(['dim', 'study_id', 'species_latin', 'dose']).rel.mean().reset_index()
    out = {}
    for k in dims:
        g = p[p.dim == k]
        out[k] = float(g.dose @ g.rel / (g.dose @ g.dose)) if len(g) else np.nan
    return out, p


def sensory_cap(contrasts=None, tol=0.0625, n_boot=2000, seed=42, dmax=6):
    """Highest dried-seaweed dose (%) at which no sensory dimension loses more than `tol` of the scale.
    Returns dict(cap, lo, hi, binding, taste_share). `contrasts` defaults to results/sensory_contrasts.csv."""
    if contrasts is None:
        contrasts = pd.read_csv(os.path.join(RESULTS, 'sensory_contrasts.csv'), encoding='utf-8-sig')
    dims = ['colour', 'aroma', 'taste', 'texture']
    def cap(b):
        c = {k: (tol / -v if v < 0 else np.inf) for k, v in b.items() if not np.isnan(v)}
        k = min(c, key=c.get); return c[k], k
    b0, p = sensory_slopes(contrasts, dims, dmax); c0, k0 = cap(b0)
    S = p.study_id.unique(); rng = np.random.default_rng(seed); C, K = [], []
    for _ in range(n_boot):
        d = pd.concat([p[p.study_id == s] for s in rng.choice(S, len(S))])
        b = {k: (lambda g: float(g.dose @ g.rel / (g.dose @ g.dose)) if len(g) else np.nan)(d[d.dim == k]) for k in dims}
        c, k = cap(b); C.append(min(c, dmax)); K.append(k)
    return dict(cap=c0, lo=float(np.percentile(C, 2.5)), hi=float(np.percentile(C, 97.5)), binding=k0,
                taste_share=float(np.mean(np.array(K) == 'taste')), studies=len(S))


def load_sensory_cap():
    """Sensory limit computed by pipelines/11_sensory_constraint.py."""
    return json.load(open(os.path.join(RESULTS, 'sensory_cap.json')))


# ---------------------------------------------------------------------------------------------------- legal maxima
def regulatory_table():
    """Cells of the census (pipelines/20_regulatory_census.py): food x gum x jurisdiction -> max_pct
    (inf = permitted without a number; 0 = no authorisation found; NaN = unresolved)."""
    return pd.read_csv(os.path.join(RESULTS, 'e1_census_cells.csv'), encoding='utf-8-sig')


def legal_max(food, gum, jurisdiction, table=None):
    """Legal maximum (% of food) for a gum in a census food in one jurisdiction; None = no numeric limit."""
    t = regulatory_table() if table is None else table
    r = t[(t.food == food) & (t.gum == gum) & (t.jurisdiction == jurisdiction)]
    if r.empty:
        raise KeyError((food, gum, jurisdiction))
    v = float(r.max_pct.iloc[0])
    if np.isnan(v):
        raise ValueError(f'unresolved cell: {food} / {gum} / {jurisdiction}')
    return None if np.isinf(v) else v


def apply_legal_caps(problem, food, gum_vars, jurisdiction, table=None):
    """gum_vars: {decision variable: census gum name}. Sets each variable's upper bound to the legal maximum;
    a gum with no authorisation is fixed at 0."""
    for var, gum in gum_vars.items():
        m = legal_max(food, gum, jurisdiction, table)
        if m is not None:
            problem.cap(var, m, f'{jurisdiction} legal maximum for {gum} in {food}')
    return problem


# ---------------------------------------------------------------------------------------------------- iodine
def iodine_budget_ug(jurisdiction, share_of_ul=1 / 3):
    return IODINE_UL[jurisdiction] * share_of_ul


def add_iodine_budget(problem, iodine_ug_per_pct, jurisdiction, serving_g=100, share_of_ul=1 / 3, const=0.0):
    """iodine_ug_per_pct: {variable: µg iodine contributed per serving by 1 % of the ingredient in a `serving_g` serving}."""
    return problem.add_response('iodine per serving (µg)', iodine_ug_per_pct, const=const,
                                upper=iodine_budget_ug(jurisdiction, share_of_ul), note=f'{jurisdiction} UL × {share_of_ul:.2f}')


def iodine_ug_per_pct(iodine_mg_per_kg_dry, serving_g=100):
    """µg iodine in a serving per 1 % (dry basis) of a seaweed with the given iodine content."""
    return iodine_mg_per_kg_dry * serving_g / 100   # 1 % of 100 g = 1 g dry seaweed; mg/kg = µg/g
