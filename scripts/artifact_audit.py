"""Check provenance, array archive references and figure formats after a full run."""
from pathlib import Path
import ast,json,hashlib,csv
from PIL import Image
from pypdf import PdfReader
cls=next(n for n in ast.parse(Path('grid_constants.py').read_text()).body if isinstance(n,ast.ClassDef))
assignments=[n for n in cls.body if isinstance(n,ast.Assign)][:6]
assert [n.targets[0].id for n in assignments]==['_N','_M','_L','_v','_r','_history_file']
assert len(json.loads(Path('reference/marker_inventory.json').read_text()))==28
for rec in json.loads(Path('reference/source_manifest.json').read_text()):
 assert hashlib.sha256(Path(rec['local_copy']).read_bytes()).hexdigest()==rec['sha256']
count=0
for prefix,n in [('outputs',100),('outputs/smoke',3),('outputs/gas_informed_smoke',3)]:
 for scale in [1.,1.1,1.2]:
  rows=list(csv.DictReader((Path(prefix)/f'cv_{scale:.2f}_runs.csv').open()));assert len(rows)==n
  for r in rows:
   assert hashlib.sha256(Path(r['path_file']).read_bytes()).hexdigest()==r['path_sha256']
   count+=1
assert count==318
png=Image.open('outputs/workflow/pjm_workflow.png');assert png.size==(3000,2400)
assert abs(png.info['dpi'][0]-300)<.1
assert '<text' in Path('outputs/workflow/pjm_workflow.svg').read_text()
assert len(PdfReader('outputs/workflow/pjm_workflow.pdf').pages)==1
study=Path('outputs/design_studies')
if (study/'optimization_status.json').exists():
 status=json.loads((study/'optimization_status.json').read_text())
 mc=json.loads((study/'monte_carlo_summary.json').read_text())
 surrogate=json.loads((study/'surrogate_summary.json').read_text())
 assert status['function_evaluations']>0 and status['iterations']>0
 assert status['feasible']==(max(status['g'])<=1e-10)
 assert set(mc['sampling_seeds'])=={'gas_growth','e_F','policy'}
 assert surrogate['split_seed']>0
 for case in 'abc':
  rows=list(csv.DictReader((study/f'case_{case}_runs.csv').open()))
  assert len(rows)==mc['runs_per_case']
  assert all(int(row['gas_growth_seed'])==mc['sampling_seeds']['gas_growth'] and
             int(row['e_F_seed'])==mc['sampling_seeds']['e_F'] and
             int(row['policy_seed'])==mc['sampling_seeds']['policy'] for row in rows)
  assert all({'gas_growth_seed','e_F_seed','policy_seed',
              'v_m','v_Rfloor','v_retire','r_gas','r_growth','e_F',
              'f_CO2_Mt','g_unmet','g_adequacy','g_budget'} <= set(row) for row in rows)
 failure_rows=list(csv.DictReader((study/'failure_probability.csv').open()))
 assert len(failure_rows)==3
 assert 'reserve_target_violation_frequency' in failure_rows[0]
 assert (study/'surrogate_model.npz').exists()
 assert (study/'surrogate_penalty_search.png').exists()
 assert set(surrogate['heldout_correlations'])==set(surrogate['outputs'])
 print('Design-study artifacts passed: optimizer status, 3 raw MCS datasets, failure intervals, and surrogate files.')
print('Artifact audit passed: first six assignments; 28 markers; all reference hashes; 318 saved paths; editable SVG text; 3000x2400 PNG at 300 dpi; one-page vector PDF.')
