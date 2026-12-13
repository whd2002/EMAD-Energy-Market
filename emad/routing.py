"""Discrete seller selection with a feasible incumbent and optional dual search."""

from dataclasses import dataclass
import numpy as np


@dataclass
class Candidate:
    pool_id: str
    commitment_id: str
    quote: object
    swap: object
    cost: float
    violations: np.ndarray


class SellerRouter:
    def __init__(self, mode='enumeration', iterations=100, step=1.0):
        self.mode, self.iterations, self.step = mode, iterations, step

    def candidates(self, order, pools, commitments, grid, tariffs, budget):
        accepted, rejected = [], {}
        for commitment_id, commitment in commitments.items():
            seller = commitment['order']
            if seller.user_id == order.user_id or commitment['remaining'] <= 1e-9:
                continue
            quote = grid.quote(seller.node, order.node, order.energy_mwh)
            if quote.injected_mwh > commitment['remaining'] + 1e-8:
                rejected[commitment_id] = 'insufficient_seller_commitment'
                continue
            pool = pools[commitment['pool_id']]
            try:
                swap = pool.quote_buy(quote.injected_mwh)
            except ValueError:
                rejected[commitment_id] = 'pool_reserve_or_price_bound'
                continue
            cost = swap.money + swap.fee
            upper = min(order.limit_price, tariffs[order.region][1]) * order.energy_mwh
            if cost > min(upper, budget) + 1e-8:
                rejected[commitment_id] = 'buyer_price_or_cash_limit'
                continue
            violations = np.concatenate([
                quote.flow_mw.ravel() - np.asarray(grid.capacity).ravel(),
                -quote.flow_mw.ravel() - np.asarray(grid.capacity).ravel(),
                quote.voltage_pu.ravel() - grid.voltage_max,
                grid.voltage_min - quote.voltage_pu.ravel()])
            accepted.append(Candidate(commitment['pool_id'], commitment_id, quote, swap,
                                      cost, violations))
        return accepted, rejected

    def select(self, candidates):
        feasible = [candidate for candidate in candidates if candidate.quote.feasible]
        incumbent = min(feasible, key=lambda item: (item.cost, item.commitment_id)) if feasible else None
        if self.mode == 'enumeration' or not candidates:
            return incumbent, {'solver': self.mode, 'candidates': len(candidates),
                               'feasible_candidates': len(feasible), 'dual_history': []}
        multipliers = np.zeros_like(candidates[0].violations)
        history = []
        best_lower = -np.inf
        for iteration in range(self.iterations):
            selected = min(candidates, key=lambda item: item.cost + multipliers @ item.violations)
            lower = float(selected.cost + multipliers @ selected.violations)
            best_lower = max(best_lower, lower)
            if selected.quote.feasible and (incumbent is None or selected.cost < incumbent.cost):
                incumbent = selected
            upper = incumbent.cost if incumbent else None
            history.append({'iteration': iteration, 'dual_bound': best_lower,
                            'feasible_cost': upper,
                            'violation': float(np.maximum(selected.violations, 0).max(initial=0))})
            if upper is not None and upper - best_lower <= 1e-8:
                break
            multipliers = np.maximum(0, multipliers + self.step / np.sqrt(iteration + 1) * selected.violations)
        return incumbent, {'solver': 'projected_lagrangian_discrete_search',
                           'feasible_incumbent_from_enumeration': True,
                           'dual_history': history, 'dual_multipliers': multipliers.tolist()}
