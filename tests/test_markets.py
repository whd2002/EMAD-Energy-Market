import importlib
import numpy as np
import pytest
from common.types import Order
from common.data import synthetic_case, build_grid
from common.metrics import evaluate
from experiments.run import METHODS
from baselines.admm.market import solve_dispatch
from emad.market import clear


@pytest.mark.parametrize('method', list(METHODS))
def test_market_resource_and_tariff_invariants(method):
    orders, nodes, branches, tariffs = synthetic_case(24, 3, 1, 7)
    grid = build_grid(nodes, branches)
    result = importlib.import_module(METHODS[method]).clear(orders, grid, tariffs)
    allocations = {order.order_id: 0.0 for order in orders}
    for trade in result.trades:
        assert trade.injected_mwh >= trade.delivered_mwh > 0
        assert trade.buyer_payment <= tariffs[trade.buyer_region][1] * trade.delivered_mwh + 1e-6
        assert trade.seller_receipt >= tariffs[trade.seller_region][0] * trade.injected_mwh - 1e-6
        allocations[trade.buyer_order] += trade.delivered_mwh
        allocations[trade.seller_order] += trade.injected_mwh
    for order in orders:
        assert allocations[order.order_id] <= order.energy_mwh + 1e-6
    assert np.all(np.abs(grid.flow) <= grid.capacity + 1e-6)
    metrics = evaluate(result, orders, tariffs)
    assert 0 <= metrics['completion_rate'] <= 1
    assert metrics['buyer_utility'] >= -1e-6
    assert metrics['seller_utility'] >= -1e-6


def test_admm_consensus_and_scarce_supply():
    orders = [Order('s', 'seller', 0, 'sell', 'a', 'a', 5, 20),
              Order('b', 'buyer', 0, 'buy', 'b', 'b', 10, 100)]
    dispatch, info = solve_dispatch(orders)
    assert info['converged']
    assert dispatch.sum() == pytest.approx(0, abs=1e-4)
    assert dispatch == pytest.approx([5, -5], abs=1e-4)


def test_emad_order_is_not_split_across_sellers():
    orders = [Order('s1', 'seller1', 0, 'sell', 'R0', 'R0', 60, 30, 0),
              Order('s2', 'seller2', 0, 'sell', 'R0', 'R0', 60, 30, 1),
              Order('b', 'buyer', 0, 'buy', 'R1', 'R1', 100, 100, 2)]
    _, nodes, branches, tariffs = synthetic_case(4, 2, 1)
    result = clear(orders, build_grid(nodes, branches), tariffs)
    assert result.trades == []
    refunds = [refund for settlement in result.settlement for refund in settlement['seller_refunds']]
    assert sum(refund['energy_return'] for refund in refunds) == pytest.approx(120)


def test_cross_region_order_executes_and_losses_are_locked():
    orders = [Order('s', 'seller', 0, 'sell', 'R0', 'R0', 300, 30, 0),
              Order('b', 'buyer', 0, 'buy', 'R1', 'R1', 100, 100, 1)]
    _, nodes, branches, tariffs = synthetic_case(4, 2, 1)
    result = clear(orders, build_grid(nodes, branches), tariffs)
    assert len(result.trades) == 1
    assert result.trades[0].buyer_region != result.trades[0].seller_region
    assert result.diagnostics['loss_account_mwh'] > 0


def test_seed_reproducibility():
    assert synthetic_case(24, 3, 2, 42) == synthetic_case(24, 3, 2, 42)
