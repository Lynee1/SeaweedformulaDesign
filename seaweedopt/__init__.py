# -*- coding: utf-8 -*-
"""seaweedopt: constrained formulation design for foods made with seaweed and seaweed-derived ingredients."""
from .optimizer import FormulationProblem, Solution, Response
from .surrogate import fit_through_origin, bootstrap_studies
from .constraints import (sensory_cap, load_sensory_cap, legal_max, apply_legal_caps, regulatory_table,
                          add_iodine_budget, iodine_budget_ug, iodine_ug_per_pct, IODINE_UL, JURISDICTIONS, GUMS)
__version__ = '0.5.0'
