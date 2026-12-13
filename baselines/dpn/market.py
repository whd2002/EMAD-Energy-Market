"""Producer negotiation and explicit physical primal recovery."""

import numpy as np
from common.allocation import AllocationModel, allocate_trade_payments
from .negotiation import negotiate


def clear(orders, grid, tariffs, max_iterations=1000, tolerance=1e-5,
          curvature=0.1, regularization=0.01, step_size=1.0,
          network_fee=0.0, allow_inexact=True, **options):
    model = AllocationModel(orders, grid, tariffs, network_fee)

    def allocate(current):
        demand, diagnostics = negotiate(current, max_iterations, tolerance,
            curvature, regularization, step_size)
        if not diagnostics['converged'] and not allow_inexact:
            raise RuntimeError('Price negotiation did not converge; grid was not modified')
        recovered = current.project(demand, extra_matrix=np.eye(len(demand)), extra_limits=demand)
        diagnostics['primal_recovery_distance'] = float(((recovered - demand) ** 2).sum() ** 0.5)
        return recovered, diagnostics

    allocation, quotes, trial, diagnostics = model.reconcile(allocate)
    prices = diagnostics['producer_prices']
    bills, receipts = {}, {}
    for edge, quantity, quote in zip(model.edges, allocation, quotes):
        if quote is None:
            continue
        buyer = orders[edge.buyer_index]
        seller = orders[edge.seller_index]
        receipt = prices[seller.order_id] * quote.injected_mwh
        if receipt + network_fee * quantity > min(buyer.limit_price, tariffs[buyer.region][1]) * quantity + 1e-6:
            raise RuntimeError('Physical loss update exceeded the accepted buyer price')
        receipts[seller.user_id] = receipts.get(seller.user_id, 0.0) + receipt
        bills[buyer.user_id] = bills.get(buyer.user_id, 0.0) + receipt + network_fee * quantity
    result = allocate_trade_payments(model, allocation, quotes, bills, receipts, 'DPN')
    result.diagnostics = {**diagnostics,
        'settlement': 'producer_price_plus_explicit_network_fee',
        'congestion_duals': 'coordination_signals_not_additional_cash_transfers',
        'fidelity': 'concave_best_response_and_projected_dual_price_adapter'}
    model.commit_trial(trial)
    return result
