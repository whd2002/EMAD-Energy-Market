import argparse
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('run', type=Path)
    arguments = parser.parse_args()
    frame = pd.read_csv(arguments.run / 'metrics.csv')
    means = frame.groupby('method').mean(numeric_only=True)
    figure, axes = plt.subplots(1, 3, figsize=(14, 4), constrained_layout=True)
    for axis, column, title in zip(axes, ['completion_rate', 'buyer_utility', 'runtime_seconds'],
                                  ['Energy completion rate', 'Buyer utility (currency)', 'Runtime per slot (s)']):
        means[column].plot.bar(ax=axis, color='#1d8a99', rot=0)
        axis.set_title(title)
        axis.set_xlabel('')
        axis.spines[['top', 'right']].set_visible(False)
    figure.suptitle('Local benchmark outputs - not manuscript reproduction', fontsize=14)
    figure.savefig(arguments.run / 'benchmark.png', dpi=180)
    plt.close(figure)


if __name__ == '__main__':
    main()
