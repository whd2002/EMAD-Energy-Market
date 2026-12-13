from common.types import MarketResult, Trade
from .pool import ConcentratedPool


def clear(orders, grid, tariffs, liquidity_per_region=2000.0, fee_rate=0.003,
          pooled=False, method='EMAD', **options):
    pools = {}
    if pooled:
        lower = max(bounds[0] for bounds in tariffs.values())
        upper = min(bounds[1] for bounds in tariffs.values())
        if lower >= upper:
            return MarketResult(method, diagnostics={'reason': 'empty_common_tariff_interval'})
        pools['global'] = ConcentratedPool(lower, upper, liquidity_per_region * len(tariffs), fee_rate)
    else:
        pools = {region: ConcentratedPool(*bounds, liquidity_per_region, fee_rate) for region, bounds in tariffs.items()}
    deposits = {name: [] for name in pools}
    result = MarketResult(method)
    rejected = 0
    for order in sorted(orders, key=lambda item: (item.arrival, item.order_id)):
        if order.side == 'sell':
            pool_id = 'global' if pooled else order.region
            pool = pools[pool_id]
            try:
                quote = pool.quote_sell(order.energy_mwh)
                if (quote.money - quote.fee) / order.energy_mwh < max(tariffs[order.region][0], order.limit_price):
                    rejected += 1
                    continue
                quote = pool.sell(order.energy_mwh)
            except ValueError:
                rejected += 1
                continue
            deposits[pool_id].append({'seller': order.user_id, 'order': order,
                                     'energy': order.energy_mwh, 'remaining': order.energy_mwh,
                                     'money': quote.money, 'fee': quote.fee})
            continue
        candidates = []
        for pool_id, pool in pools.items():
            for deposit in deposits[pool_id]:
                seller = deposit['order']
                if seller.user_id == order.user_id:
                    continue
                grid_quote = grid.quote(seller.node, order.node, order.energy_mwh)
                if not grid_quote.feasible or grid_quote.injected_mwh > deposit['remaining'] + 1e-9:
                    continue
                try:
                    swap = pool.quote_buy(grid_quote.injected_mwh)
                except ValueError:
                    continue
                total = swap.money + swap.fee
                if total > min(order.limit_price, tariffs[order.region][1]) * order.energy_mwh + 1e-9:
                    continue
                candidates.append((total, seller.order_id, pool_id, deposit, grid_quote))
        if not candidates:
            rejected += 1
            continue
        total, _, pool_id, deposit, grid_quote = min(candidates, key=lambda item: (item[0], item[1]))
        swap = pools[pool_id].buy(grid_quote.injected_mwh)
        deposit['remaining'] -= grid_quote.injected_mwh
        seller = deposit['order']
        seller_receipt = (deposit['money'] - deposit['fee']) * grid_quote.injected_mwh / deposit['energy']
        seller_fee = deposit['fee'] * grid_quote.injected_mwh / deposit['energy']
        grid.commit(grid_quote, seller.node, order.node)
        result.trades.append(Trade(order.user_id, seller.user_id, order.order_id, seller.order_id,
                                   order.region, seller.region, order.energy_mwh, grid_quote.injected_mwh,
                                   total, seller_receipt, swap.fee + seller_fee, pool_id))
    for pool_id, pool in pools.items():
        result.settlement.append({'pool': pool_id, 'final_price': pool.price,
                                  **pool.finalize(deposits[pool_id])})
    result.diagnostics.update({'rejected_orders': rejected, 'routing': 'exhaustive_atomic_candidate_search',
                               'grid_backend': 'dc_ptdf_i2r_approximation',
                               'loss_account_mwh': sum(trade.injected_mwh - trade.delivered_mwh for trade in result.trades)})
    return result
