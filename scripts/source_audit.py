"""Rebuild marker inventory and local original-to-working-copy map."""
from pathlib import Path
import re,json,hashlib
root=Path(__file__).resolve().parents[1]; manifest=json.loads((root/'reference/source_manifest.json').read_text())
changes={
73:('changed','grid_constants.py:c._N','Six climate levers become three existing grid policy levers; actual dimension 3.'),
74:('changed','grid_constants.py:c._M','Three grid feasibility metrics: unmet power, adequacy shortfall, budget excess; dimension retained but meanings replaced.'),
75:('changed','grid_constants.py:c._L','Two scalar multipliers logged; full stochastic monthly paths and seeds saved separately. No unlogged random mechanism.'),
446:('intentionally omitted','grid_demo.py:scenarios; outputs/optimization_status.json','Optimizer deferred after physical feasibility screens fail. No tuned hyperparameters or successful convergence invented.'),
466:('intentionally omitted','grid_emissions_model.py:exogenous_inputs','No optimized design exists; use v_init input construction. MW, $/MWh, $/yr replace GHG trajectories.'),
472:('intentionally omitted','grid_demo.py:plot_my_designs','No optimum plot claimed; initial/scenario plots instead.'),
516:('changed','grid_constants.py:c.x_init; grid_emissions_model.py:simulate','Replace climate states with seven grid stocks [MW, Mt, $, $/MW-year], using draft initial conditions, illustrative.'),
525:('changed','grid_emissions_model.py:exogenous_inputs','Policies set investment floors and retirement; pre-generated load/weather/gas paths are paired across comparisons.'),
594:('changed','grid_demo.py:plot_my_designs','Separate small figures for capacities, delivered generation, annual/cumulative CO2, price, adequacy, capital, investment, unmet/spill and floor gaps.'),
596:('changed','grid_demo.py:plot_my_designs specs','Start of original plot block: climate concentrations/temperature/SLR/cost replaced with grid states/diagnostics and audited units.'),
654:('changed','grid_demo.py:plot_my_designs specs','End of original plot block: all outputs described in prior entry; no climate variables imported.'),
673:('changed','grid_demo.py:scenarios; outputs/scenario_summary.csv','Machine-readable metrics plus CLI JSON replace printout of 2100 climate outputs. Records unmet energy alongside emissions.'),
684:('changed','grid_constants.py:SCENARIOS','Start scenario block: baseline and three one-lever policy comparisons, hypothetical 2026 onward; paired inputs.'),
692:('changed','grid_constants.py:SCENARIOS','End scenario block: m .15→.25; R floor $2→$4B/yr; retirement multiplier 1→0.'),
699:('changed','grid_constants.py:v_lb,v_ub,v_init','Start bounds/init block: [m,floor,retire] bounds [.05,0,0] to [.30,6e9,2], initial [.15,2e9,1]. Illustrative study choices.'),
711:('changed','grid_constants.py:v_lb,v_ub,v_init','End bounds/init block: preserve one initial design, no duplicate overwrite of the guess.'),
718:('changed','grid_constants.py:c.years','75-year climate horizon becomes original 30-year grid horizon [yr].'),
719:('changed','grid_constants.py:c.__init__','300 samples become 361 points, monthly spacing including endpoints.'),
723:('changed','grid_emissions_model.py:exogenous_inputs','13 input rows replace three emissions inputs. Inputs generated after scalar samples, before ODE calls.'),
725:('changed','grid_constants.py:c.x_init','State label: X_N,X_R,X_F,X_S,E,K,P_cap, units as model note.'),
726:('changed','grid_constants.py:c.x_init; grid_emissions_model.py:simulate','Actual initial vector [60000,20000,80000,5000,0,5e10,40000]; illustrative draft values, not calibrated fleet.'),
731:('changed','grid_demo.py:scenarios initial plot','Pure plotting receives computed arrays and explicit labels. Removes undefined label_list dependence.'),
743:('retained','grid_demo.py:mcs; CLI --runs','Default 100 simulations, with smoke ensemble run separately. Counts recorded in each summary.'),
744:('changed','grid_demo.py:mcs; grid_constants.py:c.scalar_cvs','Hold v fixed; sample uncertain gas/load multipliers with medians 1 and CV .10/.11/.12. No lognormal randomization of zero/bounded policies.'),
}
entries=[]
for name in ['climate_constants.py','fair_lite_demo.py','grid_emissions_model.py','climate_data_howto.md']:
 source=next(r for r in manifest if r['source'].endswith('/Dynamic_Systems_Reference_Files/'+name))
 text=(root/source['local_copy']).read_text()
 for n,line in enumerate(text.splitlines(),1):
  if not re.search(r'#\s*\*',line):continue
  if name=='climate_constants.py' and n>=552:
   status,dest,reason='intentionally omitted','docs/model_note.md:Scope','Explanatory climate feedback bullet, not a grid modification marker. Inventory retains it literally; no cloud/radiative physics in PJM model.'
  else:status,dest,reason=changes[n]
  entries.append(dict(file=name,line=n,excerpt=line.strip(),status=status,destination=dest,reason=reason))
(root/'reference/marker_inventory.json').write_text(json.dumps(entries,indent=2))
report=['# Instructor marker changes','',f'Automatically inventoried {len(entries)} literal `#*` / `# *` lines, including block endpoints and four explanatory bullet false positives. Each entry below retains its original line and stable excerpt. No marker was silently discarded. The grid draft and guide have no such literal markers.','']
for e in entries:
 report += [f"## {e['file']}:{e['line']}",'',f"`{e['excerpt']}`",'',f"**{e['status']}** → `{e['destination']}`. {e['reason']}",'']
report += ['## Essential adaptations beyond marked regions','',
'Physics and accounting changes are listed equation by equation in `docs/model_note.md`: stock-limited nuclear retirement, funding allocation, explicit unmet/spill, delivered-energy payments, endpoint correction and stable sigmoid. They are necessary outside instructor markers. The original grid equations are the starting point, rather than climate forcing equations.',
'', 'Keep system/analysis/exogenous_inputs/design_variable_study/plot_my_designs recognizable. Replace interactive prompts with CLI. Context instances isolate random state. Sample constants BEFORE paths that depend on them; derivative evaluations never sample. Log every scalar and save path provenance. Reset contexts for every simulation.',
'', 'Template discrepancies corrected explicitly: cloud feedback is sampled but absent from the original six-element _r; the grid version has no unlogged scalar random draw. Demo analysis docstring lists two constraints but implementation returns three; grid _M and g both equal three with matching documentation. The template configures inputs before sampling constants; this ordering is corrected. The original demo references a climate-specific ipcc_ar6_sarf helper not supplied; it is not needed for the grid and its contents were not invented. The template ramps using max(E0(1-t/T),floor), so a nonzero floor is not generally reached at T; that climate trajectory convention is irrelevant to the retained grid schedule and was not copied. Original optimize plotting depends on external label/time/state variables; each grid plot receives computed arrays explicitly.',
'', 'Compatibility: current upstream includes opt_open_history(L,M,N), eliminating the demo import gap in the older checkout. ODE return time is actually 1D although docstring says (1,p). Lognormal uses median/CV and squeezes singleton axes. No optimizer run is claimed; see dependency notes for verified m_max role.']
(root/'docs/template_changes.md').write_text('\n'.join(report)+'\n')
copies=[]
for p in (root/'reference/working').glob('*'):
 original=next(r for r in manifest if r['source'].endswith('/Dynamic_Systems_Reference_Files/'+p.name))
 copies.append(dict(source=original['source'],original_copy=original['local_copy'],working_copy=str(p.relative_to(root)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(root/'reference/working_copy_map.json').write_text(json.dumps(copies,indent=2))
print(f'{len(entries)} marker entries')
