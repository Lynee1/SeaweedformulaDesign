# -*- coding: utf-8 -*-
"""Checks that the pipeline reproduces the published numbers and that the library agrees with the pipeline.
Runs the pipeline first if results are missing (about 2-3 minutes)."""
import os, sys, json, subprocess
import pandas as pd
import pytest
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, ROOT)
from seaweedopt import FormulationProblem, fit_through_origin, legal_max, add_iodine_budget
from seaweedopt.paths import RESULTS

if not os.path.exists(os.path.join(RESULTS, 'cost_nori_sweep.csv')):
    subprocess.run([sys.executable, os.path.join(ROOT, 'pipelines', 'run_all.py')], check=True)
rd = lambda f: pd.read_csv(os.path.join(RESULTS, f), encoding='utf-8-sig')
CAP = json.load(open(os.path.join(RESULTS, 'sensory_cap.json')))


def test_sensory_cap():
    assert CAP['cap'] == pytest.approx(1.1176, abs=1e-3) and CAP['binding'] == 'taste'
    assert (CAP['cap_lo'], CAP['cap_hi']) == pytest.approx((0.624, 1.313), abs=1e-3)
    assert CAP['binding_share']['taste'] == pytest.approx(0.92, abs=0.01)


def test_sensory_sensitivity():
    s = rd('sensory_sensitivity.csv').set_index('case').cap
    assert list(s.round(1)) == [1.1, 0.7, 1.6, 1.3]


def test_regulatory_census():
    c = rd('e1_census_cells.csv'); n = c.assign(ok=c.max_pct > 0).groupby(['food', 'gum']).ok.sum()
    assert len(n) == 189 and c.max_pct.notna().all() and (n == 6).sum() == 66 and (n == 1).sum() == 0
    assert rd('e1_codex_gsfa.csv').codex.sum() == 161
    assert legal_max('poultry sausage', 'carrageenan', 'USA') == pytest.approx(0.5)


def test_sodium_routes():
    r = rd('case2_v42_routes.csv').set_index('route')
    assert r.loc['salt only', 'red'] == pytest.approx(8.2, abs=.05)
    assert r.loc['kappa-carrageenan', 'red'] == pytest.approx(21.7, abs=.05) and r.loc['kappa-carrageenan', 'carr'] == pytest.approx(.48, abs=.005)
    assert r.loc['nori (sensory cap)', 'red'] == pytest.approx(20.3, abs=.05) and r.loc['nori (sensory cap)', 'sw'] == pytest.approx(.71, abs=.005)


def test_cost():
    c = rd('cost_nori_sweep.csv'); q = c[(c.target_red_pct == 20)].set_index(['nori_price', 'option']).cost_usd_per_t
    assert q[(17.98, 'nori')] == pytest.approx(124.0, abs=.5) and q[(4.05, 'nori')] == pytest.approx(27.7, abs=.5) and q[(17.98, 'carrageenan')] == pytest.approx(37.2, abs=.5)


def test_library_matches_sodium_pipeline():
    sys.path.insert(0, os.path.join(ROOT, 'examples')); import sodium_reduction as S
    c = fit_through_origin(rd('case2_v42_training.csv'), S.X, S.Y); r = rd('case2_v42_routes.csv').set_index('route')
    for kw, route in [(dict(use_carr=False, use_nori=False), 'salt only'), (dict(use_nori=False), 'kappa-carrageenan'), (dict(use_carr=False), 'nori (sensory cap)')]:
        assert S.reduction(S.build(c, **kw).solve()) == pytest.approx(r.loc[route, 'red'], abs=1e-6)


def test_library_matches_older_adults_pipeline():
    r = rd('case1_older_adults.csv'); r = r[(r.jurisdiction == 'China/EU') & ((r.nori_pct - CAP['cap']).abs() < 1e-9) & (r.nori_glu == 'high (E016 max)')].iloc[0]
    p = FormulationProblem().add_variable('nori', 0, CAP['cap']).add_variable('dashi', 0, 100)
    add_iodine_budget(p, {'nori': 14, 'dashi': 110}, 'China'); p.maximise({'nori': 25.5, 'dashi': .25})
    assert p.solve().objective == pytest.approx(r.glu_mg, abs=1e-6)


def test_infeasible_reported():
    p = FormulationProblem().add_variable('x', 0, 1).add_response('r', {'x': 1}, lower=2).minimise({'x': 1})
    assert p.solve().status == 'infeasible'
