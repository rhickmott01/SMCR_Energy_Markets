"""Cached official-source probes and pre-generated monthly inputs.

Observed gas may inform the price proxy; observed electricity is a validation
series only, never a second independent price shock. See docs/data_sources.md.
"""
from pathlib import Path
import hashlib
import json
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import requests

URLS = {
 'henry_hub': 'https://www.eia.gov/dnav/ng/hist_xls/RNGWHHDm.xls',
 'electricity_2025': 'https://www.eia.gov/electricity/wholesale/xls/archive/ice_electric-2025final.xlsx',
 'pjm_probe': 'https://api.pjm.com/api/v1/da_hrl_lmps?startRow=1&rowCount=1&datetime_beginning_ept=1/1/2025%2000:00to1/1/2025%2023:00',
}

def fetch_sources(out='outputs/raw'):
    """Small test first; cache each raw reply, including access errors."""
    out = Path(out); out.mkdir(parents=True,exist_ok=True)
    records=[]
    for name,url in URLS.items():
        suffix='.xls' if name=='henry_hub' else '.xlsx' if name=='electricity_2025' else '.json'
        dest=out/(name+suffix)
        meta=out/(name+'_metadata.json')
        if dest.exists() and meta.exists():
            records.append(json.loads(meta.read_text())); continue
        record=dict(name=name,url=url,retrieved_utc=datetime.now(timezone.utc).isoformat())
        try:
            response=requests.get(url,timeout=30)
            dest.write_bytes(response.content)
            record.update(status=response.status_code,bytes=len(response.content),
                          content_type=response.headers.get('Content-Type'),
                          sha256=hashlib.sha256(response.content).hexdigest())
        except requests.RequestException as exc:
            record['error']=str(exc)
        meta.write_text(json.dumps(record,indent=2)); records.append(record)
    Path('outputs/source_requests.json').write_text(json.dumps(records,indent=2))
    return records

def load_gas(path):
    """Documented local CSV: month YYYY-MM-01, gas_usd_mmbtu; complete months."""
    d=pd.read_csv(path,na_values=['NA','W','-','--',''])
    if not {'month','gas_usd_mmbtu'} <= set(d):
        raise ValueError('Need month and gas_usd_mmbtu columns')
    dates=pd.to_datetime(d.month,format='%Y-%m-%d')
    values=pd.to_numeric(d.gas_usd_mmbtu,errors='raise').to_numpy()
    expected=pd.date_range(dates.min(),periods=len(d),freq='MS')
    if len(d)<36 or not np.array_equal(dates.to_numpy(),expected.to_numpy()):
        raise ValueError('Need at least 36 ordered consecutive monthly observations')
    if not np.all(np.isfinite(values)) or np.any(values<=0):
        raise ValueError('Missing/nonpositive gas observations require explicit treatment')
    return d.assign(month=dates,gas_usd_mmbtu=values)

def fit_gas(d):
    """Fit log gas = intercept + linear trend + annual sin/cos, retain residuals.

    Six-month moving-block resampling preserves short persistence. Remove fitted
    trend for future paths; repeat seasonality at the final fitted trend level.
    No claim of future-regime coverage. Electricity is NOT log-transformed.
    """
    t=np.arange(len(d))/12
    A=np.column_stack([np.ones(len(t)),t,np.sin(2*np.pi*t),np.cos(2*np.pi*t)])
    beta=np.linalg.lstsq(A,np.log(d.gas_usd_mmbtu),rcond=None)[0]
    residual=np.log(d.gas_usd_mmbtu)-A@beta
    return dict(beta=beta,residual=np.asarray(residual),n=len(t),
                residual_sd=float(np.std(residual,ddof=4)),
                lag1=float(np.corrcoef(residual[:-1],residual[1:])[0,1]),
                trend_log_per_year=float(beta[1]))

def generate_paths(c):
    """Generate on a fixed MONTHLY mesh; solver refinement interpolates same paths."""
    time=np.linspace(0,c.years,round(c.years*12)+1)
    rng=np.random.default_rng(c.seed)
    trend=c.demand_base*(1+c.demand_growth*c.growth_multiplier)**time
    demand=trend*(1+.08*np.sin(2*np.pi*time-np.pi/2))*(1+.02*rng.standard_normal(len(time)))
    peak=trend*c.peak_factor*(1+.10*np.sin(2*np.pi*time-np.pi/2))
    ar=np.zeros(len(time)); ar[0]=.30
    eps=.04*rng.standard_normal(len(time))
    for i in range(1,len(time)):
        ar[i]=.30+.6*(ar[i-1]-.30)+eps[i]
    renewable_cf=np.clip(ar+.05*np.sin(2*np.pi*time+np.pi/6),.05,.65)
    blocks=[]
    if c.gas_history is not None:
        fit=fit_gas(load_gas(c.gas_history)); beta=fit['beta']; residual=fit['residual']
        while len(blocks)<len(time):
            start=int(rng.integers(0,len(residual)-5)); blocks.extend(range(start,start+6))
        ids=np.array(blocks[:len(time)])
        loggas=beta[0]+beta[1]*(fit['n']-1)/12+beta[2]*np.sin(2*np.pi*time)+beta[3]*np.cos(2*np.pi*time)+residual[ids]
        gas=np.exp(loggas)*c.gas_multiplier
    else:
        gas=np.full(len(time),c.gas_mean*c.gas_multiplier)
        for i in range(1,len(time)):
            gas[i]=max(gas[i-1]+c.gas_revert*(c.gas_mean*c.gas_multiplier-gas[i-1])/12+
                       c.gas_vol/np.sqrt(12)*rng.standard_normal(),c.gas_floor)
        ids=np.array([],dtype=int)
    return dict(time=time,demand=demand,peak=peak,renewable_cf=renewable_cf,
                gas=gas,energy_price=c.heat_rate*gas+c.var_OM,block_ids=ids)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(); parser.add_argument('--fetch',action='store_true')
    args=parser.parse_args()
    if args.fetch: print(json.dumps(fetch_sources(),indent=2))
