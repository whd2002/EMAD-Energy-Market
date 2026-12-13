"""Figure 5(a-d): transaction volume-price distributions. Not executed/tested."""

from .common import parser_for, pyplot, read_trades, heatmap, export_figure


def build_figure(directory):
    trades = read_trades(directory)
    plotting = pyplot()
    figure, axes = plotting.subplots(1, 4, figsize=(17, 4.5), constrained_layout=True)
    for axis, method, panel in zip(axes, ['EMAD', 'DPN', 'ODB', 'OA'], ['a', 'b', 'c', 'd']):
        artist = heatmap(axis, trades, method, f'({panel}) {method} Market Performance')
        figure.colorbar(artist, ax=axis, label='Count', shrink=0.8)
    return figure


def main(argv=None):
    arguments = parser_for(5).parse_args(argv)
    figure = build_figure(arguments.data)
    export_figure(figure, arguments.output, 5, arguments.data)
    pyplot().close(figure)


if __name__ == '__main__':
    main()
