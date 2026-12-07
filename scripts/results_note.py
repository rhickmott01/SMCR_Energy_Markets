"""Summarize executed outputs without claiming unexecuted checks."""
from pathlib import Path
import json
import re
import pandas as pd

root = Path('outputs'); study = root/'design_studies'; policy = study/'policy_scenarios'
audit = json.loads((root/'numerical_audit.json').read_text())
tests = Path(root/'test_results.txt').read_text() if (root/'test_results.txt').exists() else ''
passed = re.search(r'(\d+) passed', tests)
lines = ['# Executed results', '',
 'All tables below are generated from the current 2024-anchored model (`scripts/results_note.py`). '
 'Earlier draft-baseline tables (pre-2024 recalibration, all infeasible) are superseded and no longer reported. '
 'None of these results is a PJM forecast.', '']

d = pd.read_csv(policy/'scenario_summary.csv'); base = d.cumulative_CO2_Mt.iloc[0]
lines += ['## Six paired policy scenarios', '',
 'One lever changes from the baseline v_init = [0.15, $2B/yr, 1] in each case; all share seed 42 paths. '
 'Damages = $190/t × cumulative CO₂ (constant 2020$, undiscounted, post-processing only).', '',
 '| Scenario | CO₂ [Mt] | vs baseline | Unmet [TWh] | Min adequacy margin | Public subsidy [$B] | Subsidy per t avoided | Damages at $190/t [$B] | Feasible |',
 '|---|---:|---:|---:|---:|---:|---:|---:|---|']
for _, r in d.iterrows():
    per_t = f'${r.subsidy_per_t_avoided:,.0f}/t' if pd.notna(r.subsidy_per_t_avoided) else '—'
    lines.append(f'| {r.scenario} | {r.cumulative_CO2_Mt:,.0f} | {(r.cumulative_CO2_Mt/base-1)*100:+.1f}% | '
                 f'{r.unmet_MWh/1e6:.2f} | {r.min_adequacy_margin:+.1%} | {r.subsidy_outlay_dollars/1e9:,.0f} | '
                 f'{per_t} | {r.damages_at_SCC_dollars/1e9:,.0f} | {r.feasible} |')
s = pd.read_csv(policy/'scc_sensitivity.csv')
lines += ['', 'SCC charge sensitivity (fossil-only charge, same v and paths): ' + '; '.join(
    f'${r.scc:g}/t → {r.cumulative_CO2_Mt:,.0f} Mt ({(r.cumulative_CO2_Mt/base-1)*100:+.1f}%), min margin {r.min_adequacy_margin:+.1%}'
    for _, r in s.iterrows()) + '.', '',
 '**Clean subsidy.** A constant 30% capital subsidy for nuclear, renewables and storage makes each private dollar build '
 '1/0.7 times more MW, so clean capacity grows faster. Fossil still serves residual demand, but less of it. '
 'The public cost is reported separately because the model has no government budget state.', '',
 '**SCC charge.** With the fossil-only charge you selected, $190/t × 0.44 t/MWh exceeds the ~$30/MWh energy-price proxy, '
 'so fossil energy revenue is floored at zero. Dispatch is not price-based, so fossil output does not fall. The pooled capital '
 'K loses fossil revenue, so less is built of every technology, and emissions rise. The adequacy screen fails at $190/t. '
 'This shows a limit of the model structure, not evidence that carbon pricing raises emissions.', '']

opt = json.loads((study/'optimization_status.json').read_text())
mc = json.loads((study/'monte_carlo_summary.json').read_text())
sur = json.loads((study/'surrogate_summary.json').read_text())
lines += ['## Optimization', '',
 f"Local NMS status: **{opt['status']}**; {opt['iterations']} iterations, {opt['function_evaluations']} evaluations. "
 'v* = ' + ', '.join(f'{n}={x:g}' for n, x in zip(['m', 'renewable floor ($/yr)', 'retirement multiplier'], opt['v_opt'])) +
 f"; f = {opt['f_CO2_Mt']:,.1f} Mt; g = [" + ', '.join(f'{x:.3g}' for x in opt['g']) + ']. '
 'Every variable is at a bound. The bounds were kept: f falls monotonically with m and the floor because it has no cost '
 'term, m = 0.30 already exceeds PJM\'s 20% 2027/28 target, and a retirement multiplier of 0 is a physical lower limit. '
 'A pre-change probe found that widening the floor to $10B/yr (the per-technology investment cap) lowered CO₂ by only ~1%.', '',
 '## Monte Carlo (three cases)', '',
 '| Case | Runs | Failures | Frequency | Wilson 95% | Reserve target missed | CO₂ P5 / P50 / P95 [Mt] | Max g_adequacy |',
 '|---|---:|---:|---:|---:|---:|---|---:|']
for item in mc['failure_probability']:
    f = pd.read_csv(study/f"case_{item['case']}_runs.csv"); q = f.f_CO2_Mt.quantile([.05, .5, .95])
    lines.append(f"| {item['case']} | {item['runs']} | {item['failures']} | {item['failure_probability']:.1%} | "
                 f"{item['ci95_low']:.1%}–{item['ci95_high']:.1%} | {item['reserve_target_violation_frequency']:.1%} | "
                 f"{q.iloc[0]:,.0f} / {q.iloc[1]:,.0f} / {q.iloc[2]:,.0f} | {f.g_adequacy.max():+.4f} |")
lines += ['', 'Case (b), with the optimized v fixed and c random, gives the only meaningful failure probability for the optimized design. '
 'Failure is any g > 1e-10. The adequacy constraint comes closest to binding (largest g_adequacy shown). '
 'Frequencies depend on the model and are not PJM reliability probabilities.', '',
 '## Multivariate surrogate (case a)', '',
 f"Selected L1 penalty = {sur['selected_penalty']:.4g}; held-out correlations: " +
 ', '.join(f'{k} = {v:.3f}' for k, v in sur['heldout_correlations'].items()) +
 f"; zero-coefficient fraction = {sur['sparse_fraction']:.1%}. Criteria (0.80–0.97 and >50% zeros) passed: **{sur['criteria_passed']}**. "
 f"Constant outputs omitted: {', '.join(sur['omitted_constant_outputs']) or 'none'}.", '']
imp = pd.read_csv(study/'surrogate_importance.csv')
for out, g in imp.groupby('output', sort=False):
    top = g.sort_values('grouped_abs_coefficient_including_interactions', ascending=False).head(3)
    lines.append(f'- {out}: ' + ', '.join(f'{r.input} ({r.grouped_abs_coefficient_including_interactions:.3f})' for _, r in top.iterrows()))
lines += ['', 'Importance = sum of |scaled coefficients| of terms containing the input; a screening measure.', '',
 '## Data and limitations', '',
 'EIA gas and electricity workbook requests returned 200; the direct one-row PJM day-ahead API test returned 401. Gas fitting uses 60 complete monthly observations in 2021–2025. '
 'The one-year EIA PJM West RT Peak workbook is a transaction-price diagnostic, not all-hours LMP. The fitted gas residual lag-one correlation is about .829.', '',
 '## Verification', '',
 (f'The current test suite: {passed.group(1)} passed (`outputs/test_results.txt`).' if passed else 'Test log not found.'), '',
 f"Halved-step maximum relative state difference: {audit['max_relative_halved_step_difference']:.6%}; final CO₂ monthly {audit['final_CO2_coarse_Mt']:.6f} vs half-monthly {audit['final_CO2_fine_Mt']:.6f} Mt. "
 'Non-smooth dispatch/allocation boundaries limit strict RK4 convergence-order claims.', '',
 f"Maximum generation balance residual: {audit['generation_balance_max_abs_MW']:.3g} MW. Largest floating-point investment-minus-budget residual: {audit['max_spending_excess_dollars_per_year']:.3g} $/year.", '',
 '## Future work', '',
 'Model dispatch by price so a carbon charge can shift generation; recycle carbon-charge revenue; separate public and private capital; add the current-law credit phase-out; '
 'acquire authorized PJM all-hours LMP data; replace gross-revenue capital accumulation with sourced costs; add construction delays and hourly storage/accreditation checks.']
Path('docs/results.md').write_text('\n'.join(lines)+'\n')
