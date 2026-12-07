"""Seven-state reduced PJM model, adapted from the user's unsuffixed draft."""
import numpy as np
from scipy.special import expit
from multivarious.ode import ode4u
from grid_constants import c, v_init, v_lb, v_ub
from grid_data import generate_paths

Y_NAMES = ['G_N_MW','G_R_MW','G_F_MW','kappa_R','reliable_MW','price_target',
           'I_N','I_R','I_F','I_S','curtailment_MW','unmet_MW','annual_CO2_Mt',
           'adequacy_margin','budget','floor_unfunded','gross_revenue','retire_extra_MW_yr',
           'budget_excess','demand_MW','subsidy_outlay']

def investment_allocation(scores, lower, upper, budget):
    """Fund feasible floors first; ration impossible floors proportionally.

    Residual follows nonnegative revenue scores, with per-technology caps.
    Unallocated money remains in K. Returns spending and unmet floor dollars/yr.
    """
    if np.any(lower < 0) or np.any(upper < lower) or budget < 0:
        raise ValueError('Invalid funding bounds or budget')
    need = lower.sum()
    if need > budget:
        spend = lower * (budget / need)
        return spend, float(need-budget)
    spend = lower.copy()
    remaining = budget - need
    for _ in range(4):
        weights = np.where(upper-spend > 1e-5, np.maximum(scores, 0), 0.)
        if weights.sum() == 0 or remaining <= 1e-5:
            break
        add = np.minimum(remaining * weights/weights.sum(), upper-spend)
        spend += add
        remaining -= add.sum()
    return spend, 0.

def system(t, x, u, c):
    """Return dx/dt (7,) and diagnostics (21,); t in years, u (13,)."""
    X = x[:4]
    E, K, price = x[4:]
    D, Dpk, aR, Pe, rN = u[:5]
    lower, upper = u[5::2], u[6::2]
    m = c._v[0]
    if min(D, Dpk) <= 0 or Pe < 0:
        raise ValueError('Positive demand and nonnegative price required by gross-revenue proxy')
    # Gross available generation includes spilled energy. Payments use delivered generation.
    GN, GR = c.a_N*X[0], aR*X[1]
    GF = np.clip(D-GN-GR, 0., c.a_F_max*X[2])
    spill = max(GN+GR+GF-D, 0.)
    unmet = max(D-GN-GR-GF, 0.)
    delivered = np.array([GN, GR, GF])
    # Curtail renewables first, then nuclear; fossil only runs against residual demand.
    cut_R = min(spill, GR)
    delivered[1] -= cut_R
    delivered[0] -= spill-cut_R
    credit_R = c.kappa_R0*c.X_half/(c.X_half+X[1])
    credits = np.array([1., credit_R, 1., c.kappa_S])
    reliable = credits @ X
    required = (1+m)*Dpk
    target = c.P_cap_max*expit(c.sigma_k*(required-reliable)/required)
    # SCC scenario: carbon charge on fossil energy only, floored so revenue >= 0.
    energy_price = np.array([Pe, Pe, max(Pe-c.scc*c.e_F, 0.)])            #*
    revenues = price*credits*X
    revenues[:3] += c.H*energy_price*delivered
    # Subsidy scenario: public share s_j of capital cost; private I_j buys I_j/(c_j(1-s_j)) MW.
    cost = c.costs*(1-c.subsidy)                                          #*
    scores = revenues/(cost*np.maximum(X, 1.))
    budget = c.g*K
    invest, floor_gap = investment_allocation(scores, lower, upper, budget)
    # Smooth boundary: extra scheduled MW/yr is limited by a one-year stock taper.
    extra_retire = min(rN, X[0]/c.retirement_taper)
    dX = invest/cost-c.delta*X
    dX[0] -= extra_retire
    emissions = c.H*(c.e_N*delivered[0]+c.e_F*delivered[2])/1e6
    dx = np.r_[dX, emissions, revenues.sum()-invest.sum(), (target-price)/c.tau_P]
    y = np.r_[GN, GR, GF, credit_R, reliable, target, invest,
              spill, unmet, emissions, reliable/Dpk-1, budget, floor_gap,
              revenues.sum(), extra_retire, invest.sum()-budget, D,
              invest @ (c.subsidy/(1-c.subsidy))]                         # public outlay $/yr
    return dx, y

def exogenous_inputs(time, c):
    """Build all paths BEFORE integration; same seed gives paired scenarios."""
    paths = c.paths if c.paths is not None else generate_paths(c)
    u = np.zeros((13, len(time)))
    for row, name in enumerate(['demand','peak','renewable_cf','energy_price']):
        u[row] = np.interp(time, paths['time'], paths[name])
    # Hypothetical extra retirement pulse 2036--2041; linearly interpolated monthly edges.
    policy_time = paths['time']
    retirement = c._v[2]*3000*((policy_time > 10)&(policy_time < 15))
    u[4] = np.interp(time, policy_time, retirement)
    u[5::2] = 0.
    u[6::2] = c.investment_cap
    u[c.iIRmin] = c._v[1] # hypothetical funding floor from 2026 onward
    return u

def simulate(v, c):
    v = np.asarray(v, dtype=float)
    if v.shape != (c._N,) or not np.all(np.isfinite(v)) or np.any(v<v_lb) or np.any(v>v_ub):
        raise ValueError('Policy vector outside documented bounds')
    c._v = v.copy()
    u = exogenous_inputs(c.time, c)
    time, x, dx, y = ode4u(system, c.time, c.x_init.copy(), u, c)
    if not all(np.all(np.isfinite(a)) for a in [x, dx, y]):
        raise ArithmeticError('Nonfinite ODE output')
    if np.min(x[:4]) < 0 or np.min(x[5]) < 0:
        raise ArithmeticError('Negative stock: reduce step size; stocks are never clipped')
    return time, x, dx, y, u

def metrics(time, x, y, c):
    # Diagnostic trapezoids are monthly proxies. E itself is an RK4-integrated stock.
    unmet_MWh = np.trapezoid(y[11], time)*c.H
    demand_MWh = np.trapezoid(y[19], time)*c.H
    return dict(cumulative_CO2_Mt=float(x[4,-1]), unmet_MWh=float(unmet_MWh),
                unmet_fraction=float(unmet_MWh/demand_MWh),
                min_adequacy_margin=float(y[13].min()), final_capital_dollars=float(x[5,-1]),
                investment_dollars=float(np.trapezoid(y[6:10].sum(axis=0), time)),
                unfunded_floor_dollars=float(np.trapezoid(y[15],time)),
                subsidy_outlay_dollars=float(np.trapezoid(y[20],time)))

def feasibility(y, c):
    # Require peak-load coverage, not the policy target reserve margin.
    return np.array([np.max(y[11])/c.demand_base,
                     -np.min(y[13]),
                     np.max(y[18])/c.investment_cap])

def analysis(v, c):
    """f cumulative operational CO2 [Mt]; g (3,), positive means violation."""
    time, x, dx, y, u = simulate(v, c)
    f, g = float(x[4,-1]), feasibility(y,c)
    row = np.r_[c._v,c._r,f,g]
    assert row.size == c._N+c._L+1+c._M
    if c._history_file is not None:
        np.savetxt(c._history_file,row[None],delimiter=',',fmt='%.17g')
        c._history_file.flush()
    return f,g

def design_variable_study(v_list, context=None, contexts=None):
    """Simulate each v; optional per-scenario contexts carry non-design constants."""
    contexts = contexts or [context or c()]*len(v_list)
    xs, ys, us, labels = [], [], [], []
    for v, context in zip(v_list, contexts):
        time, x, dx, y, u = simulate(v, context)
        xs.append(x); ys.append(y); us.append(u)
        extra = (f', subsidy {context.subsidy.max():.0%}' if context.subsidy.any() else '') + \
                (f', SCC ${context.scc:g}/t' if context.scc else '')
        labels.append(f'm={v[0]:.2f}, R floor=${v[1]/1e9:g}B/yr, retire ×{v[2]:g}{extra}')
    return time, xs, ys, us, labels
