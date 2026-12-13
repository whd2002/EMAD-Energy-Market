from dataclasses import dataclass
import numpy as np


@dataclass
class GridQuote:
    feasible: bool
    injected_mwh: float
    delivered_mwh: float
    flow_mw: np.ndarray
    voltage_pu: np.ndarray
    reason: str = ''


class SensitivityGrid:
    """Signed DC PTDF screening plus optional voltage sensitivities and I²R losses.

    This is an explicitly approximate backend, not the paper's OC-PF validation.
    All branches are checked simultaneously, including meshed-network loop flows.
    """

    def __init__(self, nodes, branches, slot_hours=1.0, base_mva=1000.0,
                 voltage_sensitivity=None, voltage_min=0.9, voltage_max=1.1):
        self.nodes = list(nodes)
        self.index = {name: position for position, name in enumerate(self.nodes)}
        if len(self.index) != len(self.nodes) or len(self.nodes) < 2:
            raise ValueError('At least two unique grid nodes are required')
        if slot_hours <= 0 or base_mva <= 0:
            raise ValueError('slot_hours and base_mva must be positive')
        self.slot_hours = slot_hours
        self.base_mva = base_mva
        incidence = np.zeros((len(branches), len(nodes)))
        resistance, reactance, capacity = [], [], []
        for position, branch in enumerate(branches):
            incidence[position, self.index[branch['source']]] = 1
            incidence[position, self.index[branch['target']]] = -1
            resistance.append(branch['r_pu'])
            reactance.append(branch['x_pu'])
            capacity.append(branch['capacity_mw'])
        self.resistance = np.asarray(resistance, dtype=float)
        reactance = np.asarray(reactance, dtype=float)
        self.capacity = np.asarray(capacity, dtype=float)
        if np.any(reactance <= 0) or np.any(self.resistance < 0) or np.any(self.capacity <= 0):
            raise ValueError('Invalid branch resistance, reactance, or capacity')
        laplacian = incidence.T @ (incidence / reactance[:, None])
        if np.linalg.matrix_rank(laplacian[1:, 1:]) != len(nodes) - 1:
            raise ValueError('Grid must be connected')
        self.ptdf = np.zeros_like(incidence)
        self.ptdf[:, 1:] = (incidence[:, 1:] / reactance[:, None]) @ np.linalg.inv(laplacian[1:, 1:])
        self.voltage_sensitivity = np.zeros((len(nodes), len(nodes))) if voltage_sensitivity is None else np.asarray(voltage_sensitivity, dtype=float)
        if self.voltage_sensitivity.shape != (len(nodes), len(nodes)):
            raise ValueError('voltage_sensitivity must have shape (nodes, nodes)')
        self.voltage_min = voltage_min
        self.voltage_max = voltage_max
        self.reset()

    def reset(self):
        self.injection = np.zeros(len(self.nodes))
        self.flow = np.zeros(len(self.capacity))
        self.voltage = np.ones(len(self.nodes))

    def quote(self, source, target, delivered_mwh):
        if delivered_mwh <= 0:
            raise ValueError('Trade energy must be positive')
        delta = np.zeros(len(self.nodes))
        power = delivered_mwh / self.slot_hours
        delta[self.index[source]] += power
        delta[self.index[target]] -= power
        delta_flow = self.ptdf @ delta
        incremental_loss = np.sum(self.resistance * ((self.flow + delta_flow) ** 2 - self.flow ** 2)) / self.base_mva
        loss_mwh = max(0.0, float(incremental_loss)) * self.slot_hours
        flow = self.flow + delta_flow
        voltage = np.ones(len(self.nodes)) + self.voltage_sensitivity @ (self.injection + delta)
        feasible = bool(np.all(np.abs(flow) <= self.capacity + 1e-9) and np.all(voltage >= self.voltage_min) and np.all(voltage <= self.voltage_max))
        return GridQuote(feasible, delivered_mwh + loss_mwh, delivered_mwh, flow, voltage, '' if feasible else 'thermal_or_voltage_limit')

    def commit(self, quote, source, target):
        if not quote.feasible:
            raise ValueError('Cannot commit an infeasible grid quote')
        power = quote.delivered_mwh / self.slot_hours
        self.injection[self.index[source]] += power
        self.injection[self.index[target]] -= power
        self.flow = quote.flow_mw.copy()
        self.voltage = quote.voltage_pu.copy()
