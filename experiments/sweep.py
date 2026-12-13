import argparse
from pathlib import Path
from common.data import synthetic_case
from experiments.run import run_case, METHODS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seeds', type=int, nargs='+', default=[7, 42, 2026])
    parser.add_argument('--users', type=int, default=48)
    parser.add_argument('--slots', type=int, default=4)
    parser.add_argument('--regions', type=int, default=4)
    parser.add_argument('--output', type=Path, default=Path('results/runs/sweep'))
    arguments = parser.parse_args()
    for scenario in ['normal', 'edr', 'dl', 'gc', 'rca']:
        for seed in arguments.seeds:
            case = synthetic_case(arguments.users, arguments.regions, arguments.slots, seed, scenario)
            run_case(*case, list(METHODS), arguments.output / f'{scenario}-{seed}', seed,
                     {'kind': 'synthetic', 'scenario': scenario, 'not_pypsa_eur': True})
            print(f'Completed {scenario}, seed {seed}', flush=True)


if __name__ == '__main__':
    main()
