import numpy as np


def evaluate(result, orders, tariffs):
    requested = sum(order.energy_mwh for order in orders if order.side == 'buy')
    offered = sum(order.energy_mwh for order in orders if order.side == 'sell')
    delivered = sum(trade.delivered_mwh for trade in result.trades)
    injected = sum(trade.injected_mwh for trade in result.trades)
    buyer_utility = sum(tariffs[trade.buyer_region][1] * trade.delivered_mwh - trade.buyer_payment for trade in result.trades)
    seller_utility = sum(trade.seller_receipt - tariffs[trade.seller_region][0] * trade.injected_mwh for trade in result.trades)
    grid_buy = max(0.0, requested - delivered)
    grid_sell = max(0.0, offered - injected)
    prices = np.array([trade.buyer_payment / trade.delivered_mwh for trade in result.trades])
    weights = np.array([trade.delivered_mwh for trade in result.trades])
    volumes = {}
    for trade in result.trades:
        volumes[trade.seller] = volumes.get(trade.seller, 0) + trade.injected_mwh
    shares = np.array(list(volumes.values())) / injected if injected else np.array([])
    weighted_price = float(np.average(prices, weights=weights)) if delivered else None
    denominator = delivered + grid_buy + grid_sell
    return {'method': result.method, 'trade_count': len(result.trades),
            'cleared_mwh': delivered, 'injected_mwh': injected, 'loss_mwh': injected - delivered,
            'grid_buy_mwh': grid_buy, 'grid_sell_mwh': grid_sell,
            'completion_rate': delivered / denominator if denominator else 0.0,
            'buyer_fill_rate': delivered / requested if requested else 0.0,
            'buyer_utility': buyer_utility, 'seller_utility': seller_utility,
            'supplier_hhi': float(np.sum((shares * 100) ** 2)),
            'weighted_price': weighted_price,
            'price_std': float(np.sqrt(np.average((prices - weighted_price) ** 2, weights=weights))) if delivered else None,
            'fees': sum(trade.fee for trade in result.trades)}
