import numpy as np


def solve_ocpf(active_demand, reactive_demand, feeder_incidence, path_matrix,
               resistance, reactance, parent_nodes, reference_voltage=1.0,
               tolerance=1e-9, max_iterations=500):
    """Equations (25)-(30), using consistent per-unit data on a radial network.

    Caller supplies topology matrices and validates their radial interpretation.
    Failure to converge is an error, never a successful feasibility certificate.
    """
    active = np.asarray(active_demand, dtype=float)
    reactive = np.asarray(reactive_demand, dtype=float)
    feeder = np.asarray(feeder_incidence, dtype=float)
    paths = np.asarray(path_matrix, dtype=float)
    resistance = np.asarray(resistance, dtype=float)
    reactance = np.asarray(reactance, dtype=float)
    voltage = np.full(active.shape, reference_voltage, dtype=float)
    if active.shape != reactive.shape or feeder.shape[1] != active.size:
        raise ValueError('Inconsistent node dimensions')
    for iteration in range(max_iterations):
        auxiliary_active = feeder @ (active / voltage)
        auxiliary_reactive = feeder @ (reactive / voltage)
        updated = reference_voltage - paths @ (resistance * auxiliary_active + reactance * auxiliary_reactive)
        if not np.all(np.isfinite(updated)) or np.any(updated <= 0):
            raise RuntimeError('OC-PF reached a nonphysical voltage')
        if np.max(np.abs(updated - voltage)) < tolerance:
            voltage = updated
            auxiliary_active = feeder @ (active / voltage)
            auxiliary_reactive = feeder @ (reactive / voltage)
            parents = np.asarray(parent_nodes, dtype=int)
            parent_voltage = np.where(parents < 0, reference_voltage, voltage[np.maximum(parents, 0)])
            return {'voltage_pu': voltage, 'active_flow_pu': auxiliary_active * parent_voltage,
                    'reactive_flow_pu': auxiliary_reactive * parent_voltage,
                    'loss_pu': float(np.sum(active * (reference_voltage / voltage - 1))),
                    'iterations': iteration + 1}
        voltage = updated
    raise RuntimeError('OC-PF did not converge')
