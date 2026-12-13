import json
from pathlib import Path
import numpy as np
import pandas as pd
from common.types import Order
from common.grid import SensitivityGrid


def synthetic_case(users=48, regions=4, slots=4, seed=42, scenario='normal'):
    if users < 2 or not 2 <= regions <= users or slots < 1:
        raise ValueError('Require users >= regions >= 2 and slots >= 1')
    generator = np.random.default_rng(seed)
    nodes = [f'R{region}' for region in range(regions)]
    branches = [{'source': nodes[region], 'target': nodes[(region + 1) % regions],
                 'r_pu': 0.005, 'x_pu': 0.1, 'capacity_mw': 1250.0} for region in range(regions)]
    tariffs = {node: (30.0 + region % 3, 100.0 + region % 5) for region, node in enumerate(nodes)}
    scales = {'normal': (1, 1), 'edr': (2, 1), 'dl': (0.5, 1), 'gc': (1, 0.5), 'rca': (1, 2)}
    if scenario not in scales:
        raise ValueError('Unknown stress scenario')
    demand_scale, supply_scale = scales[scenario]
    producer_count = round(users * 192 / 512)
    consumer_count = round(users * 160 / 512)
    orders = []
    for slot in range(slots):
        arrivals = generator.permutation(users)
        for participant in range(users):
            if participant < producer_count:
                side = 'sell'
            elif participant < producer_count + consumer_count:
                side = 'buy'
            else:
                side = 'buy' if generator.random() < 0.5 else 'sell'
            region = nodes[participant % regions]
            mean, deviation = (286, 118) if side == 'buy' else (273, 129)
            quantity = max(1.0, float(generator.normal(mean, deviation)))
            if region == nodes[0]:
                quantity *= demand_scale if side == 'buy' else supply_scale
            lower, upper = tariffs[region]
            limit = float(generator.uniform(70, upper)) if side == 'buy' else float(generator.uniform(lower, 50))
            orders.append(Order(f'{slot}-{participant}', f'user-{participant}', slot, side, region,
                                region, quantity, limit, int(arrivals[participant])))
    return orders, nodes, branches, tariffs


def load_case(directory):
    directory = Path(directory)
    frame = pd.read_csv(directory / 'orders.csv', dtype={'order_id': str, 'user_id': str, 'region': str, 'node': str})
    orders = [Order(**record) for record in frame.to_dict('records')]
    if len({order.order_id for order in orders}) != len(orders):
        raise ValueError('order_id must be globally unique')
    network = json.loads((directory / 'network.json').read_text(encoding='utf-8'))
    tariffs = json.loads((directory / 'tariffs.json').read_text(encoding='utf-8'))
    for order in orders:
        if order.region not in tariffs or order.node not in network['nodes']:
            raise ValueError('Order refers to an unknown region or grid node')
    return orders, network['nodes'], network['branches'], tariffs


def build_grid(nodes, branches, backend='dc', **parameters):
    if backend == 'dc':
        return SensitivityGrid(nodes, branches, **parameters)
    if backend == 'radial_ocpf':
        from common.radial_grid import RadialOCPFGrid
        return RadialOCPFGrid(nodes, branches, **parameters)
    if backend == 'three_phase':
        from common.three_phase import ThreePhaseGrid
        return ThreePhaseGrid(nodes, branches, **parameters)
    raise ValueError('Unknown physical-network backend')
