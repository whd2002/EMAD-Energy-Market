"""Counterfactual utility replay with supplied truthful orders and fixed wallets."""

from copy import deepcopy
from .engine import EMADMarket
from .penalties import externality_penalty, shortfall_penalty


def user_utilities(result, tariffs):
    utilities = {}
    for trade in result.trades:
        utilities[trade.buyer] = utilities.get(trade.buyer, 0.0) + (
            tariffs[trade.buyer_region][1] * trade.delivered_mwh - trade.buyer_payment)
        utilities[trade.seller] = utilities.get(trade.seller, 0.0) + (
            trade.seller_receipt - tariffs[trade.seller_region][0] * trade.injected_mwh)
    return utilities


def replay_externality(actual_orders, truthful_orders, reporting_user, grid, tariffs, config):
    if config.auto_fund_accounts:
        raise ValueError('Counterfactual runs require fixed explicit account endowments')
    actual_by_id = {order.order_id: order for order in actual_orders}
    truth_by_id = {order.order_id: order for order in truthful_orders}
    if actual_by_id.keys() != truth_by_id.keys():
        raise ValueError('Counterfactual orders must retain the same IDs')
    for order_id, order in actual_by_id.items():
        truth = truth_by_id[order_id]
        if truth.user_id != order.user_id:
            raise ValueError('Counterfactual identity changed')
        if order.user_id != reporting_user and order != truth:
            raise ValueError('Only the reporting participant may differ')
    actual = EMADMarket(actual_orders, deepcopy(grid), tariffs, deepcopy(config)).run()
    honest = EMADMarket(truthful_orders, deepcopy(grid), tariffs, deepcopy(config)).run()
    actual_utility = user_utilities(actual, tariffs)
    honest_utility = user_utilities(honest, tariffs)
    others = sorted((actual_utility.keys() | honest_utility.keys()) - {reporting_user})
    charge = externality_penalty(
        [honest_utility.get(user, 0.0) for user in others],
        [actual_utility.get(user, 0.0) for user in others],
        honest_utility.get(reporting_user, 0.0), actual_utility.get(reporting_user, 0.0))
    return {'reporting_user': reporting_user, 'externality_penalty': charge,
            'actual_utilities': actual_utility, 'honest_utilities': honest_utility,
            'counterfactual_source': 'caller_supplied_truthful_orders',
            'automatic_collection': False}


def assess_metered_shortfall(orders, delivered_by_order, tariffs, multiplier=2.0, tolerance=0.0):
    records = []
    for order in orders:
        if order.side != 'sell':
            continue
        if order.order_id not in delivered_by_order:
            raise ValueError(f'Missing meter reading for {order.order_id}')
        delivered = delivered_by_order[order.order_id]
        records.append({'order_id': order.order_id, 'declared_mwh': order.energy_mwh,
                        'metered_mwh': delivered,
                        'penalty': shortfall_penalty(order.energy_mwh, delivered,
                            tariffs[order.region][1], multiplier, tolerance)})
    return records
