from common.bilateral import execute_pair, feasible_quantity
from common.types import MarketResult


def clear(orders, grid, tariffs, **options):
    result = MarketResult('ODB')
    remaining = {order.order_id: order.energy_mwh for order in orders}
    book = {'buy': [], 'sell': []}
    for incoming in sorted(orders, key=lambda item: (item.arrival, item.order_id)):
        opposite = 'sell' if incoming.side == 'buy' else 'buy'
        resting = sorted(book[opposite], key=lambda item: (item.limit_price if opposite == 'sell' else -item.limit_price, item.arrival, item.order_id))
        for maker in resting:
            buyer, seller = (incoming, maker) if incoming.side == 'buy' else (maker, incoming)
            if buyer.limit_price < seller.limit_price:
                continue
            quantity = feasible_quantity(buyer, seller, remaining[incoming.order_id], grid, remaining)
            if quantity < 1e-7:
                continue
            quote = grid.quote(seller.node, buyer.node, quantity)
            seller_price = maker.limit_price
            buyer_price = seller_price * quote.injected_mwh / quantity
            execute_pair(buyer, seller, quantity, buyer_price, seller_price, grid, remaining, tariffs, result)
            if remaining[incoming.order_id] < 1e-7:
                break
        book[incoming.side].append(incoming)
    result.diagnostics = {'allocation': 'price_time_priority', 'execution_price': 'resting_limit_plus_buyer_loss',
                          'fidelity': 'order_book_adapter_without_unit_commitment_milp'}
    return result
