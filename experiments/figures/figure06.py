"""Figure 6(a-d): DA/ADMM heatmaps, completion, and matching runtime. Unrun."""

import numpy as np
from .common import METHODS, COLORS, USER_SCALES, parser_for, pyplot, read_table, read_trades
from .common import heatmap, require_methods, tidy_axis, export_figure


def completion_rates(frame):
    if (frame[['cleared_mwh', 'grid_mwh']] < 0).any().any():
        raise ValueError('Energy must be nonnegative')
    totals = frame.groupby('method')[['cleared_mwh', 'grid_mwh']].sum()
    denominator = totals.sum(axis=1)
    if (denominator <= 0).any():
        raise ValueError('Completion denominator must be positive')
    return totals['cleared_mwh'] / denominator


def build_figure(directory):
    trades = read_trades(directory)
    energy = read_table(directory, 'completion.csv', ['method', 'cleared_mwh', 'grid_mwh'], ['cleared_mwh', 'grid_mwh'])
    timings = read_table(directory, 'matching_times.csv', ['method', 'user_scale', 'match_id', 'seconds'], ['user_scale', 'seconds'])
    require_methods(energy)
    timings = timings.loc[timings['method'] == 'EMAD']
    if (timings['seconds'] < 0).any() or set(timings['user_scale']) != set(USER_SCALES):
        raise ValueError('Provide EMAD per-match timings at all four user scales')
    if timings.duplicated(['user_scale', 'match_id']).any():
        raise ValueError('match_id must identify an individual timed match within its scale')
    plotting = pyplot()
    figure, axes = plotting.subplots(1, 4, figsize=(18, 4.5), constrained_layout=True)
    for axis, method, panel in zip(axes[:2], ['DA', 'ADMM'], ['a', 'b']):
        artist = heatmap(axis, trades, method, f'({panel}) {method} Market Performance')
        figure.colorbar(artist, ax=axis, label='Count', shrink=0.8)
    rates = completion_rates(energy)
    axes[2].bar(METHODS, rates.reindex(METHODS), color=[COLORS[method] for method in METHODS], edgecolor='black')
    axes[2].tick_params(axis='x', labelrotation=30)
    for position, method in enumerate(METHODS):
        axes[2].text(position, rates[method] + 0.02, f'{rates[method]:.2f}', ha='center', fontsize=8)
    axes[2].set_ylim(0, 1.2)
    tidy_axis(axes[2], '(c) Order Completion Rate', 'Methods', 'Order Completion Rate')
    summary = timings.groupby('user_scale')['seconds'].agg(['max', 'min', 'mean']).reindex(USER_SCALES)
    locations = np.arange(len(USER_SCALES))
    for offset, (column, label, color) in enumerate([('max', 'Maximum', '#d66262'), ('min', 'Minimum', '#0785c8'), ('mean', 'Average', '#8b8b8b')]):
        bars = axes[3].bar(locations + (offset - 1) * 0.24, summary[column], width=0.24, label=label, color=color, edgecolor='black')
        axes[3].bar_label(bars, fmt='%.2f', fontsize=7, padding=2)
    axes[3].set_xticks(locations, [f'×{scale:.1f}' for scale in USER_SCALES])
    axes[3].legend(fontsize=8)
    tidy_axis(axes[3], '(d) Running Time', 'Scaling User Number', 'Matching Time (s)')
    return figure


def main(argv=None):
    arguments = parser_for(6).parse_args(argv)
    figure = build_figure(arguments.data)
    export_figure(figure, arguments.output, 6, arguments.data)
    pyplot().close(figure)


if __name__ == '__main__':
    main()
