# PJM policy, capacity and operational CO₂

Runnable first iteration for System Dynamics for Climate Response. The seven-state model retains the user's `system(t,x,u,c)` structure and the instructor's analysis/design-study/plotting interfaces. It uses **multivarious ode4u**, three existing policy levers, a 30-year monthly grid, explicit shortages/curtailment, stock-limited retirement and funding-constrained investment.

**Results are illustrative, not a PJM forecast.** Initial demand and technology-group capacities use 2024 PJM Monitor report values as historical anchors; the simulation still starts in hypothetical 2026, and costs, financial states, growth, and operational accreditation remain assumptions. The adequacy screen requires credited capacity to cover projected peak load but does not enforce the reserve target or certify PJM reliability compliance.

## Run

From this directory, the prepared environment works directly:

```sh
export MPLCONFIGDIR="${TMPDIR:-/tmp}/pjm-mpl"   # optional: any writable folder; on Windows use .venv\Scripts\python
.venv/bin/python grid_demo.py scenarios
.venv/bin/python -m pytest -q
.venv/bin/python grid_demo.py uncertainty --runs 3 --out outputs/smoke
.venv/bin/python grid_demo.py all --runs 100
.venv/bin/python grid_demo.py optimize
.venv/bin/python grid_demo.py design-studies --runs 1000
```

`scenarios` runs the initial design first, then baseline plus five paired comparisons (higher reserve, higher renewable floor, avoided nuclear retirement, 30% clean-energy subsidy, $190/t SCC charge) and a one-line SCC sensitivity (`scc_sensitivity.csv`). `all` additionally runs one-parameter sensitivity and three fixed-policy relative-CV ensembles. `optimize` runs bounded Nelder-Mead optimization. `design-studies` runs optimization, all three Monte Carlo cases, and the L1 Hermite MIMO surrogate; use `--runs` to select the ensemble size. These results are written under `outputs/design_studies/` (or `<--out>/design_studies/`) so the older draft outputs are not overwritten. There are no mandatory prompts or GUI requirements. `--out` selects a result folder.

Optional official-data workflow:

```sh
.venv/bin/python grid_data.py --fetch
.venv/bin/python scripts/prepare_data.py
.venv/bin/python grid_demo.py scenarios --gas-history outputs/data/gas_monthly.csv --out outputs/gas_informed
.venv/bin/python grid_demo.py uncertainty --gas-history outputs/data/gas_monthly.csv --runs 3 --out outputs/gas_informed_smoke
```

Observed-gas mode changes only the gas path. It does **not** turn the model into a calibrated PJM electricity-price or fleet model. The actual EIA workbook and public gas data downloaded successfully. Direct PJM API access returned 401; no credentials were available. Cached raw replies are retained locally. See [data source audit](docs/data_sources.md) for products, units, timestamps, aggregation, missing values and local CSV schema.

Rebuild documentation artifacts:

```sh
.venv/bin/python scripts/workflow.py
.venv/bin/python scripts/source_audit.py
.venv/bin/python scripts/parameter_register.py
.venv/bin/python scripts/reproducibility.py
.venv/bin/python scripts/results_note.py
.venv/bin/python scripts/artifact_audit.py
.venv/bin/python grid_demo.py scenarios --out outputs/design_studies/policy_scenarios
.venv/bin/python scripts/build_project_report.py
```

The source-audit script needs local preserved reference originals from the supplied files; reference placement and hashes are in [reference/README.md](reference/README.md). Other run modes do not require copyrighted source PDFs.

## Install elsewhere

Python 3.15.0 was used here (any recent Python 3 with `requirements.txt` should work, but only 3.15.0 was tested); actual versions and API signatures are in `outputs/reproducibility.json`. The verified multivarious checkout is a **sibling** directory, outside this repository:

```sh
git clone https://github.com/hpgavin/multivarious ../multivarious
# For an existing checkout, inspect status first; update with git pull --ff-only.
# To reproduce this run exactly, select commit 6b4ab41d8b13f72d71baa7c4dd646633378433a3.
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install ../multivarious
```

`requirements.txt` pins directly used packages; `requirements-lock.txt` records the full installed environment, including the original absolute local multivarious path. Replace that path if using the lock file after moving the project. Upstream multivarious currently omits runtime dependencies from its package metadata, so installing the numerical requirements explicitly is necessary. No alternative numerical solver silently replaces it.

## Outputs and reading guide

* `outputs/initial_design.json`, `initial/`: first design and ten small figures.
* `outputs/scenario_summary.csv`, `scenarios/`: machine-readable comparisons and capacity, delivered generation, annual/cumulative CO₂, price, adequacy, capital, investment, shortage/spill and unfunded-floor plots.
* `outputs/*_trajectory.npz`: seven states, 20 diagnostics and 13 inputs with time.
* `outputs/cv_*_history.csv`: legacy fixed-policy experiments; rows contain `v[3],r[3],f,g[3]`, with fossil emissions factor held at nominal.
* `outputs/cv_*_summary.json`: sample counts, runtime, CO₂ quantiles and violation frequencies.
* `outputs/sensitivity.csv` and PNG: one-at-a-time engineering parameter comparisons, fixed policy and seed.
* `outputs/design_studies/`: optimization evaluation/convergence logs and plots; three Monte Carlo input/output CSVs, ECDFs, failure probabilities, Wilson intervals and reserve-target miss frequencies; surrogate penalty search, model, coefficients, held-out correlations, and importance summaries. `policy_scenarios/` contains the recalibrated policy comparison used in the report. `_L=3` records gas level, load growth and fossil emissions factor.
* `project_report.docx`: editable report with the current scenarios, optimization, Monte Carlo cases, and multivariate surrogate results. Rebuild it after running the studies with `scripts/build_project_report.py`.
* `outputs/data/`: observed gas fit, electricity diagnostic and cleaned local input tables.
* `outputs/gas_informed/`: separately labeled observed-gas-informed scenario experiment.
* `outputs/workflow/pjm_workflow.svg`, `.pdf`, `.png`: editable/vector workflow and 300 dpi raster at 254 mm intended width; [caption and notation](docs/workflow_caption.md).
* [Model note](docs/model_note.md): equations, feedback signs, assumptions, original/revised table, feasibility and limitations.
* [Variable/parameter dictionary](docs/variable_dictionary.csv), [12-paper evidence register](docs/evidence_register.md), [28-entry template-change report](docs/template_changes.md), [dependency notes](docs/dependency_api.md), [executed results](docs/results.md).
* `outputs/test_results.txt`, `numerical_audit.json`, `reproducibility.json`: checks and environment evidence.

Local environments, dependency checkouts, PDFs/originals, raw datasets, full uncertainty paths and binary trajectory arrays are excluded from Git. They remain available locally; run the commands above to recreate them.
