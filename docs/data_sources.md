# External data and uncertainty audit

Official documentation was checked on 2026-11-05. Raw request status, URL, retrieval UTC timestamp, content type, size and SHA-256 are in `outputs/source_requests.json`; raw replies remain local in ignored `outputs/raw/`. No credentials are stored.

| Source / requested variable | Geography and product | Access and time convention | Use |
|---|---|---|---|
| [PJM Data Miner](https://www.pjm.com/markets-and-operations/etools/data-miner-2), [DA feed](https://dataminer2.pjm.com/feed/da_hrl_lmps/definition), [API guide](https://www.pjm.com/-/media/DotCom/etools/data-miner-2/data-miner-2-api-guide.pdf) | Candidate PJM Western Hub hourly day-ahead total LMP, $/MWh; final hub/node identifier must be verified from exported metadata | API test requested one row for 2025-01-01, `datetime_beginning_ept`; returned 401 without subscription credentials. EPT is Eastern Prevailing Time; use UTC fields to distinguish repeated DST hours when exporting. No observed PJM DA series obtained. | Documented access gap, not calibration |
| [EIA Henry Hub monthly](https://www.eia.gov/dnav/ng/hist/rngwhhdm.htm), [XLS export](https://www.eia.gov/dnav/ng/hist_xls/RNGWHHDm.xls) | Louisiana wholesale Henry Hub spot price, $/MMBtu | Public, no API key; monthly date labels in workbook use day 15, converted explicitly to month-start. A month label is not an intraday timestamp. Missing markers in EIA page include NA, W, -, --. Parsed window 2021-01 through 2025-12; 60 consecutive months, no missing values. | Optional gas residual model; Henry Hub is NOT PJM-delivered gas |
| [EIA wholesale electricity](https://www.eia.gov/electricity/wholesale/), [2025 workbook](https://www.eia.gov/electricity/wholesale/xls/archive/ice_electric-2025final.xlsx) | `PJM WH Real Time Peak`, published daily weighted-average index, $/MWh | Public download from EIA's ICE agreement. Trade date and delivery dates are distinct date-only fields. Filter by **delivery start date** in 2025; report excluded cross-year rows. No hourly UTC/EPT timestamp exists in this workbook. | 12 monthly diagnostic means of available published daily indices; NOT day-ahead, NOT all-hours or system-wide LMP |

EIA describes its products as ICE transaction-based indices. The workbook's “Real Time Peak” product name does not turn a transaction index into a complete hourly PJM real-time LMP series. Missing trading days and weekends are not interpolated into observed values. Monthly electricity means are unweighted across available daily indices (each of which is trade-volume-weighted); this is a transparent diagnostic, not a load-weighted annual energy price. Use `outputs/data/pjm_west_monthly_diagnostic.csv` for counts, minima and maxima. One-year electricity/gas correlation is descriptive and too short for a joint seasonal fit. Electricity prices are not log-transformed; negative observations would be retained in diagnostics. Capacity-auction prices are never mixed into these energy price records.

`grid_data.py --fetch` caches a small gas workbook and a one-year electricity workbook, plus the one-row PJM access test. `scripts/prepare_data.py` inspects known sheets and headers, filters dates, validates gas completeness, writes cleaned data and fit metadata, and draws a diagnostic figure. Synthetic default runs do not pretend to use these downloads. The separate `outputs/gas_informed/` experiment uses observed gas residuals and is still an illustrative grid model.

Local CSV fallback: UTF-8 header `month,gas_usd_mmbtu`, dates exactly YYYY-MM-DD at month start, at least 36 ordered consecutive months, positive finite gas values. Missing/duplicate months raise an error; do not silently fill them. Record source/window/units and transformations alongside any replacement CSV. Optional electricity diagnostic exports should retain delivery date, product name, $/MWh units, daily mean/index convention, and missing-day counts. Direct PJM exports should retain hub/node, total LMP, product, and UTC and EPT timestamps and be audited before aggregation. The present model does not ingest such exports directly.

The gas residual distribution is empirical, not an assumed lognormal distribution for electricity. The log transformation is applied only to strictly positive gas values. Multiplicative **scalar** regime uncertainty uses multivarious lognormal with median and CV, whose current API was inspected. No fitted empirical gas residual is represented as a CV around zero. Six-month blocks retain some persistence, with dependence lost at block joins; results need sensitivity to block length and regime assumptions before external interpretation.

## PJM historical load and capacity reference

The initial load and technology-group capacity values use the 2024 *State of the Market Report for PJM* from Monitoring Analytics, the independent market monitor. This is a historical reference for the model's hypothetical 2026 start, not a 2026 calibration.

| Model input | Value | Report definition |
|---|---:|---|
| Average load `demand_base` | 94,787 MW | Volume I, Table 1, “Average Hourly Load Plus Exports,” 2024 |
| Peak load | 154,045 MW | Volume I, Table 1, “Peak Load Plus Export,” 2024 |
| Peak factor | 154,045 / 94,787 | Derived ratio, used to map the average-load trend to peak load |
| Nuclear capacity | 33,452.6 MW | Section 12, Table 12-1, nuclear |
| Renewable capacity | 27,014.8 MW | Solar + wind + hydro run-of-river |
| Fossil capacity | 131,812.3 MW | Coal + combined cycle + natural-gas CT/steam/RICE + oil CT/steam/RICE |
| Storage capacity | 5,167.3 MW | Battery + hydro pumped storage |
| Unassigned residual | 1,394.1 MW | CT-other + fuel cell + RICE-other + steam-other; retained in this note, not silently added to a model category |

Sources: [2024 report landing page](https://www.monitoringanalytics.com/reports/PJM_State_of_the_Market/2024.shtml); [Volume I PDF](https://www.monitoringanalytics.com/reports/PJM_State_of_the_Market/2024/2024-som-pjm-vol1.pdf), Table 1, printed p. 6; [Section 12 PDF](https://www.monitoringanalytics.com/reports/PJM_State_of_the_Market/2024/2024-som-pjm-sec12.pdf), Table 12-1, printed p. 661.

The technology buckets are arithmetic sums of the table's unit-type columns, not categories published in that form. Table 12-1 totals 198,841.1 MW and reports summer installed-capacity ratings; it includes energy-only and external units and uses nameplate values for solar and wind. Its scope differs from Volume I's 179,656 MW “Installed Capacity at December 31” summary measure. The included storage MW do not establish duration or capacity accreditation. The model's 2026 initial stocks and load should therefore be described as sourced 2024 anchors with a hypothetical projection start. Demand growth, generation availability, financial states, costs, and operational accreditation remain assumptions.

The Monte Carlo fossil emissions factor is triangular (0.37, 0.44, 0.59) t CO₂/MWh. The low value is a gas combined-cycle unit at the model heat rate (7 MMBtu/MWh × 53.07 kg CO₂/MMBtu, EIA). The mode is the EIA 2023 U.S. natural-gas average (0.96 lb/kWh). The high value is the 2024 PJM fossil mix (Monitoring Analytics SOM 2024, slide 18: coal 14.5%, gas 44.5% of generation) weighted by EIA coal and gas rates. The nominal value is 0.44. Sources are listed in `evidence_register.md`.
