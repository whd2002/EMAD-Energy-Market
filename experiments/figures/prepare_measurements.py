"""Source-only aggregation helpers. No simulation or automatic file output.

These helpers express explicit accounting choices; they do not recover missing
paper data or substitute synthetic runs for manuscript measurements.
"""

import pandas as pd


def transaction_records(trades, price_definition):
    """Convert executed trades into Figure 5/6 records with explicit prices.

    all_in_delivered uses buyer_payment / delivered_mwh. An independently
    recorded price_per_mwh is required for executed_unit or pool_spot prices.
    """
    if price_definition == 'all_in_delivered':
        if (trades['delivered_mwh'] <= 0).any():
            raise ValueError('Delivered energy must be positive')
        prices = trades['buyer_payment'] / trades['delivered_mwh']
    elif price_definition in {'executed_unit', 'pool_spot'}:
        if 'price_per_mwh' not in trades:
            raise ValueError('The selected price definition requires directly recorded prices')
        prices = trades['price_per_mwh']
    else:
        raise ValueError('Explicitly select all_in_delivered, executed_unit, or pool_spot')
    return pd.DataFrame({'method': trades['method'], 'trade_volume_mwh': trades['delivered_mwh'],
                         'price_per_mwh': prices})


def completion_records(metrics, include_grid_exports):
    """Select, rather than silently guess, the grid-energy denominator."""
    grid_energy = metrics['grid_buy_mwh'].copy()
    if include_grid_exports:
        grid_energy = grid_energy + metrics['grid_sell_mwh']
    return pd.DataFrame({'method': metrics['method'], 'cleared_mwh': metrics['cleared_mwh'],
                         'grid_mwh': grid_energy})


def participant_hhi(volumes):
    """Compute percentage-share HHI from explicitly selected participant volumes."""
    if (volumes['energy_mwh'] < 0).any():
        raise ValueError('Participant energy volumes cannot be negative')
    grouped = volumes.groupby(['method', 'user_scale', 'replicate', 'participant_id'])['energy_mwh'].sum()
    totals = grouped.groupby(level=['method', 'user_scale', 'replicate']).transform('sum')
    if (totals <= 0).any():
        raise ValueError('HHI requires positive total volume in each group')
    return ((100 * grouped / totals) ** 2).groupby(level=['method', 'user_scale', 'replicate']).sum().rename('hhi').reset_index()


def scaling_metric_records(utilities, participant_volumes):
    """Combine genuine participant utilities and declared HHI volume records."""
    keys = ['method', 'user_scale', 'replicate']
    values = utilities.groupby(keys)[['buyer_utility', 'seller_utility']].sum().reset_index()
    concentration = participant_hhi(participant_volumes)
    combined = values.merge(concentration, on=keys, how='outer', validate='one_to_one', indicator=True)
    if not combined['_merge'].eq('both').all():
        raise ValueError('Utility and HHI experiment groups must match')
    return combined.drop(columns='_merge')


def stress_metric_records(regional_metrics, affected_region, include_grid_exports):
    """Select actual affected-region measurements for Figure 9."""
    selected = regional_metrics.loc[regional_metrics['region'] == affected_region].copy()
    if selected.empty:
        raise ValueError('No records for the specified affected region')
    selected['grid_mwh'] = selected['grid_buy_mwh']
    if include_grid_exports:
        selected['grid_mwh'] = selected['grid_mwh'] + selected['grid_sell_mwh']
    return selected[['scenario', 'method', 'replicate', 'buyer_utility', 'seller_utility', 'cleared_mwh', 'grid_mwh']]
