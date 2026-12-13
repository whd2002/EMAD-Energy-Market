"""Clarke-pivot payments on a fixed loss-linearized feasible domain."""

import numpy as np


def pivot_transfers(model, allocation):
    roles, values = {}, {}
    for order in model.orders:
        roles.setdefault(order.user_id, set()).add(order.side)
        values.setdefault(order.user_id, 0.0)
    if any(len(role) != 1 for role in roles.values()):
        raise ValueError('Pivot settlement requires one role per participant per slot')
    for edge, quantity in zip(model.edges, allocation):
        buyer = model.orders[edge.buyer_index]
        seller = model.orders[edge.seller_index]
        bid = min(buyer.limit_price, model.tariffs[buyer.region][1])
        ask = max(seller.limit_price, model.tariffs[seller.region][0])
        values[buyer.user_id] += float(bid * quantity)
        values[seller.user_id] -= float(ask * edge.loss_factor * quantity)
    welfare = float(model.value @ allocation)
    network_cost = float(sum(edge.network_fee * quantity
                             for edge, quantity in zip(model.edges, allocation)))
    bills, receipts, counterfactuals, utilities = {}, {}, {}, {}
    active_users = {model.orders[index].user_id for index in
                    np.flatnonzero(model.incidence @ allocation > 1e-8)}
    for participant, role in roles.items():
        if participant in active_users:
            _, outside_welfare, _ = model.welfare(excluded_user=participant)
            net_payment = outside_welfare - welfare + values[participant]
        else:
            outside_welfare, net_payment = welfare, 0.0
        counterfactuals[participant] = float(outside_welfare)
        utilities[participant] = float(values[participant] - net_payment)
        if 'buy' in role:
            bills[participant] = float(net_payment)
        else:
            receipts[participant] = float(-net_payment)
    return {'buyer_payments': bills, 'seller_receipts': receipts,
            'participant_values': values, 'participant_utilities': utilities,
            'without_participant_welfare': counterfactuals, 'network_cost': network_cost,
            'operator_net': float(sum(bills.values()) - sum(receipts.values()) - network_cost)}
