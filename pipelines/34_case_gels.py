# -*- coding: utf-8 -*-
"""Case 3 — molecular gastronomy with seaweed hydrocolloids (public data only).

(a) Alginate 'seaweed caviar' by direct spherification in calcium lactate.
    Surrogates fitted here on the 27 tabulated CCD runs of Jeong et al. 2020 (Foods 9:180, doi 10.3390/foods9020180):
      rupture strength RS (kPa) and diameter D (mm) = linear in alginate A (%), bath C (%), T (°C), t (min);
      valid only inside A 1.2–3.6, C 0.5–4.5, T 5–85, t 6–30 (enforced as bounds).
    Bead Ca 1.67–2.63 mg/g and Na: theoretical 11.6% of alginate (Na-alginate formula weight), measured 0.278 mg/g at A=2.4.
    Decision: A, C, T, t and bead mass fraction phi in the served product. Objective: maximise phi, then minimise alginate.
    Scenarios (regulation_perm.csv; conflicts kept):
      CN jelly (GB 2760-2024 16.01): calcium lactate as served <= 6.0 g/kg  [ASSUMPTION: bead-bound Ca counted as Ca lactate, 13.0% Ca]
      CN beverage: calcium lactate not permitted in liquid beverages -> infeasible (flag)
      US: calcium lactate GMP; CaCl2 bath variant capped at 0.1% (jams/jellies) as CaCl2 equivalent of bead Ca (36.1% Ca)
      EU: GMP; jelly mini-cup format prohibited for E401/E406/E407 -> format infeasible, loose beads allowed
      Codex: GMP baseline
(b) Warm-served gel: agar vs kappa-carrageenan + KCl. kappa melting T vs total K+ (Tm = a + b ln C_T) fitted on the
    DB series HF2-0012..0019 (doi 10.5772/36619). Requirement Tm >= serving T + 5 °C.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from seaweedopt.paths import RESULTS, INPUTS, RAW, FIGURES, connect
import os, json, re
import numpy as np, pandas as pd
import pyomo.environ as pyo

SP = pd.read_csv(os.path.join(INPUTS, "molgastro", "sphere_params.csv"), encoding="utf-8-sig")
GP = pd.read_csv(os.path.join(INPUTS, "molgastro", "gel_params.csv"), encoding="utf-8-sig")

# ---------- (a) surrogate fit ----------
j = SP[SP.doi_or_url.astype(str).str.contains("foods9020180") & SP.variable.str.contains("CCD run")].copy()
j["run"] = j.variable.str.extract(r"run (\d+)").astype(int)
j["kind"] = np.where(j.variable.str.contains("rupture"), "RS", "D")
num = lambda s: float(re.findall(r"[\d.]+", str(s))[0])
j["A"] = j.alginate_pct.map(num); j["C"] = j.Ca_bath_conc.map(num); j["t"] = j.time.map(num)
j["T"] = j.conditions.str.extract(r"gelation temperature (\d+)").astype(float)
w = j.pivot_table(index=["run", "A", "C", "T", "t"], columns="kind", values="value", aggfunc="first").reset_index()
w["RS"] = w.RS.astype(float); w["D"] = w.D.astype(float)
X = np.c_[np.ones(len(w)), w[["A", "C", "T", "t"]].values]


def fit(y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    pred = X @ b; r2 = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    loo = [];  # leave-one-out Q2
    for i in range(len(y)):
        m = np.ones(len(y), bool); m[i] = False
        bi, *_ = np.linalg.lstsq(X[m], y[m], rcond=None); loo.append(X[i] @ bi)
    q2 = 1 - ((y - np.array(loo)) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return b, r2, q2


bRS, r2RS, q2RS = fit(w.RS.values); bD, r2D, q2D = fit(w.D.values)
CA_BEAD = 2.63          # mg Ca/g bead, upper end measured (worst case)
NA_FRAC = 0.116         # Na mass fraction of sodium alginate
CA_LACT, CA_CL2 = 0.130, 0.361

SCEN = {
    "China (jelly, 16.01)":        dict(ca_lactate_max_gkg=6.0, feasible=True),
    "China (liquid beverage)":     dict(feasible=False, why="calcium lactate not permitted in liquid beverages (GB 2760-2024)"),
    "US (calcium lactate)":        dict(feasible=True),
    "US (CaCl2 bath variant)":     dict(cacl2_max_gkg=1.0, feasible=True),
    "EU (loose beads)":            dict(feasible=True, note="jelly mini-cup format prohibited for E401/E406/E407"),
    "Codex (GMP)":                 dict(feasible=True),
}


def solve_bead(rs_min, d_lo=2.6, d_hi=3.1, phi_max=0.5, scen=None):
    s = SCEN[scen]
    if not s["feasible"]: return dict(status="infeasible (regulatory)", why=s["why"])
    m = pyo.ConcreteModel()
    m.A = pyo.Var(bounds=(1.2, 3.6)); m.C = pyo.Var(bounds=(0.5, 4.5)); m.T = pyo.Var(bounds=(5, 85)); m.t = pyo.Var(bounds=(6, 30))
    m.phi = pyo.Var(bounds=(0, phi_max))
    RS = bRS[0] + bRS[1] * m.A + bRS[2] * m.C + bRS[3] * m.T + bRS[4] * m.t
    D = bD[0] + bD[1] * m.A + bD[2] * m.C + bD[3] * m.T + bD[4] * m.t
    m.rs = pyo.Constraint(expr=RS >= rs_min); m.dl = pyo.Constraint(expr=D >= d_lo); m.dh = pyo.Constraint(expr=D <= d_hi)
    bind = "bead-load ceiling (assumption)"
    if "ca_lactate_max_gkg" in s:   # phi * Ca_bead[mg/g] / 0.13 -> g Ca-lactate per kg product
        m.reg = pyo.Constraint(expr=m.phi * CA_BEAD / CA_LACT <= s["ca_lactate_max_gkg"]); bind = "calcium lactate limit"
    if "cacl2_max_gkg" in s:
        m.reg = pyo.Constraint(expr=m.phi * CA_BEAD / CA_CL2 <= s["cacl2_max_gkg"]); bind = "CaCl2 limit"
    m.o = pyo.Objective(expr=-1000 * m.phi + m.A)
    r = pyo.SolverFactory("appsi_highs").solve(m, load_solutions=False)
    if r.solver.termination_condition != pyo.TerminationCondition.optimal:
        return dict(status="infeasible (texture window)")
    m.solutions.load_from(r)
    phi = pyo.value(m.phi); A = pyo.value(m.A)
    return dict(status="optimal", phi=round(phi, 3), A=round(A, 2), C=round(pyo.value(m.C), 2), T=round(pyo.value(m.T), 1),
                t=round(pyo.value(m.t), 1), RS=round(pyo.value(RS)), D=round(pyo.value(D), 2),
                Na_mg_per_100g=round(phi * 0.278 * A / 2.4 * 100, 1), Na_upper_mg_per_100g=round(phi * A / 100 * NA_FRAC * 1e5, 1), Ca_mg_per_100g=round(phi * CA_BEAD * 100, 1),
                binding=bind if phi < phi_max - 1e-6 else "bead-load ceiling (assumption)", note=s.get("note", ""))


rows = []
for rs in (1500, 2500, 3500, 4500):
    for sc in SCEN:
        rows.append(dict(scenario=sc, RS_min_kPa=rs, **solve_bead(rs, scen=sc)))
bead = pd.DataFrame(rows)

# ---------- (b) warm gel ----------
g = GP[GP.param_id.astype(str).isin([f"DB:HF2-00{i}" for i in (12, 13, 14, 16, 17, 18, 19)])].copy()
g["CT"] = g.conditions.str.extract(r"CT = ([\d.]+) mM").astype(float); g["Tm"] = g.value.astype(float)
b1, b0 = np.polyfit(np.log(g.CT), g.Tm, 1)
r2g = np.corrcoef(np.log(g.CT), g.Tm)[0, 1] ** 2
warm = []
for Tserve in (40, 50, 60, 70):
    need = Tserve + 5
    CT = float(np.exp((need - b0) / b1))
    K_mg100 = CT * 39.098 / 10            # mM -> mg K per 100 g (density ~1)
    agar_ok = need <= 79                  # lowest agar melting T in the data set (1.5% agar, 79 °C)
    warm.append(dict(serve_C=Tserve, kappa_CT_mM=round(CT, 1), kappa_K_mg_per_100g=round(K_mg100),
                     kappa_within_data=CT <= 204.1, agar_feasible=agar_ok))
warm = pd.DataFrame(warm)

out = RESULTS
w[["run", "A", "C", "T", "t", "D", "RS"]].to_csv(os.path.join(out, "jeong2020_ccd27.csv"), index=False, encoding="utf-8-sig")
bead.to_csv(os.path.join(out, "case3_beads.csv"), index=False, encoding="utf-8-sig")
warm.to_csv(os.path.join(out, "case3_warmgel.csv"), index=False, encoding="utf-8-sig")
json.dump(dict(RS_coef=list(map(float, bRS)), RS_R2=r2RS, RS_Q2=q2RS, D_coef=list(map(float, bD)), D_R2=r2D, D_Q2=q2D,
               kappa_Tm_fit=dict(a=float(b0), b_ln=float(b1), R2=float(r2g), n=int(len(g)))),
          open(os.path.join(out, "case3_fits.json"), "w"), indent=1)
pd.set_option("display.width", 250)
print(f"RS R2={r2RS:.3f} Q2={q2RS:.3f} coef={np.round(bRS, 3)}; D R2={r2D:.3f} Q2={q2D:.3f}; n={len(w)}")
print(f"kappa Tm = {b0:.1f} + {b1:.2f} ln CT (R2 {r2g:.3f}, n {len(g)})")
print(bead.drop(columns=["note", "why"], errors="ignore").to_string()); print(warm.to_string())
