"""Figure 8(a-b): observed manipulation capital and supply-demand price traces.

No attack cost is fabricated from pool sizes or inserted as a paper constant.
The input must contain measured attack costs from the selected attack protocol.
"""

import numpy as np
from .common import COLORS, HATCHES, parser_for, pyplot, read_table, normalization
from .common import require_methods, grouped_summary, draw_trajectories, tidy_axis, export_figure


ATTACK_METHODS = ['EMAD', 'DPN', 'ODB', 'DA', 'ADMM']
TARGETS = [0.4, 0.6, 0.8, 1.2, 1.4, 1.6]


def build_figure(directory, break_low=1.0, break_high=1000.0):
    if not 0 < break_low < break_high:
        raise ValueError('Cost-axis break must satisfy 0 < low < high')
    costs = read_table(directory, 'manipulation_costs.csv', ['method', 'target_multiplier', 'replicate', 'capital_cost'], ['target_multiplier', 'capital_cost'])
    prices = read_table(directory, 'response_prices.csv', ['method', 'replicate', 'trade_fraction', 'price'], ['trade_fraction', 'price'])
    balance = read_table(directory, 'supply_demand.csv', ['replicate', 'trade_fraction', 'demand_mwh', 'supply_mwh'], ['trade_fraction', 'demand_mwh', 'supply_mwh'])
    references = normalization(directory, ['manipulation_cost', 'price'])
    if (costs['capital_cost'] < 0).any() or (balance['supply_mwh'] <= 0).any() or (balance['demand_mwh'] < 0).any():
        raise ValueError('Invalid capital, supply, or demand measurements')
    for target in TARGETS:
        require_methods(costs.loc[np.isclose(costs['target_multiplier'], target)], ATTACK_METHODS)
    summary = grouped_summary(costs, ['method', 'target_multiplier'], ['capital_cost']) / references['manipulation_cost']
    if balance.duplicated(['replicate', 'trade_fraction']).any():
        raise ValueError('Supply-demand measurements must have one row per replicate and fraction')
    if ((balance['trade_fraction'] < 0) | (balance['trade_fraction'] > 1)).any():
        raise ValueError('Supply-demand trade_fraction must be in [0, 1]')
    plotting = pyplot()
    figure = plotting.figure(figsize=(15, 5), constrained_layout=True)
    layout = figure.add_gridspec(2, 2, height_ratios=[1, 1], width_ratios=[1, 1])
    upper = figure.add_subplot(layout[0, 0])
    lower = figure.add_subplot(layout[1, 0], sharex=upper)
    response = figure.add_subplot(layout[:, 1])
    locations = np.arange(len(TARGETS))
    width = 0.15
    maximum = float(summary['capital_cost'].max())
    for position, method in enumerate(ATTACK_METHODS):
        values = summary.loc[method].reindex(TARGETS)['capital_cost']
        if ((values > break_low) & (values < break_high)).any():
            raise ValueError('A measured cost lies inside the axis break; choose different break limits')
        for axis in [upper, lower]:
            axis.bar(locations + (position - 2) * width, values, width=width,
                     color=COLORS[method], hatch=HATCHES[method], edgecolor='black', linewidth=0.5, label=method)
    upper.set_ylim(break_high, max(break_high * 1.1, maximum * 1.08))
    lower.set_ylim(0, break_low)
    upper.spines['bottom'].set_visible(False)
    lower.spines['top'].set_visible(False)
    upper.tick_params(axis='x', which='both', bottom=False, labelbottom=False)
    for axis, vertical in [(upper, 0), (lower, 1)]:
        for horizontal in [0, 1]:
            axis.plot([horizontal - 0.012, horizontal + 0.012], [vertical - 0.025, vertical + 0.025], transform=axis.transAxes, color='black', clip_on=False)
    lower.set_xticks(locations, [f'×{target:.1f}' for target in TARGETS])
    upper.legend(fontsize=7, ncol=5)
    upper.set_ylabel('Normalized Cost')
    tidy_axis(lower, '(a) Cost of Dictating Prices', 'Multiple of Dictated Energy Price', 'Normalized Cost')
    draw_trajectories(response, prices, references['price'], '(b) Energy Supply-Demand Response')
    balance = balance.assign(ratio=balance['demand_mwh'] / balance['supply_mwh'])
    ratio = balance.groupby('trade_fraction')['ratio'].mean().sort_index()
    right = response.twinx()
    right.plot(ratio.index, ratio.to_numpy(), '--', color='black', label='Demand / Supply', linewidth=1)
    right.set_ylabel('Demand / Supply')
    handles, labels = response.get_legend_handles_labels()
    ratio_handles, ratio_labels = right.get_legend_handles_labels()
    response.legend(handles + ratio_handles, labels + ratio_labels, fontsize=7, ncol=4)
    return figure


def main(argv=None):
    parser = parser_for(8)
    parser.add_argument('--cost-break-low', type=float, default=1.0)
    parser.add_argument('--cost-break-high', type=float, default=1000.0)
    arguments = parser.parse_args(argv)
    figure = build_figure(arguments.data, arguments.cost_break_low, arguments.cost_break_high)
    export_figure(figure, arguments.output, 8, arguments.data)
    pyplot().close(figure)


if __name__ == '__main__':
    main()
