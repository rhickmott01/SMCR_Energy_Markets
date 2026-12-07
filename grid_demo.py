"""Noninteractive scenarios, optimization, Monte Carlo and sensitivity runs."""
from pathlib import Path
import argparse
import json
import time as timer
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from multivarious.rvs import lognormal
from grid_constants import c, v_init, SCENARIOS, SCENARIO_CONSTANTS, SCC_CENTRAL, SCC_SENSITIVITY
from grid_data import generate_paths
from grid_emissions_model import simulate, analysis, metrics, feasibility, design_variable_study
from grid_design_studies import optimize_design, run_design_studies

plt.rcParams.update({'font.size':9,'svg.fonttype':'none','pdf.fonttype':42})

def plot_my_designs(time, xsol_list, y_list, u_list, label_list, pdf_plots=True,
                    title='Illustrative policy comparisons', output='outputs/scenarios'):
    """Plot already-computed trajectories. Color=quantity; linestyle=policy."""
    out=Path(output); out.mkdir(parents=True,exist_ok=True)
    specs={
      'capacity':('Operating capacity (GW)',[(f'X_{k}',lambda x,y,u,i=i:x[i]/1000) for i,k in enumerate('NRFS')]),
      'generation':('Delivered generation (GW)', [('nuclear',lambda x,y,u:(y[0]-np.maximum(y[10]-y[1],0))/1000),('renewable',lambda x,y,u:(y[1]-np.minimum(y[10],y[1]))/1000),('fossil',lambda x,y,u:y[2]/1000)]),
      'annual_emissions':('Operational CO₂ (Mt/year)', [('annual CO₂',lambda x,y,u:y[12])]),
      'cumulative_emissions':('Cumulative operational CO₂ (Mt)', [('CO₂ since start',lambda x,y,u:x[4])]),
      'capacity_price':('Capacity price ($/MW-year)', [('price',lambda x,y,u:x[6])]),
      'adequacy':('Credited capacity / peak − 1',[('margin',lambda x,y,u:y[13])]),
      'capital':('Available capital ($ billion)', [('K',lambda x,y,u:x[5]/1e9)]),
      'investment':('Investment ($ billion/year)',[(f'I_{k}',lambda x,y,u,i=i:y[6+i]/1e9) for i,k in enumerate('NRFS')]+[('deployable budget',lambda x,y,u:y[14]/1e9)]),
      'balance':('Power (GW)', [('unmet demand',lambda x,y,u:y[11]/1000),('curtailment',lambda x,y,u:y[10]/1000)]),
      'floor_gap':('Unfunded policy floor ($ billion/year)', [('floor gap',lambda x,y,u:y[15]/1e9)]),
      'subsidy_outlay':('Public subsidy outlay ($ billion/year)', [('subsidy',lambda x,y,u:y[20]/1e9)]),
    }
    styles=['-','--',':','-.',(0,(5,1,1,1,1,1)),(0,(10,4))]; colors=['#0072B2','#009E73','#D55E00','#CC79A7','#777777']
    for name,(ylabel,series) in specs.items():
        fig,ax=plt.subplots(figsize=(7.2,3.8))
        for s,(x,y,u,label) in enumerate(zip(xsol_list,y_list,u_list,label_list)):
            for j,(quantity,get) in enumerate(series):
                ax.plot(c.base_year+time,get(x,y,u),color=colors[j],ls=styles[s%len(styles)],label=quantity if s==0 else None,lw=1.4)
            if name=='adequacy':
                margin=float(label.split('=')[1].split(',')[0])
                ax.axhline(margin,color='#777777',ls=styles[s%len(styles)],lw=.7)
        ax.set(xlabel='Calendar year (hypothetical)',ylabel=ylabel,title=title)
        ax.grid(alpha=.25); ax.legend(fontsize=8,loc='best')
        handles=[plt.Line2D([0],[0],color='black',ls=styles[i%len(styles)],label=lab.replace('$',r'\$')) for i,lab in enumerate(label_list)]
        fig.legend(handles=handles,loc='lower center',ncol=min(2,len(handles)),fontsize=7.5,frameon=False)
        fig.tight_layout(rect=(0,.17,1,1))
        fig.savefig(out/(name+'.png'),dpi=180)
        if pdf_plots: fig.savefig(out/(name+'.pdf'))
        plt.close(fig)

def scenarios(out,gas_history=None):
    ctx=c(gas_history=gas_history)
    # Initial design runs FIRST, before comparisons or any optimization decision.
    t,x,dx,y,u=simulate(v_init,ctx)
    initial=metrics(t,x,y,ctx); initial['g']=feasibility(y,ctx).tolist()
    Path(out,'initial_design.json').write_text(json.dumps(initial,indent=2))
    plot_my_designs(t,[x],[y],[u],['m=0.15, R floor=$2B/yr, retire ×1'],output=Path(out,'initial'))
    shared=generate_paths(ctx)  # one seeded path set: all six scenarios are paired
    contexts=[c(gas_history=gas_history,paths=shared,**SCENARIO_CONSTANTS.get(name,{})) for name in SCENARIOS]
    result=design_variable_study(list(SCENARIOS.values()),contexts=contexts)
    plot_my_designs(*result,output=Path(out,'scenarios'))
    rows=[]
    for (name,v),cx,xs,ys,us in zip(SCENARIOS.items(),contexts,result[1],result[2],result[3]):
        cx._v=v.copy(); g=feasibility(ys,cx)
        rows.append(dict(scenario=name,**metrics(t,xs,ys,cx),g_unmet=g[0],g_adequacy=g[1],g_budget=g[2],
                         feasible=bool(np.all(g<=1e-10))))
        np.savez_compressed(Path(out,f'{name}_trajectory.npz'),time=t,x=xs,y=ys,u=us)
    d=pd.DataFrame(rows)
    # Post-processing only: constant central SCC x cumulative CO2 (undiscounted, 2020$).
    d['CO2_avoided_Mt']=d.cumulative_CO2_Mt.iloc[0]-d.cumulative_CO2_Mt
    d['damages_at_SCC_dollars']=SCC_CENTRAL*d.cumulative_CO2_Mt*1e6
    d['subsidy_per_t_avoided']=np.where(d.subsidy_outlay_dollars>0,d.subsidy_outlay_dollars/(d.CO2_avoided_Mt*1e6),np.nan)
    d.to_csv(Path(out,'scenario_summary.csv'),index=False)
    sens=[]
    for scc in (SCC_CENTRAL,)+SCC_SENSITIVITY:  # one-line SCC sensitivity, same v and paths
        cx=c(gas_history=gas_history,paths=shared,scc=scc); tt,xs,_,ys,_=simulate(v_init,cx)
        sens.append(dict(scc=scc,**metrics(tt,xs,ys,cx),g_adequacy=float(feasibility(ys,cx)[1])))
    pd.DataFrame(sens).to_csv(Path(out,'scc_sensitivity.csv'),index=False)
    rows=d.to_dict(orient='records')
    return rows

def mcs(out,n=100,multiplier=1.,gas_history=None):
    """Fixed v_init, independent contexts, paired seeds across CV experiments."""
    start=timer.perf_counter(); rows=[]; paths_dir=Path(out,'paths'); paths_dir.mkdir(exist_ok=True)
    label=f'cv_{multiplier:.2f}'; cvs=c.scalar_cvs*multiplier
    history=Path(out,f'{label}_history.csv')
    with history.open('w') as fh:
        fh.write('# v_m,v_Rfloor,v_retire,r_gas,r_growth,e_F,f_CO2,g_unmet,g_adequacy,g_budget\n')
        for i in range(n):
            seed=10000+i
            r=np.atleast_1d(lognormal.rnd([1.,1.],cvs,1,seed=seed))
            ctx=c(seed=20000+i,gas_multiplier=float(r[0]),growth_multiplier=float(r[1]),gas_history=gas_history)
            ctx._r=np.array([r[0],r[1],ctx.e_F]); ctx.paths=generate_paths(ctx); ctx._history_file=fh
            f,g=analysis(v_init,ctx)
            # Save full paths; this legacy ensemble holds e_F at its nominal value.
            path=paths_dir/f'{label}_{i:03d}.npz'; np.savez_compressed(path,**ctx.paths)
            import hashlib
            row=dict(run=i,scalar_seed=seed,path_seed=ctx.seed,path_file=str(path),
                     path_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),gas_multiplier=r[0],growth_multiplier=r[1],
                     CO2_Mt=f,g_unmet=g[0],g_adequacy=g[1],g_budget=g[2])
            rows.append(row)
    d=pd.DataFrame(rows); d.to_csv(Path(out,f'{label}_runs.csv'),index=False)
    summary=dict(n=n,v=v_init.tolist(),cv_multiplier=multiplier,scalar_cvs=cvs.tolist(),
                 CO2_quantiles=d.CO2_Mt.quantile([.05,.5,.95]).to_dict(),
                 violation_frequencies={k:float((d[k]>1e-10).mean()) for k in ['g_unmet','g_adequacy','g_budget']},
                 seconds=timer.perf_counter()-start,mode='synthetic' if gas_history is None else 'observed-gas-informed illustrative model')
    Path(out,f'{label}_summary.json').write_text(json.dumps(summary,indent=2))
    fig,ax=plt.subplots(figsize=(5.5,3.5)); ax.hist(d.CO2_Mt,bins=15,color='#0072B2')
    ax.set(xlabel='Cumulative operational CO₂ (Mt)',ylabel='Simulation count',title=f'Fixed v_init; n={n}; scalar CVs={cvs.tolist()}')
    fig.tight_layout(); fig.savefig(Path(out,f'{label}_CO2.png'),dpi=180); plt.close(fig)
    return summary

def sensitivity(out):
    rows=[]
    for name in ['e_F','demand_growth','kappa_S','tau_P']:
        nominal=getattr(c,name)
        factors=[.9,1.,1.1] if name=='kappa_S' else [.8,1.,1.2]
        for factor in factors:
            ctx=c(**{name:nominal*factor}); t,x,dx,y,u=simulate(v_init,ctx)
            rows.append(dict(parameter=name,factor=factor,value=nominal*factor,**metrics(t,x,y,ctx)))
    pd.DataFrame(rows).to_csv(Path(out,'sensitivity.csv'),index=False)
    fig,ax=plt.subplots(figsize=(6,3.8))
    d=pd.DataFrame(rows)
    for name,g in d.groupby('parameter'): ax.plot(g.factor,g.cumulative_CO2_Mt,'o-',label=name)
    ax.set(xlabel='Multiplier of nominal engineering parameter',ylabel='Cumulative CO₂ (Mt)',title='One parameter at a time; fixed policy and paths')
    ax.legend(); fig.tight_layout(); fig.savefig(Path(out,'sensitivity.png'),dpi=180); plt.close(fig)

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['scenarios','uncertainty','sensitivity','optimize','design-studies','all'])
    parser.add_argument('--runs',type=int,default=100); parser.add_argument('--out',default='outputs'); parser.add_argument('--gas-history')
    args=parser.parse_args(); out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    if args.runs<(2 if args.mode=='design-studies' else 1):
        parser.error('--runs must be at least 2 for design-studies and positive otherwise')
    if args.mode in ['scenarios','all']: print(json.dumps(scenarios(out,args.gas_history),indent=2))
    if args.mode in ['sensitivity','all']: sensitivity(out)
    if args.mode in ['uncertainty','all']:
        for scale in [1.,1.1,1.2]: print(json.dumps(mcs(out,args.runs,scale,args.gas_history),indent=2))
    study_out=out/'design_studies'
    if args.mode=='optimize':
        print(json.dumps(optimize_design(study_out,args.gas_history),indent=2))
    if args.mode=='design-studies':
        print(json.dumps(run_design_studies(study_out,args.runs,args.gas_history),indent=2))

if __name__=='__main__': main()
