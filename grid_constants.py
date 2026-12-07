"""Small course-model context. Numerical assumptions are audited in docs/model_note.md."""
import numpy as np

class c:
    _N = 3                 # m, renewable funding floor, retirement multiplier
    _M = 3                 # unmet energy, adequacy shortfall, budget excess
    _L = 3                 # gas level, load growth and fossil emissions factor
    _v = None
    _r = None
    _history_file = None

    base_year = 2026        # hypothetical projection year; historical anchor is 2024
    years = 30.
    time_step = 1 / 12
    H = 8760.
    costs = np.array([9e6, 1.2e6, 1e6, 2e6])  # $/MW, original draft
    delta = np.array([1/60, 1/25, 1/35, 1/12]) # /yr
    e_N, e_F = 0., .44      # operational t CO2/MWh; EIA 2023 U.S. gas average 0.96 lb/kWh  #*
    # Triangular e_F: NGCC at heat_rate 7 x EIA 53.07 kg/MMBtu; EIA gas mean;
    # 2024 PJM fossil mix (IMM SOM: 14.5% coal at 2.31 lb/kWh, 44.5% gas).        #*
    e_F_triangular = (.37, .44, .59)
    # Policy scenarios (defaults reproduce the no-subsidy, no-carbon-charge baseline).
    subsidy = np.zeros(4)   # capital subsidy fraction s_j for N,R,F,S (ITC-style)   #*
    scc = 0.                # $/t CO2 charged on fossil energy revenue (2020$)       #*
    a_N, a_F_max = .92, .88
    kappa_R0, X_half, kappa_S = .55, 40000., .85
    storage_duration = 4.   # hours, illustrative accreditation premise ONLY
    P_cap_max, sigma_k, tau_P = 100000., 4., 2.
    g = .20                # /yr deployable capital rate
    retirement_taper = 1.  # yr: requested extra retirement <= remaining stock / yr
    investment_cap = 1e10  # $/yr PER technology
    # 2024 PJM Monitor report: average and peak load plus exports (MW).
    demand_base, demand_growth = 94787., .015
    peak_factor = 154045. / 94787.
    heat_rate, var_OM = 7., 5. # MMBtu/MWh and $/MWh, price-proxy intercept, NOT cost debit
    gas_mean, gas_revert, gas_vol = 3.5, 1.2, 1.
    gas_floor = .5
    # 2024 PJM Monitor capacity by technology; residual 1,394.1 MW is
    # deliberately unassigned because the model has no matching technology.
    x_init = np.array([33452.6, 27014.8, 131812.3, 5167.3, 0., 5e10, 40000.])
    seed = 42
    gas_multiplier, growth_multiplier = 1., 1.
    scalar_cvs = np.array([.10, .10])
    gas_history = None
    paths = None
    (iD, iDpk, iaR, iPe, irN,
     iINmin, iINmax, iIRmin, iIRmax,
     iIFmin, iIFmax, iISmin, iISmax) = range(13)

    def __init__(self, **kwargs):
        self._v = v_init.copy()
        for name, value in kwargs.items():
            setattr(self, name, value)
        self.subsidy = np.asarray(self.subsidy, dtype=float)
        self._r = np.array([self.gas_multiplier, self.growth_multiplier, self.e_F], dtype=float)
        if not 0 <= self.kappa_S <= 1 or self.tau_P <= 0 or self.g < 0:
            raise ValueError('Accreditation must be in [0,1], price lag positive, and deployment rate nonnegative')
        if np.any((self.subsidy < 0) | (self.subsidy >= 1)) or self.subsidy[2] != 0 or self.scc < 0:
            raise ValueError('Subsidy fractions in [0,1) with none for fossil; SCC nonnegative')
        if np.any(self.costs <= 0) or np.any(self.delta < 0) or self.time_step <= 0:
            raise ValueError('Costs and time step must be positive; retirement rates nonnegative')
        self.time = np.linspace(0., self.years, round(self.years/self.time_step)+1)
        self.n_time = len(self.time)

v_init = np.array([.15, 2e9, 1.])
v_lb = np.array([.05, 0., 0.])
v_ub = np.array([.30, 6e9, 2.])
SCENARIOS = {
    'baseline': v_init,
    'higher_reserve': np.array([.25, 2e9, 1.]),
    'higher_renewable_floor': np.array([.15, 4e9, 1.]),
    'avoid_extra_nuclear_retirement': np.array([.15, 2e9, 0.]),
    'clean_subsidy': v_init,   # same v as baseline; constants below differ
    'scc_charge': v_init,
}
# Non-design constants changed by the two policy scenarios.                     #*
CLEAN_SUBSIDY = np.array([.30, .30, 0., .30])  # IRC 45Y/48E 30% base rate (P.L. 117-169, kept by P.L. 119-21)
SCC_CENTRAL = 190.               # $/t CO2, 2020$, 2% (EPA 2023 SC-GHG report)
SCC_SENSITIVITY = (51., 24.)     # IWG 2021 interim (3%); 2025 RGGI average $21.81/short ton
SCENARIO_CONSTANTS = {'clean_subsidy': dict(subsidy=CLEAN_SUBSIDY),
                      'scc_charge': dict(scc=SCC_CENTRAL)}
