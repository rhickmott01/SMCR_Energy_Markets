"""Optimization, Monte Carlo and multivariate sensitivity studies."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import warnings

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from multivarious.opt import nms
from multivarious.rvs import lognormal
from multivarious.fit import mimo_srs

from grid_constants import c, v_init, v_lb, v_ub
from grid_data import generate_paths
from grid_emissions_model import analysis, simulate, metrics

INPUT_NAMES = ['m', 'I_R_min', 'q_N', 'r_gas', 'r_growth', 'e_F']
PATH_SEED = 42
SAMPLE_SEED = 260514
G_TOL = 1e-10


def _write_history_header(file):
    file.write('v_m,v_Rfloor,v_retire,r_gas,r_growth,e_F,f_CO2,'
               'g_unmet,g_adequacy,g_budget\n')


def _to_policy(normalized):
    return v_lb + (np.asarray(normalized, dtype=float) + 1.) * (v_ub-v_lb) / 2.


def optimize_design(out, gas_history=None):
    """Minimize nominal cumulative CO2 with bounded NMS policy search."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ctx = c(seed=PATH_SEED, gas_history=gas_history)
    ctx._r = np.array([ctx.gas_multiplier, ctx.growth_multiplier, ctx.e_F])
    ctx.paths = generate_paths(ctx)
    eval_path = out / 'optimization_evaluations.csv'
    cvg_path = out / 'optimization_convergence.csv'

    def objective(normalized, context):
        return analysis(_to_policy(normalized), context)

    with eval_path.open('w') as stream:
        _write_history_header(stream)
        ctx._history_file = stream
        x0 = 2. * (v_init-v_lb) / (v_ub-v_lb) - 1.
        hyp = np.zeros(19)
        hyp[:5] = [0., 1e-4, 1e-4, G_TOL, 800.]
        x_opt, f_opt, g_opt, raw_history, evaluations, iterations = nms(
            objective, x0, -np.ones(c._N), np.ones(c._N), hyp_in=hyp, consts=ctx)
    ctx._history_file = None

    v_opt = _to_policy(x_opt)
    history = np.asarray(raw_history, dtype=float)
    valid_columns = np.isfinite(history).all(axis=0)
    history = history[:, valid_columns]
    if history.shape[1] == 0:
        raise RuntimeError('NMS returned no finite convergence history')
    history[:c._N] = np.column_stack([_to_policy(row) for row in history[:c._N].T])
    convergence = pd.DataFrame({
        'iteration': np.arange(history.shape[1]),
        'v_m': history[0],
        'v_Rfloor': history[1],
        'v_retire': history[2],
        'best_f_CO2_Mt': history[3],
        'max_g': history[4],
        'function_evaluations': history[5],
        'cvg_v': history[6],
        'cvg_f': history[7],
    })
    convergence.to_csv(cvg_path, index=False)
    last = history[:, -1]
    converged = bool(last[-2] < hyp[1] and last[-1] < hyp[2])
    feasible = bool(np.max(g_opt) <= G_TOL)
    np.savez_compressed(out/'nominal_paths_seed_42.npz', **ctx.paths)

    t, x, _, y, _ = simulate(v_opt, ctx)
    result_metrics = metrics(t, x, y, ctx)
    pd.DataFrame([{
        'variable': INPUT_NAMES[i],
        'initial': v_init[i],
        'optimum': v_opt[i],
        'lower_bound': v_lb[i],
        'upper_bound': v_ub[i],
    } for i in range(c._N)]).to_csv(out/'optimized_design.csv', index=False)

    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    ax.plot(convergence.function_evaluations, convergence.best_f_CO2_Mt, '-o', ms=2)
    ax.set(xlabel='Objective evaluations', ylabel='Best cumulative operational CO2 (Mt)',
           title='Nelder-Mead objective convergence')
    ax.grid(alpha=.25); fig.tight_layout()
    fig.savefig(out/'optimization_objective_convergence.png', dpi=180); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    ax.plot(convergence.function_evaluations, convergence.max_g, '-o', ms=2)
    ax.axhline(0., color='black', lw=.8, ls='--')
    ax.set(xlabel='Objective evaluations', ylabel='Largest normalized constraint',
           title='Nelder-Mead constraint convergence')
    ax.grid(alpha=.25); fig.tight_layout()
    fig.savefig(out/'optimization_constraint_convergence.png', dpi=180); plt.close(fig)

    status = {
        'optimizer': 'multivarious.opt.nms',
        'status': 'converged_feasible' if converged and feasible else
                  'converged_infeasible' if converged else
                  'stopped_feasible' if feasible else 'stopped_infeasible',
        'converged': converged,
        'feasible': feasible,
        'iterations': int(iterations),
        'function_evaluations': int(evaluations),
        'convergence_tolerances': {'policy': float(hyp[1]), 'objective': float(hyp[2]),
                                   'constraint': G_TOL},
        'v_opt': v_opt.tolist(),
        'f_CO2_Mt': float(f_opt),
        'g': np.asarray(g_opt).tolist(),
        'nominal_uncertainty': ctx._r.tolist(),
        'path_seed': PATH_SEED,
        'metrics': result_metrics,
        'reserve_target_met': bool(result_metrics['min_adequacy_margin'] >= v_opt[0]-G_TOL),
        'note': 'NMS uses normalized policy coordinates and is a local search, not a global-optimum guarantee.',
    }
    (out/'optimization_status.json').write_text(json.dumps(status, indent=2))
    return status


def _policy_draws(optimum, n, seed):
    """Bounded triangular draws centered at the optimum, including at bounds."""
    optimum = np.asarray(optimum, dtype=float)
    if np.any(optimum < v_lb) or np.any(optimum > v_ub):
        raise ValueError('Optimized policy lies outside documented bounds')
    rng = np.random.default_rng(seed)
    draws = np.empty((n, c._N))
    for j in range(c._N):
        width = min(optimum[j]-v_lb[j], v_ub[j]-optimum[j])
        if width <= 0.:
            boundary_count = n//2 + 1
            tail_count = n-boundary_count
            if optimum[j] == v_lb[j]:
                tail = rng.triangular(v_lb[j], v_lb[j],
                                      v_lb[j]+.2*(v_ub[j]-v_lb[j]), size=tail_count)
            else:
                tail = rng.triangular(v_ub[j]-.2*(v_ub[j]-v_lb[j]),
                                      v_ub[j], v_ub[j], size=tail_count)
            values = np.r_[np.full(boundary_count, optimum[j]), tail]
            rng.shuffle(values)
            draws[:, j] = values
        else:
            draws[:, j] = rng.triangular(optimum[j]-width, optimum[j],
                                         optimum[j]+width, size=n)
    return draws


def _wilson_interval(successes, n, z=1.96):
    p = successes/n
    denominator = 1. + z*z/n
    center = (p + z*z/(2*n))/denominator
    half = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))/denominator
    return max(0., center-half), min(1., center+half)


def _draw_uncertainties(n):
    gas_load = np.asarray(lognormal.rnd([1., 1.], c.scalar_cvs, n, seed=SAMPLE_SEED))
    gas_load = gas_load.reshape(n, 2)
    rng = np.random.default_rng(SAMPLE_SEED+1)
    e_f = rng.triangular(*c.e_F_triangular, size=n)
    return np.column_stack([gas_load, e_f])


def _run_case(case, policies, constants, gas_history):
    records = []
    for i, (v, r) in enumerate(zip(policies, constants)):
        ctx = c(seed=PATH_SEED, gas_history=gas_history,
                gas_multiplier=float(r[0]), growth_multiplier=float(r[1]), e_F=float(r[2]))
        ctx._r = r.copy()
        ctx.paths = generate_paths(ctx)
        f, g = analysis(v, ctx)
        records.append({
            'case': case, 'run': i, 'path_seed': PATH_SEED,
            'gas_growth_seed': SAMPLE_SEED, 'e_F_seed': SAMPLE_SEED+1,
            'policy_seed': SAMPLE_SEED+2,
            'v_m': v[0], 'v_Rfloor': v[1], 'v_retire': v[2],
            'r_gas': r[0], 'r_growth': r[1], 'e_F': r[2],
            'f_CO2_Mt': f, 'g_unmet': g[0], 'g_adequacy': g[1], 'g_budget': g[2],
        })
    return pd.DataFrame(records)


def _plot_ecdf(data, out):
    specs = [
        ('f_CO2_Mt', 'Cumulative operational CO2 (Mt)'),
        ('g_unmet', 'Normalized unmet-energy constraint'),
        ('g_adequacy', 'Normalized adequacy constraint'),
    ]
    labels = {'a': 'Policies and constants vary', 'b': 'Constants vary; policy fixed',
              'c': 'Policy varies; constants fixed'}
    for column, xlabel in specs:
        fig, ax = plt.subplots(figsize=(6.2, 3.8))
        for case in 'abc':
            values = np.sort(data[case][column].to_numpy())
            ax.step(values, np.arange(1, len(values)+1)/len(values),
                    where='post', label=labels[case])
        ax.set(xlabel=xlabel, ylabel='Empirical cumulative probability',
               title=f'Case-comparison ECDF: {column}')
        ax.grid(alpha=.25); ax.legend(fontsize=8); fig.tight_layout()
        fig.savefig(out/f'ecdf_{column}.png', dpi=180); plt.close(fig)


def run_monte_carlo(out, optimum, n=1000, gas_history=None):
    """Run the three paired MCS designs and estimate model failure frequencies."""
    if n < 2:
        raise ValueError('Monte Carlo runs must be at least two')
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    policies_random = _policy_draws(optimum, n, SAMPLE_SEED+2)
    constants_random = _draw_uncertainties(n)
    constants_nominal = np.tile([1., 1., c.e_F], (n, 1))
    policies_fixed = np.tile(np.asarray(optimum, dtype=float), (n, 1))
    datasets = {
        'a': _run_case('a', policies_random, constants_random, gas_history),
        'b': _run_case('b', policies_fixed, constants_random, gas_history),
        'c': _run_case('c', policies_random, constants_nominal, gas_history),
    }
    for case, frame in datasets.items():
        frame.to_csv(out/f'case_{case}_runs.csv', index=False)
    _plot_ecdf(datasets, out)

    rows = []
    for case, frame in datasets.items():
        failed = (frame[['g_unmet', 'g_adequacy', 'g_budget']] > G_TOL).any(axis=1)
        successes = int(failed.sum())
        low, high = _wilson_interval(successes, n)
        rows.append({
            'case': case, 'runs': n, 'failures': successes,
            'failure_probability': successes/n, 'ci95_low': low, 'ci95_high': high,
            'g_unmet_violation_frequency': float((frame.g_unmet > G_TOL).mean()),
            'g_adequacy_violation_frequency': float((frame.g_adequacy > G_TOL).mean()),
            'g_budget_violation_frequency': float((frame.g_budget > G_TOL).mean()),
            'reserve_target_violation_frequency':
                float(((frame.v_m+frame.g_adequacy) > G_TOL).mean()),
        })
    failure = pd.DataFrame(rows)
    failure.to_csv(out/'failure_probability.csv', index=False)
    fig, ax = plt.subplots(figsize=(5.8, 3.8))
    y = failure.failure_probability.to_numpy()
    err = np.vstack([y-failure.ci95_low, failure.ci95_high-y])
    ax.bar(failure.case, y, color=['#0072B2', '#009E73', '#D55E00'], yerr=err,
           capsize=4)
    ax.set(ylim=(0, 1.05), xlabel='Monte Carlo case',
           ylabel='Probability any constraint is violated',
           title=f'Model failure frequency with 95% Wilson intervals (n={n})')
    ax.grid(axis='y', alpha=.25); fig.tight_layout()
    fig.savefig(out/'failure_probability.png', dpi=180); plt.close(fig)

    summary = {
        'runs_per_case': n,
        'optimum': np.asarray(optimum).tolist(),
        'policy_sampling': 'bounded triangular centered at each optimum; at a bound, a majority atom at the bound plus a one-sided triangular tail',
        'gas_growth_sampling': 'multivarious lognormal, median 1, CV 0.10 each',
        'e_F_sampling': {'distribution': 'triangular', 'low_mode_high': list(c.e_F_triangular),
                         'source': 'low: NGCC at 7 MMBtu/MWh x EIA 53.07 kg/MMBtu; mode: EIA 2023 '
                                   'U.S. gas average; high: IMM 2024 PJM coal/gas generation mix'},
        'sampling_seeds': {'gas_growth': SAMPLE_SEED, 'e_F': SAMPLE_SEED+1,
                           'policy': SAMPLE_SEED+2},
        'path_seed': PATH_SEED,
        'uncertain_inputs': ['r_gas', 'r_growth', 'e_F'],
        'failure_definition': f'any normalized g > {G_TOL:g}',
        'failure_probability': failure.to_dict(orient='records'),
        'note': 'Conditional model frequencies, not PJM reliability probabilities; paths use common random numbers.',
    }
    (out/'monte_carlo_summary.json').write_text(json.dumps(summary, indent=2))
    return summary


def fit_multivariate_surrogate(out, case_a_path, seed=7301):
    """Fit a second-order Hermite L1 MIMO surrogate to Monte Carlo case (a)."""
    out = Path(out).resolve(); out.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(case_a_path)
    x_names = ['v_m', 'v_Rfloor', 'v_retire', 'r_gas', 'r_growth', 'e_F']
    candidate_y = ['f_CO2_Mt', 'g_unmet', 'g_adequacy', 'g_budget']
    y_names = [name for name in candidate_y if data[name].std(ddof=0) > 1e-12]
    dropped = [name for name in candidate_y if name not in y_names]
    if not y_names:
        raise ValueError('Case (a) has no variable response to fit')
    X = data[x_names].to_numpy(dtype=float).T
    Y = data[y_names].to_numpy(dtype=float).T
    # multivarious l1 (pinned commit) adapts alfa internally, so search a wide range.
    penalties = np.geomspace(1e-3, 1e6, 19)
    search_rows = []
    original_directory = Path.cwd()
    with tempfile.TemporaryDirectory(prefix='mimo-search-', dir=out) as search_dir:
        try:
            os.chdir(search_dir)
            for penalty in penalties:
                np.random.seed(seed)
                with warnings.catch_warnings():
                    warnings.filterwarnings('ignore',
                                            message='FigureCanvasAgg is non-interactive.*',
                                            category=UserWarning)
                    with redirect_stdout(io.StringIO()):
                        result = mimo_srs(X, Y, max_order=2, pTrain=70,
                                          scaling=[1, 1], L1_pnlty=float(penalty),
                                          basis_fctn='H',
                                          var_names={'X': x_names, 'Y': y_names})
                order, coeff, _, _, _, _, _, test_y, pred_y = result
                correlations = []
                for actual, predicted in zip(test_y, pred_y):
                    if np.std(actual) == 0. or np.std(predicted) == 0.:
                        correlations.append(float('nan'))
                    else:
                        correlations.append(float(np.corrcoef(actual, predicted)[0, 1]))
                sparse_fraction = float(np.mean(np.abs(coeff) <= 1e-3))
                search_rows.append({
                    'penalty': float(penalty),
                    'sparse_fraction': sparse_fraction,
                    'mean_heldout_correlation': float(np.nanmean(correlations)),
                    'all_correlations_0.80_to_0.97': bool(
                        np.all(np.isfinite(correlations)) and
                        np.all((np.asarray(correlations) >= .80) &
                               (np.asarray(correlations) <= .97))),
                    **{f'corr_{name}': value for name, value in zip(y_names, correlations)},
                })
                plt.close('all')
        finally:
            os.chdir(original_directory)
        plt.close('all')
    search = pd.DataFrame(search_rows)
    search.to_csv(out/'surrogate_penalty_search.csv', index=False)
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    for name in y_names:
        ax.plot(search.penalty, search[f'corr_{name}'], '-o', ms=3, label=f'{name} correlation')
    ax.axhline(.80, color='#777777', lw=.8, ls='--')
    ax.axhline(.97, color='#777777', lw=.8, ls=':')
    ax.set_xscale('log'); ax.set_ylim(0, 1.02)
    ax.set(xlabel='L1 penalty', ylabel='Held-out correlation',
           title='MIMO L1 penalty search')
    ax.grid(alpha=.25)
    ax2 = ax.twinx()
    ax2.plot(search.penalty, search.sparse_fraction, color='#D55E00',
             marker='s', ms=3, label='zero-coefficient fraction')
    ax2.axhline(.50, color='#D55E00', lw=.8, ls='--')
    ax2.set_ylim(0, 1.02); ax2.set_ylabel('Coefficient sparsity (|coef| <= 1e-3)')
    fig.tight_layout(); fig.savefig(out/'surrogate_penalty_search.png', dpi=180); plt.close(fig)
    eligible = search[(search['all_correlations_0.80_to_0.97']) &
                     (search.sparse_fraction > .50)]
    if len(eligible):
        selected = eligible.sort_values(
            ['sparse_fraction', 'mean_heldout_correlation'],
            ascending=[False, False]).iloc[0]
    else:
        selected = search.sort_values(
            ['all_correlations_0.80_to_0.97', 'sparse_fraction',
             'mean_heldout_correlation'],
            ascending=[False, False, False]).iloc[0]
    penalty = float(selected.penalty)

    original_directory = Path.cwd()
    try:
        os.chdir(out)
        np.random.seed(seed)
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',
                                    message='FigureCanvasAgg is non-interactive.*',
                                    category=UserWarning)
            with redirect_stdout(io.StringIO()):
                result = mimo_srs(X, Y, max_order=2, pTrain=70, scaling=[1, 1],
                                  L1_pnlty=penalty, basis_fctn='H',
                                  var_names={'X': x_names, 'Y': y_names})
    finally:
        os.chdir(original_directory)
    order, coeff, mean_x, mean_y, inv_tx, transform_y, _, test_y, pred_y = result
    correlations = {}
    for name, actual, predicted in zip(y_names, test_y, pred_y):
        correlations[name] = (float(np.corrcoef(actual, predicted)[0, 1])
                              if np.std(actual) > 0. and np.std(predicted) > 0.
                              else float('nan'))
    np.savez_compressed(out/'surrogate_model.npz', order=order, coefficients=coeff,
                        mean_x=mean_x, mean_y=mean_y, inv_tx=inv_tx,
                        transform_y=transform_y, input_names=np.asarray(x_names),
                        output_names=np.asarray(y_names), penalty=penalty)

    coefficient_rows = []
    exponents = np.asarray(order, dtype=int)
    for i, powers in enumerate(exponents):
        terms = [f'{name}^{power}' for name, power in zip(x_names, powers) if power]
        row = {'term': ' * '.join(terms) if terms else '1'}
        row.update({name: float(coeff[i, j]) for j, name in enumerate(y_names)})
        coefficient_rows.append(row)
    pd.DataFrame(coefficient_rows).to_csv(out/'surrogate_coefficients.csv', index=False)

    importance_rows = []
    for j, name in enumerate(y_names):
        for k, input_name in enumerate(x_names):
            contains_input = exponents[:, k] > 0
            main_effect = (exponents[:, k] == 1) & (exponents.sum(axis=1) == 1)
            importance_rows.append({
                'output': name, 'input': input_name,
                'main_effect_abs_coefficient': float(np.abs(coeff[main_effect, j]).sum()),
                'grouped_abs_coefficient_including_interactions':
                    float(np.abs(coeff[contains_input, j]).sum()),
            })
    importance = pd.DataFrame(importance_rows)
    importance.to_csv(out/'surrogate_importance.csv', index=False)

    predictions = []
    for i, name in enumerate(y_names):
        predictions.extend({
            'output': name, 'observed': float(actual), 'predicted': float(predicted),
        } for actual, predicted in zip(test_y[i], pred_y[i]))
    pd.DataFrame(predictions).to_csv(out/'surrogate_test_predictions.csv', index=False)
    criteria = all(.80 <= value <= .97 for value in correlations.values()) and \
        float(selected.sparse_fraction) > .50
    summary = {
        'method': 'second-order Hermite MIMO polynomial with L1 penalty',
        'inputs': x_names,
        'outputs': y_names,
        'omitted_constant_outputs': dropped,
        'training_fraction_percent': 70,
        'split_seed': seed,
        'selected_penalty': penalty,
        'heldout_correlations': correlations,
        'sparse_fraction': float(selected.sparse_fraction),
        'coefficient_zero_threshold': 1e-3,
        'criteria_passed': bool(criteria),
        'criteria': 'held-out correlation 0.80–0.97 for every output and >50% zero coefficients',
        'note': 'Only case (a) is fitted; coefficient importance is a model-based screening measure.',
    }
    (out/'surrogate_summary.json').write_text(json.dumps(summary, indent=2))
    return summary


def run_design_studies(out, n=1000, gas_history=None):
    out = Path(out)
    optimization = optimize_design(out, gas_history)
    monte_carlo = run_monte_carlo(out, optimization['v_opt'], n, gas_history)
    surrogate = fit_multivariate_surrogate(out, out/'case_a_runs.csv')
    return {'optimization': optimization, 'monte_carlo': monte_carlo,
            'surrogate': surrogate}
