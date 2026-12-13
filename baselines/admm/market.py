"""Network consensus dispatch with separately declared bilateral settlement."""

import numpy as np
from common.allocation import AllocationModel, allocate_trade_payments
from .consensus import solve_consensus


def solve_dispatch(orders, rho=1.0, curvature=0.05, tolerance=1e-5, max_iterations=3000):
    if rho <= 0 or curvature <= 0 or tolerance <= 0 or max_iterations < 1:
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



def clear(orders, grid, tariffs, rho=1.0, curvature=0.05, tolerance=1e-5,
          relative_tolerance=1e-4, max_iterations=3000, relaxation=1.0,
          adaptive_rho=True, allow_inexact=False, network_fee=0.0, **options):
    model = AllocationModel(orders, grid, tariffs, network_fee)

    def allocate(current):
        allocation, diagnostics = solve_consensus(current, rho, curvature, tolerance,
            relative_tolerance, max_iterations, relaxation, adaptive_rho)
        if not diagnostics['converged'] and not allow_inexact:
            raise RuntimeError('ADMM did not converge; no physical trades were committed')
        return allocation, diagnostics

    allocation, quotes, trial, diagnostics = model.reconcile(allocate)
    bills, receipts = {}, {}
    for edge, quantity, quote in zip(model.edges, allocation, quotes):
        if quote is None:
            continue
        buyer = orders[edge.buyer_index]
        seller = orders[edge.seller_index]
        floor = max(seller.limit_price, tariffs[seller.region][0])
        ceiling = (min(buyer.limit_price, tariffs[buyer.region][1]) * quantity -
                   network_fee * quantity) / quote.injected_mwh
        if ceiling < floor - 1e-7:
            raise RuntimeError('Reconciled allocation has no individually rational linear-price interval')
        price = (floor + ceiling) / 2
        receipt = price * quote.injected_mwh
        receipts[seller.user_id] = receipts.get(seller.user_id, 0.0) + receipt
        bills[buyer.user_id] = bills.get(buyer.user_id, 0.0) + receipt + network_fee * quantity
    result = allocate_trade_payments(model, allocation, quotes, bills, receipts, 'ADMM')
    result.diagnostics = {**diagnostics,
        'settlement': 'midpoint_linear_bid_ask_NOT_ADMM_dual_price',
        'fidelity': 'network_consensus_dispatch_NOT_three_phase_AC_investment_design',
        'quadratic_utility_individual_rationality_claimed': False}
    model.commit_trial(trial)
    return result
