import numpy as np
import pandas as pd

from grid_constants import v_lb, v_ub
from grid_design_studies import (SAMPLE_SEED, _draw_uncertainties, _policy_draws,
                                _wilson_interval, run_monte_carlo)


def test_policy_samples_are_bounded_and_centered():
    optimum = np.array([.15, 3e9, .8])
    draws = _policy_draws(optimum, 10000, 13)
    assert draws.shape == (10000, 3)
    assert np.all(draws >= v_lb) and np.all(draws <= v_ub)
    np.testing.assert_allclose(draws.mean(axis=0), optimum, rtol=.01, atol=.01)
    np.testing.assert_allclose(np.median(draws, axis=0), optimum, rtol=.01, atol=.01)


def test_policy_sampling_at_bound_keeps_optimum_as_median():
    optimum = np.array([v_lb[0], v_ub[1], v_lb[2]])
    draws = _policy_draws(optimum, 20, 17)
    np.testing.assert_array_equal(np.median(draws, axis=0), optimum)
    assert np.all(draws >= v_lb) and np.all(draws <= v_ub)
    assert np.any(draws[:, 0] > v_lb[0])
    assert np.any(draws[:, 1] < v_ub[1])


def test_scalar_uncertainty_draws_and_failure_interval_are_reproducible():
    first = _draw_uncertainties(50)
    second = _draw_uncertainties(50)
    np.testing.assert_array_equal(first, second)
    assert first.shape == (50, 3)
    assert np.all(first[:, :2] > 0.)
    assert np.all((first[:, 2] >= .36) & (first[:, 2] <= .54))
    low, high = _wilson_interval(0, 100)
    assert 0. <= low < high < 1.


def test_three_monte_carlo_cases_save_inputs_outputs_and_failure_intervals(tmp_path):
    optimum = np.array([.30, 6e9, 0.])
    summary = run_monte_carlo(tmp_path, optimum, n=2)
    assert summary['runs_per_case'] == 2
    assert summary['sampling_seeds'] == {
        'gas_growth': SAMPLE_SEED, 'e_F': SAMPLE_SEED+1,
        'policy': SAMPLE_SEED+2}
    for case in 'abc':
        data = pd.read_csv(tmp_path/f'case_{case}_runs.csv')
        assert len(data) == 2
        assert {'gas_growth_seed','e_F_seed','policy_seed',
                'v_m','v_Rfloor','v_retire','r_gas','r_growth','e_F',
                'f_CO2_Mt','g_unmet','g_adequacy','g_budget'} <= set(data.columns)
        assert np.all(data.gas_growth_seed == SAMPLE_SEED)
        assert np.all(data.e_F_seed == SAMPLE_SEED+1)
        assert np.all(data.policy_seed == SAMPLE_SEED+2)
    failure = pd.read_csv(tmp_path/'failure_probability.csv')
    assert len(failure) == 3
    assert 'reserve_target_violation_frequency' in failure
