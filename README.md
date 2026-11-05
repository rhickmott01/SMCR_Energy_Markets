# PJM policy, capacity and operational CO₂

Runnable first iteration for System Dynamics for Climate Response. The seven-state model retains the user's `system(t,x,u,c)` structure and the instructor's analysis/design-study/plotting interfaces. It uses **multivarious ode4u**, three existing policy levers, a 30-year monthly grid, explicit shortages/curtailment, stock-limited retirement and funding-constrained investment.

**Results are illustrative.** The initial fleet/load are not PJM calibration. Scenario emissions must be read with unmet demand. Optimization is deferred because the starting system fails physical feasibility, including before future policy can change the fleet. The default run holds policies fixed during uncertainty analysis.

## Run

From this directory, the prepared environment works directly:

```sh
export MPLCONFIGDIR=/private/tmp/pjm-mpl
.venv/bin/python grid_demo.py scenarios
.venv/bin/python -m pytest -q
.venv/bin/python grid_demo.py uncertainty --runs 3 --out outputs/smoke
.venv/bin/python grid_demo.py all --runs 100
.venv/bin/python grid_demo.py optimize
```

`scenarios` runs the initial design first, then baseline plus three comparisons. `all` additionally runs one-parameter sensitivity and three 100-run fixed-design ensembles (CVs .10, .11 and .12); expect roughly a minute on a recent laptop, with font-cache setup sometimes slower. `optimize` screens scenarios and records deferral; it does not invoke an optimizer. There are no mandatory prompts or GUI requirements. `--out` selects a result folder.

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
```

The source-audit script needs local preserved reference originals from the supplied files; reference placement and hashes are in [reference/README.md](reference/README.md). Other run modes do not require copyrighted source PDFs.

## Install elsewhere

Python 3.15.0 was used here; actual versions and API signatures are in `outputs/reproducibility.json`. The verified multivarious checkout is a **sibling** directory, outside this repository:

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
* `outputs/cv_*_history.csv`: nine numeric columns (`v[3],r[2],f,g[3]`). Companion runs CSVs retain seeds and full-path hashes; `outputs/paths/` stores the paths locally. `_L=2` counts scalar draws, not time samples.
* `outputs/cv_*_summary.json`: sample counts, runtime, CO₂ quantiles and violation frequencies.
* `outputs/sensitivity.csv` and PNG: one-at-a-time engineering parameter comparisons, fixed policy and seed.
* `outputs/data/`: observed gas fit, electricity diagnostic and cleaned local input tables.
* `outputs/gas_informed/`: separately labeled observed-gas-informed scenario experiment.
* `outputs/workflow/pjm_workflow.svg`, `.pdf`, `.png`: editable/vector workflow and 300 dpi raster at 254 mm intended width; [caption and notation](docs/workflow_caption.md).
* [Model note](docs/model_note.md): equations, feedback signs, assumptions, original/revised table, feasibility and limitations.
* [Variable/parameter dictionary](docs/variable_dictionary.csv), [12-paper evidence register](docs/evidence_register.md), [28-entry template-change report](docs/template_changes.md), [dependency notes](docs/dependency_api.md), [executed results](docs/results.md).
* `outputs/test_results.txt`, `numerical_audit.json`, `reproducibility.json`: checks and environment evidence.

Local environments, dependency checkouts, PDFs/originals, raw datasets, full uncertainty paths and binary trajectory arrays are excluded from Git. They remain available locally; run the commands above to recreate them. No repository push or PR was requested or performed.
