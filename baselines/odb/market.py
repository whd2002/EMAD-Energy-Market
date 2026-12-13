from .book import LimitOrderBook
from .commitment import GenerationUnit, schedule_portfolio


def clear(orders, grid, tariffs, time_in_force=None, book_events=None, **options):
    book = LimitOrderBook(grid, tariffs)
    instructions = time_in_force or {}
    timeline = [(order.arrival, 0, position, order) for position, order in enumerate(orders)]
    timeline += [(event['arrival'], 1, position, event) for position, event in enumerate(book_events or [])]
    for arrival, event_kind, position, event in sorted(timeline, key=lambda item: item[:3]):
        if event_kind == 0:
            book.submit(event, instructions.get(event.order_id, 'GTC'))
        elif event['type'] == 'cancel':
            book.cancel(event['order_id'], event['user_id'])
        elif event['type'] == 'amend':
            book.amend(event['order_id'], event['user_id'], event['remaining_mwh'],
                       event['limit_price'], event['arrival'])
        else:
            raise ValueError('Unknown book event')
    return book.finish()


def clear_portfolio(units, prices, sale_capacity_mwh, buyer_orders, grid_factory, tariffs, **schedule_options):
    schedule = schedule_portfolio(units, prices, sale_capacity_mwh, **schedule_options)
    combined = list(buyer_orders) + schedule['orders']
    results = {}
    for slot in sorted({order.slot for order in combined}):
        selected = [order for order in combined if order.slot == slot]
        result = clear(selected, grid_factory(slot), tariffs)
        result.diagnostics['unit_commitment_objective'] = schedule['objective_cost_minus_revenue']
        results[slot] = result
    return results, schedule
