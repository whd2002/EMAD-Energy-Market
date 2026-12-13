"""Unbalanced radial three-phase load flow with full branch impedance matrices.

This is a physical feasibility backend, not an investment-design optimizer.
The model uses constant-power phase loads and assumes a fixed neutral reference.
"""

from copy import deepcopy
import numpy as np
from .grid import GridQuote


class ThreePhaseGrid:
    def __init__(self, nodes, branches, slack=None, phase_weights=None, loads_mva=None,
                 per_phase_base_mva=1.0, slot_hours=1.0, voltage_min=0.9,
                 voltage_max=1.1, tolerance=1e-8, max_iterations=300):
        self.nodes = list(nodes)
        self.index = {node: position for position, node in enumerate(nodes)}
        self.slack = slack or nodes[0]
        self.base_mva, self.slot_hours = per_phase_base_mva, slot_hours
        self.voltage_min, self.voltage_max = voltage_min, voltage_max
        self.tolerance, self.max_iterations = tolerance, max_iterations
        if len(branches) != len(nodes) - 1 or self.base_mva <= 0 or slot_hours <= 0:
            raise ValueError('Three-phase backend requires a radial tree and positive bases')
        self.parent = {}
        self.children = {node: [] for node in nodes}
        self.branches = deepcopy(branches)
        for position, branch in enumerate(branches):
            source, target = branch['source'], branch['target']
            if target == self.slack or target in self.parent:
                raise ValueError('Branch orientation must define a radial tree')
            self.parent[target] = (source, position)
            self.children[source].append(target)
        self.traversal = []
        queue = [self.slack]
        while queue:
            node = queue.pop(0)
            if node in self.traversal:
                raise ValueError('Cycle detected')
            self.traversal.append(node)
            queue.extend(self.children[node])
        if len(self.traversal) != len(nodes):
            raise ValueError('The network is disconnected')
        self.impedances = np.array([np.asarray(branch['z_pu'], dtype=complex) for branch in branches])
        if self.impedances.shape != (len(branches), 3, 3):
            raise ValueError('Each branch needs a complex 3x3 phase impedance matrix')
        self.current_limits = np.array([np.broadcast_to(branch['current_limit_pu'], (3,)) for branch in branches])
        if np.any(self.current_limits <= 0):
            raise ValueError('Per-phase current limits must be positive')
        self.capacity = self.current_limits * self.base_mva * voltage_max
        self.phase_weights = {}
        for node in nodes:
            weights = np.asarray((phase_weights or {}).get(node, [1/3, 1/3, 1/3]), dtype=float)
            if weights.shape != (3,) or np.any(weights < 0) or not np.isclose(weights.sum(), 1):
                raise ValueError('Phase weights must be a nonnegative length-3 probability vector')
            self.phase_weights[node] = weights
        self.base_loads = np.zeros((len(nodes), 3), dtype=complex) if loads_mva is None else np.asarray(loads_mva, dtype=complex)
        if self.base_loads.shape != (len(nodes), 3):
            raise ValueError('loads_mva must have shape (nodes, 3)')
        self.slack_voltage = np.exp(1j * np.array([0, -2*np.pi/3, 2*np.pi/3]))
        self.reset()

    def solve(self, loads):
        voltage = np.tile(self.slack_voltage, (len(self.nodes), 1))
        currents = np.zeros((len(self.branches), 3), dtype=complex)
        for iteration in range(self.max_iterations):
            if np.any(np.abs(voltage) < 0.1):
                raise RuntimeError('Voltage collapse during three-phase iteration')
            injection = np.conj((loads / self.base_mva) / voltage)
            for node in reversed(self.traversal[1:]):
                parent, branch_index = self.parent[node]
                current = injection[self.index[node]].copy()
                for child in self.children[node]:
                    current += currents[self.parent[child][1]]
                currents[branch_index] = current
            updated = voltage.copy()
            updated[self.index[self.slack]] = self.slack_voltage
            for node in self.traversal[1:]:
                parent, branch_index = self.parent[node]
                updated[self.index[node]] = updated[self.index[parent]] - self.impedances[branch_index] @ currents[branch_index]
            residual = float(np.max(np.abs(updated - voltage)))
            voltage = 0.5 * voltage + 0.5 * updated
            if residual <= self.tolerance:
                voltage = updated
                break
        else:
            raise RuntimeError('Three-phase load flow did not converge')
        flows = np.array([voltage[self.index[branch['source']]] * np.conj(currents[position]) * self.base_mva
                          for position, branch in enumerate(self.branches)])
        loss = sum(float(np.real(np.vdot(current, impedance @ current))) * self.base_mva
                   for current, impedance in zip(currents, self.impedances))
        return {'voltage': voltage, 'current': currents, 'flow': flows,
                'loss': max(0.0, loss), 'iterations': iteration + 1}

    def reset(self):
        self.loads = self.base_loads.copy()
        state = self.solve(self.loads)
        self.voltage = np.abs(state['voltage'])
        self.flow = np.abs(state['flow'])
        self.loss, self.version = state['loss'], 0
        if not self.feasible(state):
            raise ValueError('Initial three-phase network violates operating limits')

    def feasible(self, state):
        magnitudes = np.abs(state['voltage'])
        return bool(np.all(magnitudes >= self.voltage_min) and np.all(magnitudes <= self.voltage_max)
                    and np.all(np.abs(state['current']) <= self.current_limits + self.tolerance))

    def quote(self, source, target, delivered_mwh):
        if delivered_mwh <= 0 or not np.isfinite(delivered_mwh):
            raise ValueError('Delivered energy must be finite and positive')
        loss_energy = 0.0
        for iteration in range(60):
            loads = self.loads.copy()
            loads[self.index[source]] -= self.phase_weights[source] * (delivered_mwh + loss_energy) / self.slot_hours
            loads[self.index[target]] += self.phase_weights[target] * delivered_mwh / self.slot_hours
            try:
                state = self.solve(loads)
            except RuntimeError:
                return GridQuote(False, delivered_mwh + loss_energy, delivered_mwh,
                                 self.flow.copy(), self.voltage.copy(), 'three_phase_nonconvergence')
            updated = max(0.0, state['loss'] - self.loss) * self.slot_hours
            if abs(updated - loss_energy) <= self.tolerance:
                break
            loss_energy = (updated + loss_energy) / 2
        else:
            return GridQuote(False, delivered_mwh + loss_energy, delivered_mwh,
                             np.abs(state['flow']), np.abs(state['voltage']), 'loss_allocation_nonconvergence')
        quote = GridQuote(self.feasible(state), delivered_mwh + loss_energy, delivered_mwh,
                          np.abs(state['flow']), np.abs(state['voltage']),
                          '' if self.feasible(state) else 'phase_voltage_or_current_limit')
        quote.backend_state = {'version': self.version, 'source': source, 'target': target,
                               'loads': loads, 'state': state}
        return quote

    def commit(self, quote, source, target):
        metadata = getattr(quote, 'backend_state', None)
        if not quote.feasible or metadata is None or metadata['version'] != self.version:
            raise ValueError('Three-phase quote is infeasible or stale')
        if (source, target) != (metadata['source'], metadata['target']):
            raise ValueError('Quote endpoints changed')
        self.loads = metadata['loads'].copy()
        self.voltage, self.flow = quote.voltage_pu.copy(), quote.flow_mw.copy()
        self.loss = metadata['state']['loss']
        self.version += 1
