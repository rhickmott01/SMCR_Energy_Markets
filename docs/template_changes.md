# Instructor marker changes

Automatically inventoried 28 literal `#*` / `# *` lines, including block endpoints and four explanatory bullet false positives. Each entry below retains its original line and stable excerpt. No marker was silently discarded. The grid draft and guide have no such literal markers.

## climate_constants.py:73

`_N = 6   # number of design variables                          # *`

**changed** → `grid_constants.py:c._N`. Six climate levers become three existing grid policy levers; actual dimension 3.

## climate_constants.py:74

`_M = 3   # number of design constraints                        # *`

**changed** → `grid_constants.py:c._M`. Three grid feasibility metrics: unmet power, adequacy shortfall, budget excess; dimension retained but meanings replaced.

## climate_constants.py:75

`_L = 6   # number of random values                             # *`

**changed** → `grid_constants.py:c._L`. Two scalar multipliers logged; full stochastic monthly paths and seeds saved separately. No unlogged random mechanism.

## climate_constants.py:552

`# * Planck radiation (well-constrained, ~3.85 (W/m²)/K from Stefan-Boltzmann),`

**intentionally omitted** → `docs/model_note.md:Scope`. Explanatory climate feedback bullet, not a grid modification marker. Inventory retains it literally; no cloud/radiative physics in PJM model.

## climate_constants.py:553

`# * water vapor + lapse rate (moderate, fairly well-constrained combined),`

**intentionally omitted** → `docs/model_note.md:Scope`. Explanatory climate feedback bullet, not a grid modification marker. Inventory retains it literally; no cloud/radiative physics in PJM model.

## climate_constants.py:554

`# * surface albedo (smaller, moderate uncertainty),`

**intentionally omitted** → `docs/model_note.md:Scope`. Explanatory climate feedback bullet, not a grid modification marker. Inventory retains it literally; no cloud/radiative physics in PJM model.

## climate_constants.py:555

`# * cloud feedback (the dominant source of uncertainty, but not all of it).`

**intentionally omitted** → `docs/model_note.md:Scope`. Explanatory climate feedback bullet, not a grid modification marker. Inventory retains it literally; no cloud/radiative physics in PJM model.

## fair_lite_demo.py:446

`hyp = [ 2,   1e-1,   3e-1,  2e-1,  5000,      1e3,   0.5, 1,    0.1 ]  # *`

**intentionally omitted** → `grid_demo.py:scenarios; outputs/optimization_status.json`. Optimizer deferred after physical feasibility screens fail. No tuned hyperparameters or successful convergence invented.

## fair_lite_demo.py:466

`u = exogenous_inputs(time, c)                                           # *`

**intentionally omitted** → `grid_emissions_model.py:exogenous_inputs`. No optimized design exists; use v_init input construction. MW, $/MWh, $/yr replace GHG trajectories.

## fair_lite_demo.py:472

`title="optimized", fignum=4, filename="fair_lite_demo-4.pdf")  # *`

**intentionally omitted** → `grid_demo.py:plot_my_designs`. No optimum plot claimed; initial/scenario plots instead.

## fair_lite_demo.py:516

`x0 = np.hstack([c.R0, c.Ga0,   1900.0, 335.0, 1.2, 0.3, 0.0, 0.0, c.GDP_0]) # *`

**changed** → `grid_constants.py:c.x_init; grid_emissions_model.py:simulate`. Replace climate states with seven grid stocks [MW, Mt, $, $/MW-year], using draft initial conditions, illustrative.

## fair_lite_demo.py:525

`u = exogenous_inputs(time, c)  # compute the emissions plan         # *`

**changed** → `grid_emissions_model.py:exogenous_inputs`. Policies set investment floors and retirement; pre-generated load/weather/gas paths are paired across comparisons.

## fair_lite_demo.py:594

`fig1, ax1 = plt.subplots(3, 2, num=fignum, figsize=(8, 8), sharex=True)   # *`

**changed** → `grid_demo.py:plot_my_designs`. Separate small figures for capacities, delivered generation, annual/cumulative CO2, price, adequacy, capital, investment, unmet/spill and floor gaps.

## fair_lite_demo.py:596

`# * from here ...`

**changed** → `grid_demo.py:plot_my_designs specs`. Start of original plot block: climate concentrations/temperature/SLR/cost replaced with grid states/diagnostics and audited units.

## fair_lite_demo.py:654

`# * ... to here`

**changed** → `grid_demo.py:plot_my_designs specs`. End of original plot block: all outputs described in prior entry; no climate variables imported.

## fair_lite_demo.py:673

`# print the plotted simulation results to the screen                    # *`

**changed** → `grid_demo.py:scenarios; outputs/scenario_summary.csv`. Machine-readable metrics plus CLI JSON replace printout of 2100 climate outputs. Records unmet energy alongside emissions.

## fair_lite_demo.py:684

`# * from here ...`

**changed** → `grid_constants.py:SCENARIOS`. Start scenario block: baseline and three one-lever policy comparisons, hypothetical 2026 onward; paired inputs.

## fair_lite_demo.py:692

`# * ... to here`

**changed** → `grid_constants.py:SCENARIOS`. End scenario block: m .15→.25; R floor $2→$4B/yr; retirement multiplier 1→0.

## fair_lite_demo.py:699

`# * from here ...`

**changed** → `grid_constants.py:v_lb,v_ub,v_init`. Start bounds/init block: [m,floor,retire] bounds [.05,0,0] to [.30,6e9,2], initial [.15,2e9,1]. Illustrative study choices.

## fair_lite_demo.py:711

`# * ... to here`

**changed** → `grid_constants.py:v_lb,v_ub,v_init`. End bounds/init block: preserve one initial design, no duplicate overwrite of the guess.

## fair_lite_demo.py:718

`t_end = 75    # number of years  in the time simulation                 # *`

**changed** → `grid_constants.py:c.years`. 75-year climate horizon becomes original 30-year grid horizon [yr].

## fair_lite_demo.py:719

`n_time = 300  # number of points in the time simulation                 # *`

**changed** → `grid_constants.py:c.__init__`. 300 samples become 361 points, monthly spacing including endpoints.

## fair_lite_demo.py:723

`u = exogenous_inputs(time, c)                                           # *`

**changed** → `grid_emissions_model.py:exogenous_inputs`. 13 input rows replace three emissions inputs. Inputs generated after scalar samples, before ODE calls.

## fair_lite_demo.py:725

`# initial states: CO2 acum.emsn    M      N    T1   T2   SLR  PV   GDP  # *`

**changed** → `grid_constants.py:c.x_init`. State label: X_N,X_R,X_F,X_S,E,K,P_cap, units as model note.

## fair_lite_demo.py:726

`x0 = np.hstack([c.R0, c.Ga0,   1900.0, 335.0, 1.2, 0.3, 0.0, 0.0, c.GDP_0]) # *`

**changed** → `grid_constants.py:c.x_init; grid_emissions_model.py:simulate`. Actual initial vector [60000,20000,80000,5000,0,5e10,40000]; illustrative draft values, not calibrated fleet.

## fair_lite_demo.py:731

`title="initial guess", fignum=3, filename="fair_lite_demo-3.pdf") # *`

**changed** → `grid_demo.py:scenarios initial plot`. Pure plotting receives computed arrays and explicit labels. Removes undefined label_list dependence.

## fair_lite_demo.py:743

`N_mcs = 100  # number of monte carlo simulations                        # *`

**retained** → `grid_demo.py:mcs; CLI --runs`. Default 100 simulations, with smoke ensemble run separately. Counts recorded in each summary.

## fair_lite_demo.py:744

`v_covn = 0.1 * np.ones(c._N)  # coefficient of variation of dsgn vars   # *`

**changed** → `grid_demo.py:mcs; grid_constants.py:c.scalar_cvs`. Hold v fixed; sample uncertain gas/load multipliers with medians 1 and CV .10/.11/.12. No lognormal randomization of zero/bounded policies.

## Essential adaptations beyond marked regions

Physics and accounting changes are listed equation by equation in `docs/model_note.md`: stock-limited nuclear retirement, funding allocation, explicit unmet/spill, delivered-energy payments, endpoint correction and stable sigmoid. They are necessary outside instructor markers. The original grid equations are the starting point, rather than climate forcing equations.

Keep system/analysis/exogenous_inputs/design_variable_study/plot_my_designs recognizable. Replace interactive prompts with CLI. Context instances isolate random state. Sample constants BEFORE paths that depend on them; derivative evaluations never sample. Log every scalar and save path provenance. Reset contexts for every simulation.

Template discrepancies corrected explicitly: cloud feedback is sampled but absent from the original six-element _r; the grid version has no unlogged scalar random draw. Demo analysis docstring lists two constraints but implementation returns three; grid _M and g both equal three with matching documentation. The template configures inputs before sampling constants; this ordering is corrected. The original demo references a climate-specific ipcc_ar6_sarf helper not supplied; it is not needed for the grid and its contents were not invented. The template ramps using max(E0(1-t/T),floor), so a nonzero floor is not generally reached at T; that climate trajectory convention is irrelevant to the retained grid schedule and was not copied. Original optimize plotting depends on external label/time/state variables; each grid plot receives computed arrays explicitly.

Compatibility: current upstream includes opt_open_history(L,M,N), eliminating the demo import gap in the older checkout. ODE return time is actually 1D although docstring says (1,p). Lognormal uses median/CV and squeezes singleton axes. No optimizer run is claimed; see dependency notes for verified m_max role.
