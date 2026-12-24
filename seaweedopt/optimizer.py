# -*- coding: utf-8 -*-
"""Constrained formulation design as a linear programme.

A formulation is a vector of decision variables (ingredient levels, usually % of the product). The designer states
  * bounds on each variable (technical range, the shared sensory limit, or a legal maximum from `regulations`),
  * linear responses (surrogate models, nutrient or contaminant budgets) with lower and/or upper limits,
  * one linear objective (cost, sodium, iodine, ...),
and the solver (HiGHS via scipy) returns the optimum and the constraints that bind it.

Responses are linear in the variables:  response = const + sum_i coef_i * x_i.
Surrogates fitted as within-study changes vs a reference are written with const = 0 (see examples/)."""
from dataclasses import dataclass, field
import numpy as np
from scipy.optimize import linprog


@dataclass
class Response:
    name: str
    coef: dict                 # variable -> coefficient
    const: float = 0.0
    lower: float = None
    upper: float = None
    note: str = ''


@dataclass
class Solution:
    status: str
    x: dict = field(default_factory=dict)
    objective: float = None
    responses: dict = field(default_factory=dict)
    binding: list = field(default_factory=list)

    def __repr__(self):
        if self.status != 'optimal':
            return f'Solution({self.status})'
        xs = ', '.join(f'{k}={v:.4g}' for k, v in self.x.items())
        return f'Solution(objective={self.objective:.4g}; {xs}; binding={self.binding})'


class FormulationProblem:
    def __init__(self, name=''):
        self.name, self.vars, self.bounds, self.bound_src, self.responses, self.objective = name, [], {}, {}, [], None

    # ---- variables -------------------------------------------------------------------------------------------------
    def add_variable(self, name, lower=0.0, upper=None, source=''):
        if name in self.vars:
            raise ValueError(f'duplicate variable {name}')
        self.vars.append(name); self.bounds[name] = [lower, upper]; self.bound_src[name] = [source or 'lower', source or 'upper']
        return self

    def cap(self, name, upper, source):
        """Tighten the upper bound of a variable (e.g. sensory limit, legal maximum); the tightest cap wins and is recorded."""
        lo, up = self.bounds[name]
        if up is None or upper < up:
            self.bounds[name][1] = upper; self.bound_src[name][1] = source
        return self

    # ---- constraints and objective -----------------------------------------------------------------------------------
    def add_response(self, name, coef, const=0.0, lower=None, upper=None, note=''):
        bad = set(coef) - set(self.vars)
        if bad:
            raise KeyError(f'unknown variables in {name}: {bad}')
        self.responses.append(Response(name, dict(coef), const, lower, upper, note)); return self

    def minimise(self, coef, const=0.0):
        self.objective = (dict(coef), const, 1); return self

    def maximise(self, coef, const=0.0):
        self.objective = (dict(coef), const, -1); return self

    # ---- solve -------------------------------------------------------------------------------------------------------
    def _row(self, coef):
        return np.array([coef.get(v, 0.0) for v in self.vars], float)

    def evaluate(self, x):
        """Response values for a given formulation dict."""
        return {r.name: r.const + sum(r.coef.get(v, 0) * x.get(v, 0) for v in self.vars) for r in self.responses}

    def solve(self, tol=1e-7):
        if self.objective is None:
            raise ValueError('set an objective with minimise() or maximise()')
        coef, const, sense = self.objective
        A, b, tags = [], [], []
        for r in self.responses:
            row = self._row(r.coef)
            if r.upper is not None:
                A.append(row); b.append(r.upper - r.const); tags.append((r.name, 'upper'))
            if r.lower is not None:
                A.append(-row); b.append(r.const - r.lower); tags.append((r.name, 'lower'))
        res = linprog(sense * self._row(coef), A_ub=np.array(A) if A else None, b_ub=np.array(b) if b else None,
                      bounds=[tuple(self.bounds[v]) for v in self.vars], method='highs')
        if res.status == 2:
            return Solution('infeasible')
        if res.status != 0:
            return Solution(res.message)
        x = dict(zip(self.vars, res.x)); binding = [f'{n} ({s})' for (n, s), q in zip(tags, res.slack if A else []) if q < tol]
        for v in self.vars:
            lo, up = self.bounds[v]
            if up is not None and up - x[v] < tol and up > (lo or 0):
                binding.append(f'{v} ≤ {up:g} [{self.bound_src[v][1]}]')
        return Solution('optimal', x, sense * res.fun + const, self.evaluate(x), binding)
