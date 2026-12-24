# -*- coding: utf-8 -*-
"""Linear surrogates for within-study changes, fitted through the origin, with study-level bootstrap."""
import numpy as np
import pandas as pd


def fit_through_origin(d, X, Y):
    """Least squares without intercept for each response in Y on predictors X. Rows with a missing response are dropped
    per response; a coefficient is NaN when its predictor never varies in the data for that response."""
    c = {}
    for y in Y:
        g = d[d[y].notna()]; A = g[X].values
        b = np.linalg.lstsq(A, g[y].values, rcond=None)[0]
        for x, v, col in zip(X, b, A.T):
            c[y, x] = v if np.any(col) else np.nan
    return c


def bootstrap_studies(d, X, Y, n=2000, seed=1, study='study_id'):
    """Refit on resamples of whole studies; resamples with any undetermined coefficient are discarded and redrawn."""
    rng = np.random.default_rng(seed); S = d[study].unique(); out = []
    while len(out) < n:
        c = fit_through_origin(pd.concat([d[d[study] == s] for s in rng.choice(S, len(S))]), X, Y)
        if not any(np.isnan(v) for v in c.values()):
            out.append(c)
    return out
