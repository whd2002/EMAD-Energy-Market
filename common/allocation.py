"""Shared loss-linearized allocation model and physical realization interface."""

from copy import deepcopy
from dataclasses import dataclass
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, minimize


@dataclass
class TradingEdge:
    buyer_index: int
    seller_index: int
    loss_factor: float
    maximum: float
    network_fee: float
    flow_column: np.ndarray
    voltage_column: np.ndarray


class AllocationModel:
    def __init__(self, orders, grid, tariffs, network_fee=0.0):
        self.orders = list(orders)
        orders = self.orders
        if network_fee < 0 or not np.isfinite(network_fee):
            raise ValueError('Network fee must be finite and nonnegative')
        if len({order.order_id for order in orders}) != len(orders):
            raise ValueError('Allocation requires unique order identifiers')
        if len({order.slot for order in orders}) > 1:
            raise ValueError('Clear each physical time slot separately')
        self.grid = grid
        self.tariffs = tariffs
        self.edges = []
        self.buyers = [position for position, order in enumerate(orders) if order.side == 'buy']
        self.sellers = [position for position, order in enumerate(orders) if order.side == 'sell']
        for buyer_index in self.buyers:
            buyer = orders[buyer_index]
            for seller_index in self.sellers:
                seller = orders[seller_index]
                if buyer.slot != seller.slot or buyer.user_id == seller.user_id:
                    continue
                probe = min(1.0, buyer.energy_mwh, seller.energy_mwh)
                quote = grid.quote(seller.node, buyer.node, probe)
                for reduction in range(24):
                    if quote.feasible:
                        break
                    probe *= 0.5
                    quote = grid.quote(seller.node, buyer.node, probe)
                if not quote.feasible:
                    continue
                factor = quote.injected_mwh / probe
                bid = min(buyer.limit_price, tariffs[buyer.region][1])
                ask = max(seller.limit_price, tariffs[seller.region][0])
                if bid <= ask * factor + network_fee:
                    continue
                self.edges.append(TradingEdge(buyer_index, seller_index, factor,
                    min(buyer.energy_mwh, seller.energy_mwh / factor), float(network_fee),
                    (quote.flow_mw - grid.flow) / probe,
                    (quote.voltage_pu - grid.voltage) / probe))
        self.rebuild()

    def rebuild(self):
        count = len(self.edges)
        self.incidence = np.zeros((len(self.orders), count))
        self.value = np.zeros(count)
        self.upper = np.zeros(count)
        for position, edge in enumerate(self.edges):
            buyer = self.orders[edge.buyer_index]
            seller = self.orders[edge.seller_index]
            self.incidence[edge.buyer_index, position] = 1
            self.incidence[edge.seller_index, position] = edge.loss_factor
            bid = min(buyer.limit_price, self.tariffs[buyer.region][1])
            ask = max(seller.limit_price, self.tariffs[seller.region][0])
            self.value[position] = bid - ask * edge.loss_factor - edge.network_fee
            self.upper[position] = edge.maximum
        self.resource_limits = np.array([order.energy_mwh for order in self.orders])
        if count:
            flows = np.column_stack([edge.flow_column.ravel() for edge in self.edges])
            voltages = np.column_stack([edge.voltage_column.ravel() for edge in self.edges])
            self.network_matrix = np.vstack([flows, -flows, voltages, -voltages])
            self.network_limits = np.concatenate([
                np.asarray(self.grid.capacity).ravel() - self.grid.flow.ravel(),
                np.asarray(self.grid.capacity).ravel() + self.grid.flow.ravel(),
                self.grid.voltage_max - self.grid.voltage.ravel(),
                self.grid.voltage.ravel() - self.grid.voltage_min])
        else:
            self.network_matrix = np.zeros((0, 0))
            self.network_limits = np.zeros(0)
        self.matrix = np.vstack([self.incidence, self.network_matrix])
        self.limits = np.concatenate([self.resource_limits, self.network_limits])

    def bounds(self, excluded_user=None):
        upper = self.upper.copy()
        if excluded_user is not None:
            for position, edge in enumerate(self.edges):
                participants = [self.orders[edge.buyer_index].user_id,
                                self.orders[edge.seller_index].user_id]
                if excluded_user in participants:
                    upper[position] = 0
        return upper

    def welfare(self, excluded_user=None):
        if not self.edges:
            return np.zeros(0), 0.0, {'status': 'empty'}
        solution = linprog(-self.value, A_ub=self.matrix, b_ub=self.limits,
                           bounds=list(zip(np.zeros(len(self.edges)), self.bounds(excluded_user))),
                           method='highs')
        if not solution.success:
            raise RuntimeError(f'Welfare allocation failed: {solution.message}')
        return solution.x, float(self.value @ solution.x), {
            'status': solution.message, 'iterations': solution.nit,
            'resource_duals': (-solution.ineqlin.marginals[:len(self.orders)]).tolist(),
            'network_duals': (-solution.ineqlin.marginals[len(self.orders):]).tolist()}

    def project(self, desired, weights=None, extra_matrix=None, extra_limits=None):
        if not self.edges:
            return np.zeros(0)
        desired = np.asarray(desired, dtype=float)
        weights = np.ones_like(desired) if weights is None else np.asarray(weights)
        matrix, limits = self.matrix, self.limits
        if extra_matrix is not None:
            matrix = np.vstack([matrix, extra_matrix])
            limits = np.concatenate([limits, extra_limits])
        objective = lambda allocation: 0.5 * np.sum(weights * (allocation - desired) ** 2)
        gradient = lambda allocation: weights * (allocation - desired)
        solution = minimize(objective, np.zeros_like(desired), jac=gradient,
            bounds=Bounds(np.zeros_like(desired), self.upper),
            constraints=[LinearConstraint(matrix, -np.inf, limits)],
            method='SLSQP', options={'maxiter': 1000, 'ftol': 1e-9})
        if not solution.success or np.max(matrix @ solution.x - limits, initial=0) > 1e-6:
            raise RuntimeError(f'Network projection failed: {solution.message}')
        return solution.x

    def preview(self, allocation):
        trial = deepcopy(self.grid)
        consumed = np.zeros(len(self.orders))
        quotes = []
        for position, (edge, quantity) in enumerate(zip(self.edges, allocation)):
            if quantity <= 1e-8:
                quotes.append(None)
                continue
            buyer = self.orders[edge.buyer_index]
            seller = self.orders[edge.seller_index]
            quote = trial.quote(seller.node, buyer.node, float(quantity))
            consumed[edge.buyer_index] += quantity
            consumed[edge.seller_index] += quote.injected_mwh
            if not quote.feasible or consumed[edge.seller_index] > seller.energy_mwh + 1e-6:
                return None, quotes, position
            trial.commit(quote, seller.node, buyer.node)
            quotes.append(quote)
        return trial, quotes, None

    def reconcile(self, allocation_solver, maximum_rounds=30, loss_tolerance=1e-7):
        history = []
        for iteration in range(maximum_rounds):
            allocation, metadata = allocation_solver(self)
            trial, quotes, failed = self.preview(allocation)
            if failed is not None:
                self.edges[failed].maximum = min(self.edges[failed].maximum,
                                                  float(allocation[failed]) * 0.5)
                self.rebuild()
                history.append({'round': iteration, 'action': 'reduce_infeasible_edge', 'edge': failed})
                continue
            discrepancy = 0.0
            for edge, quantity, quote in zip(self.edges, allocation, quotes):
                if quote is None:
                    continue
                factor = quote.injected_mwh / quantity
                discrepancy = max(discrepancy, abs(factor - edge.loss_factor))
                edge.loss_factor = factor
            history.append({'round': iteration, 'loss_factor_change': discrepancy})
            if discrepancy <= loss_tolerance:
                return allocation, quotes, trial, {**metadata, 'reconciliation': history}
            self.rebuild()
        raise RuntimeError('Physical allocation reconciliation did not converge')

    def commit_trial(self, trial):
        if trial is None:
            raise ValueError('A feasible physical trial is required')
        self.grid.__dict__.clear()
        self.grid.__dict__.update(deepcopy(trial.__dict__))


def allocate_trade_payments(model, allocation, quotes, buyer_bills, seller_receipts, method):
    from common.types import MarketResult, Trade
    result = MarketResult(method)
    buyer_energy, seller_energy = {}, {}
    for edge, quantity, quote in zip(model.edges, allocation, quotes):
        if quote is None:
            continue
        buyer = model.orders[edge.buyer_index]
        seller = model.orders[edge.seller_index]
        buyer_energy[buyer.user_id] = buyer_energy.get(buyer.user_id, 0) + quantity
        seller_energy[seller.user_id] = seller_energy.get(seller.user_id, 0) + quote.injected_mwh
    for edge, quantity, quote in zip(model.edges, allocation, quotes):
        if quote is None:
            continue
        buyer = model.orders[edge.buyer_index]
        seller = model.orders[edge.seller_index]
        payment = buyer_bills[buyer.user_id] * quantity / buyer_energy[buyer.user_id]
        receipt = seller_receipts[seller.user_id] * quote.injected_mwh / seller_energy[seller.user_id]
        result.trades.append(Trade(buyer.user_id, seller.user_id, buyer.order_id, seller.order_id,
            buyer.region, seller.region, float(quantity), quote.injected_mwh, float(payment),
            float(receipt), float(edge.network_fee * quantity)))
    return result
