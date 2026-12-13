"""Figure 9(a-d): EDR, DL, GC, and RCA performance. Not executed/tested."""

import numpy as np
from .common import METHODS, SCENARIOS, parser_for, pyplot, read_table, normalization
from .common import require_methods, tidy_axis, export_figure


def build_figure(directory):
    frame = read_table(directory, 'stress_metrics.csv',
                       ['scenario', 'method', 'replicate', 'buyer_utility', 'seller_utility', 'cleared_mwh', 'grid_mwh'],
                       ['buyer_utility', 'seller_utility', 'cleared_mwh', 'grid_mwh'])
    references = normalization(directory, [f'{scenario.lower()}_{metric}' for scenario in SCENARIOS for metric in ['buyer_utility', 'seller_utility']])
    if (frame[['cleared_mwh', 'grid_mwh']] < 0).any().any():
        raise ValueError('Energy must be nonnegative')
    grouped = frame.groupby(['scenario', 'method', 'replicate'])[['buyer_utility', 'seller_utility', 'cleared_mwh', 'grid_mwh']].sum()
    denominator = grouped['cleared_mwh'] + grouped['grid_mwh']
    if (denominator <= 0).any():
        raise ValueError('Stress completion denominator must be positive')
    grouped['completion_rate'] = grouped['cleared_mwh'] / denominator
    means = grouped.groupby(['scenario', 'method']).mean()
    plotting = pyplot()
    figure, axes = plotting.subplots(1, 4, figsize=(18, 4.5), constrained_layout=True)
    locations = np.arange(len(METHODS))
    for axis, scenario, panel in zip(axes, SCENARIOS, ['a', 'b', 'c', 'd']):
        require_methods(frame.loc[frame['scenario'] == scenario])
        values = means.loc[scenario].reindex(METHODS)
        metrics = [values['buyer_utility'] / references[f'{scenario.lower()}_buyer_utility'],
                   values['completion_rate'], values['seller_utility'] / references[f'{scenario.lower()}_seller_utility']]
        for offset, series, label, color, hatch in zip([-1, 0, 1], metrics,
                ['Buyer Utility', 'Order Completion Rate', 'Seller Utility'],
                ['#df4b4b', '#71b4d8', '#779444'], ['///', 'xxx', '...']):
            bars = axis.bar(locations + offset * 0.25, series, width=0.25, label=label,
                            color=color, hatch=hatch, edgecolor='black', linewidth=0.5)
            axis.bar_label(bars, fmt='%.2f', fontsize=6, padding=2)
        axis.set_xticks(locations, METHODS, rotation=30)
        axis.legend(fontsize=6)
        tidy_axis(axis, f'({panel}) {scenario} Performance', 'Methods', 'Normalized Value / Rate')
    return figure


def main(argv=None):
    arguments = parser_for(9).parse_args(argv)
    figure = build_figure(arguments.data)
    export_figure(figure, arguments.output, 9, arguments.data)
    pyplot().close(figure)


if __name__ == '__main__':
    main()
