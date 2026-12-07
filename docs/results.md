# Executed results

All tables below are generated from the current 2024-anchored model (`scripts/results_note.py`). Earlier draft-baseline tables (pre-2024 recalibration, all infeasible) are superseded and no longer reported. None of these results is a PJM forecast.

## Six paired policy scenarios

One lever changes from the baseline v_init = [0.15, $2B/yr, 1] in each case; all share seed 42 paths. Damages = $190/t × cumulative CO₂ (constant 2020$, undiscounted, post-processing only).

| Scenario | CO₂ [Mt] | vs baseline | Unmet [TWh] | Min adequacy margin | Public subsidy [$B] | Subsidy per t avoided | Damages at $190/t [$B] | Feasible |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| baseline | 7,606 | +0.0% | 0.00 | +4.7% | 0 | — | 1,445 | True |
| higher_reserve | 7,578 | -0.4% | 0.00 | +4.7% | 0 | — | 1,440 | True |
| higher_renewable_floor | 7,530 | -1.0% | 0.00 | +3.9% | 0 | — | 1,431 | True |
| avoid_extra_nuclear_retirement | 6,808 | -10.5% | 0.00 | +4.7% | 0 | — | 1,294 | True |
| clean_subsidy | 5,961 | -21.6% | 0.00 | +4.5% | 303 | $184/t | 1,133 | True |
| scc_charge | 8,406 | +10.5% | 0.00 | -11.9% | 0 | — | 1,597 | False |

SCC charge sensitivity (fossil-only charge, same v and paths): $190/t → 8,406 Mt (+10.5%), min margin -11.9%; $51/t → 8,259 Mt (+8.6%), min margin +0.4%; $24/t → 7,917 Mt (+4.1%), min margin +3.7%.

**Clean subsidy.** A constant 30% capital subsidy for nuclear, renewables and storage makes each private dollar build 1/0.7 times more MW, so clean capacity grows faster. Fossil still serves residual demand, but less of it. The public cost is reported separately because the model has no government budget state.

**SCC charge.** With the fossil-only charge you selected, $190/t × 0.44 t/MWh exceeds the ~$30/MWh energy-price proxy, so fossil energy revenue is floored at zero. Dispatch is not price-based, so fossil output does not fall. The pooled capital K loses fossil revenue, so less is built of every technology, and emissions rise. The adequacy screen fails at $190/t. This shows a limit of the model structure, not evidence that carbon pricing raises emissions.

## Optimization

Local NMS status: **converged_feasible**; 30 iterations, 93 evaluations. v* = m=0.3, renewable floor ($/yr)=6e+09, retirement multiplier=0; f = 6,627.2 Mt; g = [0, -0.0309, 7.63e-16]. Every variable is at a bound. The bounds were kept: f falls monotonically with m and the floor because it has no cost term, m = 0.30 already exceeds PJM's 20% 2027/28 target, and a retirement multiplier of 0 is a physical lower limit. A pre-change probe found that widening the floor to $10B/yr (the per-technology investment cap) lowered CO₂ by only ~1%.

## Monte Carlo (three cases)

| Case | Runs | Failures | Frequency | Wilson 95% | Reserve target missed | CO₂ P5 / P50 / P95 [Mt] | Max g_adequacy |
|---|---:|---:|---:|---:|---:|---|---:|
| a | 1000 | 0 | 0.0% | 0.0%–0.4% | 100.0% | 5,922 / 7,003 / 8,602 | -0.0176 |
| b | 1000 | 0 | 0.0% | 0.0%–0.4% | 100.0% | 5,875 / 6,956 / 8,535 | -0.0174 |
| c | 1000 | 0 | 0.0% | 0.0%–0.4% | 100.0% | 6,627 / 6,649 / 6,849 | -0.0307 |

Case (b), with the optimized v fixed and c random, gives the only meaningful failure probability for the optimized design. Failure is any g > 1e-10. The adequacy constraint comes closest to binding (largest g_adequacy shown). Frequencies depend on the model and are not PJM reliability probabilities.

## Multivariate surrogate (case a)

Selected L1 penalty = 1e+05; held-out correlations: f_CO2_Mt = 1.000, g_adequacy = 0.995; zero-coefficient fraction = 41.1%. Criteria (0.80–0.97 and >50% zeros) passed: **False**. Constant outputs omitted: g_unmet, g_budget.

- f_CO2_Mt: e_F (4.541), r_growth (2.488), r_gas (0.910)
- g_adequacy: r_growth (5.281), r_gas (4.979), v_Rfloor (2.534)

Importance = sum of |scaled coefficients| of terms containing the input; a screening measure.

## Data and limitations

EIA gas and electricity workbook requests returned 200; the direct one-row PJM day-ahead API test returned 401. Gas fitting uses 60 complete monthly observations in 2021–2025. The one-year EIA PJM West RT Peak workbook is a transaction-price diagnostic, not all-hours LMP. The fitted gas residual lag-one correlation is about .829.

## Verification

The current test suite: 18 passed (`outputs/test_results.txt`).

Halved-step maximum relative state difference: 0.003893%; final CO₂ monthly 7605.956599 vs half-monthly 7605.968500 Mt. Non-smooth dispatch/allocation boundaries limit strict RK4 convergence-order claims.

Maximum generation balance residual: 2.91e-11 MW. Largest floating-point investment-minus-budget residual: 7.63e-06 $/year.

## Future work

Model dispatch by price so a carbon charge can shift generation; recycle carbon-charge revenue; separate public and private capital; add the current-law credit phase-out; acquire authorized PJM all-hours LMP data; replace gross-revenue capital accumulation with sourced costs; add construction delays and hourly storage/accreditation checks.
