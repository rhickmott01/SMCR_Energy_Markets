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
print('Artifact audit passed: first six assignments; 28 markers; all reference hashes; 318 saved paths; editable SVG text; 3000x2400 PNG at 300 dpi; one-page vector PDF.')
