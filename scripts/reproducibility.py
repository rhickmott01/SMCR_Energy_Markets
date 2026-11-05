"""Capture actual API, environment, numerical checks and result summary."""
from pathlib import Path
import sys,json,platform,subprocess,inspect,importlib.metadata as md
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from multivarious.ode import ode4u
from multivarious.rvs import lognormal,normal
from multivarious.utl import opt_open_history
from multivarious.opt import nms
from grid_constants import c,v_init
from grid_emissions_model import simulate

def git(*args):return subprocess.check_output(['git',*args],text=True).strip()
info=dict(python=platform.python_version(),executable=sys.executable,platform=platform.platform(),
 packages={p:md.version(p) for p in ['multivarious','numpy','scipy','matplotlib','pandas','pytest','pypdf','requests','xlrd','openpyxl']},
 multivarious_commit=git('-C','../multivarious','rev-parse','HEAD'),
 remote=git('remote','get-url','origin'),branch=git('symbolic-ref','--short','HEAD'),
 installation_commands=['python3 -m venv .venv','.venv/bin/python -m pip install ../multivarious pytest pypdf','.venv/bin/python -m pip install numpy scipy matplotlib pandas rich requests xlrd cairosvg','.venv/bin/python -m pip install openpyxl'],
 signatures={name:str(inspect.signature(fn)) for name,fn in [('ode4u',ode4u),('lognormal.rnd',lognormal.rnd),('normal.rnd',normal.rnd),('opt_open_history',opt_open_history),('nms',nms)]})
Path('outputs/reproducibility.json').write_text(json.dumps(info,indent=2))
a=simulate(v_init,c());b=simulate(v_init,c(time_step=1/24))
scale=np.maximum(np.abs(b[1][:,::2]),1.)
checks=dict(max_relative_halved_step_difference=float(np.max(np.abs(a[1]-b[1][:,::2])/scale)),
 final_CO2_coarse_Mt=float(a[1][4,-1]),final_CO2_fine_Mt=float(b[1][4,-1]),
 min_capacity_MW=float(a[1][:4].min()),min_capital_dollars=float(a[1][5].min()),
 generation_balance_max_abs_MW=float(np.max(np.abs(a[3][:3].sum(axis=0)+a[3][11]-a[4][0]-a[3][10]))),
 max_spending_excess_dollars_per_year=float(a[3][18].max()),
 hand_check_Mt_per_year=.3942)
Path('outputs/numerical_audit.json').write_text(json.dumps(checks,indent=2))
print(json.dumps(checks,indent=2))
