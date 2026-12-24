# -*- coding: utf-8 -*-
"""Repository paths. Override the database with the environment variable SEAWEEDOPT_DB."""
import os, sqlite3

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATA = os.path.join(ROOT, 'data')
INPUTS = os.path.join(DATA, 'inputs')
RAW = os.path.join(DATA, 'raw')
DB = os.environ.get('SEAWEEDOPT_DB', os.path.join(DATA, 'macroalgae_food_design_v0.5.sqlite'))
RESULTS = os.environ.get('SEAWEEDOPT_RESULTS', os.path.join(ROOT, 'results'))
FIGURES = os.environ.get('SEAWEEDOPT_FIGURES', os.path.join(ROOT, 'figures'))
for _d in (RESULTS, FIGURES):
    os.makedirs(_d, exist_ok=True)


def connect(db=None):
    """Read-only connection to the SQLite database."""
    p = os.path.abspath(db or DB).replace('\\', '/')
    return sqlite3.connect(f'file:{p}?mode=ro', uri=True)
