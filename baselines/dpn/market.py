import numpy as np
from common.bilateral import execute_pair, feasible_quantity
from common.types import MarketResult


def clear(orders, grid, tariffs, max_iterations=500, tolerance=1e-4, **options):
    buyers = [order for order in orders if order.side == 'buy']
    sellers = [order for order in orders if order.side == 'sell']
    result = MarketResult('DPN')
    if not buyers or not sellers:
        return result
    supply = np.array([order.energy_mwh for order in sellers])
    floors = np.array([max(order.limit_price, tariffs[order.region][0]) for order in sellers])
    ceilings = np.array([tariffs[order.region][1] for order in sellers])
    prices = (floors + ceilings) / 2
    delivered_cost = np.ones((len(buyers), len(sellers)))
    for buyer_index, buyer in enumerate(buyers):
        for seller_index, seller in enumerate(sellers):
            quote = grid.quote(seller.node, buyer.node, min(buyer.energy_mwh, seller.energy_mwh))
            delivered_cost[buyer_index, seller_index] = quote.injected_mwh / quote.delivered_mwh if quote.feasible else 1e6
    history = []
    demand = np.zeros_like(delivered_cost)
    for iteration in range(max_iterations):
        for buyer_index, buyer in enumerate(buyers):
            gains = np.maximum(0, buyer.limit_price - prices * delivered_cost[buyer_index])
            total = gains.sum()
            participation = min(1.0, total / max(1.0, 0.2 * buyer.limit_price))
            demand[buyer_index] = buyer.energy_mwh * participation * gains / max(total, 1e-12)
        mismatch = (demand * delivered_cost).sum(axis=0) - supply
        updated = np.clip(prices + 5 / np.sqrt(iteration + 1) * mismatch / np.maximum(supply, 1), floors, ceilings)
        residual = float(np.max(np.abs(updated - prices)))
        history.append(residual)
        prices = updated
        if residual < tolerance:
            break
    remaining = {order.order_id: order.energy_mwh for order in orders}
    for buyer_index, buyer in enumerate(buyers):
        for seller_index in np.argsort(prices * delivered_cost[buyer_index]):
            seller = sellers[seller_index]
            quantity = feasible_quantity(buyer, seller, demand[buyer_index, seller_index], grid, remaining)
            if quantity < 1e-7:
                continue
            quote = grid.quote(seller.node, buyer.node, quantity)
            execute_pair(buyer, seller, quantity, prices[seller_index] * quote.injected_mwh / quantity,
                         prices[seller_index], grid, remaining, tariffs, result)
    result.diagnostics = {'iterations': iteration + 1, 'price_update_residual': history[-1],
                          'converged': history[-1] < tolerance,
                          'fidelity': 'projected_price_negotiation_adapter', 'residual_history': history}
    return result
