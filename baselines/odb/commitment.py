"""Multi-period unit-commitment MILP for a renewable/generation portfolio."""

from dataclasses import dataclass
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix
from common.types import Order


@dataclass(frozen=True)
class GenerationUnit:
    user_id: str
    region: str
    node: str
    minimum_mw: float
    maximum_mw: float
    marginal_cost: float
    no_load_cost: float = 0.0
    startup_cost: float = 0.0
    shutdown_cost: float = 0.0
    ramp_up_mw: float = 1e9
    ramp_down_mw: float = 1e9
    minimum_up_slots: int = 1
    minimum_down_slots: int = 1
    initially_on: bool = False
    initial_power_mw: float = 0.0
    initial_state_duration: int = 0


def schedule_portfolio(units, market_prices, sale_capacity_mwh, slot_hours=1.0,
                       availability=None, network_matrix=None, network_lower=None,
                       network_upper=None, time_limit=120.0, mip_gap=1e-6):
    units = [GenerationUnit(**unit) if isinstance(unit, dict) else unit for unit in units]
    prices = np.asarray(market_prices, dtype=float)
    limits = np.asarray(sale_capacity_mwh, dtype=float)
    periods, unit_count = len(prices), len(units)
    if not periods or not unit_count or slot_hours <= 0 or limits.shape != prices.shape:
        raise ValueError('Provide units, prices, capacities, and a positive slot duration')
    availability = np.ones((unit_count, periods)) if availability is None else np.asarray(availability)
    if availability.shape != (unit_count, periods) or np.any(availability < 0) or np.any(availability > 1):
        raise ValueError('Availability must have shape (units, slots) and lie in [0, 1]')
    block = unit_count * periods
    variable_count = 4 * block
    objective = np.zeros(variable_count)
    lower = np.zeros(variable_count)
    upper = np.ones(variable_count)
    integrality = np.ones(variable_count, dtype=int)
    integrality[:block] = 0
    rows, row_lower, row_upper = [], [], []

    def variable(kind, unit_index, period):
        return kind * block + unit_index * periods + period

    def constrain(coefficients, minimum=-np.inf, maximum=np.inf):
        rows.append(coefficients)
        row_lower.append(minimum)
        row_upper.append(maximum)

    for unit_index, unit in enumerate(units):
        if not 0 <= unit.minimum_mw <= unit.maximum_mw:
            raise ValueError('Invalid generation limits')
        if min(unit.minimum_up_slots, unit.minimum_down_slots) < 1:
            raise ValueError('Minimum operating durations must be positive integers')
        for period in range(periods):
            generation = variable(0, unit_index, period)
            online = variable(1, unit_index, period)
            startup = variable(2, unit_index, period)
            shutdown = variable(3, unit_index, period)
            available = unit.maximum_mw * availability[unit_index, period]
            upper[generation] = available
            objective[generation] = (unit.marginal_cost - prices[period]) * slot_hours
            objective[online] = unit.no_load_cost * slot_hours
            objective[startup], objective[shutdown] = unit.startup_cost, unit.shutdown_cost
            constrain({generation: 1, online: -available}, maximum=0)
            constrain({generation: -1, online: unit.minimum_mw}, maximum=0)
            transition = {online: 1, startup: -1, shutdown: 1}
            if period:
                transition[variable(1, unit_index, period - 1)] = -1
                constrain(transition, 0, 0)
                constrain({generation: 1, variable(0, unit_index, period - 1): -1,
                           variable(1, unit_index, period - 1): -unit.ramp_up_mw,
                           startup: -unit.maximum_mw}, maximum=0)
                constrain({variable(0, unit_index, period - 1): 1, generation: -1,
                           online: -unit.ramp_down_mw, shutdown: -unit.maximum_mw}, maximum=0)
            else:
                constrain(transition, int(unit.initially_on), int(unit.initially_on))
                constrain({generation: 1, startup: -unit.maximum_mw},
                          maximum=unit.initial_power_mw + unit.ramp_up_mw * int(unit.initially_on))
                constrain({generation: -1, online: -unit.ramp_down_mw, shutdown: -unit.maximum_mw},
                          maximum=-unit.initial_power_mw)
            constrain({startup: 1, shutdown: 1}, maximum=1)
            up = {variable(2, unit_index, previous): 1
                  for previous in range(max(0, period - unit.minimum_up_slots + 1), period + 1)}
            up[online] = -1
            constrain(up, maximum=0)
            down = {variable(3, unit_index, previous): 1
                    for previous in range(max(0, period - unit.minimum_down_slots + 1), period + 1)}
            down[online] = 1
            constrain(down, maximum=1)
            required = (unit.minimum_up_slots if unit.initially_on else unit.minimum_down_slots) - unit.initial_state_duration
            if period < max(0, required):
                lower[online] = upper[online] = int(unit.initially_on)
    for period in range(periods):
        constrain({variable(0, unit_index, period): slot_hours for unit_index in range(unit_count)},
                  maximum=float(limits[period]))
    if network_matrix is not None:
        network_matrix = np.asarray(network_matrix)
        lower_network, upper_network = np.asarray(network_lower), np.asarray(network_upper)
        if network_matrix.shape[1] != unit_count:
            raise ValueError('Network rows must map portfolio generation units')
        for period in range(periods):
            for row_index, coefficients in enumerate(network_matrix):
                constrain({variable(0, unit_index, period): float(coefficient)
                           for unit_index, coefficient in enumerate(coefficients)},
                          float(lower_network[period, row_index]), float(upper_network[period, row_index]))
    matrix = lil_matrix((len(rows), variable_count))
    for row_index, coefficients in enumerate(rows):
        for column, coefficient in coefficients.items():
            matrix[row_index, column] = coefficient
    solution = milp(objective, integrality=integrality, bounds=Bounds(lower, upper),
                    constraints=LinearConstraint(matrix.tocsc(), row_lower, row_upper),
                    options={'time_limit': time_limit, 'mip_rel_gap': mip_gap})
    if not solution.success:
        raise RuntimeError(f'Unit-commitment MILP failed: {solution.message}')
    generation = solution.x[:block].reshape(unit_count, periods)
    online = solution.x[block:2*block].reshape(unit_count, periods)
    orders = []
    for unit_index, unit in enumerate(units):
        for period in range(periods):
            energy = float(generation[unit_index, period] * slot_hours)
            if energy > 1e-8:
                orders.append(Order(f'portfolio-{unit_index}-{period}', unit.user_id, period,
                    'sell', unit.region, unit.node, energy, max(1e-8, unit.marginal_cost), unit_index))
    return {'orders': orders, 'generation_mw': generation.tolist(), 'online': online.tolist(),
            'objective_cost_minus_revenue': float(solution.fun),
            'solver_message': solution.message,
            'horizon_boundary_policy': 'minimum_on_off_obligations_truncated_at_end'}
