"""Figure 7(a-d): scaling utilities, HHI, and price boxplots. Unrun/untested."""

import numpy as np
from .common import METHODS, COLORS, HATCHES, USER_SCALES, parser_for, pyplot
from .common import read_table, normalization, require_methods, grouped_summary, tidy_axis, export_figure


def build_figure(directory):
    metrics = read_table(directory, 'scaling_metrics.csv',
                         ['method', 'user_scale', 'replicate', 'buyer_utility', 'seller_utility', 'hhi'],
                         ['user_scale', 'buyer_utility', 'seller_utility', 'hhi'])
    prices = read_table(directory, 'scaling_prices.csv', ['method', 'user_scale', 'replicate', 'price'], ['user_scale', 'price'])
    references = normalization(directory, ['buyer_utility', 'seller_utility', 'hhi', 'price'])
    for frame in [metrics, prices]:
        for scale in USER_SCALES:
            require_methods(frame.loc[frame['user_scale'] == scale])
    summary = grouped_summary(metrics, ['method', 'user_scale'], ['buyer_utility', 'seller_utility', 'hhi'])
    plotting = pyplot()
    figure, axes = plotting.subplots(1, 4, figsize=(18, 4.5), constrained_layout=True)
    locations = np.arange(len(USER_SCALES))
    width = 0.12
    for metric, axis, panel, label in [('buyer_utility', axes[0], 'a', 'Buyer Utility'), ('seller_utility', axes[1], 'b', 'Seller Utility')]:
        for position, method in enumerate(METHODS):
            values = summary.loc[method].reindex(USER_SCALES)[metric] / references[metric]
            axis.bar(locations + (position - 2.5) * width, values, width=width, color=COLORS[method], hatch=HATCHES[method], edgecolor='black', linewidth=0.5, label=method)
        axis.set_xticks(locations, [f'×{scale:.1f}' for scale in USER_SCALES])
        axis.legend(fontsize=6, ncol=3)
        tidy_axis(axis, f'({panel}) {label}', 'Scaling User Number', f'Normalized {label}')
    markers = ['o', 's', '^', 'D', 'v', '+']
    for method, marker in zip(METHODS, markers):
        values = summary.loc[method].reindex(USER_SCALES)['hhi'] / references['hhi']
        axes[2].plot(locations, values, marker=marker, color=COLORS[method], label=method)
    axes[2].set_xticks(locations, [f'×{scale:.1f}' for scale in USER_SCALES])
    axes[2].legend(fontsize=6, ncol=3)
    tidy_axis(axes[2], '(c) HHI Parameter', 'Scaling User Number', 'Normalized HHI')
    for position, method in enumerate(METHODS):
        samples = [prices.loc[(prices['method'] == method) & (prices['user_scale'] == scale), 'price'].to_numpy() / references['price'] for scale in USER_SCALES]
        boxes = axes[3].boxplot(samples, positions=locations + (position - 2.5) * width, widths=width * 0.9,
                               patch_artist=True, manage_ticks=False, showfliers=True,
                               medianprops={'color': 'black'}, flierprops={'markersize': 2})
        for box in boxes['boxes']:
            box.set_facecolor(COLORS[method])
        axes[3].plot([], [], color=COLORS[method], linewidth=6, label=method)
    axes[3].set_xticks(locations, [f'×{scale:.1f}' for scale in USER_SCALES])
    axes[3].legend(fontsize=6, ncol=3)
    tidy_axis(axes[3], '(d) Energy Price', 'Scaling User Number', 'Normalized Price')
    return figure


def main(argv=None):
    arguments = parser_for(7).parse_args(argv)
    figure = build_figure(arguments.data)
    export_figure(figure, arguments.output, 7, arguments.data)
    pyplot().close(figure)


if __name__ == '__main__':
    main()
