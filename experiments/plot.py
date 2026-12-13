"""Optional manuscript-figure entry point; no work is performed on import."""

import argparse
import importlib


def main():
    parser = argparse.ArgumentParser(description='Choose a manuscript figure implementation; no synthetic fallback')
    parser.add_argument('--figure', type=int, choices=range(5, 11), required=True)
    arguments, remaining = parser.parse_known_args()
    module = importlib.import_module(f'experiments.figures.figure{arguments.figure:02d}')
    module.main(remaining)


if __name__ == '__main__':
    main()
