import numpy as np
from common.bilateral import execute_pair, feasible_quantity
from common.types import MarketResult


def solve_dispatch(orders, rho=1.0, curvature=0.05, tolerance=1e-5, max_iterations=3000):
    if rho <= 0 or curvature <= 0:
        raise ValueError('rho and curvature must be positive')
    linear = np.array([order.limit_price for order in orders])
    lower = np.array([-order.energy_mwh if order.side == 'buy' else 0 for order in orders])
    upper = np.array([order.energy_mwh if order.side == 'sell' else 0 for order in orders])
    consensus = np.zeros(len(orders))
    dual = np.zeros(len(orders))
    history = []
    if not orders:
        return consensus, {'converged': True, 'iterations': 0, 'residual_history': []}
    for iteration in range(max_iterations):
        local = np.clip((rho * (consensus - dual) - linear) / (rho + curvature), lower, upper)
        previous = consensus.copy()
        consensus = local + dual
        consensus -= consensus.mean()
        dual += local - consensus
        primal = float(np.linalg.norm(local - consensus))
        dual_residual = float(rho * np.linalg.norm(consensus - previous))
        history.append([primal, dual_residual])
        if max(primal, dual_residual) < tolerance:
            break
    return local, {'converged': max(primal, dual_residual) < tolerance, 'iterations': iteration + 1,
                   'primal_residual': primal, 'dual_residual': dual_residual, 'residual_history': history}


def clear(orders, grid, tariffs, **options):
    dispatch, diagnostics = solve_dispatch(orders)
    result = MarketResult('ADMM', diagnostics=diagnostics)
    planned = {order.order_id: abs(float(value)) for order, value in zip(orders, dispatch)}
    remaining = {order.order_id: order.energy_mwh for order in orders}
    buyers = sorted((order for order in orders if order.side == 'buy'), key=lambda item: -item.limit_price)
    sellers = sorted((order for order in orders if order.side == 'sell'), key=lambda item: item.limit_price)
    for buyer in buyers:
        for seller in sellers:
            maximum = min(planned[buyer.order_id], planned[seller.order_id])
            quantity = feasible_quantity(buyer, seller, maximum, grid, remaining)
            if quantity < 1e-7:
                continue
            quote = grid.quote(seller.node, buyer.node, quantity)
            factor = quote.injected_mwh / quantity
            upper = min(buyer.limit_price, tariffs[buyer.region][1]) / factor
            lower = max(seller.limit_price, tariffs[seller.region][0])
            if lower > upper:
                continue
            price = (lower + upper) / 2
            if execute_pair(buyer, seller, quantity, price * factor, price, grid, remaining, tariffs, result):
                planned[buyer.order_id] = max(0.0, planned[buyer.order_id] - quantity)
                planned[seller.order_id] = max(0.0, planned[seller.order_id] - quote.injected_mwh)
    diagnostics['fidelity'] = 'convex_consensus_dispatch_NOT_three_phase_AC_design'
    return result
