"""Figure 10(a-d): stress-price trajectories and late-period insets. Unrun."""

from .common import SCENARIOS, parser_for, pyplot, read_table, normalization
from .common import draw_trajectories, export_figure


def build_figure(directory):
    frame = read_table(directory, 'stress_prices.csv',
                       ['scenario', 'method', 'replicate', 'trade_fraction', 'price'], ['trade_fraction', 'price'])
    references = normalization(directory, [f'{scenario.lower()}_price' for scenario in SCENARIOS])
    plotting = pyplot()
    figure, axes = plotting.subplots(1, 4, figsize=(18, 4.5), constrained_layout=True)
    for axis, scenario, panel in zip(axes, SCENARIOS, ['a', 'b', 'c', 'd']):
        subset = frame.loc[frame['scenario'] == scenario]
        draw_trajectories(axis, subset, references[f'{scenario.lower()}_price'],
                          f'({panel}) Energy Price of {scenario}', inset=True)
    return figure


def main(argv=None):
    arguments = parser_for(10).parse_args(argv)
    figure = build_figure(arguments.data)
    export_figure(figure, arguments.output, 10, arguments.data)
    pyplot().close(figure)


if __name__ == '__main__':
    main()
