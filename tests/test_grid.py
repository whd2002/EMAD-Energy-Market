import numpy as np
import pytest
from common.grid import SensitivityGrid
from common.ocpf import solve_ocpf


def test_grid_capacity_and_counterflow():
    grid = SensitivityGrid(['a', 'b'], [{'source': 'a', 'target': 'b', 'r_pu': 0.01, 'x_pu': 0.1, 'capacity_mw': 100}])
    assert not grid.quote('a', 'b', 101).feasible
    quote = grid.quote('a', 'b', 80)
    assert quote.feasible and quote.injected_mwh > quote.delivered_mwh
    grid.commit(quote, 'a', 'b')
    assert not grid.quote('a', 'b', 30).feasible
    assert grid.quote('b', 'a', 30).feasible
    assert grid.flow[0] == pytest.approx(80)


def test_voltage_screen():
    sensitivity = np.array([[0, 0], [0, 0.02]])
    grid = SensitivityGrid(['a', 'b'], [{'source': 'a', 'target': 'b', 'r_pu': 0, 'x_pu': 0.1, 'capacity_mw': 100}], voltage_sensitivity=sensitivity)
    assert not grid.quote('a', 'b', 10).feasible


def test_ocpf_single_branch_matches_quadratic_solution():
    result = solve_ocpf([0.5], [0.0], [[1]], [[1]], [0.05], [0], [-1])
    expected = (1 + np.sqrt(1 - 4 * 0.05 * 0.5)) / 2
    assert result['voltage_pu'][0] == pytest.approx(expected)
    assert result['loss_pu'] > 0


def test_ocpf_nonconvergence_is_not_feasible():
    with pytest.raises(RuntimeError):
        solve_ocpf([0.5], [0.0], [[1]], [[1]], [0.05], [0], [-1], max_iterations=1)
