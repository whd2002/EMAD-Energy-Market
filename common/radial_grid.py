"""Radial OC-PF backend with per-trade voltage, thermal, and loss updates."""

from copy import deepcopy
import numpy as np
from .grid import GridQuote
from .ocpf import solve_ocpf


class RadialOCPFGrid:
    def __init__(self, nodes, branches, slack=None, base_mva=1000.0, slot_hours=1.0,
                 active_demand_mw=None, reactive_demand_mvar=None,
                 voltage_min=0.9, voltage_max=1.1, tolerance=1e-8, max_iterations=500):
        self.nodes = list(nodes)
        self.index = {node: position for position, node in enumerate(nodes)}
        self.slack = slack or nodes[0]
        self.base_mva, self.slot_hours = base_mva, slot_hours
        self.voltage_min, self.voltage_max = voltage_min, voltage_max
        self.tolerance, self.max_iterations = tolerance, max_iterations
        if len(branches) != len(nodes) - 1 or len(self.index) != len(nodes):
            raise ValueError('OC-PF backend requires a radial tree with unique nodes')
        if base_mva <= 0 or slot_hours <= 0:
            raise ValueError('Power base and interval duration must be positive')
        self.branches = deepcopy(branches)
        self.capacity = np.array([branch['capacity_mw'] for branch in branches], dtype=float)
        self.resistance = np.array([branch['r_pu'] for branch in branches], dtype=float)
        self.reactance = np.array([branch['x_pu'] for branch in branches], dtype=float)
        self.parent = {}
        for branch_index, branch in enumerate(branches):
            child = branch['target']
            if child in self.parent or child == self.slack:
                raise ValueError('Branches must be oriented away from the root')
            self.parent[child] = (branch['source'], branch_index)
        self.feeder = np.zeros((len(branches), len(nodes)))
        for node in nodes:
            cursor, visited = node, set()
            while cursor != self.slack:
                if cursor in visited or cursor not in self.parent:
                    raise ValueError('Grid must be a connected directed tree')
                visited.add(cursor)
                parent, branch_index = self.parent[cursor]
                self.feeder[branch_index, self.index[node]] = 1
                cursor = parent
        self.paths = self.feeder.T
        self.parent_indices = np.array([self.index[branch['source']] for branch in branches])
        self.base_active = np.zeros(len(nodes)) if active_demand_mw is None else np.asarray(active_demand_mw, dtype=float)
        self.base_reactive = np.zeros(len(nodes)) if reactive_demand_mvar is None else np.asarray(reactive_demand_mvar, dtype=float)
        self.reset()

    def solve(self, active):
        result = solve_ocpf(active / self.base_mva, self.reactive / self.base_mva,
            self.feeder, self.paths, self.resistance, self.reactance, self.parent_indices,
            tolerance=self.tolerance, max_iterations=self.max_iterations)
        return {'voltage': result['voltage_pu'], 'flow': result['active_flow_pu'] * self.base_mva,
                'reactive_flow': result['reactive_flow_pu'] * self.base_mva,
                'loss': result['loss_pu'] * self.base_mva, 'iterations': result['iterations']}

    def reset(self):
        self.active = self.base_active.copy()
        self.reactive = self.base_reactive.copy()
        state = self.solve(self.active)
        self.flow, self.voltage, self.loss = state['flow'], state['voltage'], state['loss']
        self.version = 0
        if not self.feasible(state):
            raise ValueError('Initial radial-network state is infeasible')

    def feasible(self, state):
        apparent = np.hypot(state['flow'], state['reactive_flow'])
        return bool(np.all(apparent <= self.capacity + self.tolerance)
                    and np.all(state['voltage'] >= self.voltage_min)
                    and np.all(state['voltage'] <= self.voltage_max))

    def quote(self, source, target, delivered_mwh):
        if delivered_mwh <= 0 or not np.isfinite(delivered_mwh):
            raise ValueError('Delivered energy must be finite and positive')
        loss_energy = 0.0
        state = None
        for iteration in range(60):
            active = self.active.copy()
            active[self.index[source]] -= (delivered_mwh + loss_energy) / self.slot_hours
            active[self.index[target]] += delivered_mwh / self.slot_hours
            try:
                state = self.solve(active)
            except RuntimeError:
                return GridQuote(False, delivered_mwh + loss_energy, delivered_mwh,
                                 self.flow.copy(), self.voltage.copy(), 'ocpf_nonconvergence')
            updated = max(0.0, state['loss'] - self.loss) * self.slot_hours
            if abs(updated - loss_energy) <= self.tolerance:
                break
            loss_energy = 0.5 * (updated + loss_energy)
        else:
            return GridQuote(False, delivered_mwh + loss_energy, delivered_mwh,
                             state['flow'], state['voltage'], 'loss_allocation_nonconvergence')
        quote = GridQuote(self.feasible(state), delivered_mwh + loss_energy, delivered_mwh,
                          state['flow'], state['voltage'], '')
        quote.backend_state = {'version': self.version, 'active': active, 'loss': state['loss'],
                               'source': source, 'target': target}
        if not quote.feasible:
            quote.reason = 'radial_voltage_or_apparent_power_limit'
        return quote

    def commit(self, quote, source, target):
        state = getattr(quote, 'backend_state', None)
        if not quote.feasible or state is None or state['version'] != self.version:
            raise ValueError('Quote is infeasible or stale')
        if (state['source'], state['target']) != (source, target):
            raise ValueError('Quote endpoints differ from committed endpoints')
        self.active = state['active'].copy()
        self.flow, self.voltage, self.loss = quote.flow_mw.copy(), quote.voltage_pu.copy(), state['loss']
        self.version += 1
