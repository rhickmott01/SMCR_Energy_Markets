import io
import numpy as np
import pytest
from grid_constants import c,v_init
from grid_data import generate_paths,load_gas,fit_gas
from grid_emissions_model import (system,simulate,analysis,feasibility,investment_allocation,exogenous_inputs,Y_NAMES)

def test_shapes_balance_and_finite_stocks():
    ctx=c(); t,x,dx,y,u=simulate(v_init,ctx)
    assert t.shape==(361,) and t[0]==0 and t[-1]==30
    assert x.shape==dx.shape==(7,361) and y.shape==(len(Y_NAMES),361) and u.shape==(13,361)
    assert np.isfinite(dx).all() and (x[:4]>=0).all() and (x[5]>=0).all()
    assert (x[6]>=0).all() and (x[6]<=ctx.P_cap_max).all()
    np.testing.assert_allclose(y[:3].sum(axis=0)+y[11],u[0]+y[10],atol=1e-8)
    assert (y[6:10].sum(axis=0)<=y[14]+1e-4).all()
    assert (y[6:10]<=ctx.investment_cap+1e-4).all()
    np.testing.assert_allclose(dx[5],y[16]-y[6:10].sum(axis=0),atol=1e-4)

def test_determinism_and_logging():
    a,b=c(),c(); a._history_file=io.StringIO()
    fa,ga=analysis(v_init,a); fb,gb=analysis(v_init,b)
    assert fa==fb; np.testing.assert_array_equal(ga,gb)
    row=np.loadtxt(io.StringIO(a._history_file.getvalue()),delimiter=',')
    assert len(row)==a._N+a._L+1+a._M==10
    np.testing.assert_array_equal(row[:3],v_init)
    np.testing.assert_array_equal(row[3:6],a._r)

def test_2024_pjm_reference_baseline_and_uncertain_emissions_factor():
    ctx=c()
    np.testing.assert_allclose(ctx.x_init[:4],[33452.6,27014.8,131812.3,5167.3])
    assert ctx.demand_base==94787.
    assert ctx.peak_factor*ctx.demand_base==pytest.approx(154045.)
    np.testing.assert_allclose(ctx._r,[1.,1.,.44])
    assert ctx._L==3

def test_adequacy_constraint_requires_peak_coverage_not_policy_reserve_target():
    ctx=c(); ctx._v=np.array([.30,0.,0.])
    y=np.zeros((len(Y_NAMES),3)); y[13]=[.02,.10,.05]
    assert feasibility(y,ctx)[1]<0.
    y[13,1]=-.01
    assert feasibility(y,ctx)[1]==pytest.approx(.01)

def test_emissions_hand_check_and_zero_factor():
    # 100 MW fossil x 8760 hours/yr x .45 t/MWh = 394200 t/yr = .3942 Mt/yr.
    ctx=c(e_F=.45); x=np.array([0.,0.,1000.,0.,0.,0.,0.]); u=np.zeros(13)
    u[:5]=[100.,130.,.3,30.,0.]; u[6::2]=1e10
    dx,y=system(0,x,u,ctx); assert dx[4]==pytest.approx(.3942)
    zero=c(e_N=0.,e_F=0.); t,x,dx,y,u=simulate(v_init,zero)
    assert np.all(x[4]==0.) and np.all(y[12]==0.)

def test_funding_infeasible_floors_and_zero_capital():
    spending,gap=investment_allocation(np.ones(4),np.array([4.,6.,0.,0.]),np.full(4,20.),5.)
    np.testing.assert_allclose(spending,[2.,3.,0.,0.]); assert gap==5.
    ctx=c(); ctx.x_init=ctx.x_init.copy();ctx.x_init[5]=0
    t,x,dx,y,u=simulate(v_init,ctx)
    assert y[6:10,0].sum()==0 and y[15,0]==2e9
    assert (x[5]>=0).all()

def test_retirement_boundary_and_no_overshoot():
    ctx=c(); x=ctx.x_init.copy(); x[0]=.001; x[5:]=0
    u=np.zeros(13);u[:5]=[140000,182000,.3,30,1e12];u[6::2]=1e10
    dx,y=system(0,x,u,ctx)
    assert y[17]==pytest.approx(.001/ctx.retirement_taper)
    x[0]=0.; assert system(0,x,u,ctx)[0][0]>=0
    ctx.x_init=x.copy();ctx.x_init[0]=1.;ctx.paths=generate_paths(ctx)
    t,x,dx,y,u=simulate(np.array([.15,0.,2.]),ctx)
    assert (x[0]>=0).all()

def test_surplus_does_not_earn_energy_revenue():
    ctx=c();x=ctx.x_init.copy();x[6]=0
    u=np.zeros(13);u[:5]=[100.,130.,.3,30.,0.];u[6::2]=1e10
    dx,y=system(0,x,u,ctx)
    assert y[10]>0 and y[11]==0
    assert y[16]==pytest.approx(100*ctx.H*30)

def test_halved_step_same_exogenous_path():
    coarse,fine=c(),c(time_step=1/24)
    a=simulate(v_init,coarse); b=simulate(v_init,fine)
    np.testing.assert_allclose(a[4],b[4][:,::2],atol=1e-5)
    np.testing.assert_allclose(b[4][:,1::2],(a[4][:,:-1]+a[4][:,1:])/2,atol=1e-5)
    scaled=np.maximum(np.abs(b[1][:,::2]),np.array([1,1,1,1,1,1,1])[:,None])
    assert np.max(np.abs(a[1]-b[1][:,::2])/scaled)<.005

def test_bounds_and_bad_inputs():
    with pytest.raises(ValueError): c(kappa_S=1.02)
    with pytest.raises(ValueError): c(tau_P=0)
    with pytest.raises(ValueError): simulate([.2,-1,1],c())
    with pytest.raises(ValueError): investment_allocation(np.ones(4),np.ones(4),np.zeros(4),1)

def test_policy_pairing():
    a,b=c(),c();a._v=v_init.copy(); b._v=np.array([.25,4e9,0])
    np.testing.assert_array_equal(exogenous_inputs(a.time,a)[:4],exogenous_inputs(b.time,b)[:4])

def test_gas_csv_validation(tmp_path):
    import pandas as pd
    path=tmp_path/'gas.csv';dates=pd.date_range('2020-01-01',periods=48,freq='MS')
    pd.DataFrame({'month':dates,'gas_usd_mmbtu':3+np.sin(np.arange(48))*.1}).to_csv(path,index=False)
    fitted=fit_gas(load_gas(path));assert fitted['n']==48 and np.isfinite(fitted['residual_sd'])
    d=pd.read_csv(path);d.loc[2,'gas_usd_mmbtu']=np.nan;d.to_csv(path,index=False)
    with pytest.raises(ValueError): load_gas(path)

def test_zero_subsidy_and_scc_reproduce_pre_scenario_baseline_exactly():
    # f recorded before the subsidy/SCC code was added (e_F=.45, commit 1b01edc).
    f,g=analysis(v_init,c(e_F=.45))
    assert f==7778.819248903974
    t,x,dx,y,u=simulate(v_init,c())
    assert np.all(y[20]==0.)

def test_subsidy_build_rate_outlay_and_scc_revenue_floor():
    x=c().x_init.copy(); u=np.zeros(13); u[:5]=[150000.,200000.,.3,30.,0.]; u[6::2]=1e10
    base=c(); sub=c(subsidy=[.3,.3,0.,.3])
    dx0,y0=system(0,x,u,base); dx1,y1=system(0,x,u,sub)
    invest=y1[6:10]; np.testing.assert_allclose(dx1[:4]+sub.delta*x[:4],invest/(sub.costs*[.7,.7,1.,.7]))
    assert y1[20]==pytest.approx(invest@[.3/.7,.3/.7,0.,.3/.7])
    # $190/t x .44 t/MWh > $30/MWh: fossil energy revenue floors at zero, others unchanged.
    dx2,y2=system(0,x,u,c(scc=190.))
    fossil_energy=base.H*30.*y0[2]
    assert y0[16]-y2[16]==pytest.approx(fossil_energy)
    with pytest.raises(ValueError): c(subsidy=[0.,0.,.3,0.])
