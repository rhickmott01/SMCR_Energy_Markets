"""Inspect cached official files, validate a limited window, fit gas residuals."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':9,'axes.titlesize':9})
from grid_data import load_gas,fit_gas

out=Path('outputs/data');out.mkdir(parents=True,exist_ok=True)
gas=pd.read_excel('outputs/raw/henry_hub.xls',sheet_name='Data 1',skiprows=2)
gas.columns=['date','gas_usd_mmbtu']
gas['month']=pd.to_datetime(gas.date).dt.to_period('M').dt.to_timestamp()
gas=gas.loc[gas.month.between('2021-01-01','2025-12-01'),['month','gas_usd_mmbtu']]
gas.to_csv(out/'gas_monthly.csv',index=False)
gas=load_gas(out/'gas_monthly.csv');fit=fit_gas(gas)
price=pd.read_excel('outputs/raw/electricity_2025.xlsx')
hubs=price['Price hub'].unique().tolist()
price=price.loc[price['Price hub'].eq('PJM WH Real Time Peak')].copy()
if price.empty: raise ValueError(f'Expected PJM product absent; found {hubs}')
price['month']=pd.to_datetime(price['Delivery start date']).dt.to_period('M').dt.to_timestamp()
outside=int((~pd.to_datetime(price['Delivery start date']).between('2025-01-01','2025-12-31')).sum())
price=price.loc[pd.to_datetime(price['Delivery start date']).between('2025-01-01','2025-12-31')].copy()
price['value']=pd.to_numeric(price['Wtd avg price $/MWh'],errors='raise')
monthly=price.groupby('month')['value'].agg(['mean','count','min','max'])
monthly.to_csv(out/'pjm_west_monthly_diagnostic.csv')
pair=gas.set_index('month').join(monthly,how='inner')
meta=dict(gas_window=['2021-01','2025-12'],gas_n=len(gas),gas_missing=int(gas.gas_usd_mmbtu.isna().sum()),
          gas_beta_log_intercept_trend_sin_cos=fit['beta'].tolist(),gas_residual_sd=fit['residual_sd'],
          gas_residual_lag1=fit['lag1'],gas_log_trend_per_year=fit['trend_log_per_year'],
          gas_half_window_means=[float(gas.gas_usd_mmbtu.iloc[:30].mean()),float(gas.gas_usd_mmbtu.iloc[30:].mean())],
          electricity_product='PJM WH Real Time Peak',electricity_year=2025,electricity_n_rows=len(price),
          electricity_missing=int(price.value.isna().sum()),electricity_negative_rows=int((price.value<0).sum()),
          electricity_outside_delivery_year_removed=outside,electricity_months=len(monthly),monthly_pair_correlation=float(pair[['gas_usd_mmbtu','mean']].corr().iloc[0,1]),
          electricity_role='diagnostic only; 12 months insufficient for joint seasonal uncertainty fitting',
          aggregation='unweighted mean of published daily weighted indices by delivery-start month; NOT all-hours LMP',
          future_gas='six-month residual block bootstrap; trend frozen at Dec 2025; seasonality repeated')
(out/'fit_diagnostics.json').write_text(json.dumps(meta,indent=2))
fig,ax=plt.subplots(2,2,figsize=(8,6))
ax[0,0].plot(gas.month,gas.gas_usd_mmbtu);ax[0,0].set(title='Observed Henry Hub, 2021–2025',ylabel='$/MMBtu')
ax[0,1].plot(gas.month,fit['residual']);ax[0,1].set(title='Gas residuals: trend + annual cycle removed')
ax[1,0].hist(fit['residual'],bins=12);ax[1,0].set(title='Empirical gas residual distribution',xlabel='log-price residual')
ax[1,1].plot(monthly.index,monthly['mean'],'o-');ax[1,1].set(title='Observed PJM West RT Peak index, 2025',ylabel='$/MWh')
for a in ax.flat:a.grid(alpha=.25);a.tick_params(axis='x',labelrotation=25)
fig.tight_layout();fig.savefig(out/'diagnostics.png',dpi=200);fig.savefig(out/'diagnostics.pdf');plt.close(fig)
print(json.dumps(meta,indent=2))
