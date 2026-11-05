# Reduced PJM policy model, iteration 1

This is an illustrative course model, not a PJM forecast. The default runs use synthetic input paths and the user's draft fleet and engineering values. The optional observed-gas experiment uses EIA Henry Hub residuals but retains an illustrative fleet, load, and electricity-price proxy. The calendar starts in 2026, immediately after the complete 2025 data window; this is a hypothetical anchor, not a claim that the starting fleet represents PJM in 2026. All policy schedules are hypothetical.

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

`analysis(v,c)` returns f=E(30) [Mt] and one-dimensional g of length 3. Physical criteria use g≤0; upstream optimizer documentation uses g<0. No optimizer has been run. Criteria are maximum unmet MW divided by 140000 MW; (m−minimum adequacy margin)/(1+m); and maximum(investment−budget)/1e10 $/yr. Numerical reporting tolerance is 1e-10 in normalized units. Zero unmet demand and spending exactly at budget have zero slack and are acceptable physical boundaries. There is no empirically justified cumulative spending cap. The budget is enforced directly at every ODE evaluation.

Initial shortages and adequacy deficits cannot be fixed retroactively by future policy. The screened designs fail feasibility; treating emissions reductions accompanied by unmet demand as an optimum would be misleading. Optimization is deferred until fleet/load calibration and defensible feasibility conditions exist. `optimize` produces the scenario screens and explicit deferral metadata, with **zero optimizer evaluations**. There is no convergence or optimality claim and no invented convenient reliability/spending limit.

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

Two scalar uncertainties (gas level multiplier and load growth multiplier) are drawn once per simulation using multivarious lognormal medians 1 and CVs .10. CV experiments multiply both CVs by 1.10 and 1.20, giving **.11 and .12**, not absolute .20. Fixed policies remain v_init. Full monthly demand/weather/gas paths are pre-generated, saved, hashed, and identified separately; `_L=2` counts scalar draws only. Seeds are identical across relative-CV experiments; each simulation gets a fresh context. There is no shared mutable randomized class state. Synthetic weather/load/gas variation and scalar future-regime uncertainty are distinct assumptions, neither a calibrated joint PJM distribution.

The observed-gas workflow uses 60 monthly 2021–2025 values, removes a linear log trend and annual sin/cos, then resamples six-month residual blocks. It freezes the fitted trend at December 2025 rather than projecting the downward historical trend for 30 years. Short records, the 2022 shock, and high persistence limit that assumption; future regimes are not captured by empirical variation. Electricity has only one year in this compact download and is not fitted or sampled independently, so no gas/electricity dependence is discarded in a simulation that uses both as separate shocks. A future joint model needs several aligned years and paired residual blocks.

Quantiles and violation frequencies are conditional on these equations and draws, not real-world probabilities of PJM failure. There is no post-optimization validation ensemble because optimization is deferred.

## Scope and future work

Version 1 excludes global climate states, GDP, full unit commitment, nodal networks, strategic bids, and construction pipelines. Priorities: verify fleet/load and PJM-delivered gas baselines; obtain authorized all-hours PJM LMP exports; introduce operating costs and construction delays; evaluate accreditation using appropriate hourly data; only then define and solve a feasible optimization problem.
