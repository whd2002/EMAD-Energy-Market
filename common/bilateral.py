from common.types import Trade


def execute_pair(buyer, seller, delivered, buyer_unit_price, seller_unit_price,
                 grid, remaining, tariffs, result):
    if delivered <= 1e-9 or buyer.user_id == seller.user_id:
        return False
    quote = grid.quote(seller.node, buyer.node, delivered)
    if not quote.feasible or quote.injected_mwh > remaining[seller.order_id] + 1e-8:
        return False
    payment = buyer_unit_price * delivered
    receipt = seller_unit_price * quote.injected_mwh
    if payment + 1e-8 < receipt:
        return False
    if payment > min(buyer.limit_price, tariffs[buyer.region][1]) * delivered + 1e-8:
        return False
    if receipt + 1e-8 < max(seller.limit_price, tariffs[seller.region][0]) * quote.injected_mwh:
        return False
    grid.commit(quote, seller.node, buyer.node)
    remaining[buyer.order_id] -= delivered
    remaining[seller.order_id] -= quote.injected_mwh
    result.trades.append(Trade(buyer.user_id, seller.user_id, buyer.order_id, seller.order_id,
                               buyer.region, seller.region, delivered, quote.injected_mwh,
                               payment, receipt, payment - receipt))
    return True


def feasible_quantity(buyer, seller, maximum, grid, remaining):
    lower, upper = 0.0, min(maximum, remaining[buyer.order_id], remaining[seller.order_id])
    for _ in range(40):
        middle = (lower + upper) / 2
        if middle <= 1e-12:
            break
        quote = grid.quote(seller.node, buyer.node, middle)
        if quote.feasible and quote.injected_mwh <= remaining[seller.order_id]:
            lower = middle
        else:
            upper = middle
    return lower
