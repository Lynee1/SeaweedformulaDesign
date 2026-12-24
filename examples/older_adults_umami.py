# -*- coding: utf-8 -*-
"""Example: maximise free glutamate from nori and kombu dashi in a 100 g porridge gel under an iodine budget
(one third of the UL per meal) and the shared sensory limit on dried seaweed. Values per 1 % of product:
nori iodine 14 µg (composition table), kombu dashi (3 % kombu, simmered) iodine 110 µg and glutamate 0.25 mg.
Run the pipeline first: python pipelines/run_all.py"""
import os, sys, argparse
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt import FormulationProblem, load_sensory_cap, add_iodine_budget, JURISDICTIONS

GLU_NORI = {'low (late harvest)': 2.8, 'dried sheets': 6.75, 'high (first harvest)': 25.5}   # mg glutamate per 1 % nori

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--jurisdiction', default='China', choices=JURISDICTIONS); o = a.parse_args()
    for label, g in GLU_NORI.items():
        p = FormulationProblem('umami porridge gel')
        p.add_variable('nori', 0, None).cap('nori', load_sensory_cap()['cap'], 'shared sensory limit')
        p.add_variable('kombu_dashi', 0, 100)
        add_iodine_budget(p, {'nori': 14, 'kombu_dashi': 110}, o.jurisdiction)
        p.maximise({'nori': g, 'kombu_dashi': 0.25})
        s = p.solve(); print(f'{label:22s} glutamate {s.objective:5.2f} mg/100 g |', s)
