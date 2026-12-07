"""Generate a compact numerical parameter + variable dictionary."""
from pathlib import Path
import sys,csv,ast
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from grid_constants import c,v_init,v_lb,v_ub,CLEAN_SUBSIDY,SCC_CENTRAL,SCC_SENSITIVITY
from grid_emissions_model import Y_NAMES
import numpy as np
rows=[]
def add(symbol,code,units,value,role,source,status='illustrative',bounds='',uncertainty='fixed',transform='none',currency='not applicable'):
 rows.append(dict(symbol=symbol,code_name=code,units=units,initial_or_value=str(value),bounds=bounds,role=role,source_location=source,status=status,original_year_currency=currency,transformation=transform,uncertainty_treatment=uncertainty))
for i,(symbol,units) in enumerate(zip(['X_N','X_R','X_F','X_S','E','K','P_cap'],['MW']*4+['Mt CO2','$','$/MW-year'])):
 source=('Monitoring Analytics 2024 PJM State of the Market, Section 12, Table 12-1; grouped fuel capacities'
         if i<4 else 'original grid_emissions_model.py:x_init')
 status='data-derived historical reference (2024)' if i<4 else 'illustrative'
 add(symbol,f'x[{i}]',units,c.x_init[i],'state',source,status,currency='draft dollar year unspecified' if i>=5 else 'not applicable')
for i,(symbol,code,units) in enumerate(zip(['m','I_R_min','q_N'],['c._v[0]','c._v[1]','c._v[2]'],['fraction','$/year','dimensionless'])):
 add(symbol,code,units,v_init[i],'design variable v','draft reserve/floor/pulse; bounds are v1 study choices',bounds=f'[{v_lb[i]},{v_ub[i]}]',currency='draft dollar year unspecified' if i==1 else 'not applicable')
unit_map={'base_year':'calendar year','years':'year','time_step':'year','H':'hours/year','costs':'$/MW','delta':'1/year','e_N':'t CO2/MWh','e_F':'t CO2/MWh','e_F_triangular':'t CO2/MWh','a_N':'fraction','a_F_max':'fraction','kappa_R0':'fraction','X_half':'MW','kappa_S':'fraction','storage_duration':'hours','P_cap_max':'$/MW-year','sigma_k':'dimensionless','tau_P':'year','g':'1/year','retirement_taper':'year','investment_cap':'$/year','demand_base':'MW','demand_growth':'1/year','peak_factor':'dimensionless','heat_rate':'MMBtu/MWh','var_OM':'$/MWh','gas_mean':'$/MMBtu','gas_revert':'1/year','gas_vol':'($/MMBtu)/sqrt(year)','gas_floor':'$/MMBtu','seed':'integer ID','gas_multiplier':'dimensionless','growth_multiplier':'dimensionless','scalar_cvs':'dimensionless','subsidy':'fraction','scc':'$/t CO2'}
new={'base_year','retirement_taper','storage_duration','scalar_cvs','gas_multiplier','growth_multiplier','e_F_triangular'}
for name,unit in unit_map.items():
 value=getattr(c,name);loc='grid_constants.py:c.'+name
 status='literature-supported' if name=='storage_duration' else 'illustrative'
 source=loc+'; '+('Wang et al. PDF p.6 (duration premise only)' if name=='storage_duration' else 'v1 implementation assumption' if name in new else 'original grid draft')
 if name in ['demand_base','peak_factor']:
  status='data-derived historical reference (2024)'
  source=('Monitoring Analytics 2024 PJM State of the Market, Volume I, Table 1'
          + ('; Average Hourly Load Plus Exports' if name=='demand_base'
             else '; derived Peak Load Plus Export / Average Hourly Load Plus Exports'))
 if name=='e_F_triangular':
  status='data-derived uncertainty range'
  source=('low: NGCC at heat_rate 7 MMBtu/MWh x 53.07 kg CO2/MMBtu (EIA); mode: EIA FAQ 74 2023 U.S. natural gas 0.96 lb/kWh; '
          'high: IMM 2024 SOM slide 18 generation shares (coal 14.5%, gas 44.5%) x EIA 2.31/0.96 lb/kWh')
 if name=='e_F':
  status='data-derived'; source='EIA FAQ 74 (2023): natural gas 0.96 lb CO2/kWh = 0.435 t/MWh, rounded'
 if name in ['subsidy','scc']:
  status='policy scenario constant (default 0 = baseline)'; source='grid_constants.py; scenario values below'
 if name=='H':status='unit convention'
 add(name,'c.'+name,unit,np.asarray(value).tolist(),
     'uncertain parameter' if name in ['gas_multiplier','growth_multiplier','e_F'] else 'fixed parameter c',source,status,
     uncertainty=('lognormal median 1, CV .10 for MCS' if name in ['gas_multiplier','growth_multiplier']
                  else 'triangular distribution defined by c.e_F_triangular in design-study Monte Carlo' if name=='e_F'
                  else 'defines triangular distribution for design-study Monte Carlo' if name=='e_F_triangular'
                  else 'fixed; stochastic path parameters where applicable'),
     currency='2020$ (EPA 2023 SC-GHG)' if name=='scc' else 'draft dollar year unspecified' if '$' in unit else 'not applicable')
add('CLEAN_SUBSIDY','grid_constants.CLEAN_SUBSIDY','fraction (N,R,F,S)',CLEAN_SUBSIDY.tolist(),'scenario constant','IRC 45Y/48E base rate 30% with prevailing wage/apprenticeship (P.L. 117-169 IRA; retained for storage and nuclear by P.L. 119-21); constant-rate simplification','sourced policy rate')
add('SCC_CENTRAL','grid_constants.SCC_CENTRAL','$/t CO2',SCC_CENTRAL,'scenario constant','EPA (2023) Report on the Social Cost of Greenhouse Gases, Table ES.1: 2020 emissions, 2% near-term discount rate','sourced (federal use withdrawn 2025, EO 14154)',currency='2020$')
add('SCC_SENSITIVITY','grid_constants.SCC_SENSITIVITY','$/t CO2',list(SCC_SENSITIVITY),'scenario sensitivity','$51: IWG (2021) interim, 3%; $24: 2025 RGGI weighted average $21.81/short ton converted to metric ton','sourced',currency='2020$ / 2025$ (not inflation-adjusted)')
# Original synthetic-path assumptions retained as small visible literals.
for code,value,unit,source in [
 ('load_seasonal_amplitude',.08,'fraction','draft demand block'),('load_noise_sd',.02,'fraction','draft demand block'),
 ('peak_seasonal_amplitude',.10,'fraction','draft peak block'),('aR_mean',.30,'fraction','draft renewable block'),
 ('aR_AR1',.6,'dimensionless','draft renewable block'),('aR_noise_sd',.04,'fraction','draft renewable block'),
 ('aR_seasonal_amplitude',.05,'fraction','draft renewable block'),('aR_lower',.05,'fraction','draft renewable block'),
 ('aR_upper',.65,'fraction','draft renewable block'),('retirement_pulse_rate',3000.,'MW/year','draft extra retirement schedule'),
 ('retirement_pulse_start',10.,'year since start','draft extra retirement schedule'),('retirement_pulse_end',15.,'year since start','draft extra retirement schedule'),
 ('bootstrap_block',6,'months','v1 modest persistence assumption'),('fit_minimum_record',36,'months','v1 validation rule'),
 ('gas_fit_window','2021–2025','calendar year','EIA monthly 60 observations'),('electricity_window',2025,'calendar year','EIA PJM West index')]:
 add(code,code,unit,value,'fixed parameter c / input construction','grid_data.py or grid_emissions_model.py; '+source)
for i,(name,unit) in enumerate(zip(['D','D_peak','a_R','P_energy','r_N'],['MW','MW','fraction','$/MWh','MW/year'])):
 add(name,f'u[{i}]',unit,'time series','exogenous input' if i<4 else 'policy schedule','grid_data.py:generate_paths; grid_emissions_model.py:exogenous_inputs',uncertainty='pre-generated seeded path' if i<4 else 'fixed v pulse')
for j,k in enumerate('NRFS'):
 add(f'I_{k}_min',f'u[{5+2*j}]','$/year',2e9 if k=='R' else 0,'policy input','grid_emissions_model.py:exogenous_inputs; renewable floor uses v',currency='draft dollar year unspecified')
 add(f'I_{k}_max',f'u[{6+2*j}]','$/year',1e10,'fixed input cap','draft investment bounds',currency='draft dollar year unspecified')
y_units=['MW','MW','MW','fraction','MW','$/MW-year']+['$/year']*4+['MW','MW','Mt CO2/year','fraction','$/year','$/year','$/year','MW/year','$/year','MW','$/year']
for i,(name,unit) in enumerate(zip(Y_NAMES,y_units)):
 add(name,f'y[{i}]',unit,'computed','diagnostic output','grid_emissions_model.py:system; formula in model note')
add('f','analysis return f','Mt CO2','E[-1]','objective','grid_emissions_model.py:analysis')
for i in range(3):add(f'g{i+1}',f'analysis return g[{i}]','dimensionless','computed','feasibility metric','grid_emissions_model.py:feasibility; normalization in model note')
fit_path=Path('outputs/data/fit_diagnostics.json')
if fit_path.exists():
 import json
 fit=json.loads(fit_path.read_text())
 for key in ['gas_beta_log_intercept_trend_sin_cos','gas_residual_sd','gas_residual_lag1']:
  add(key,key,'log-price fit coefficients / dimensionless',fit[key],'fitted uncertainty parameter','EIA monthly 2021–2025; scripts/prepare_data.py; outputs/data/fit_diagnostics.json','data-derived',uncertainty='empirical residual blocks',transform='log gas; remove intercept/trend/annual sin/cos')
with Path('docs/variable_dictionary.csv').open('w') as fh:
 writer=csv.DictWriter(fh,fieldnames=rows[0].keys(),lineterminator="\n");writer.writeheader();writer.writerows(rows)
print(len(rows),'dictionary entries')
