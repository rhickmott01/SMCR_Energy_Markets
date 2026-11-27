# Executed results — design-study update

The scenario and relative-CV tables below are retained historical outputs from the original draft baseline. Current optimization, Monte Carlo and surrogate results are reported separately at the end of this note. Neither set is a PJM forecast.

## Historical draft-baseline policy comparisons

| Scenario | Cumulative CO₂ [Mt] | Unmet energy [TWh] | Unmet share [%] | Minimum adequacy margin [%] |
|---|---:|---:|---:|---:|
| baseline | 12038.45 | 180.45 | 0.389 | -24.03 |
| higher_reserve | 12037.54 | 180.32 | 0.389 | -24.03 |
| higher_renewable_floor | 11980.66 | 199.73 | 0.431 | -24.29 |
| avoid_extra_nuclear_retirement | 11227.16 | 180.45 | 0.389 | -24.03 |

Increasing the renewable funding floor modestly reduces CO₂ but raises unmet energy in this historical draft run. These are conditional feedback responses, not causal forecasts. The figures use the pre-recalibration fleet/load values and should not be treated as current results. Large retained capital balances reflect gross-revenue reinvestment and investment caps, not calibrated profits.

## Historical fixed-design uncertainty

These older runs hold v_init fixed and vary gas/load multipliers only. Their `_L=2` description reflects the model at the time; the current model uses `_L=3` for design-study inputs.

| Scalar CVs | Runs | CO₂ 5th / median / 95th [Mt] | Unmet / adequacy / budget violation frequencies | Runtime [s] |
|---|---:|---|---|---:|
| 0.10, 0.10 | 100 | 11321.6 / 12050.0 / 12986.2 | 100% / 100% / 0% | 8.19 |
| 0.11, 0.11 | 100 | 11262.4 / 12064.2 / 13117.3 | 100% / 100% / 0% | 8.18 |
| 0.12, 0.12 | 100 | 11218.3 / 12075.9 / 13251.2 | 100% / 100% / 0% | 8.34 |

These are historical model ensemble frequencies, not real-world reliability probabilities. The 1.10/1.20 multipliers raise starting .10 CVs to .11/.12. No policy randomization was included in these older runs.

Engineering sensitivity varies e_F, demand growth and price lag by ±20%; storage accreditation varies by ±10% to remain within [0,1]. Files record actual values and results. None is an adjustable policy in the main design vector.

## Data and limitations

EIA gas and electricity workbook requests returned 200; the direct one-row PJM day-ahead API test returned 401. Gas fitting uses 60 complete monthly observations in 2021–2025. The one-year EIA PJM West RT Peak workbook is a transaction-price diagnostic, not all-hours LMP. Three rows with delivery starts outside 2025 were removed; 232 rows and 12 months remain, with no missing prices in those rows. The fitted gas residual lag-one correlation is about .829; its high persistence and the 2022 spike caution against stationarity assumptions. First/second half gas means differ; all fit statistics and plots are saved.

Observed-gas-informed baseline CO₂ is 12147.05 Mt. Fleet, demand and gas-to-electricity mapping remain illustrative. No independent electricity shock duplicates gas variation. The limited electricity window does not justify a joint uncertainty fit.

## Verification

Focused current checks ran 16 model and design-study tests successfully. `outputs/test_results.txt` is retained from the earlier model iteration and is not the current test log.

Passed checks cover shape/history dimensions, deterministic fixed-seed repeats, policy path pairing, nonnegative stocks, zero emissions factors, explicit generation balance, finite derivatives, price bounds, oversubscribed floors, zero-capital funding, retirement boundary behavior, curtailment payments, invalid inputs, observed gas validation and halved solver step on identical linearly interpolated monthly inputs.

Halved-step maximum relative state difference: 0.146917%; final CO₂ monthly 12038.452776 vs half-monthly 12038.327569 Mt (0.001040%). Non-smooth dispatch/allocation boundaries limit strict RK4 convergence-order claims. The test accepts maximum relative trajectory difference below .5%; no fourth-order empirical convergence rate is claimed.

Maximum generation balance residual: 2.91e-11 MW. Largest floating-point investment-minus-budget residual: 7.63e-06 $/year, negligible relative to $10-billion/year scale and within stated numerical tolerance. No material budget excess is hidden.

Independent emissions conversion: 100 MW × 8760 h/yr × .45 t/MWh = .3942 Mt/yr. Both operational factors set to zero produce identically zero accumulated emissions.

The optimization and Monte Carlo figures are generated noninteractively and saved with their underlying CSV/JSON data.

## Git and reproducibility

The current study records path and sampling seeds in its JSON metadata and per-run CSVs. No commit or push was made for this update.

Validation included the focused model and design-study tests (16 passed), parameter-register generation, a 1,000-run-per-case end-to-end design study, and the repository artifact audit.


## Current 2024-reference design studies

Initial demand and technology-group capacities use 2024 PJM Monitor report values as historical anchors; the simulation begins in hypothetical 2026. Other key model parameters remain illustrative. The adequacy constraint only requires credited capacity to cover projected peak load; it does not require the policy reserve target to be met and does not establish PJM reliability compliance.

Local NMS status: **converged_feasible**; 30 iterations and 93 objective evaluations. Feasible under the no-peak-shortfall screen: **True**. Reserve target met: **False**. The design is m=0.3, renewable floor ($/yr)=6e+09, retirement multiplier=0; cumulative operational CO₂=6777.82 Mt.

| Case | Runs | Failures | Model failure frequency | Wilson 95% interval | Reserve target missed | CO₂ 5th / median / 95th [Mt] |
|---|---:|---:|---:|---:|---:|---:|
| a | 1000 | 0 | 0.0% | 0.0%–0.4% | 100.0% | 5795.5 / 6826.8 / 8044.1 |
| b | 1000 | 0 | 0.0% | 0.0%–0.4% | 100.0% | 5745.4 / 6761.7 / 7989.3 |
| c | 1000 | 0 | 0.0% | 0.0%–0.4% | 100.0% | 6777.8 / 6799.7 / 7004.4 |

The failure event is any normalized constraint above 1e-10. Frequencies are conditional on model assumptions, not PJM reliability probabilities. See `outputs/design_studies/failure_probability.png` and the three ECDF plots.

### Multivariate surrogate

Selected L1 penalty=19.31; held-out correlations: f_CO2_Mt=1.000, g_adequacy=0.994; coefficient zero fraction at |coef|≤1e-03: 46.4%. Reference criteria passed: **False**. Constant outputs omitted: g_unmet, g_budget.

The model, penalty search, coefficient and importance tables, held-out predictions, and performance plots are in `outputs/design_studies/`.

## Recalibrated policy comparison

These four comparisons use the 2024-reference initial load and technology-group capacities and a shared nominal path. They are separate from the historical draft-baseline tables above. All cases serve modeled demand under the peak-coverage screen.

| Scenario | Cumulative CO₂ [Mt] | Change from baseline | Unmet energy [TWh] | Minimum adequacy margin |
|---|---:|---:|---:|---:|
| baseline | 7778.8 | +0.0% | 0.00 | 4.7% |
| higher_reserve | 7750.5 | -0.4% | 0.00 | 4.7% |
| higher_renewable_floor | 7700.7 | -1.0% | 0.00 | 3.9% |
| avoid_extra_nuclear_retirement | 6963.2 | -10.5% | 0.00 | 4.7% |

The comparison is conditional on the model structure and assumptions, not a causal estimate or PJM forecast. The reserve target is not part of the peak-coverage feasibility screen.

## Future work

Validate the 2024 historical anchor against the hypothetical 2026 start; acquire authorized PJM all-hours LMP and delivered-gas series; replace gross-revenue capital accumulation with sourced costs; add construction delays and hourly storage/accreditation checks; and independently validate the policy results.
