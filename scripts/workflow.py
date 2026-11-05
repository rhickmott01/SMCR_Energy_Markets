"""Editable scientific workflow: 254 mm intended width; PNG 300 dpi."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'svg.fonttype':'none','pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(10,8),facecolor='white');ax.set(xlim=(0,10),ylim=(0,8));ax.axis('off')
boxes={
 'sources':(0.2,6.4,2.9,1.1,'Official data / source audit','EIA Henry Hub: 2021–2025 monthly\nEIA PJM West RT Peak: 2025 diagnostic\nPJM day-ahead API: 401, access needed'),
 'fit':(3.55,6.4,2.9,1.1,'Constants and uncertainty','Draft engineering assumptions\nGas: remove log trend + annual cycle\nSix-month residual blocks (optional)'),
 'paths':(6.9,6.4,2.9,1.1,'Pre-generated inputs u(t)','Demand / peak / renewable availability\nGas → energy-price proxy: 7 gas + 5\nSeeded monthly paths; no ODE draws'),
 'policy':(.2,4.75,2.9,1.1,'Chosen policy v (2026)','m ∈ [0.05, 0.30]; R floor ∈ [0, 6] B$/yr\nExtra retirement multiplier ∈ [0, 2]\nv_init = [0.15, 2 B$/yr, 1]'),
 'model':(3.55,4.75,2.9,1.1,'Seven-state grid ODE','x = [X_N, X_R, X_F, X_S, E, K, P_cap]\nCapacity / emissions / capital stocks\nAdequacy → price → investment'),
 'solver':(6.9,4.75,2.9,1.1,'multivarious.ode.ode4u','Fourth-order Runge–Kutta\n2026–2056; monthly, 361 points\nOutputs: x(t), dx/dt, diagnostics y(t)'),
 'optional':(.2,2.9,2.9,1.1,'Optional optimization: DEFERRED','Minimize cumulative operational CO₂\nFeasibility not established in v1\nNo optimizer evaluations or optimum'),
 'analyzer':(3.55,2.9,2.9,1.1,'Analyzer: analysis(v, c)','f = E(30 years) [Mt CO₂]\ng: unmet load / reserve shortfall / budget\nInitial fleet fails feasibility screens'),
 'scenarios':(6.9,2.9,2.9,1.1,'Scenario and sensitivity outputs','Initial design + one-lever comparisons\nCapacity, delivered generation, CO₂\nUnmet demand, price, capital, funding'),
 'fixed':(.2,1.0,2.9,1.1,'Fixed-design uncertainty','Use v_init bypass; policies held fixed\n100 runs × CV scales 1.00 / 1.10 / 1.20\nScalar gas/load CVs: 0.10 / 0.11 / 0.12'),
 'risk':(3.55,1.0,2.9,1.1,'Conditional risk outputs','CO₂ quantiles; constraint violations\nSeeds, scalar draws and full paths saved\nMonthly proxies are not LOLE or ELCC'),
 'scope':(6.9,1.0,2.9,1.1,'Scope and provenance','Synthetic default; gas-informed option\nStorage: capacity proxy, no energy shift\nIllustrative fleet, no PJM calibration'),
}
for key,(x,y,w,h,title,body) in boxes.items():
 color='#0072B2' if key in ['sources','fit','paths'] else '#009E73' if key in ['model','solver'] else '#8B5A00' if key in ['optional','fixed','risk'] else '#555555'
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02',facecolor='white',edgecolor=color,linewidth=1.6))
 ax.text(x+.10,y+h-.15,title,va='top',fontsize=10,fontweight='bold',color=color)
 ax.text(x+.10,y+h-.43,body,va='top',fontsize=8.6,linespacing=1.5)
def arrow(a,b,label=None,dashed=False):
 ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=12,color='#444444',lw=1.1,linestyle='--' if dashed else '-'))
 if label:ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+.07,label,ha='center',fontsize=8,bbox={'facecolor':'white','edgecolor':'none','pad':1})
arrow((3.12,6.95),(3.53,6.95));arrow((6.47,6.95),(6.88,6.95))
arrow((5,6.38),(5,5.87),'c');arrow((8.35,6.38),(8.35,5.87),'u(t)')
arrow((3.12,5.3),(3.53,5.3),'v');arrow((6.47,5.3),(6.88,5.3),'h(x,u,c)')
arrow((8.1,4.73),(5.9,4.02),'x(t), y(t)')
arrow((4.3,4.02),(4.3,4.73),'simulate')
arrow((6.47,3.45),(6.88,3.45))
arrow((3.53,3.45),(3.12,3.45),'f, g',True)
arrow((1.65,4.73),(1.65,4.02),'v',True)
ax.plot([.18,.07,.07],[5.05,5.05,1.55],color='#444444',lw=1.1)
arrow((.07,1.55),(.18,1.55))
ax.text(.08,3.42,'v_init bypass',rotation=90,fontsize=8,ha='left',va='center')
arrow((1.9,2.12),(4.0,2.88),'sample c, paths; fixed v')
arrow((5,2.88),(5,2.12),'f, g samples')
arrow((6.47,1.55),(6.88,1.55))
ax.text(.2,7.85,'PJM policy, capacity and operational emissions: implemented v1 workflow',fontsize=14,fontweight='bold',va='top')
ax.text(.2,.5,'Key: v chosen policy; c constants; u exogenous paths; x states; y diagnostics; f objective; g ≤ 0 feasible.',fontsize=9)
ax.text(.2,.23,'Adapted conceptually from supplied design_optimization_workflow_v6.png. Dashed links are deferred; no controller or system identification.',fontsize=8)
fig.subplots_adjust(left=.01,right=.99,top=.99,bottom=.01)
out=Path('outputs/workflow');out.mkdir(exist_ok=True)
for ext in ['svg','pdf','png']:fig.savefig(out/f'pjm_workflow.{ext}',dpi=300,facecolor='white')
plt.close(fig)

svg=out/'pjm_workflow.svg'
svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
