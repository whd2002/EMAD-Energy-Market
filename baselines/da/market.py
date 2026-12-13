import numpy as np
from scipy.optimize import linprog
from common.bilateral import execute_pair, feasible_quantity
from common.types import MarketResult


def welfare_allocation(buyers, sellers, grid, excluded=None):
    pairs = [(buyer_index, seller_index) for buyer_index, buyer in enumerate(buyers)
             for seller_index, seller in enumerate(sellers)
             if buyer.user_id != seller.user_id and buyer.user_id != excluded and seller.user_id != excluded]
    if not pairs:
        return [], np.array([]), 0.0
    objective = []
    constraints = np.zeros((len(buyers) + len(sellers), len(pairs)))
    limits = [order.energy_mwh for order in buyers + sellers]
    bounds = []
    for position, (buyer_index, seller_index) in enumerate(pairs):
        buyer, seller = buyers[buyer_index], sellers[seller_index]
        quantity = min(buyer.energy_mwh, seller.energy_mwh)
        quote = grid.quote(seller.node, buyer.node, quantity)
        factor = quote.injected_mwh / quantity
        objective.append(-(buyer.limit_price - seller.limit_price * factor))
        constraints[buyer_index, position] = 1
        constraints[len(buyers) + seller_index, position] = factor
        bounds.append((0, quantity if quote.feasible else 0))
    solution = linprog(objective, A_ub=constraints, b_ub=limits, bounds=bounds, method='highs')
    if not solution.success:
        raise RuntimeError('Welfare LP failed: ' + solution.message)
    return pairs, solution.x, float(-solution.fun)


def clear(orders, grid, tariffs, **options):
    buyers = [order for order in orders if order.side == 'buy']
    sellers = [order for order in orders if order.side == 'sell']
    result = MarketResult('DA')
    if not buyers or not sellers:
        return result
    pairs, allocations, welfare = welfare_allocation(buyers, sellers, grid)
    remaining = {order.order_id: order.energy_mwh for order in orders}
    for (buyer_index, seller_index), allocation in zip(pairs, allocations):
        buyer, seller = buyers[buyer_index], sellers[seller_index]
        quantity = feasible_quantity(buyer, seller, allocation, grid, remaining)
        if quantity < 1e-7:
            continue
        quote = grid.quote(seller.node, buyer.node, quantity)
        factor = quote.injected_mwh / quantity
        lower = max(seller.limit_price, tariffs[seller.region][0])
        upper = min(buyer.limit_price, tariffs[buyer.region][1]) / factor
        if lower > upper:
            continue
        price = (lower + upper) / 2
        execute_pair(buyer, seller, quantity, price * factor, price, grid, remaining, tariffs, result)
    result.diagnostics = {'allocation': 'welfare_lp_then_network_screen', 'planned_welfare': welfare,
                          'settlement': 'individually_rational_midpoint',
                          'fidelity': 'NOT_the_published_MTR_modified_VCG_rule',
                          'incentive_compatibility_claimed': False}
    return result
