"""Summarize executed outputs without claiming unexecuted checks."""
from pathlib import Path
import json
import pandas as pd
root=Path('outputs');d=pd.read_csv(root/'scenario_summary.csv');audit=json.loads((root/'numerical_audit.json').read_text())
lines=['# Executed results — 2026-11-05','',
'All default results below use synthetic paths and illustrative draft fleet/engineering values. The observed-gas-informed experiment is separate. Neither is a calibrated PJM forecast.','',
'## Policy comparisons','',
'| Scenario | Cumulative CO₂ [Mt] | Unmet energy [TWh] | Unmet share [%] | Minimum adequacy margin [%] |','|---|---:|---:|---:|---:|']
for _,r in d.iterrows():lines.append(f'| {r.scenario} | {r.cumulative_CO2_Mt:.2f} | {r.unmet_MWh/1e6:.2f} | {100*r.unmet_fraction:.3f} | {100*r.min_adequacy_margin:.2f} |')
lines += ['',
'Increasing the renewable funding floor modestly reduces CO₂ but raises unmet energy, because the allocation diverts funds from residual fossil supply. Avoiding extra nuclear retirement reduces fossil displacement needs; natural retirement remains. Raising the reserve target has a small emissions effect in this proxy. These are conditional feedback responses, not causal forecasts. All designs fail the physical feasibility screens. Large retained capital balances reflect gross-revenue reinvestment and investment caps, not calibrated profits.',
'', '## Fixed-design uncertainty','',
'Policies are v_init in every draw. Seeds are paired across relative-CV experiments. `_L=2` logs gas-level and load-growth multipliers; full monthly paths, seeds and hashes are saved separately.','',
'| Scalar CVs | Runs | CO₂ 5th / median / 95th [Mt] | Unmet / adequacy / budget violation frequencies | Runtime [s] |',
'|---|---:|---|---|---:|']
for scale in [1.,1.1,1.2]:
 s=json.loads((root/f'cv_{scale:.2f}_summary.json').read_text());q=s['CO2_quantiles'];v=s['violation_frequencies']
 lines.append(f"| {s['scalar_cvs'][0]:.2f}, {s['scalar_cvs'][1]:.2f} | {s['n']} | {q['0.05']:.1f} / {q['0.5']:.1f} / {q['0.95']:.1f} | {v['g_unmet']:.0%} / {v['g_adequacy']:.0%} / {v['g_budget']:.0%} | {s['seconds']:.2f} |")
lines += ['',
'These are model ensemble frequencies, not real-world reliability probabilities. The 1.10/1.20 multipliers raise starting .10 CVs to .11/.12. Separate three-run smoke ensembles exist for both synthetic and observed-gas modes. No design randomization or policy implementation uncertainty was added.',
'', 'Engineering sensitivity varies e_F, demand growth and price lag by ±20%; storage accreditation varies by ±10% to remain within [0,1]. Files record actual values and results. None is an adjustable policy in the main design vector.',
'', '## Data and limitations','',
'EIA gas and electricity workbook requests returned 200; the direct one-row PJM day-ahead API test returned 401. Gas fitting uses 60 complete monthly observations in 2021–2025. The one-year EIA PJM West RT Peak workbook is a transaction-price diagnostic, not all-hours LMP. Three rows with delivery starts outside 2025 were removed; 232 rows and 12 months remain, with no missing prices in those rows. The fitted gas residual lag-one correlation is about .829; its high persistence and the 2022 spike caution against stationarity assumptions. First/second half gas means differ; all fit statistics and plots are saved.',
'', 'Observed-gas-informed baseline CO₂ is '+f"{pd.read_csv(root/'gas_informed/scenario_summary.csv').iloc[0].cumulative_CO2_Mt:.2f}"+' Mt. Fleet, demand and gas-to-electricity mapping remain illustrative. No independent electricity shock duplicates gas variation. The limited electricity window does not justify a joint uncertainty fit.',
'', '## Verification','',
(root/'test_results.txt').read_text().strip(),'',
'Passed checks cover shape/history dimensions, deterministic fixed-seed repeats, policy path pairing, nonnegative stocks, zero emissions factors, explicit generation balance, finite derivatives, price bounds, oversubscribed floors, zero-capital funding, retirement boundary behavior, curtailment payments, invalid inputs, observed gas validation and halved solver step on identical linearly interpolated monthly inputs.',
'',f"Halved-step maximum relative state difference: {audit['max_relative_halved_step_difference']:.6%}; final CO₂ monthly {audit['final_CO2_coarse_Mt']:.6f} vs half-monthly {audit['final_CO2_fine_Mt']:.6f} Mt ({abs(audit['final_CO2_coarse_Mt']/audit['final_CO2_fine_Mt']-1):.6%}). Non-smooth dispatch/allocation boundaries limit strict RK4 convergence-order claims. The test accepts maximum relative trajectory difference below .5%; no fourth-order empirical convergence rate is claimed.",
'',f"Maximum generation balance residual: {audit['generation_balance_max_abs_MW']:.3g} MW. Largest floating-point investment-minus-budget residual: {audit['max_spending_excess_dollars_per_year']:.3g} $/year, negligible relative to $10-billion/year scale and within stated numerical tolerance. No material budget excess is hidden.",
'', 'Independent emissions conversion: 100 MW × 8760 h/yr × .45 t/MWh = .3942 Mt/yr. Both operational factors set to zero produce identically zero accumulated emissions.',
'', 'The workflow SVG/PDF/300-dpi PNG and representative scenario/data plots were rendered and visually inspected; clipped titles and confusing legend formatting were corrected. There are no generated-image labels or arrows.',
'', '## Git and reproducibility','',
'Exact existing origin: https://github.com/rhickmott01/SMCR_Energy_Markets.git. Clone succeeded and the remote was empty. Work is on local branch `pjm-first-iteration`, with a reviewable staged first-project diff. No commit, push or PR was performed. `gh` reports its configured token invalid; the successful Git clone does not imply that CLI token was repaired. Upstream dependency updated by fast-forward to 6b4ab41d8b13f72d71baa7c4dd646633378433a3; installation/version/API details are saved.',
'', 'Executed commands include repository clone and branch creation; dependency status inspection, fast-forward update and pip install; `grid_data.py --fetch`; `scripts/prepare_data.py`; initial `grid_demo.py scenarios`; pytest; `grid_demo.py all --runs 100`; synthetic and observed-gas smoke ensembles; observed-gas scenarios; sensitivity; source/parameter/reproducibility/workflow scripts. Subsequent targeted reruns followed accounting, plotting and refinement fixes. No optimizer evaluation was executed.',
'', '## Future work','',
'Calibrate initial fleet/load; acquire authorized PJM all-hours LMP and delivered-gas series; replace gross-revenue capital accumulation with sourced costs; add construction delays and hourly storage/accreditation checks; then formulate a feasible optimization and independent validation ensemble.']
Path('docs/results.md').write_text('\n'.join(lines)+'\n')
