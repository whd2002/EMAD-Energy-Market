"""Concave buyer responses and projected supply/network dual updates."""

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, minimize


def buyer_response(model, buyer_index, prices, congestion, previous, curvature, regularization):
    selected = np.array([index for index, edge in enumerate(model.edges)
                         if edge.buyer_index == buyer_index], dtype=int)
    if not len(selected):
        return selected, np.zeros(0)
    buyer = model.orders[buyer_index]
    marginal_value = min(buyer.limit_price, model.tariffs[buyer.region][1])
    costs = np.array([prices[model.edges[index].seller_index] * model.edges[index].loss_factor
                      + model.edges[index].network_fee for index in selected])
    admissible_upper = np.where(costs <= marginal_value, model.upper[selected], 0.0)
    if len(congestion):
        costs += model.network_matrix[:, selected].T @ congestion

    def objective(quantity):
        total = quantity.sum()
        return float(costs @ quantity - marginal_value * total +
                     curvature * total ** 2 / 2 + regularization * (quantity @ quantity) / 2)

    def gradient(quantity):
        return costs - marginal_value + curvature * quantity.sum() + regularization * quantity

    response = minimize(objective, np.minimum(previous[selected], admissible_upper), jac=gradient,
        bounds=Bounds(np.zeros(len(selected)), admissible_upper),
        constraints=[LinearConstraint(np.ones((1, len(selected))), 0, buyer.energy_mwh)],
        method='SLSQP', options={'ftol': 1e-10, 'maxiter': 500})
    if not response.success:
        raise RuntimeError(f'Buyer best response failed: {response.message}')
    return selected, response.x


def negotiate(model, max_iterations=1000, tolerance=1e-5,
              curvature=0.1, regularization=0.01, step_size=1.0):
    if min(curvature, regularization, step_size, tolerance) <= 0 or max_iterations < 1:
        raise ValueError('Positive solver parameters and iteration budget required')
    sellers = model.sellers
    floors = np.zeros(len(model.orders))
    for index in sellers:
        order = model.orders[index]
        floors[index] = max(order.limit_price, model.tariffs[order.region][0])
    prices = floors.copy()
    congestion = np.zeros(len(model.network_limits))
    demand = np.zeros(len(model.edges))
    history = []
    converged = not bool(model.edges)
    if model.edges:
        for iteration in range(max_iterations):
            previous = demand.copy()
            for buyer_index in model.buyers:
                selected, response = buyer_response(model, buyer_index, prices, congestion,
                                                      demand, curvature, regularization)
                demand[selected] = response
            supply_gradient = model.incidence @ demand - model.resource_limits
            network_gradient = model.network_matrix @ demand - model.network_limits
            price_residual = float(np.max(np.abs(
                np.maximum(floors[sellers], prices[sellers] + supply_gradient[sellers]) - prices[sellers]), initial=0))
            network_residual = float(np.max(np.abs(np.maximum(0, congestion + network_gradient) - congestion), initial=0))
            demand_residual = float(np.max(np.abs(demand - previous), initial=0))
            violation = float(np.max(model.matrix @ demand - model.limits, initial=0))
            complementarity = float(max(
                np.max(np.abs((prices[sellers] - floors[sellers]) * supply_gradient[sellers]), initial=0),
                np.max(np.abs(congestion * network_gradient), initial=0)))
            history.append({'iteration': iteration + 1, 'price_residual': price_residual,
                'network_residual': network_residual, 'demand_residual': demand_residual,
                'constraint_violation': violation, 'complementarity': complementarity,
                'prices': prices[sellers].tolist(), 'demand': demand.tolist()})
            if max(price_residual, network_residual, demand_residual, violation, complementarity) <= tolerance:
                converged = True
                break
            if iteration + 1 < max_iterations:
                step = step_size / np.sqrt(iteration + 1)
                prices[sellers] = np.maximum(floors[sellers], prices[sellers] + step * supply_gradient[sellers])
                congestion = np.maximum(0, congestion + step * network_gradient)
    return demand, {'converged': converged, 'iterations': len(history), 'history': history,
        'producer_prices': {model.orders[index].order_id: float(prices[index]) for index in sellers},
        'network_multipliers': congestion.tolist(), 'curvature': curvature,
        'regularization': regularization, 'price_update': 'diminishing_projected_supply_dual'}
