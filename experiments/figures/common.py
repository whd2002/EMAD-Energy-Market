"""Shared plotting/data conventions; newly written, not executed or tested."""

import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd


METHODS = ['EMAD', 'DPN', 'ODB', 'OA', 'DA', 'ADMM']
COLORS = {'EMAD': '#f6a25b', 'DPN': '#0785c8', 'ODB': '#31945e',
          'OA': '#9371db', 'DA': '#d66262', 'ADMM': '#8b8b8b'}
HATCHES = {'EMAD': '///', 'DPN': '\\\\', 'ODB': 'xxx', 'OA': '++', 'DA': '---', 'ADMM': '||||'}
SCENARIOS = ['EDR', 'DL', 'GC', 'RCA']
USER_SCALES = [0.5, 1.0, 1.5, 2.0]


def pyplot():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    return plt


def parser_for(number):
    parser = argparse.ArgumentParser(description=f'Manuscript Figure {number}; requires supplied measurements')
    parser.add_argument('--data', type=Path, required=True, help='Directory of CSV inputs; no simulation fallback')
    parser.add_argument('--output', type=Path, required=True, help='Explicit destination for a future user-requested plot')
    return parser


def read_table(directory, filename, columns, numeric=()):
    frame = pd.read_csv(Path(directory) / filename)
    missing = set(columns) - set(frame.columns)
    if missing:
        raise ValueError(f'{filename}: missing columns {sorted(missing)}')
    if frame.empty:
        raise ValueError(f'{filename}: empty input; no synthetic data will be inserted')
    for column in numeric:
        frame[column] = pd.to_numeric(frame[column], errors='raise')
        if not np.isfinite(frame[column].to_numpy(dtype=float)).all():
            raise ValueError(f'{filename}: nonfinite {column}')
    if 'method' in frame and not set(frame['method']).issubset(METHODS):
        raise ValueError(f'{filename}: unknown method')
    if 'scenario' in frame:
        frame['scenario'] = frame['scenario'].str.upper()
        if not set(frame['scenario']).issubset(SCENARIOS):
            raise ValueError(f'{filename}: unknown scenario')
    return frame


def normalization(directory, keys):
    values = json.loads((Path(directory) / 'normalization.json').read_text(encoding='utf-8'))
    for key in keys:
        if key not in values or not isinstance(values[key], (int, float)) or not np.isfinite(values[key]) or values[key] <= 0:
            raise ValueError(f'Provide a positive, documented normalization reference for {key}')
    return values


def require_methods(frame, methods=METHODS):
    missing = set(methods) - set(frame['method'])
    if missing:
        raise ValueError(f'Missing methods: {sorted(missing)}')


def tidy_axis(axis, title, xlabel=None, ylabel=None):
    axis.set_title(title)
    if xlabel:
        axis.set_xlabel(xlabel)
    if ylabel:
        axis.set_ylabel(ylabel)
    axis.grid(axis='y', alpha=0.2)
    axis.set_axisbelow(True)


def export_figure(figure, output, number, inputs):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f'Refusing to replace {output}')
    figure.savefig(output, dpi=300, bbox_inches='tight')
    output.with_suffix(output.suffix + '.json').write_text(json.dumps({
        'figure': number, 'input_directory': str(Path(inputs)),
        'kind': 'plot_from_user_supplied_data', 'original_paper_image': False,
        'scientific_replication_verified': False,
    }, indent=2), encoding='utf-8')


def read_trades(directory):
    frame = read_table(directory, 'trades.csv', ['method', 'trade_volume_mwh', 'price_per_mwh'],
                       ['trade_volume_mwh', 'price_per_mwh'])
    if (frame[['trade_volume_mwh', 'price_per_mwh']] <= 0).any().any():
        raise ValueError('Trade volumes and prices must be positive')
    return frame


def heatmap(axis, trades, method, title):
    subset = trades.loc[trades['method'] == method]
    if subset.empty:
        raise ValueError(f'No transactions for {method}')
    volumes = subset['trade_volume_mwh'].to_numpy()
    prices = subset['price_per_mwh'].to_numpy()
    counts, _, _ = np.histogram2d(volumes, prices,
                                 bins=([0, 150, 250, 350, 450, np.inf], [0, 40, 55, 70, 85, np.inf]))
    values = counts.T[::-1]
    artist = axis.imshow(values, cmap='Blues', aspect='auto')
    total = values.sum()
    for row in range(5):
        for column in range(5):
            count = int(values[row, column])
            color = 'white' if count > values.max() * 0.55 else 'black'
            axis.text(column, row, f'{count}\n({count / total:.1%})', ha='center', va='center', fontsize=6, color=color)
    axis.set_xticks(range(5), ['<150', '150-250', '250-350', '350-450', '450+'], rotation=30)
    axis.set_yticks(range(5), ['85+', '70-85', '55-70', '40-55', '<40'])
    axis.set(xlabel='Trade Volume (MWh)', ylabel='Price ($/MWh)', title=title)
    return artist


def grouped_summary(frame, group_columns, values):
    duplicates = frame.duplicated(group_columns + ['replicate'])
    if duplicates.any():
        raise ValueError('Expected one measurement per group and replicate; aggregate slots explicitly first')
    return frame.groupby(group_columns, sort=True)[values].mean()


def draw_trajectories(axis, frame, price_reference, title, inset=False):
    require_methods(frame)
    if ((frame['trade_fraction'] < 0) | (frame['trade_fraction'] > 1)).any():
        raise ValueError('trade_fraction must be in [0, 1]')
    if frame.duplicated(['method', 'replicate', 'trade_fraction']).any():
        raise ValueError('Duplicate trajectory sample within a replicate')
    traces = {}
    for method in METHODS:
        subset = frame.loc[frame['method'] == method].copy()
        subset['normalized_price'] = subset['price'] / price_reference
        trace = subset.groupby('trade_fraction')['normalized_price'].agg(['mean', 'std', 'count']).sort_index()
        horizontal = trace.index.to_numpy(dtype=float)
        center = trace['mean'].to_numpy()
        axis.plot(horizontal, center, color=COLORS[method], label=method, linewidth=1.3)
        repeated = trace['count'].to_numpy() > 1
        if repeated.any():
            deviation = trace['std'].fillna(0).to_numpy()
            axis.fill_between(horizontal, center - deviation, center + deviation,
                              where=repeated, color=COLORS[method], alpha=0.12)
        traces[method] = (horizontal, center)
    tidy_axis(axis, title, 'Scaling Trade Number', 'Normalized Price')
    axis.set_xlim(0, 1)
    axis.legend(fontsize=7, ncol=3)
    if inset:
        zoom = axis.inset_axes([0.53, 0.10, 0.43, 0.38])
        selected = []
        for method, (horizontal, center) in traces.items():
            zoom.plot(horizontal, center, color=COLORS[method], linewidth=0.9)
            selected.extend(center[horizontal >= 0.55])
        zoom.set_xlim(0.55, 1)
        if selected:
            lower, upper = min(selected), max(selected)
            padding = max(0.01, (upper - lower) * 0.1)
            zoom.set_ylim(lower - padding, upper + padding)
        zoom.tick_params(labelsize=6)
    return traces
