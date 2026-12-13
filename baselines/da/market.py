"""Network-constrained auction with explicit participant externality transfers."""

import numpy as np
from common.allocation import AllocationModel, allocate_trade_payments
from .payments import pivot_transfers


def welfare_allocation(buyers, sellers, grid, excluded=None):
    orders = list(buyers) + list(sellers)
    tariffs = {order.region: (0.0, float('inf')) for order in orders}
    model = AllocationModel(orders, grid, tariffs)
    allocation, welfare, _ = model.welfare(excluded)
    pairs = [(edge.buyer_index, edge.seller_index - len(buyers)) for edge in model.edges]
    return pairs, allocation, welfare


def clear(orders, grid, tariffs, payment_rule='vcg', network_fee=0.0,
          budget_tolerance=1e-7, **options):
    if payment_rule not in {'vcg', 'budget_reduction'} or network_fee < 0 or budget_tolerance < 0:
        raise ValueError('Unknown payment rule or negative network fee')
    model = AllocationModel(orders, grid, tariffs, network_fee)
    reductions = []

    def allocate(current):
        while True:
            quantity, welfare, solver = current.welfare()
            transfers = pivot_transfers(current, quantity)
            if payment_rule == 'vcg' or transfers['operator_net'] >= -budget_tolerance:
                return quantity, {'planned_welfare': welfare, 'solver': solver,
                                  'transfers': transfers}
            active = np.flatnonzero(quantity > 1e-8)
            if not len(active):
                raise RuntimeError('Nonzero deficit for empty allocation')
            removed = min(active, key=lambda index: current.value[index] * quantity[index])
            reductions.append({'edge': int(removed), 'quantity': float(quantity[removed]),
                               'deficit_before': -transfers['operator_net']})
            current.edges[removed].maximum = 0.0
            current.rebuild()

    allocation, quotes, trial, diagnostics = model.reconcile(allocate)
    transfers = diagnostics['transfers']
    result = allocate_trade_payments(model, allocation, quotes,
        transfers['buyer_payments'], transfers['seller_receipts'], 'DA')
    result.diagnostics = {**diagnostics, 'payment_rule': payment_rule,
        'reduction_history': reductions, 'counterfactual_domain': 'final_frozen_linear_model',
        'truthfulness_claimed_for_physical_pipeline': False,
        'fidelity': 'Clarke_pivot_or_edge_reduction_NOT_published_MTR'}
    result.settlement = [{'kind': 'auction_budget',
        'buyer_payments': sum(transfers['buyer_payments'].values()),
        'seller_receipts': sum(transfers['seller_receipts'].values()),
        'network_cost': transfers['network_cost'], 'operator_net': transfers['operator_net']}]
    model.commit_trial(trial)
    return result
