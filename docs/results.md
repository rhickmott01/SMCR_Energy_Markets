# Executed results — 2026-11-05

All default results below use synthetic paths and illustrative draft fleet/engineering values. The observed-gas-informed experiment is separate. Neither is a calibrated PJM forecast.

## Policy comparisons

| Scenario | Cumulative CO₂ [Mt] | Unmet energy [TWh] | Unmet share [%] | Minimum adequacy margin [%] |
|---|---:|---:|---:|---:|
| baseline | 12038.45 | 180.45 | 0.389 | -24.03 |
| higher_reserve | 12037.54 | 180.32 | 0.389 | -24.03 |
| higher_renewable_floor | 11980.66 | 199.73 | 0.431 | -24.29 |
| avoid_extra_nuclear_retirement | 11227.16 | 180.45 | 0.389 | -24.03 |

Increasing the renewable funding floor modestly reduces CO₂ but raises unmet energy, because the allocation diverts funds from residual fossil supply. Avoiding extra nuclear retirement reduces fossil displacement needs; natural retirement remains. Raising the reserve target has a small emissions effect in this proxy. These are conditional feedback responses, not causal forecasts. All designs fail the physical feasibility screens. Large retained capital balances reflect gross-revenue reinvestment and investment caps, not calibrated profits.

## Fixed-design uncertainty

Policies are v_init in every draw. Seeds are paired across relative-CV experiments. `_L=2` logs gas-level and load-growth multipliers; full monthly paths, seeds and hashes are saved separately.

| Scalar CVs | Runs | CO₂ 5th / median / 95th [Mt] | Unmet / adequacy / budget violation frequencies | Runtime [s] |
|---|---:|---|---|---:|
| 0.10, 0.10 | 100 | 11321.6 / 12050.0 / 12986.2 | 100% / 100% / 0% | 8.30 |
| 0.11, 0.11 | 100 | 11262.4 / 12064.2 / 13117.3 | 100% / 100% / 0% | 8.48 |
| 0.12, 0.12 | 100 | 11218.3 / 12075.9 / 13251.2 | 100% / 100% / 0% | 8.39 |

These are model ensemble frequencies, not real-world reliability probabilities. The 1.10/1.20 multipliers raise starting .10 CVs to .11/.12. Separate three-run smoke ensembles exist for both synthetic and observed-gas modes. No design randomization or policy implementation uncertainty was added.

Engineering sensitivity varies e_F, demand growth and price lag by ±20%; storage accreditation varies by ±10% to remain within [0,1]. Files record actual values and results. None is an adjustable policy in the main design vector.

## Data and limitations

EIA gas and electricity workbook requests returned 200; the direct one-row PJM day-ahead API test returned 401. Gas fitting uses 60 complete monthly observations in 2021–2025. The one-year EIA PJM West RT Peak workbook is a transaction-price diagnostic, not all-hours LMP. Three rows with delivery starts outside 2025 were removed; 232 rows and 12 months remain, with no missing prices in those rows. The fitted gas residual lag-one correlation is about .829; its high persistence and the 2022 spike caution against stationarity assumptions. First/second half gas means differ; all fit statistics and plots are saved.

Observed-gas-informed baseline CO₂ is 12147.05 Mt. Fleet, demand and gas-to-electricity mapping remain illustrative. No independent electricity shock duplicates gas variation. The limited electricity window does not justify a joint uncertainty fit.

## Verification

..........                                                               [100%]
10 passed in 2.59s

Passed checks cover shape/history dimensions, deterministic fixed-seed repeats, policy path pairing, nonnegative stocks, zero emissions factors, explicit generation balance, finite derivatives, price bounds, oversubscribed floors, zero-capital funding, retirement boundary behavior, curtailment payments, invalid inputs, observed gas validation and halved solver step on identical linearly interpolated monthly inputs.

Halved-step maximum relative state difference: 0.146917%; final CO₂ monthly 12038.452776 vs half-monthly 12038.327569 Mt (0.001040%). Non-smooth dispatch/allocation boundaries limit strict RK4 convergence-order claims. The test accepts maximum relative trajectory difference below .5%; no fourth-order empirical convergence rate is claimed.

Maximum generation balance residual: 2.91e-11 MW. Largest floating-point investment-minus-budget residual: 7.63e-06 $/year, negligible relative to $10-billion/year scale and within stated numerical tolerance. No material budget excess is hidden.

Independent emissions conversion: 100 MW × 8760 h/yr × .45 t/MWh = .3942 Mt/yr. Both operational factors set to zero produce identically zero accumulated emissions.

The workflow SVG/PDF/300-dpi PNG and representative scenario/data plots were rendered and visually inspected; clipped titles and confusing legend formatting were corrected. There are no generated-image labels or arrows.

## Git and reproducibility

Exact existing origin: https://github.com/rhickmott01/SMCR_Energy_Markets.git. Clone succeeded and the remote was empty. Work is on local branch `pjm-first-iteration`, with a reviewable staged first-project diff. No commit, push or PR was performed. `gh` reports its configured token invalid; the successful Git clone does not imply that CLI token was repaired. Upstream dependency updated by fast-forward to 6b4ab41d8b13f72d71baa7c4dd646633378433a3; installation/version/API details are saved.

Executed commands include repository clone and branch creation; dependency status inspection, fast-forward update and pip install; `grid_data.py --fetch`; `scripts/prepare_data.py`; initial `grid_demo.py scenarios`; pytest; `grid_demo.py all --runs 100`; synthetic and observed-gas smoke ensembles; observed-gas scenarios; sensitivity; source/parameter/reproducibility/workflow scripts. Subsequent targeted reruns followed accounting, plotting and refinement fixes. No optimizer evaluation was executed.

The independent artifact audit also passed: first six constants assignments, all 28 marker entries, original reference hashes, 318 saved uncertainty paths, editable SVG text, 300-dpi PNG dimensions and one-page vector PDF. `git diff --cached --check` passes after normalizing generated text whitespace.

## Future work

Calibrate initial fleet/load; acquire authorized PJM all-hours LMP and delivered-gas series; replace gross-revenue capital accumulation with sourced costs; add construction delays and hourly storage/accreditation checks; then formulate a feasible optimization and independent validation ensemble.
