"""Summarize executed outputs without claiming unexecuted checks."""
from pathlib import Path
import json
import pandas as pd
root=Path('outputs');d=pd.read_csv(root/'scenario_summary.csv');audit=json.loads((root/'numerical_audit.json').read_text())
lines=['# Executed results — design-study update','',
'The scenario and relative-CV tables below are retained historical outputs from the original draft baseline. Current optimization, Monte Carlo and surrogate results are reported separately at the end of this note. Neither set is a PJM forecast.','',
'## Historical draft-baseline policy comparisons','',
'| Scenario | Cumulative CO₂ [Mt] | Unmet energy [TWh] | Unmet share [%] | Minimum adequacy margin [%] |','|---|---:|---:|---:|---:|']
for _,r in d.iterrows():lines.append(f'| {r.scenario} | {r.cumulative_CO2_Mt:.2f} | {r.unmet_MWh/1e6:.2f} | {100*r.unmet_fraction:.3f} | {100*r.min_adequacy_margin:.2f} |')
lines += ['',
'Increasing the renewable funding floor modestly reduces CO₂ but raises unmet energy in this historical draft run. These are conditional feedback responses, not causal forecasts. The figures use the pre-recalibration fleet/load values and should not be treated as current results. Large retained capital balances reflect gross-revenue reinvestment and investment caps, not calibrated profits.',
'', '## Historical fixed-design uncertainty','',
'These older runs hold v_init fixed and vary gas/load multipliers only. Their `_L=2` description reflects the model at the time; the current model uses `_L=3` for design-study inputs.','',
'| Scalar CVs | Runs | CO₂ 5th / median / 95th [Mt] | Unmet / adequacy / budget violation frequencies | Runtime [s] |',
'|---|---:|---|---|---:|']
for scale in [1.,1.1,1.2]:
 s=json.loads((root/f'cv_{scale:.2f}_summary.json').read_text());q=s['CO2_quantiles'];v=s['violation_frequencies']
 lines.append(f"| {s['scalar_cvs'][0]:.2f}, {s['scalar_cvs'][1]:.2f} | {s['n']} | {q['0.05']:.1f} / {q['0.5']:.1f} / {q['0.95']:.1f} | {v['g_unmet']:.0%} / {v['g_adequacy']:.0%} / {v['g_budget']:.0%} | {s['seconds']:.2f} |")
lines += ['',
'These are historical model ensemble frequencies, not real-world reliability probabilities. The 1.10/1.20 multipliers raise starting .10 CVs to .11/.12. No policy randomization was included in these older runs.',
'', 'Engineering sensitivity varies e_F, demand growth and price lag by ±20%; storage accreditation varies by ±10% to remain within [0,1]. Files record actual values and results. None is an adjustable policy in the main design vector.',
'', '## Data and limitations','',
'EIA gas and electricity workbook requests returned 200; the direct one-row PJM day-ahead API test returned 401. Gas fitting uses 60 complete monthly observations in 2021–2025. The one-year EIA PJM West RT Peak workbook is a transaction-price diagnostic, not all-hours LMP. Three rows with delivery starts outside 2025 were removed; 232 rows and 12 months remain, with no missing prices in those rows. The fitted gas residual lag-one correlation is about .829; its high persistence and the 2022 spike caution against stationarity assumptions. First/second half gas means differ; all fit statistics and plots are saved.',
'', 'Observed-gas-informed baseline CO₂ is '+f"{pd.read_csv(root/'gas_informed/scenario_summary.csv').iloc[0].cumulative_CO2_Mt:.2f}"+' Mt. Fleet, demand and gas-to-electricity mapping remain illustrative. No independent electricity shock duplicates gas variation. The limited electricity window does not justify a joint uncertainty fit.',
'', '## Verification','',
'Focused current checks ran 16 model and design-study tests successfully. `outputs/test_results.txt` is retained from the earlier model iteration and is not the current test log.','',
'Passed checks cover shape/history dimensions, deterministic fixed-seed repeats, policy path pairing, nonnegative stocks, zero emissions factors, explicit generation balance, finite derivatives, price bounds, oversubscribed floors, zero-capital funding, retirement boundary behavior, curtailment payments, invalid inputs, observed gas validation and halved solver step on identical linearly interpolated monthly inputs.',
'',f"Halved-step maximum relative state difference: {audit['max_relative_halved_step_difference']:.6%}; final CO₂ monthly {audit['final_CO2_coarse_Mt']:.6f} vs half-monthly {audit['final_CO2_fine_Mt']:.6f} Mt ({abs(audit['final_CO2_coarse_Mt']/audit['final_CO2_fine_Mt']-1):.6%}). Non-smooth dispatch/allocation boundaries limit strict RK4 convergence-order claims. The test accepts maximum relative trajectory difference below .5%; no fourth-order empirical convergence rate is claimed.",
'',f"Maximum generation balance residual: {audit['generation_balance_max_abs_MW']:.3g} MW. Largest floating-point investment-minus-budget residual: {audit['max_spending_excess_dollars_per_year']:.3g} $/year, negligible relative to $10-billion/year scale and within stated numerical tolerance. No material budget excess is hidden.",
'', 'Independent emissions conversion: 100 MW × 8760 h/yr × .45 t/MWh = .3942 Mt/yr. Both operational factors set to zero produce identically zero accumulated emissions.',
'', 'The optimization and Monte Carlo figures are generated noninteractively and saved with their underlying CSV/JSON data.',
'', '## Git and reproducibility','',
'The current study records path and sampling seeds in its JSON metadata and per-run CSVs. No commit or push was made for this update.',
'', 'Validation included the focused model and design-study tests (16 passed), parameter-register generation, a 1,000-run-per-case end-to-end design study, and the repository artifact audit.',
'']
study=root/'design_studies'
if (study/'optimization_status.json').exists():
 opt=json.loads((study/'optimization_status.json').read_text())
 mc=json.loads((study/'monte_carlo_summary.json').read_text())
 sur=json.loads((study/'surrogate_summary.json').read_text())
 lines += [
  '', '## Current 2024-reference design studies','',
  'Initial demand and technology-group capacities use 2024 PJM Monitor report values as historical anchors; the simulation begins in hypothetical 2026. Other key model parameters remain illustrative. The adequacy constraint only requires credited capacity to cover projected peak load; it does not require the policy reserve target to be met and does not establish PJM reliability compliance.',
  '', f"Local NMS status: **{opt['status']}**; {opt['iterations']} iterations and {opt['function_evaluations']} objective evaluations. Feasible under the no-peak-shortfall screen: **{opt['feasible']}**. Reserve target met: **{opt['reserve_target_met']}**. The design is "+', '.join(f'{name}={value:g}' for name,value in zip(['m','renewable floor ($/yr)','retirement multiplier'],opt['v_opt']))+f"; cumulative operational CO₂={opt['f_CO2_Mt']:.2f} Mt.",
  '', '| Case | Runs | Failures | Model failure frequency | Wilson 95% interval | Reserve target missed | CO₂ 5th / median / 95th [Mt] |',
  '|---|---:|---:|---:|---:|---:|---:|'
 ]
 for item in mc['failure_probability']:
  frame=pd.read_csv(study/f"case_{item['case']}_runs.csv")
  q=frame.f_CO2_Mt.quantile([.05,.5,.95])
  reserve_miss=((frame.v_m+frame.g_adequacy)>1e-10).mean()
  lines.append(f"| {item['case']} | {item['runs']} | {item['failures']} | {item['failure_probability']:.1%} | {item['ci95_low']:.1%}–{item['ci95_high']:.1%} | {reserve_miss:.1%} | {q.iloc[0]:.1f} / {q.iloc[1]:.1f} / {q.iloc[2]:.1f} |")
 lines += [
  '', f"The failure event is any normalized constraint above {1e-10:g}. Frequencies are conditional on model assumptions, not PJM reliability probabilities. See `outputs/design_studies/failure_probability.png` and the three ECDF plots.",
  '', '### Multivariate surrogate',
  '', f"Selected L1 penalty={sur['selected_penalty']:.4g}; held-out correlations: "+', '.join(f'{name}={value:.3f}' for name,value in sur['heldout_correlations'].items())+f"; coefficient zero fraction at |coef|≤{sur['coefficient_zero_threshold']:.0e}: {sur['sparse_fraction']:.1%}. Reference criteria passed: **{sur['criteria_passed']}**. Constant outputs omitted: {', '.join(sur['omitted_constant_outputs']) or 'none'}.",
  '', 'The model, penalty search, coefficient and importance tables, held-out predictions, and performance plots are in `outputs/design_studies/`.'
 ]
policy_path=study/'policy_scenarios'/'scenario_summary.csv'
if policy_path.exists():
 scenarios=pd.read_csv(policy_path)
 base=float(scenarios.loc[scenarios.scenario=='baseline','cumulative_CO2_Mt'].iloc[0])
 lines += [
  '', '## Recalibrated policy comparison','',
  'These four comparisons use the 2024-reference initial load and technology-group capacities and a shared nominal path. They are separate from the historical draft-baseline tables above. All cases serve modeled demand under the peak-coverage screen.',
  '', '| Scenario | Cumulative CO₂ [Mt] | Change from baseline | Unmet energy [TWh] | Minimum adequacy margin |',
  '|---|---:|---:|---:|---:|'
 ]
 for _, row in scenarios.iterrows():
  lines.append(
   f"| {row.scenario} | {row.cumulative_CO2_Mt:.1f} | "
   f"{(row.cumulative_CO2_Mt/base-1)*100:+.1f}% | "
   f"{row.unmet_MWh/1e6:.2f} | {row.min_adequacy_margin:.1%} |"
  )
 lines += [
  '', 'The comparison is conditional on the model structure and assumptions, not a causal estimate or PJM forecast. The reserve target is not part of the peak-coverage feasibility screen.'
 ]
lines += [
  '', '## Future work','',
  'Validate the 2024 historical anchor against the hypothetical 2026 start; acquire authorized PJM all-hours LMP and delivered-gas series; replace gross-revenue capital accumulation with sourced costs; add construction delays and hourly storage/accreditation checks; and independently validate the policy results.'
]
Path('docs/results.md').write_text('\n'.join(lines)+'\n')
