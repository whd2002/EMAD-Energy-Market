"""Participant-copy consensus ADMM with constrained local proximal problems."""

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, minimize


class ParticipantProblem:
    def __init__(self, model, order_index, curvature):
        self.order = model.orders[order_index]
        self.side = 0 if self.order.side == 'buy' else 1
        self.indices = np.flatnonzero(model.incidence[order_index] > 0)
        self.coefficients = model.incidence[order_index, self.indices]
        self.upper = model.upper[self.indices]
        self.curvature = curvature
        lower, upper = model.tariffs[self.order.region]
        self.linear = -min(self.order.limit_price, upper) if self.side == 0 else max(self.order.limit_price, lower)
        self.fees = np.array([model.edges[index].network_fee if self.side == 0 else 0.0
                              for index in self.indices])

    def proximal(self, target, initial, rho):
        if not len(self.indices):
            return np.zeros(0)

        def objective(quantity):
            energy = self.coefficients @ quantity
            deviation = quantity - target
            return float(self.linear * energy + self.curvature * energy ** 2 / 2 +
                         self.fees @ quantity + rho * (deviation @ deviation) / 2)

        def gradient(quantity):
            return (self.linear + self.curvature * (self.coefficients @ quantity)) * self.coefficients + self.fees + rho * (quantity - target)

        solution = minimize(objective, initial, jac=gradient,
            bounds=Bounds(np.zeros(len(target)), self.upper),
            constraints=[LinearConstraint(self.coefficients[None, :], 0, self.order.energy_mwh)],
            method='SLSQP', options={'maxiter': 500, 'ftol': 1e-10})
        if not solution.success:
            raise RuntimeError(f'Local proximal solve failed for {self.order.order_id}: {solution.message}')
        return solution.x


def solve_consensus(model, rho=1.0, curvature=0.05, absolute_tolerance=1e-5,
                    relative_tolerance=1e-4, max_iterations=3000, relaxation=1.0,
                    adaptive_rho=True, adapt_interval=25, residual_ratio=10.0,
                    rho_scale=2.0):
    if min(rho, absolute_tolerance, relative_tolerance) <= 0 or curvature < 0:
        raise ValueError('Invalid penalty, curvature, or tolerances')
    if not 0 < relaxation < 2 or max_iterations < 1 or adapt_interval < 1:
        raise ValueError('Invalid relaxation or iteration settings')
    if residual_ratio <= 1 or rho_scale <= 1:
        raise ValueError('Residual balancing factors must exceed one')
    count = len(model.edges)
    if not count:
        return np.zeros(0), {'converged': True, 'iterations': 0, 'history': []}
    participants = [ParticipantProblem(model, index, curvature) for index in range(len(model.orders))]
    consensus = np.zeros(count)
    local = np.zeros((2, count))
    scaled_dual = np.zeros_like(local)
    history = []
    converged = False
    for iteration in range(max_iterations):
        for participant in participants:
            selected = participant.indices
            local[participant.side, selected] = participant.proximal(
                consensus[selected] - scaled_dual[participant.side, selected],
                local[participant.side, selected], rho)
        previous = consensus.copy()
        relaxed = relaxation * local + (1 - relaxation) * previous[None, :]
        consensus = model.project(np.mean(relaxed + scaled_dual, axis=0))
        scaled_dual += relaxed - consensus[None, :]
        primal = float(np.linalg.norm(local - consensus[None, :]))
        dual = float(rho * np.sqrt(2) * np.linalg.norm(consensus - previous))
        primal_limit = float(np.sqrt(2 * count) * absolute_tolerance + relative_tolerance *
                             max(np.linalg.norm(local), np.sqrt(2) * np.linalg.norm(consensus)))
        dual_limit = float(np.sqrt(2 * count) * absolute_tolerance +
                           relative_tolerance * rho * np.linalg.norm(scaled_dual))
        energies = model.incidence @ consensus
        objective = float(-model.value @ consensus + curvature * (energies @ energies) / 2)
        violation = float(np.max(model.matrix @ consensus - model.limits, initial=0))
        history.append({'iteration': iteration + 1, 'primal_residual': primal,
            'dual_residual': dual, 'primal_tolerance': primal_limit, 'dual_tolerance': dual_limit,
            'constraint_violation': violation, 'objective': objective, 'rho': rho})
        if primal <= primal_limit and dual <= dual_limit and violation <= absolute_tolerance:
            converged = True
            break
        if adaptive_rho and (iteration + 1) % adapt_interval == 0:
            previous_rho = rho
            if primal > residual_ratio * dual:
                rho = min(rho * rho_scale, 1e8)
            elif dual > residual_ratio * primal:
                rho = max(rho / rho_scale, 1e-8)
            scaled_dual *= previous_rho / rho
    return consensus, {'converged': converged, 'iterations': len(history),
        'history': history, 'primal_residual': primal, 'dual_residual': dual,
        'participant_dispatch': {order.order_id: float(energies[index])
                                 for index, order in enumerate(model.orders)},
        'rho_final': rho, 'curvature': curvature, 'relaxation': relaxation,
        'scaled_duals': scaled_dual.tolist(), 'local_copies': local.tolist()}
