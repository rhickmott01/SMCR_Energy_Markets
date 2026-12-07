# Reduced PJM policy model, iteration 1

This is an illustrative course model, not a PJM forecast. The default runs use synthetic paths and 2024 PJM Monitor report load and capacity as historical reference values. The simulation begins in hypothetical 2026; these 2024 values are not a calibrated 2026 forecast. Initial capital, starting capacity price, technology costs, growth and engineering factors remain illustrative. The optional observed-gas experiment uses EIA Henry Hub residuals but retains an illustrative electricity-price proxy. All policy schedules are hypothetical.

## Stocks, flows, units and feedbacks

Time is years, with 360 monthly intervals and **361 points**, including 0 and 30. X_N, X_R, X_F and X_S are MW of operating capacity; E is cumulative direct operational CO₂ since simulation start [Mt]; K is available investment capital [$]; P_cap is a smoothed capacity-price proxy [$/MW-year]. Nuclear and fossil operational emissions factors are t CO₂/MWh. There are no lifecycle emissions or CO₂e calculations.

For technology j, construction flow is I_j/c_j [($/yr)/($/MW) = MW/yr], retirement is δ_j X_j [MW/yr]. Nuclear has extra retirement min(r_N, X_N/τ_ret). The one-year taper makes extra retirement approach zero as the stock vanishes. At X_N=0, the derivative is nonnegative. For the allowed monthly/half-monthly steps the decay coefficient remains well inside the RK4 stability range. The solver output is checked for negative capacity and capital and raises an error; no post-integration state clipping conceals overshoot. An arbitrary large integration step is not supported.

Available generation is G_N=a_N X_N, G_R=a_R(t) X_R, and G_F=min(max(D−G_N−G_R,0), a_F_max X_F), all MW. C=max(sum G−D,0) is curtailment; U=max(D−sum G,0) is unmet load. Thus **sum G + U = D + C**. Curtail renewables first, then nuclear; revenues and emissions use delivered generation after that curtailment. The plotted generation mix is delivered generation. Input demand and peak are MW, not MWh; integrate power over years and multiply by H=8760 hours/year to get energy. Monthly unmet-energy integrals are coarse diagnostics, not hourly reliability estimates.

Renewable credit κ_R=κ_R0 X_half/(X_half+X_R) is dimensionless. Credited capacity A=X_N+X_F+κ_R X_R+κ_S X_S is MW. Required capacity Q=(1+m)D_peak is MW. P_target=P_max sigmoid[σ(Q−A)/Q] is $/MW-year. dP_cap/dt=(P_target−P_cap)/τ_P is $/MW-year². The implementation uses a numerically stable sigmoid. Firm nuclear/fossil receive unit credit as in the draft, rather than a fitted forced-outage model.

Storage has **no generation output**. It is only a capacity-payment and adequacy proxy, with κ_S=.85 and an assumed four-hour duration. Wang et al., PDF p.6, also use four-hour batteries, but neither that duration nor this model's κ_S establishes PJM accreditation. No stored-energy stock, charge/discharge flows, efficiency, energy shifting, ELCC, or LOLE is calculated. The duration is a descriptive premise; changing it alone does not change the fixed accreditation.

Capacity revenue is P_cap times credited capacity [$/yr]. Energy revenue is H P_energy times delivered MW [$/yr]. The allocation score is revenue_j/(c_j max(X_j,1 MW)) [1/yr]. **This is gross revenue per installed capital, not net profitability.** Available annual deployment B=gK [$/yr]. Fund policy minimums first, then allocate residual funding by nonnegative scores while respecting per-technology caps. If minimums exceed B, ration them proportionally and log the unfunded minimum. Money left by caps remains in K. dK/dt=sum gross revenues−sum I_j [$/yr]. Since investment never exceeds gK and revenues are nonnegative in supported simulation modes, K cannot cross below zero in the continuous model. Gross energy revenue includes fuel and operating expenses that real firms would pay; consequently capital growth and buildout are optimistic and uncalibrated. There is no cost subtraction or double debit of investment. The $5/MWh proxy intercept is not an operating-cost charge.

The synthetic gas path follows monthly Euler mean reversion with a .5 $/MMBtu floor. P_energy=7 [MMBtu/MWh] × P_gas [$/MMBtu]+5 [$/MWh]. Gas therefore changes energy revenues and investment. No independent electricity shock is added. This is not an LMP formation model and lacks merit-order price suppression. Negative historical electricity values are permitted in diagnostics, but direct negative-price ODE inputs are rejected: this gross-revenue capital model has no bankruptcy/debt mechanism. The optional observed gas path replaces synthetic gas, not electricity; electricity observations validate the proxy's limitations and do not create a second sampled mechanism.

dE/dt=H(e_N delivered_G_N+e_F G_F)/10^6 [Mt/yr]. Independent hand check: 100 MW × 8760 h/yr × .45 t/MWh = 394200 t/yr = **.3942 Mt/yr**. Annual CO₂ is a rate; E is its RK4-integrated stock.

The main balancing loop is adequacy ↓ → target capacity price ↑ → revenue score/investment ↑ → operating capacity ↑ → adequacy ↑. Price response is delayed by τ_P. Capacity stocks add another accumulation delay, but no construction pipeline exists. Additional renewable investment generally displaces fossil energy (emissions ↓), while declining renewable credit limits its marginal adequacy contribution. Reinvestment produces a reinforcing loop: capacity → revenue → K → investment → capacity. Retirement is a balancing outflow. Reserve-margin increases change a price target, not a feedback controller. The sigmoid, accreditation, and delay are approximations, not exact PJM auction rules.

## Policy vector and feasibility

Three levers already occur in the draft. `c._v=[m, renewable_floor, retirement_multiplier]`: m [fraction], initial .15, bounds [.05,.30]; annual renewable funding floor [$/yr], initial 2e9, bounds [0,6e9]; extra retirement multiplier [unitless], initial 1, bounds [0,2]. Reserve and funding policies apply from hypothetical 2026. The retirement multiplier scales the original 3000 MW/yr pulse at sampled times **10<t<15** (2036–2041), with monthly linear interpolation at the edges. Avoiding extra retirement does not cancel natural δ_N retirement. These levers represent procurement design, earmarking funding, and a hypothetical retention policy, not three engineering constants that policymakers directly set. A floor is an allocation priority subject to funding, not outside public capital. Bounds are illustrative study choices, not enacted legislation.

The baseline uses v_init; each comparison changes one lever: m=.25; renewable floor=4e9; or extra retirement multiplier=0. The same seed and monthly exogenous mesh are used in every paired comparison.

`analysis(v,c)` returns f=E(30) [Mt] and one-dimensional g of length 3. Physical criteria use g≤0; the optimizer uses a 1e-10 numerical tolerance. The criteria are maximum unmet MW divided by 94,787 MW; negative minimum credited-capacity margin (so capacity must cover projected peak load); and maximum(investment−budget)/1e10 $/yr. The adequacy screen deliberately does not require the policy reserve target m to be met: m affects the capacity-price signal, while this screen checks only for a modeled peak-capacity shortfall. This is a necessary physical screen, not a PJM reserve-margin, ELCC, LOLE, or accreditation standard. Zero unmet demand and spending exactly at budget are acceptable boundaries. There is no empirically justified cumulative spending cap. The budget is enforced directly at every ODE evaluation.

The reserve-margin policy is not constrained to meet its own target, so model feasibility must not be described as PJM reliability compliance. The 2024 historical anchor makes the initial physical balance screen workable; future capacity adequacy still depends on illustrative load growth, costs, and investment dynamics.

## Optimization, Monte Carlo and multivariate sensitivity

`grid_demo.py optimize` runs bounded multivarious Nelder-Mead optimization on normalized policy coordinates, then reports the solution in the original units. This is a local search, not a guarantee of a global optimum. The nominal run uses a fixed synthetic path, logs every `v,r,f,g` evaluation, saves convergence history and produces objective and constraint plots. Optimization status distinguishes convergence from physical feasibility; neither is assumed from the other.

`grid_demo.py design-studies --runs 1000` runs three paired Monte Carlo cases from that solution: (a) policy and constants vary, (b) constants vary with policy fixed, and (c) policy varies with constants fixed. Policy values use bounded triangular draws centered at the optimized design; if an optimum is at a bound, a majority of draws remain at that bound and a one-sided triangular tail preserves policy variation. Gas-level and load-growth multipliers are lognormal with median 1 and CV .10. Fossil emissions factor is triangular (0.37, 0.44, 0.59) t CO₂/MWh, from EIA gas and coal emission rates and the 2024 PJM coal/gas generation mix (see `data_sources.md`). Each case uses the same pre-generated random path innovations to isolate the sampled inputs. The workflow saves raw input/output rows, ECDFs, failure frequencies, and Wilson 95% intervals. Reserve-target miss frequency is also reported separately; it is not part of the peak-coverage failure event. All frequencies are conditional on this model, not real-world PJM failure probabilities.

The same case-(a) samples train a second-order Hermite MIMO polynomial surrogate with L1 penalty search and a fixed 70/30 split. Structurally constant outputs are excluded. The saved results include held-out correlations, coefficient sparsity, coefficients, importance summaries, and the package-generated performance plots. Correlation and sparsity thresholds are reported as measured, not presumed satisfied.

## Policy scenarios: clean-energy subsidy and social cost of carbon

Both are scenario constants in `c`, not design variables; `v` keeps `_N = 3`. Defaults (`subsidy = 0`, `scc = 0`) reproduce the earlier baseline exactly, which a test checks.

**Clean-energy subsidy.** An investment-tax-credit-style fraction s_j of capital cost is paid by the public for nuclear, renewables and storage (s_F = 0). The private spend I_j then buys I_j/(c_j(1−s_j)) MW/yr, and the allocation score uses the same subsidized cost: revenue_j/(c_j(1−s_j)X_j). Public outlay is a diagnostic, y[20] = Σ I_j s_j/(1−s_j) [$/yr], not a state. The scenario uses a constant s = 0.30, the §45Y/§48E base rate with prevailing-wage and apprenticeship requirements met. Simplification: current law (P.L. 119-21) ends the wind/solar credit for projects that started construction after July 4, 2026 and are not in service by the end of 2027. Storage and nuclear phase down after 2033. The constant rate therefore overstates the support that current law provides for renewables. The PTC that most wind and solar projects use is represented as an equivalent capital subsidy.

**Social cost of carbon.** A carbon charge SCC·e_F [$/MWh] is subtracted from the fossil energy price only: fossil revenue uses max(P_e − SCC·e_F, 0)·G_F. The floor keeps revenue nonnegative, as the gross-revenue capital model requires. At $190/t and e_F = 0.44, the charge ($83.6/MWh) exceeds the ~$30/MWh energy-price proxy, so fossil energy revenue is zero for the whole run. The charge is not recycled to other generators or the capital pool K. Dispatch is not price-based (fossil serves residual demand), so the SCC acts only through investment allocation and capital accumulation; there is no merit-order switching. Because K is one pooled stock, removing fossil revenue shrinks the money available for *every* technology. That is why this scenario raises emissions and violates the adequacy screen. It is a model-structure result, not a prediction that carbon pricing raises PJM emissions. A real carbon price raises the gas-set clearing price and so pays clean generators more, and it changes dispatch; neither effect is modeled here.

**Damage metric.** For every scenario, monetized climate damage = $190/t × cumulative CO₂ (undiscounted, constant 2020$). It is post-processing only and is not an objective. Model costs are in unspecified constant dollars and are not inflation-adjusted; mixing them with 2020$ SCC values is a stated simplification.

## Original versus revised equations

| Draft | Implemented revision | Reason |
|---|---|---|
| Time excludes final endpoint | linspace(0,30,361) | Includes exactly 30 years |
| Extra retirement = r_N independently of stock | min(r_N, X_N/1 yr) | Boundary-safe diminishing outflow |
| Available nuclear/renewables paid in full | Subtract curtailment before energy payments | No revenue from spilled MWh |
| Residual fossil generation alone | Also log U and C, check balance | Do not disguise shortages as decarbonization |
| Clip each I_j to min/max independently | Floors first, ration when necessary, capped residual allocation | Sum spending≤gK; no manufactured funding |
| “Profitability” = gross revenue/capital | Same score, explicitly gross-revenue proxy | No unsupported calibrated profit claim |
| “Forward auction lag” | First-order price smoothing only | No auction or construction pipeline implemented |
| All draws made in main block | Pre-generate seeded paths and isolated contexts | Reproducible comparisons; no derivative-call draws |
| Literal sigmoid exp | scipy.special.expit | Avoid overflow in surplus test |
| Inline interactive plots | Noninteractive pure plotting + CLI | Reproducible batch outputs |
| Hard-coded constants only | Three bounded levers in c._v | Small course-template analysis interface |

The user explicitly selected the unsuffixed grid file after review. Both workspace versions and the reference-folder variant are preserved with hashes. The `-2` carbon liability and fossil shutdown curve were not adopted; no missing revision was invented.

## Parameter status and uncertainty

See `variable_dictionary.csv` for numerical values, bounds, units, source locations and roles, and `evidence_register.md` for all 12 PDFs. Original monetary years are **unspecified** for the draft; values are treated as internally consistent constant illustrative dollars, without inflation conversion. They must not be represented as 2026-dollar calibrated costs. Only the EIA price records and gas residual fit are data-derived. Literature supports mechanisms, not the draft numerical fleet or sigmoid coefficients.

Two scalar uncertainties (gas level multiplier and load growth multiplier) are drawn once per simulation using multivarious lognormal medians 1 and CVs .10. The legacy relative-CV experiment multiplies both CVs by 1.10 and 1.20, giving **.11 and .12**, not absolute .20. The design-study Monte Carlo additionally samples e_F as described above. `_L=3` records the gas multiplier, load-growth multiplier, and sampled fossil emissions factor; monthly paths are pre-generated separately. Each simulation gets a fresh context. Synthetic weather/load/gas variation and scalar future-regime uncertainty are distinct assumptions, neither a calibrated joint PJM distribution.

The observed-gas workflow uses 60 monthly 2021–2025 values, removes a linear log trend and annual sin/cos, then resamples six-month residual blocks. It freezes the fitted trend at December 2025 rather than projecting the downward historical trend for 30 years. Short records, the 2022 shock, and high persistence limit that assumption; future regimes are not captured by empirical variation. Electricity has only one year in this compact download and is not fitted or sampled independently, so no gas/electricity dependence is discarded in a simulation that uses both as separate shocks. A future joint model needs several aligned years and paired residual blocks.

Quantiles and violation frequencies are conditional on these equations and draws, not real-world probabilities of PJM failure. The three Monte Carlo cases are sensitivity experiments around one model optimum; they do not represent empirical PJM frequencies.

## Scope and future work

Version 1 excludes global climate states, GDP, full unit commitment, nodal networks, strategic bids, and construction pipelines. Priorities: calibrate the hypothetical 2026 initial condition, obtain authorized all-hours PJM LMP exports, introduce operating costs and construction delays, and evaluate accreditation using appropriate hourly data before interpreting policy results as market forecasts.
