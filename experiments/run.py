import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import importlib
import json
from pathlib import Path
import platform
import time
import pandas as pd
from common.data import synthetic_case, load_case, build_grid
from common.metrics import evaluate


METHODS = {'EMAD': 'emad.market', 'ODB': 'baselines.odb.market', 'OA': 'baselines.oa.market',
           'DPN': 'baselines.dpn.market', 'DA': 'baselines.da.market', 'ADMM': 'baselines.admm.market'}


def run_case(orders, nodes, branches, tariffs, methods, output, seed, provenance, liquidity=2000.0,
             grid_config=None, method_configs=None):
    grid_config = dict(grid_config or {})
    method_configs = dict(method_configs or {})
    unknown = set(method_configs) - set(METHODS)
    if unknown:
        raise ValueError(f'Unknown configured methods: {sorted(unknown)}')
    output = Path(output)
    if (output / 'manifest.json').exists():
        raise FileExistsError('Choose a new output directory to preserve existing run provenance')
    output.mkdir(parents=True, exist_ok=True)
    order_records = [asdict(order) for order in orders]
    input_payload = {'orders': order_records, 'nodes': nodes, 'branches': branches, 'tariffs': tariffs}
    digest = hashlib.sha256(json.dumps(input_payload, sort_keys=True).encode()).hexdigest()
    manifest = {'created_utc': datetime.now(timezone.utc).isoformat(), 'seed': seed,
                'input_sha256': digest, 'data_provenance': provenance,
                'paper_reproduction': False, 'python': platform.python_version(),
                'platform': platform.platform(), 'methods': methods,
                'energy_unit': 'MWh', 'price_unit': 'currency/MWh', 'liquidity_per_region_mwh': liquidity,
                'grid_backend': grid_config.get('backend', 'dc'),
                'grid_configuration': grid_config, 'method_configurations': method_configs,
                'model_scope': 'See docs/ALGORITHM_IMPLEMENTATION.md; no real-grid certificate',
                'completion_denominator': 'delivered + unmet buyer demand + unsold seller supply',
                'slot_hours': grid_config.get('slot_hours', 1.0),
                'default_amm_fee_rate': 0.003}
    (output / 'inputs.json').write_text(json.dumps(input_payload, indent=2), encoding='utf-8')
    metrics, all_trades, diagnostics = [], [], []
    for slot in sorted({order.slot for order in orders}):
        slot_orders = [order for order in orders if order.slot == slot]
        for method in methods:
            grid = build_grid(nodes, branches, **grid_config)
            clear = importlib.import_module(METHODS[method]).clear
            started = time.perf_counter()
            configuration = {'liquidity_per_region': liquidity, **method_configs.get(method, {})}
            result = clear(slot_orders, grid, tariffs, **configuration)
            elapsed = time.perf_counter() - started
            metrics.append({'slot': slot, 'runtime_seconds': elapsed, **evaluate(result, slot_orders, tariffs)})
            all_trades.extend({'slot': slot, 'method': method, **asdict(trade)} for trade in result.trades)
            diagnostics.append({'slot': slot, 'method': method, 'diagnostics': result.diagnostics, 'settlement': result.settlement})
    frame = pd.DataFrame(metrics)
    frame.to_csv(output / 'metrics.csv', index=False)
    pd.DataFrame(all_trades).to_csv(output / 'trades.csv', index=False)
    (output / 'diagnostics.json').write_text(json.dumps(diagnostics, indent=2), encoding='utf-8')
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return frame


def main():
    parser = argparse.ArgumentParser(description='EMAD research benchmark; synthetic runs are not paper reproduction')
    parser.add_argument('--data', type=Path)
    parser.add_argument('--users', type=int, default=48)
    parser.add_argument('--regions', type=int, default=4)
    parser.add_argument('--slots', type=int, default=4)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--liquidity', type=float, default=2000)
    parser.add_argument('--config', type=Path, help='JSON with grid and methods configuration objects')
    parser.add_argument('--scenario', choices=['normal', 'edr', 'dl', 'gc', 'rca'], default='normal')
    parser.add_argument('--methods', nargs='+', choices=list(METHODS), default=list(METHODS))
    parser.add_argument('--output', type=Path, default=Path('results/runs/demo'))
    arguments = parser.parse_args()
    if arguments.data:
        if arguments.scenario != 'normal':
            parser.error('Stress transformations apply to synthetic data; transform real inputs explicitly')
        case = load_case(arguments.data)
        provenance = {'kind': 'user_supplied', 'path': str(arguments.data)}
    else:
        case = synthetic_case(arguments.users, arguments.regions, arguments.slots, arguments.seed, arguments.scenario)
        provenance = {'kind': 'synthetic', 'scenario': arguments.scenario, 'not_pypsa_eur': True}
    configuration = json.loads(arguments.config.read_text(encoding='utf-8')) if arguments.config else {}
    unexpected = set(configuration) - {'grid', 'methods'}
    if unexpected:
        parser.error(f'Unknown configuration sections: {sorted(unexpected)}')
    frame = run_case(*case, arguments.methods, arguments.output, arguments.seed, provenance,
                     arguments.liquidity, configuration.get('grid'), configuration.get('methods'))
    print(frame.groupby('method')[['completion_rate', 'buyer_fill_rate', 'runtime_seconds']].mean().to_string())
    print(f'Run artifacts: {arguments.output.resolve()}')


if __name__ == '__main__':
    main()
